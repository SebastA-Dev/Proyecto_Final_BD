"""
Middleware unificado de contexto Multi-Tenant/JWT y fábrica de endpoint /health/
para todos los microservicios Django del monorepo.
"""
from .jwt_utils import verify_jwt
from .tenant_context import (
    clear_current_role,
    clear_current_sede,
    clear_current_tenant,
    clear_current_token,
    set_current_role,
    set_current_sede,
    set_current_tenant,
    set_current_token,
)


class UnifiedTenantAuthMiddleware:
    """
    Extrae Authorization (Bearer <JWT>) y X-Tenant-ID, valida firma JWT e inyecta
    los claims en request.auth_claims y en contextvars del hilo/corutina.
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
            token = auth_header.split(" ", 1)[1].strip()
            claims = verify_jwt(token)
            if claims:
                request.auth_claims = claims
                request.tenant_id = claims.get("tenant_id", tenant_header)
                set_current_tenant(request.tenant_id)
                set_current_role(claims.get("rol"))
                set_current_sede(claims.get("sede_id"))
                set_current_token(token)

        try:
            return self.get_response(request)
        finally:
            clear_current_tenant()
            clear_current_role()
            clear_current_sede()
            clear_current_token()


def make_health_view(service_name: str, schema_name: str):
    """Genera una vista HTTP /health/ sin dependencias de BD para Docker/Nginx."""
    from django.http import JsonResponse

    def health_view(request):
        return JsonResponse(
            {"status": "ok", "service": service_name, "schema": schema_name},
            status=200,
        )

    return health_view
