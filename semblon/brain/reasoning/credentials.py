"""OS-backed credential storage for Connected AI keys.

Never store API keys in SQLite. Prefer the ``keyring`` package when installed;
otherwise Windows DPAPI for a local encrypted blob under the user config dir.
"""

from __future__ import annotations

import sys
from pathlib import Path

SERVICE = "SemblonAI"


def config_dir() -> Path:
    """Semblon user config directory. Credentials and reasoning.json live here."""
    return _config_dir()


def _config_dir() -> Path:
    if sys.platform == "win32":
        base = Path.home() / "AppData" / "Local" / "Semblon"
    else:
        base = Path.home() / ".semblon"
    base.mkdir(parents=True, exist_ok=True)
    return base


def store_secret(slot: str, secret: str) -> None:
    if not slot or not secret:
        raise ValueError("slot and secret required")
    try:
        import keyring

        keyring.set_password(SERVICE, slot, secret)
        return
    except Exception:
        pass
    if sys.platform == "win32":
        _dpapi_store(slot, secret)
        return
    raise RuntimeError("No OS credential backend available; install keyring")


def load_secret(slot: str) -> str | None:
    try:
        import keyring

        value = keyring.get_password(SERVICE, slot)
        if value:
            return value
    except Exception:
        pass
    if sys.platform == "win32":
        return _dpapi_load(slot)
    return None


def delete_secret(slot: str) -> None:
    try:
        import keyring

        keyring.delete_password(SERVICE, slot)
    except Exception:
        pass
    path = _blob_path(slot)
    if path.is_file():
        path.unlink()


def _blob_path(slot: str) -> Path:
    safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in slot)
    return _config_dir() / f"cred-{safe}.dpapi"


def _dpapi_store(slot: str, secret: str) -> None:
    import ctypes
    from ctypes import wintypes

    class DATA_BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    raw = secret.encode("utf-8")
    blob_in = DATA_BLOB(len(raw), ctypes.cast(ctypes.create_string_buffer(raw), ctypes.POINTER(ctypes.c_char)))
    blob_out = DATA_BLOB()
    if not crypt32.CryptProtectData(
        ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)
    ):
        raise OSError("CryptProtectData failed")
    try:
        data = ctypes.string_at(blob_out.pbData, blob_out.cbData)
        _blob_path(slot).write_bytes(data)
    finally:
        kernel32.LocalFree(blob_out.pbData)


def _dpapi_load(slot: str) -> str | None:
    path = _blob_path(slot)
    if not path.is_file():
        return None
    import ctypes
    from ctypes import wintypes

    class DATA_BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    raw = path.read_bytes()
    blob_in = DATA_BLOB(len(raw), ctypes.cast(ctypes.create_string_buffer(raw), ctypes.POINTER(ctypes.c_char)))
    blob_out = DATA_BLOB()
    if not crypt32.CryptUnprotectData(
        ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)
    ):
        return None
    try:
        data = ctypes.string_at(blob_out.pbData, blob_out.cbData)
        return data.decode("utf-8")
    finally:
        kernel32.LocalFree(blob_out.pbData)


def redact(value: str | None, keep: int = 4) -> str:
    if not value:
        return ""
    if len(value) <= keep:
        return "***"
    return value[:keep] + "…" + ("*" * min(8, len(value) - keep))
