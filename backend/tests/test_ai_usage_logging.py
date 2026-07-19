from sqlalchemy import select

import pytest

from app.ai import AIQuestionGenerationService, GenerateQuestionsCommand
from app.ai.commands import ProviderRequest
from app.ai.errors import AIProviderTimeoutError
from app.ai.providers import FakeProvider
from app.ai.results import ProviderResponse, ProviderUsage
from app.ai.retry import AIRetryPolicy
from app.models import AILog


def command() -> GenerateQuestionsCommand:
    return GenerateQuestionsCommand(
        knowledge_point_id="kp-test",
        knowledge_point_name="测试知识点",
        grade_scope="初一",
        exam_category="代数",
        category="测试",
        difficulty="medium",
        question_types=("choice",),
        requested_count=1,
        prompt_version="question-generation.v1",
    )


async def no_sleep(_delay: float) -> None:
    return None


class UsageProvider:
    name = "mock-provider"
    model = "mock-model"

    def __init__(self, fail_first: bool = False) -> None:
        self.fail_first = fail_first
        self.call_count = 0

    async def health_check(self):
        raise NotImplementedError

    async def generate_structured(self, request: ProviderRequest) -> ProviderResponse:
        self.call_count += 1
        if self.fail_first and self.call_count == 1:
            raise AIProviderTimeoutError("secret-key Authorization prompt body")
        fake_response = await FakeProvider(mode="validQuestions").generate_structured(request)
        return ProviderResponse(
            data=fake_response.data,
            provider=self.name,
            model=self.model,
            request_id="provider-request-001",
            finish_reason="stop",
            usage=ProviderUsage(input_tokens=100, output_tokens=50),
        )


@pytest.mark.anyio
async def test_success_log_records_tokens_request_id_and_latency(db_session) -> None:
    provider = UsageProvider()
    result = await AIQuestionGenerationService(
        db_session,
        provider,
        retry_policy=AIRetryPolicy(max_retries=2, sleep_func=no_sleep),
    ).generate_questions(command())
    log = db_session.scalar(select(AILog).where(AILog.generation_batch_id == result.batch_id))
    assert log is not None
    assert log.attempt == 1
    assert log.input_tokens == 100
    assert log.output_tokens == 50
    assert log.total_tokens == 150
    assert log.provider_request_id == "provider-request-001"
    assert log.latency_ms is not None and log.latency_ms >= 0


@pytest.mark.anyio
async def test_timeout_then_success_writes_two_attempts_for_one_batch(db_session) -> None:
    provider = UsageProvider(fail_first=True)
    result = await AIQuestionGenerationService(
        db_session,
        provider,
        retry_policy=AIRetryPolicy(max_retries=2, sleep_func=no_sleep),
    ).generate_questions(command())
    logs = list(db_session.scalars(
        select(AILog).where(AILog.generation_batch_id == result.batch_id).order_by(AILog.attempt)
    ))
    assert provider.call_count == 2
    assert len({log.generation_batch_id for log in logs}) == 1
    assert [log.attempt for log in logs] == [1, 2]
    assert [log.status for log in logs] == ["timeout", "succeeded"]
    assert logs[0].error_code == "AI_PROVIDER_TIMEOUT"
    assert logs[0].input_tokens is None
    assert logs[1].total_tokens == 150
    assert logs[0].trace_id == logs[1].trace_id


@pytest.mark.anyio
async def test_attempt_logs_do_not_store_sensitive_error_or_prompt(db_session) -> None:
    result = await AIQuestionGenerationService(
        db_session,
        UsageProvider(fail_first=True),
        retry_policy=AIRetryPolicy(max_retries=2, sleep_func=no_sleep),
    ).generate_questions(command())
    logs = list(db_session.scalars(select(AILog).where(AILog.generation_batch_id == result.batch_id)))
    serialized = " ".join(str(value) for log in logs for value in vars(log).values())
    for forbidden in ("secret-key", "Authorization", "systemPrompt", "userPrompt", "测试知识点"):
        assert forbidden not in serialized
