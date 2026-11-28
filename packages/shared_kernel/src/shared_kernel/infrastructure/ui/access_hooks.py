"""
Hooks de extensibilidad para futura autenticación (Login/Registro) y autorización RBAC
en las vistas HTML (Django Templates) de cada microservicio.

IMPORTANTE:
Por diseño actual, `OpenAccessPolicy` está activa por defecto: NO bloquea ningún
servicio ni endpoint y NO exige login ni registro. Cuando en una fase futura se
implemente login/registro y permisos por rol, bastará con configurar
`UI_ACCESS_POLICY_CLASS` en settings.py (por ejemplo apuntando a una subclase
de `RoleAccessPolicy`) sin modificar los templates ni los controladores de cada
microservicio.
"""
from dataclasses import dataclass, field
from importlib import import_module
from typing import Any

from django.conf import settings


ALL_MICROSERVICES: list[dict[str, Any]] = [
    {
        "key": "infraestructura",
        "name": "Infraestructura",
        "port": 8001,
        "nginx_prefix": "/infraestructura",
        "schema": "infraestructura",
    },
    {
        "key": "catalogo",
        "name": "Catálogo",
        "port": 8002,
        "nginx_prefix": "/catalogo",
        "schema": "catalogo",
    },
    {
        "key": "terceros",
        "name": "Terceros",
        "port": 8003,
        "nginx_prefix": "/terceros",
        "schema": "terceros",
    },
    {
        "key": "transporte",
        "name": "Transporte",
        "port": 8004,
        "nginx_prefix": "/transporte",
        "schema": "transporte",
    },
    {
        "key": "compras",
        "name": "Compras",
        "port": 8005,
        "nginx_prefix": "/compras",
        "schema": "compras",
    },
    {
        "key": "inventarios",
        "name": "Inventarios",
        "port": 8006,
        "nginx_prefix": "/inventarios",
        "schema": "inventarios",
    },
    {
        "key": "ventas",
        "name": "Ventas",
        "port": 8007,
        "nginx_prefix": "/ventas",
        "schema": "ventas",
    },
    {
        "key": "identidad",
        "name": "Identidad",
        "port": 8008,
        "nginx_prefix": "/identidad",
        "schema": "identidad",
    },
    {
        "key": "reportes",
        "name": "Reportes",
        "port": 8009,
        "nginx_prefix": "/reportes",
        "schema": "reportes",
    },
]


@dataclass(frozen=True)
class UIAuthContext:
    """
    Contexto de identidad desacoplado para templates Django.
    Preparado para consumir sesión o JWT en una fase futura.
    """
    is_authenticated: bool = False
    username: str | None = None
    role: str | None = None
    sede_id: int | None = None
    tenant_id: str = "default-tenant"
    auth_enabled: bool = False
    permissions: tuple[str, ...] = field(default_factory=tuple)


class RoleAccessPolicy:
    """
    Contrato extensible para políticas de acceso por rol en la capa UI.
    Subclasifica esta clase cuando se active Login/Registro/RBAC.
    """
    auth_enabled: bool = False

    def can_view_service(self, auth_ctx: UIAuthContext, service_key: str) -> bool:
        return True

    def can_execute_endpoint(
        self,
        auth_ctx: UIAuthContext,
        endpoint_id: str,
        required_roles: list[str] | None = None,
    ) -> bool:
        return True


class OpenAccessPolicy(RoleAccessPolicy):
    """
    Política abierta por defecto: permite acceso total a todas las vistas y
    endpoints sin login ni bloqueo por rol.
    """
    auth_enabled: bool = False


def get_ui_access_policy() -> RoleAccessPolicy:
    """
    Resuelve la política de acceso UI configurada en settings.UI_ACCESS_POLICY_CLASS.
    Por defecto retorna OpenAccessPolicy (acceso totalmente abierto).
    """
    dotted_path = getattr(settings, "UI_ACCESS_POLICY_CLASS", None)
    if not dotted_path:
        return OpenAccessPolicy()

    module_path, class_name = dotted_path.rsplit(".", 1)
    module = import_module(module_path)
    policy_cls = getattr(module, class_name)
    return policy_cls()


def resolve_ui_auth_context(request, policy: RoleAccessPolicy | None = None) -> UIAuthContext:
    """
    Construye el contexto de identidad para los templates leyendo claims si existen,
    sin exigir autenticación mientras `policy.auth_enabled` sea False.
    """
    active_policy = policy or get_ui_access_policy()
    claims = getattr(request, "auth_claims", None) or {}
    tenant_id = getattr(request, "tenant_id", "default-tenant") or "default-tenant"

    if claims:
        return UIAuthContext(
            is_authenticated=True,
            username=claims.get("username") or claims.get("sub"),
            role=claims.get("rol"),
            sede_id=claims.get("sede_id"),
            tenant_id=claims.get("tenant_id", tenant_id),
            auth_enabled=active_policy.auth_enabled,
        )

    return UIAuthContext(
        is_authenticated=False,
        username=None,
        role=None,
        sede_id=None,
        tenant_id=tenant_id,
        auth_enabled=active_policy.auth_enabled,
    )
