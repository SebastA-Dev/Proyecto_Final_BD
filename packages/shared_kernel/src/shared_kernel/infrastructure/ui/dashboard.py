"""
Helpers compartidos para renderizar el panel Django Template de cada microservicio.
"""
import json
from pathlib import Path
from typing import Any

from django.shortcuts import render

from .access_hooks import (
    ALL_MICROSERVICES,
    get_ui_access_policy,
    resolve_ui_auth_context,
)

SHARED_UI_TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"


def build_service_ui_context(
    request,
    *,
    service_key: str,
    service_name: str,
    service_subtitle: str,
    schema_name: str,
    endpoints: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Prepara el contexto completo para el template del microservicio, aplicando
    el hook de política de acceso (por defecto OpenAccessPolicy: todo permitido).
    """
    policy = get_ui_access_policy()
    auth_ctx = resolve_ui_auth_context(request, policy=policy)

    annotated_endpoints: list[dict[str, Any]] = []
    groups_order: list[str] = []
    for ep in endpoints:
        ep_copy = dict(ep)
        required_roles = ep_copy.get("required_roles") or []
        ep_copy["allowed"] = policy.can_execute_endpoint(
            auth_ctx,
            ep_copy["id"],
            required_roles=required_roles,
        )
        annotated_endpoints.append(ep_copy)
        group_name = ep_copy.get("group", "General")
        if group_name not in groups_order:
            groups_order.append(group_name)

    return {
        "service_key": service_key,
        "service_name": service_name,
        "service_subtitle": service_subtitle,
        "schema_name": schema_name,
        "endpoints": annotated_endpoints,
        "endpoints_json": json.dumps(annotated_endpoints, ensure_ascii=False),
        "groups_order": groups_order,
        "services_nav": ALL_MICROSERVICES,
        "services_nav_json": json.dumps(ALL_MICROSERVICES, ensure_ascii=False),
        "auth_context": auth_ctx,
        "service_allowed": policy.can_view_service(auth_ctx, service_key),
        "access_policy_name": policy.__class__.__name__,
    }


def make_service_dashboard_view(
    template_name: str,
    *,
    service_key: str,
    service_name: str,
    service_subtitle: str,
    schema_name: str,
    endpoints: list[dict[str, Any]],
):
    """
    Fábrica de vista Django que renderiza el template propio del microservicio
    heredando de shared_ui/base.html.
    """
    def dashboard_view(request):
        context = build_service_ui_context(
            request,
            service_key=service_key,
            service_name=service_name,
            service_subtitle=service_subtitle,
            schema_name=schema_name,
            endpoints=endpoints,
        )
        return render(request, template_name, context)

    return dashboard_view
