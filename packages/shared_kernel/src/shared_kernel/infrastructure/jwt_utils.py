"""
Utilidades para generación y verificación de JWT Multi-tenant (RFC 7519).
Implementado de forma nativa con HMAC-SHA256 para total portabilidad.
"""
import base64
from datetime import datetime, timezone, timedelta
import hashlib
import hmac
import json
import os
from typing import Any, Dict, Optional

DEFAULT_SECRET = os.environ.get("JWT_SECRET_KEY", "saas-distribucion-secret-key-2026-very-secure")


def _resolve_secret(secret_key: Optional[str]) -> str:
    return secret_key or os.environ.get("JWT_SECRET_KEY", DEFAULT_SECRET)


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")


def _b64decode(data: str) -> bytes:
    padding = 4 - (len(data) % 4)
    if padding and padding != 4:
        data += "=" * padding
    return base64.urlsafe_b64decode(data)


def generate_jwt(
    payload: Dict[str, Any],
    secret_key: Optional[str] = None,
    expires_in_hours: int = 24,
    expires_in_minutes: Optional[int] = None,
) -> str:
    """Genera un token JWT firmado con HMAC-SHA256."""
    resolved_secret = _resolve_secret(secret_key)
    header = {"alg": "HS256", "typ": "JWT"}
    now = datetime.now(timezone.utc)
    delta = (
        timedelta(minutes=expires_in_minutes)
        if expires_in_minutes is not None
        else timedelta(hours=expires_in_hours)
    )
    exp = now + delta

    full_payload = dict(payload)
    full_payload.setdefault("iat", int(now.timestamp()))
    full_payload.setdefault("exp", int(exp.timestamp()))

    header_b64 = _b64encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64encode(json.dumps(full_payload, separators=(",", ":")).encode("utf-8"))

    message = f"{header_b64}.{payload_b64}".encode("utf-8")
    signature = hmac.new(resolved_secret.encode("utf-8"), message, hashlib.sha256).digest()
    sig_b64 = _b64encode(signature)

    return f"{header_b64}.{payload_b64}.{sig_b64}"


def verify_jwt(token: str, secret_key: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """
    Verifica la firma y expiración de un JWT.
    Retorna el payload si es válido; None si es inválido o expiró.
    """
    resolved_secret = _resolve_secret(secret_key)
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        header_b64, payload_b64, sig_b64 = parts

        message = f"{header_b64}.{payload_b64}".encode("utf-8")
        expected_sig = hmac.new(resolved_secret.encode("utf-8"), message, hashlib.sha256).digest()
        actual_sig = _b64decode(sig_b64)

        if not hmac.compare_digest(expected_sig, actual_sig):
            return None

        payload_bytes = _b64decode(payload_b64)
        payload = json.loads(payload_bytes.decode("utf-8"))

        exp = payload.get("exp")
        if exp:
            now_ts = int(datetime.now(timezone.utc).timestamp())
            if now_ts > exp:
                return None  # Expirado

        return payload
    except Exception:
        return None
