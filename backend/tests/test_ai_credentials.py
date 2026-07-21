import logging
import sys
from pathlib import Path

import pytest

from app.ai import credentials as credential_module
from app.ai.credentials import (
    DEEPSEEK_CREDENTIAL_TARGET,
    WindowsCredentialStore,
)
from app.ai.errors import CredentialStoreError, CredentialStoreUnavailableError


class MemoryCredentialBackend:
    def __init__(self) -> None:
        self.values: dict[str, str] = {}

    def write(self, target: str, key: str) -> None:
        self.values[target] = key

    def read(self, target: str) -> str | None:
        return self.values.get(target)

    def delete(self, target: str) -> None:
        self.values.pop(target, None)


def test_save_read_has_and_delete_key() -> None:
    backend = MemoryCredentialBackend()
    store = WindowsCredentialStore(backend=backend)

    assert store.has_key() is False
    store.save_key("test-secret-key")
    assert store.has_key() is True
    assert store.get_key() == "test-secret-key"
    assert list(backend.values) == [DEEPSEEK_CREDENTIAL_TARGET]

    store.delete_key()
    assert store.has_key() is False
    assert store.get_key() is None


def test_store_repr_and_logs_do_not_contain_key(caplog) -> None:
    store = WindowsCredentialStore(backend=MemoryCredentialBackend())
    store.save_key("test-secret-key")

    with caplog.at_level(logging.INFO):
        logging.getLogger("credential-store-test").info("store=%r", store)

    assert "test-secret-key" not in repr(store)
    assert "test-secret-key" not in caplog.text


class FailingCredentialBackend(MemoryCredentialBackend):
    def write(self, target: str, key: str) -> None:
        raise RuntimeError(f"native failure: {key}")


def test_native_failure_does_not_expose_key_in_exception() -> None:
    store = WindowsCredentialStore(backend=FailingCredentialBackend())

    with pytest.raises(CredentialStoreError) as error:
        store.save_key("test-secret-key")

    assert error.value.code == "AI_CREDENTIAL_STORE_ERROR"
    assert "test-secret-key" not in str(error.value)
    assert error.value.__cause__ is None


def test_empty_key_is_rejected_without_echoing_input() -> None:
    store = WindowsCredentialStore(backend=MemoryCredentialBackend())
    with pytest.raises(CredentialStoreError) as error:
        store.save_key("   ")
    assert "   " not in str(error.value)


def test_implementation_has_no_plaintext_file_or_database_fallback() -> None:
    source = Path(__file__).resolve().parents[1].joinpath(
        "app", "ai", "credentials.py"
    ).read_text(encoding="utf-8")
    lowered = source.lower()
    assert "sqlite" not in lowered
    assert "open(" not in lowered
    assert "write_text" not in lowered
    assert "write_bytes" not in lowered


def test_unavailable_windows_credential_manager_fails_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(credential_module.sys, "platform", "linux")

    with pytest.raises(CredentialStoreUnavailableError) as error:
        WindowsCredentialStore()

    assert error.value.code == "AI_CREDENTIAL_STORE_UNAVAILABLE"
    assert "unavailable" in str(error.value).lower()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only integration boundary")
def test_windows_native_backend_can_be_constructed_without_accessing_a_key() -> None:
    store = WindowsCredentialStore()

    assert isinstance(store, WindowsCredentialStore)
