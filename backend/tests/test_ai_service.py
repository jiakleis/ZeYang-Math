import pytest
from sqlalchemy import func, select

from app.ai.errors import AIProviderTimeoutError
from app.ai.providers import FakeProvider
from app.ai.service import AIService
from app.core.config import Settings
from app.models import AILog


@pytest.mark.anyio
async def test_disabled_ai_does_not_call_provider_or_write_log(db_session) -> None:
    provider = FakeProvider()
    result = await AIService(db_session, Settings(ai_enabled=False), provider).health_check()
    assert result.enabled is False
    assert result.reason == "disabled"
    assert provider.call_count == 0
    assert db_session.scalar(select(func.count()).select_from(AILog)) == 0


@pytest.mark.anyio
async def test_health_check_generates_trace_and_sanitized_success_log(db_session) -> None:
    provider = FakeProvider()
    result = await AIService(db_session, Settings(ai_enabled=True), provider).health_check()
    log = db_session.scalar(select(AILog))
    assert result.healthy is True
    assert result.trace_id
    assert log is not None
    assert log.trace_id == result.trace_id
    assert log.status == "succeeded"
    assert log.request_hash is None
    assert log.response_hash is None


@pytest.mark.anyio
async def test_provider_error_is_mapped_and_logged_without_raw_payload(db_session) -> None:
    service = AIService(db_session, Settings(ai_enabled=True), FakeProvider(mode="timeout"))
    with pytest.raises(AIProviderTimeoutError):
        await service.health_check()
    log = db_session.scalar(select(AILog))
    assert log is not None
    assert log.status == "timeout"
    assert log.error_code == "AI_PROVIDER_TIMEOUT"
    assert log.error_message == "AI provider request timed out"
