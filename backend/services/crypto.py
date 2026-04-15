from __future__ import annotations

import base64
import hashlib
import os
from pathlib import Path
from typing import Optional


def _instance_dir() -> Path:
    # Store local data under backend/instance for lightweight deployment
    here = Path(__file__).resolve()
    return here.parents[1] / "instance"


def _dev_key_path() -> Path:
    return _instance_dir() / ".lxm_dev_fernet.key"


def _load_or_create_dev_key() -> bytes:
    _instance_dir().mkdir(parents=True, exist_ok=True)
    p = _dev_key_path()
    if p.exists():
        return p.read_bytes().strip()
    # Fernet key is urlsafe_b64encode(32 bytes)
    raw = os.urandom(32)
    key = base64.urlsafe_b64encode(raw)
    p.write_bytes(key + b"\n")
    return key


def get_fernet_key() -> bytes:
    """
    Prefer env LXM_FERNET_KEY (production). If missing, auto-generate dev key file.
    """
    k = (os.environ.get("LXM_FERNET_KEY") or "").strip()
    if k:
        return k.encode("utf-8")
    return _load_or_create_dev_key()


def _try_fernet():
    try:
        from cryptography.fernet import Fernet  # type: ignore

        return Fernet
    except Exception:
        return None


def encrypt_text(plain: str) -> str:
    """
    Encrypt text for local-at-rest storage. Returns a base64-like token string.
    If cryptography isn't available, falls back to a deterministic XOR stream with salt.
    """
    plain = plain or ""
    Fernet = _try_fernet()
    if Fernet is not None:
        f = Fernet(get_fernet_key())
        return f.encrypt(plain.encode("utf-8")).decode("utf-8")

    # Fallback: not as strong as Fernet; still avoids plaintext at rest for demos.
    key = hashlib.sha256(get_fernet_key()).digest()
    stream = hashlib.sha256(key + b"::stream").digest()
    data = plain.encode("utf-8")
    x = bytes([data[i] ^ stream[i % len(stream)] for i in range(len(data))])
    return "x1." + base64.urlsafe_b64encode(x).decode("ascii")


def decrypt_text(token: str) -> str:
    token = token or ""
    Fernet = _try_fernet()
    if Fernet is not None and not token.startswith("x1."):
        try:
            f = Fernet(get_fernet_key())
            return f.decrypt(token.encode("utf-8")).decode("utf-8", errors="ignore")
        except Exception:
            return ""

    if token.startswith("x1."):
        try:
            x = base64.urlsafe_b64decode(token[3:].encode("ascii"))
            key = hashlib.sha256(get_fernet_key()).digest()
            stream = hashlib.sha256(key + b"::stream").digest()
            data = bytes([x[i] ^ stream[i % len(stream)] for i in range(len(x))])
            return data.decode("utf-8", errors="ignore")
        except Exception:
            return ""
    return ""


def anonymize_session(session_id: str, salt: Optional[str] = None) -> str:
    salt = salt or (os.environ.get("LXM_INSTANCE_ID") or "lingxinmirror")
    h = hashlib.sha256((salt + "::" + (session_id or "")).encode("utf-8")).hexdigest()
    return h[:12]

