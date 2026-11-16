"""
Middleware y permisos de autorización RBAC basados en Seguridad.sql y claims JWT.
"""
from rest_framework import permissions
from shared_kernel.infrastructure.jwt_utils import verify_jwt
from shared_kernel.infrastructure.tenant_context import (
    set_current_tenant, clear_current_tenant,
    set_current_role, clear_current_role,
    set_current_sede, clear_current_sede
)

class TenantAndAuthContextMiddleware:
    """
    Middleware que extrae el header Authorization (Bearer <JWT>) y X-Tenant-ID
    e inyecta los claims en request.auth_claims y en el contexto de hilo.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        auth_header = request.headers.get("Authorization", "")
        tenant_header = request.headers.get("X-Tenant-ID", "default-tenant")

        request.auth_claims = None
        request.tenant_id = tenant_header
        set_current_tenant(tenant_header)

        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            claims = verify_jwt(token)
            if claims:
                request.auth_claims = claims
                request.tenant_id = claims.get("tenant_id", tenant_header)
                set_current_tenant(request.tenant_id)
                set_current_role(claims.get("rol"))
                set_current_sede(claims.get("sede_id"))

        response = self.get_response(request)

        clear_current_tenant()
        clear_current_role()
        clear_current_sede()
        return response


class IsRoleAllowed(permissions.BasePermission):
    """Permiso base para validar roles RBAC extraídos de claims JWT."""
    allowed_roles = []

    def has_permission(self, request, view):
        claims = getattr(request, "auth_claims", None)
        if not claims:
            return False
        rol = claims.get("rol")
        return rol in self.allowed_roles


class IsAdministrator(IsRoleAllowed):
    allowed_roles = ["ADMINISTRADOR"]

class IsAuditor(IsRoleAllowed):
    allowed_roles = ["ADMINISTRADOR", "AUDITOR"]

class IsManagement(IsRoleAllowed):
    allowed_roles = ["ADMINISTRADOR", "GERENCIA"]

class IsAuthenticatedTenant(permissions.BasePermission):
    def has_permission(self, request, view):
        return getattr(request, "auth_claims", None) is not None
