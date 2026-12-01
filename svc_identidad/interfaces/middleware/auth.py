"""
Middleware y permisos de autorización RBAC basados en Seguridad.sql y claims JWT.
"""
from rest_framework import permissions
from shared_kernel.infrastructure.django_middleware import UnifiedTenantAuthMiddleware

TenantAndAuthContextMiddleware = UnifiedTenantAuthMiddleware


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
