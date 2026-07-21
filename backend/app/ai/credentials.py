from __future__ import annotations

from abc import ABC, abstractmethod
import ctypes
from ctypes import wintypes
import sys
from typing import Protocol

from app.ai.errors import CredentialStoreError, CredentialStoreUnavailableError


DEEPSEEK_CREDENTIAL_TARGET = "ZeyangMath/DeepSeekApiKey"
_CRED_TYPE_GENERIC = 1
_CRED_PERSIST_LOCAL_MACHINE = 2
_ERROR_NOT_FOUND = 1168


class CredentialStore(ABC):
    @abstractmethod
    def save_key(self, key: str) -> None: ...

    @abstractmethod
    def get_key(self) -> str | None: ...

    @abstractmethod
    def has_key(self) -> bool: ...

    @abstractmethod
    def delete_key(self) -> None: ...


class _CredentialBackend(Protocol):
    def write(self, target: str, key: str) -> None: ...

    def read(self, target: str) -> str | None: ...

    def delete(self, target: str) -> None: ...


class _FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]


class _CREDENTIALW(ctypes.Structure):
    _fields_ = [
        ("Flags", wintypes.DWORD),
        ("Type", wintypes.DWORD),
        ("TargetName", wintypes.LPWSTR),
        ("Comment", wintypes.LPWSTR),
        ("LastWritten", _FILETIME),
        ("CredentialBlobSize", wintypes.DWORD),
        ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
        ("Persist", wintypes.DWORD),
        ("AttributeCount", wintypes.DWORD),
        ("Attributes", ctypes.c_void_p),
        ("TargetAlias", wintypes.LPWSTR),
        ("UserName", wintypes.LPWSTR),
    ]


class _WindowsCredentialBackend:
    def __init__(self) -> None:
        try:
            self._advapi32 = ctypes.WinDLL("Advapi32.dll", use_last_error=True)
        except (AttributeError, OSError):
            raise CredentialStoreUnavailableError(
                "Windows Credential Manager is unavailable"
            ) from None

        self._advapi32.CredWriteW.argtypes = [ctypes.POINTER(_CREDENTIALW), wintypes.DWORD]
        self._advapi32.CredWriteW.restype = wintypes.BOOL
        self._advapi32.CredReadW.argtypes = [
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            ctypes.POINTER(ctypes.POINTER(_CREDENTIALW)),
        ]
        self._advapi32.CredReadW.restype = wintypes.BOOL
        self._advapi32.CredDeleteW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
        self._advapi32.CredDeleteW.restype = wintypes.BOOL
        self._advapi32.CredFree.argtypes = [ctypes.c_void_p]
        self._advapi32.CredFree.restype = None

    def write(self, target: str, key: str) -> None:
        encoded = key.encode("utf-16-le")
        blob = (ctypes.c_ubyte * len(encoded)).from_buffer_copy(encoded)
        credential = _CREDENTIALW(
            Type=_CRED_TYPE_GENERIC,
            TargetName=target,
            CredentialBlobSize=len(encoded),
            CredentialBlob=ctypes.cast(blob, ctypes.POINTER(ctypes.c_ubyte)),
            Persist=_CRED_PERSIST_LOCAL_MACHINE,
            UserName="ZeyangMath",
        )
        if not self._advapi32.CredWriteW(ctypes.byref(credential), 0):
            raise OSError(ctypes.get_last_error())

    def read(self, target: str) -> str | None:
        pointer = ctypes.POINTER(_CREDENTIALW)()
        if not self._advapi32.CredReadW(
            target, _CRED_TYPE_GENERIC, 0, ctypes.byref(pointer)
        ):
            error_code = ctypes.get_last_error()
            if error_code == _ERROR_NOT_FOUND:
                return None
            raise OSError(error_code)
        try:
            credential = pointer.contents
            if not credential.CredentialBlob or credential.CredentialBlobSize == 0:
                return ""
            value = ctypes.string_at(
                credential.CredentialBlob, credential.CredentialBlobSize
            )
            return value.decode("utf-16-le")
        finally:
            self._advapi32.CredFree(pointer)

    def delete(self, target: str) -> None:
        if not self._advapi32.CredDeleteW(target, _CRED_TYPE_GENERIC, 0):
            error_code = ctypes.get_last_error()
            if error_code != _ERROR_NOT_FOUND:
                raise OSError(error_code)


class WindowsCredentialStore(CredentialStore):
    """Store one DeepSeek key in the current user's Windows credential vault."""

    def __init__(self, backend: _CredentialBackend | None = None) -> None:
        if backend is None:
            if sys.platform != "win32":
                raise CredentialStoreUnavailableError(
                    "Windows Credential Manager is unavailable"
                )
            backend = _WindowsCredentialBackend()
        self._backend = backend

    def save_key(self, key: str) -> None:
        if not isinstance(key, str) or not key.strip():
            raise CredentialStoreError("AI credential cannot be empty")
        try:
            self._backend.write(DEEPSEEK_CREDENTIAL_TARGET, key)
        except CredentialStoreError:
            raise
        except Exception:
            raise CredentialStoreError("Failed to save AI credential") from None

    def get_key(self) -> str | None:
        try:
            return self._backend.read(DEEPSEEK_CREDENTIAL_TARGET)
        except CredentialStoreError:
            raise
        except Exception:
            raise CredentialStoreError("Failed to read AI credential") from None

    def has_key(self) -> bool:
        value = self.get_key()
        return bool(value)

    def delete_key(self) -> None:
        try:
            self._backend.delete(DEEPSEEK_CREDENTIAL_TARGET)
        except CredentialStoreError:
            raise
        except Exception:
            raise CredentialStoreError("Failed to delete AI credential") from None
