from datetime import datetime, timezone
from time import perf_counter
from typing import Protocol, TYPE_CHECKING
from uuid import uuid4

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.ai.commands import ProviderRequest
from app.ai.errors import (
    AIConfigurationError,
    AIError,
    AIGenerationValidationError,
    AIOutputSchemaInvalidError,
    AIPromptVersionNotFoundError,
    AIProviderError,
    AIProviderRateLimitError,
    AIProviderTimeoutError,
)
from app.ai.generation_models import (
    CandidateGenerationResult,
    GenerationBatchResult,
    GenerateQuestionsCommand,
    QuestionGenerationResult,
)
from app.ai.interfaces import AIProvider
from app.ai.retry import AIRetryPolicy
from app.ai.usage import AIProviderAttempt
from app.ai.validation_errors import format_validation_error_summary
from app.ai.prompts import PromptContext, PromptRegistry, PromptRenderer, calculate_prompt_hash
from app.ai.schemas import CandidateQuestion, QuestionGenerationOutput
from app.ai.validators import CandidateValidationService, QuestionGenerationContext
from app.models import AIGenerationBatch, AILog

if TYPE_CHECKING:
    from app.services.ai_candidate_service import AICandidateService


class CandidateResultStore(Protocol):
    def create_candidates(
        self,
        result: QuestionGenerationResult,
        command: GenerateQuestionsCommand,
    ) -> list[object]: ...


SAFE_GENERATION_ERRORS = {
    "AI_PROVIDER_ERROR": "AI provider request failed",
    "AI_PROVIDER_TIMEOUT": "AI provider request timed out",
    "AI_PROVIDER_RATE_LIMIT": "AI provider rate limited",
    "AI_CONFIGURATION_ERROR": "AI provider configuration is invalid",
    "AI_PROMPT_VERSION_NOT_FOUND": "Prompt version was not found",
    "AI_OUTPUT_SCHEMA_INVALID": "AI output schema is invalid",
    "AI_VALIDATION_FAILED": "No generated candidate passed validation",
}


class AIQuestionGenerationService:
    def __init__(
        self,
        session: Session,
        provider: AIProvider,
        prompt_registry: PromptRegistry | None = None,
        validation_service: CandidateValidationService | None = None,
        candidate_service: CandidateResultStore | None = None,
        retry_policy: AIRetryPolicy | None = None,
    ) -> None:
        self.session = session
        self.provider = provider
        self.prompt_registry = prompt_registry or PromptRegistry()
        self.validation_service = validation_service or CandidateValidationService()
        self.candidate_service = candidate_service
        self.retry_policy = retry_policy or AIRetryPolicy()

    def get_batch(self, batch_id: str) -> GenerationBatchResult | None:
        batch = self.session.get(AIGenerationBatch, batch_id)
        if batch is None:
            return None
        return GenerationBatchResult(
            batch_id=batch.id,
            status=batch.status,
            requested_count=batch.requested_count,
            generated_count=batch.generated_count,
            valid_count=batch.valid_count,
            invalid_count=batch.invalid_count,
            created_at=batch.created_at,
            finished_at=batch.finished_at,
        )

    async def generate_questions(self, command: GenerateQuestionsCommand) -> QuestionGenerationResult:
        trace_id = str(uuid4())
        started = perf_counter()
        batch = self._create_batch(command)
        self._set_batch_status(batch, "running")
        request_hash: str | None = None
        attempt_logs: list[AILog] = []

        try:
            definition = self.prompt_registry.get(command.prompt_version)
            prompt_context = PromptContext(
                knowledge_point_id=command.knowledge_point_id,
                knowledge_point_name=command.knowledge_point_name,
                grade_scope=command.grade_scope,
                exam_category=command.exam_category,
                category=command.category,
                difficulty=command.difficulty,
                question_types=command.question_types,
                requested_count=command.requested_count,
                ai_prompt_hint=None,
                ai_restriction=None,
            )
            rendered = PromptRenderer.render(definition, prompt_context)
            request_hash = calculate_prompt_hash(command.prompt_version, prompt_context)
            request = ProviderRequest(
                operation="generateQuestions",
                schema_version=rendered.schema_version,
                payload={
                    "systemPrompt": rendered.system_prompt,
                    "userPrompt": rendered.user_prompt,
                    "count": command.requested_count,
                    "questionTypes": list(command.question_types),
                    "difficulty": command.difficulty,
                },
            )
            response = await self.retry_policy.execute(
                lambda: self.provider.generate_structured(request),
                on_attempt=lambda attempt: attempt_logs.append(self._write_attempt_log(
                    batch=batch,
                    trace_id=trace_id,
                    request_hash=request_hash,
                    attempt=attempt,
                )),
            )

            try:
                output = QuestionGenerationOutput.model_validate(response.data)
            except ValidationError as error:
                raise AIOutputSchemaInvalidError(
                    SAFE_GENERATION_ERRORS["AI_OUTPUT_SCHEMA_INVALID"],
                    validation_summary=format_validation_error_summary(error),
                ) from error

            result_items = self._validate_candidates(output.questions, command)
            generated_count = len(result_items)
            valid_count = sum(item.validation_result.valid for item in result_items)
            invalid_count = generated_count - valid_count
            status = self._completion_status(command.requested_count, valid_count)
            failure = AIGenerationValidationError(
                SAFE_GENERATION_ERRORS["AI_VALIDATION_FAILED"]
            ) if status == "failed" else None

            self._finish_batch(
                batch,
                status=status,
                generated_count=generated_count,
                valid_count=valid_count,
                invalid_count=invalid_count,
                failure=failure,
            )
            self._finalize_attempt_log(
                attempt_logs[-1],
                status="validationFailed" if failure else status,
                generated_count=generated_count,
                valid_count=valid_count,
                invalid_count=invalid_count,
                error=failure,
            )
            generation_result = QuestionGenerationResult(
                batch_id=batch.id,
                status=status,
                requested_count=command.requested_count,
                generated_count=generated_count,
                valid_count=valid_count,
                invalid_count=invalid_count,
                candidates=tuple(result_items),
            )
            if self.candidate_service is not None:
                self.candidate_service.create_candidates(generation_result, command)
            return generation_result
        except (AIPromptVersionNotFoundError, AIOutputSchemaInvalidError, AIProviderError, AIConfigurationError) as error:
            safe_error = self._sanitize_error(error)
            self._finish_batch(batch, status="failed", failure=safe_error)
            if attempt_logs and isinstance(error, AIOutputSchemaInvalidError):
                self._finalize_attempt_log(attempt_logs[-1], status="failed", error=safe_error)
            elif not attempt_logs:
                self._write_synthetic_log(
                    batch=batch,
                    trace_id=trace_id,
                    request_hash=request_hash,
                    latency_ms=self._latency_ms(started),
                    error=safe_error,
                )
            raise safe_error from error
        except AIError:
            raise
        except Exception as error:
            mapped = AIProviderError(SAFE_GENERATION_ERRORS["AI_PROVIDER_ERROR"])
            self._finish_batch(batch, status="failed", failure=mapped)
            if not attempt_logs:
                self._write_synthetic_log(
                    batch=batch,
                    trace_id=trace_id,
                    request_hash=request_hash,
                    latency_ms=self._latency_ms(started),
                    error=mapped,
                )
            raise mapped from error

    def _create_batch(self, command: GenerateQuestionsCommand) -> AIGenerationBatch:
        batch = AIGenerationBatch(
            operation="generateQuestions",
            provider=self.provider.name,
            model=self.provider.model,
            prompt_version=command.prompt_version,
            status="created",
            requested_count=command.requested_count,
        )
        self.session.add(batch)
        self.session.commit()
        return batch

    def _set_batch_status(self, batch: AIGenerationBatch, status: str) -> None:
        batch.status = status
        self.session.commit()

    def _validate_candidates(
        self,
        candidates: list[CandidateQuestion],
        command: GenerateQuestionsCommand,
    ) -> list[CandidateGenerationResult]:
        validation_context = QuestionGenerationContext(
            requested_difficulty=command.difficulty,
            allowed_question_types=command.question_types,
            supported_question_types=command.question_types,
        )
        accepted: list[CandidateQuestion] = []
        results: list[CandidateGenerationResult] = []
        for candidate in candidates:
            validation = self.validation_service.validate(candidate, validation_context, accepted)
            results.append(CandidateGenerationResult(candidate=candidate, validation_result=validation))
            if validation.valid:
                accepted.append(candidate)
        return results

    @staticmethod
    def _completion_status(requested_count: int, valid_count: int) -> str:
        if valid_count == requested_count:
            return "succeeded"
        if valid_count > 0:
            return "partiallySucceeded"
        return "failed"

    def _finish_batch(
        self,
        batch: AIGenerationBatch,
        *,
        status: str,
        generated_count: int = 0,
        valid_count: int = 0,
        invalid_count: int = 0,
        failure: AIError | None = None,
    ) -> None:
        batch.status = status
        batch.generated_count = generated_count
        batch.valid_count = valid_count
        batch.invalid_count = invalid_count
        batch.failure_code = failure.code if failure else None
        batch.failure_message = SAFE_GENERATION_ERRORS.get(failure.code) if failure else None
        batch.finished_at = datetime.now(timezone.utc)
        self.session.commit()

    def _write_attempt_log(
        self,
        *,
        batch: AIGenerationBatch,
        trace_id: str,
        request_hash: str | None,
        attempt: AIProviderAttempt,
    ) -> AILog:
        log = AILog(
            trace_id=trace_id,
            generation_batch_id=batch.id,
            operation="generateQuestions",
            provider=self.provider.name,
            model=self.provider.model,
            prompt_version=batch.prompt_version,
            status=attempt.status,
            attempt=attempt.attempt,
            latency_ms=attempt.latency_ms,
            input_tokens=attempt.input_tokens,
            output_tokens=attempt.output_tokens,
            total_tokens=attempt.total_tokens,
            requested_count=batch.requested_count,
            error_code=attempt.error_code,
            error_message=SAFE_GENERATION_ERRORS.get(attempt.error_code),
            request_hash=request_hash,
            provider_request_id=attempt.provider_request_id,
        )
        self.session.add(log)
        self.session.commit()
        return log

    def _finalize_attempt_log(
        self,
        log: AILog,
        *,
        status: str,
        generated_count: int = 0,
        valid_count: int = 0,
        invalid_count: int = 0,
        error: AIError | None = None,
    ) -> None:
        log.status = status
        log.returned_count = generated_count
        log.valid_count = valid_count
        log.invalid_count = invalid_count
        log.error_code = error.code if error else None
        log.error_message = self._safe_log_error_message(error)
        self.session.commit()

    def _write_synthetic_log(
        self,
        *,
        batch: AIGenerationBatch,
        trace_id: str,
        request_hash: str | None,
        latency_ms: int,
        error: AIError,
    ) -> None:
        self._write_attempt_log(
            batch=batch,
            trace_id=trace_id,
            request_hash=request_hash,
            attempt=AIProviderAttempt(
                attempt=1,
                status="failed",
                latency_ms=latency_ms,
                error_code=error.code,
            ),
        )

    @staticmethod
    def _latency_ms(started: float) -> int:
        return max(0, round((perf_counter() - started) * 1000))

    @staticmethod
    def _sanitize_error(error: AIError) -> AIError:
        message = SAFE_GENERATION_ERRORS.get(error.code, "AI service request failed")
        if isinstance(error, AIProviderTimeoutError):
            return AIProviderTimeoutError(message)
        if isinstance(error, AIProviderRateLimitError):
            return AIProviderRateLimitError(message)
        if isinstance(error, AIProviderError):
            return AIProviderError(message, retryable=error.retryable)
        if isinstance(error, AIConfigurationError):
            return AIConfigurationError(message)
        if isinstance(error, AIOutputSchemaInvalidError):
            return AIOutputSchemaInvalidError(
                message,
                validation_summary=error.validation_summary,
            )
        if isinstance(error, AIPromptVersionNotFoundError):
            return AIPromptVersionNotFoundError(message)
        return AIError(message)

    @staticmethod
    def _safe_log_error_message(error: AIError | None) -> str | None:
        if error is None:
            return None
        message = SAFE_GENERATION_ERRORS.get(error.code, "AI service request failed")
        if isinstance(error, AIOutputSchemaInvalidError) and error.validation_summary:
            return f"{message}; {error.validation_summary}"[:512]
        return message
