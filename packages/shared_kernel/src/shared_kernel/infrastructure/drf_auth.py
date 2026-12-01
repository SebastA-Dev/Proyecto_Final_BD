"""
Autenticación DRF compartida basada en JWT Multi-Tenant para los 9 microservicios.
"""
from typing import Any, Dict, Optional, Tuple
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

from .jwt_utils import verify_jwt
from .tenant_context import (
    set_current_role,
    set_current_sede,
    set_current_tenant,
    set_current_token,
)


class JWTPrincipal:
    """Representa la identidad autenticada extraída de los claims del JWT."""

    def __init__(self, claims: Dict[str, Any]):
        self.claims = claims
        self.id = claims.get("user_id")
        self.user_id = claims.get("user_id")
        self.username = claims.get("username")
        self.rol = claims.get("rol")
        self.sede_id = claims.get("sede_id")
        self.tenant_id = claims.get("tenant_id", "default-tenant")
        self.is_authenticated = True
        self.is_active = True

    def __str__(self) -> str:
        return str(self.username or self.user_id or "jwt-user")


class SharedJWTAuthentication(BaseAuthentication):
    """
    Autenticador DRF que valida Bearer JWT y garantiza HTTP 401 Unauthorized
    cuando falta el token o es inválido en endpoints protegidos.
    """

    keyword = "Bearer"

    def authenticate(self, request) -> Optional[Tuple[JWTPrincipal, str]]:
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith(f"{self.keyword} "):
            return None

        token = auth_header.split(" ", 1)[1].strip()
        if not token:
            raise AuthenticationFailed("Token JWT vacío.")

        claims = verify_jwt(token)
        if not claims:
            raise AuthenticationFailed("Token JWT inválido o expirado.")

        django_request = getattr(request, "_request", request)
        tenant_id = claims.get(
            "tenant_id",
            getattr(django_request, "tenant_id", "default-tenant") or "default-tenant",
        )
        django_request.auth_claims = claims
        django_request.tenant_id = tenant_id

        set_current_tenant(tenant_id)
        set_current_role(claims.get("rol"))
        set_current_sede(claims.get("sede_id"))
        set_current_token(token)

        return JWTPrincipal(claims), token

    def authenticate_header(self, request) -> str:
        return f'{self.keyword} realm="api"'
