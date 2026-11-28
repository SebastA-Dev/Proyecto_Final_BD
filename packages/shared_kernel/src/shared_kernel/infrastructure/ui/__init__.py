"""
Infraestructura compartida de UI (Django Templates) y hooks de extensibilidad
para futura autenticación y control de acceso basado en roles (RBAC).
"""
from .access_hooks import (
    ALL_MICROSERVICES,
    OpenAccessPolicy,
    RoleAccessPolicy,
    UIAuthContext,
    get_ui_access_policy,
    resolve_ui_auth_context,
)
from .dashboard import (
    SHARED_UI_TEMPLATES_DIR,
    build_service_ui_context,
    make_service_dashboard_view,
)

__all__ = [
    "ALL_MICROSERVICES",
    "OpenAccessPolicy",
    "RoleAccessPolicy",
    "SHARED_UI_TEMPLATES_DIR",
    "UIAuthContext",
    "build_service_ui_context",
    "get_ui_access_policy",
    "make_service_dashboard_view",
    "resolve_ui_auth_context",
]
