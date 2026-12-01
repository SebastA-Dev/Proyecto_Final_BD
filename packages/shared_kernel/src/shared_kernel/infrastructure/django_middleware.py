"""
Middleware unificado de contexto Multi-Tenant/JWT y fábrica de endpoint /health/
para todos los microservicios Django del monorepo.
"""
from django.conf import settings
from django.http import HttpResponse

from .jwt_utils import verify_jwt
from .redis_pubsub import publish_reportes_change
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


class SimpleCorsMiddleware:
    """
    Middleware CORS ligero controlado por settings.CORS_ALLOWED_ORIGINS.
    """

    ALLOW_HEADERS = "Authorization, Content-Type, X-Tenant-ID, Accept"
    ALLOW_METHODS = "GET, POST, PUT, PATCH, DELETE, OPTIONS"

    def __init__(self, get_response):
        self.get_response = get_response

    def _is_origin_allowed(self, origin: str) -> bool:
        allowed_origins = getattr(settings, "CORS_ALLOWED_ORIGINS", []) or []
        return bool(origin) and ("*" in allowed_origins or origin in allowed_origins)

    def _apply_cors_headers(self, response, origin: str) -> None:
        response["Access-Control-Allow-Origin"] = origin
        response["Access-Control-Allow-Credentials"] = "true"
        response["Access-Control-Allow-Headers"] = self.ALLOW_HEADERS
        response["Access-Control-Allow-Methods"] = self.ALLOW_METHODS
        vary = response.get("Vary", "")
        if "Origin" not in vary:
            response["Vary"] = f"{vary}, Origin".strip(", ") if vary else "Origin"

    def __call__(self, request):
        origin = request.headers.get("Origin", "").strip()
        allowed = self._is_origin_allowed(origin)

        if (
            allowed
            and request.method == "OPTIONS"
            and request.headers.get("Access-Control-Request-Method")
        ):
            response = HttpResponse(status=204)
            self._apply_cors_headers(response, origin)
            return response

        response = self.get_response(request)
        if allowed:
            self._apply_cors_headers(response, origin)
        return response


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
            response = self.get_response(request)
            self._maybe_publish_report_change(request, response)
            return response
        finally:
            clear_current_tenant()
            clear_current_role()
            clear_current_sede()
            clear_current_token()

    @staticmethod
    def _maybe_publish_report_change(request, response) -> None:
        method = getattr(request, "method", "").upper()
        if method not in ("POST", "PUT", "PATCH", "DELETE"):
            return
        status_code = getattr(response, "status_code", 500)
        if not (200 <= status_code < 300):
            return

        root_urlconf = str(getattr(settings, "ROOT_URLCONF", "") or "")
        # El único suscriptor (svc_reportes) no se auto-publica mutaciones operativas
        if root_urlconf.startswith("svc_reportes"):
            return

        path = getattr(request, "path", "/") or "/"
        # Excluir endpoints de flujo de tokens para no generar ruido en reportes
        if any(
            skip in path
            for skip in (
                "/auth/login/",
                "/auth/refresh/",
                "/auth/logout/",
                "/auth/logout-all/",
                "/auth/verify/",
                "/auth/password-reset/",
            )
        ):
            return

        servicio = root_urlconf.split(".")[0] if "." in root_urlconf else "servicio_operativo"
        segments = [seg for seg in path.split("/") if seg and seg not in ("api", "v1")]
        entidad = segments[0] if segments else "recurso"

        claims = getattr(request, "auth_claims", None) or {}
        sede_id = claims.get("sede_id")
        try:
            sede_int = int(sede_id) if sede_id is not None else None
        except (TypeError, ValueError):
            sede_int = None

        operacion_map = {
            "POST": "INSERT",
            "PUT": "UPDATE",
            "PATCH": "UPDATE",
            "DELETE": "DELETE",
        }

        publish_reportes_change(
            servicio=servicio,
            entidad=entidad,
            operacion=operacion_map.get(method, method),
            recurso=path,
            tenant_id=getattr(request, "tenant_id", "default-tenant"),
            id_sede=sede_int,
            origen="redis_pubsub",
            metadata={"http_method": method, "status_code": status_code},
        )


def make_health_view(service_name: str, schema_name: str):
    """Genera una vista HTTP /health/ sin dependencias de BD para Docker/Nginx."""
    from django.http import JsonResponse

    def health_view(request):
        return JsonResponse(
            {"status": "ok", "service": service_name, "schema": schema_name},
            status=200,
        )

    return health_view
