import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(BACKEND_DIR / ".env")

DEFAULT_ADMIN_USER = "admin"
DEFAULT_ADMIN_PASS = "sentinel-admin"
TOKEN_TTL_SECONDS = 60 * 60 * 24  # 24 hours

_runtime_secret = os.getenv("SENTINEL_AUTH_SECRET", "").strip()
if not _runtime_secret:
    # Deterministic fallback across single-host reloads when env secret is unset
    seed = f"{PROJECT_ROOT}:{os.getenv('ADAPTION_API_KEY', '')}:{os.getenv('SUPABASE_SERVICE_KEY', '')}"
    _runtime_secret = hashlib.sha256(seed.encode("utf-8")).hexdigest() or secrets.token_hex(32)


def get_auth_config() -> tuple[str, str, bool]:
    configured_user = os.getenv("SENTINEL_ADMIN_USER", "").strip()
    configured_pass = os.getenv("SENTINEL_ADMIN_PASSWORD", "").strip()
    using_defaults = not bool(configured_pass)
    return (
        configured_user or DEFAULT_ADMIN_USER,
        configured_pass or DEFAULT_ADMIN_PASS,
        using_defaults,
    )


def verify_credentials(username: str, password: str) -> bool:
    expected_user, expected_pass, _ = get_auth_config()
    user_ok = hmac.compare_digest(username.strip(), expected_user)
    pass_ok = hmac.compare_digest(password, expected_pass)
    return user_ok and pass_ok


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def create_access_token(username: str, ttl_seconds: int = TOKEN_TTL_SECONDS) -> tuple[str, str]:
    now = int(time.time())
    exp = now + ttl_seconds
    payload = json.dumps({"sub": username, "iat": now, "exp": exp}, separators=(",", ":")).encode("utf-8")
    payload_b64 = _b64url_encode(payload)
    sig = hmac.new(_runtime_secret.encode("utf-8"), payload_b64.encode("ascii"), hashlib.sha256).digest()
    token = f"{payload_b64}.{_b64url_encode(sig)}"
    expires_at = datetime.fromtimestamp(exp, tz=timezone.utc).isoformat()
    return token, expires_at


def verify_access_token(token: str) -> str | None:
    if not token or "." not in token:
        return None
    try:
        payload_b64, sig_b64 = token.split(".", 1)
        expected_sig = hmac.new(
            _runtime_secret.encode("utf-8"),
            payload_b64.encode("ascii"),
            hashlib.sha256,
        ).digest()
        provided_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            return None
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        subject = payload.get("sub")
        return str(subject) if subject else None
    except Exception:
        return None
