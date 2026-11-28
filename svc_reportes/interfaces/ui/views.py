"""
Vistas Django Template para el explorador interactivo de svc_reportes.
"""
from shared_kernel.infrastructure.ui import make_service_dashboard_view

ENDPOINTS = [
    {
        "id": "rep-ventas-kpis",
        "group": "Reportes de Ventas",
        "method": "GET",
        "path": "/api/v1/ventas/kpis/",
        "title": "KPIs de ventas",
        "description": "Métricas consolidadas de ventas, pedidos confirmados/cancelados y tasa de rechazo Saga.",
        "query_params": [{"name": "id_sede", "label": "ID Sede", "required": False, "placeholder": "1..5 (vacío = todas)"}],
        "required_roles": ["ADMINISTRADOR", "GERENCIA", "AUDITOR"],
    },
    {
        "id": "rep-ventas-pedidos",
        "group": "Reportes de Ventas",
        "method": "GET",
        "path": "/api/v1/ventas/pedidos/",
        "title": "Pedidos consolidados",
        "description": "Listado consolidado de pedidos multi-sede.",
        "query_params": [{"name": "id_sede", "label": "ID Sede", "required": False, "placeholder": "1..5 (vacío = todas)"}],
        "required_roles": ["ADMINISTRADOR", "GERENCIA", "AUDITOR"],
    },
    {
        "id": "rep-inv-kpis",
        "group": "Reportes de Inventarios",
        "method": "GET",
        "path": "/api/v1/inventarios/kpis/",
        "title": "KPIs de inventarios",
        "description": "Totales de existencia física, reservada, disponible e ítems bajo stock mínimo.",
        "query_params": [{"name": "id_sede", "label": "ID Sede", "required": False, "placeholder": "1..5 (vacío = todas)"}],
        "required_roles": ["ADMINISTRADOR", "GERENCIA", "RESPONSABLE_INVENTARIO", "AUDITOR"],
    },
    {
        "id": "rep-inv-consolidado",
        "group": "Reportes de Inventarios",
        "method": "GET",
        "path": "/api/v1/inventarios/consolidado/",
        "title": "Inventario consolidado",
        "description": "Detalle consolidado de inventario multi-sede.",
        "query_params": [{"name": "id_sede", "label": "ID Sede", "required": False, "placeholder": "1..5 (vacío = todas)"}],
        "required_roles": ["ADMINISTRADOR", "GERENCIA", "RESPONSABLE_INVENTARIO", "AUDITOR"],
    },
    {
        "id": "rep-inv-alertas",
        "group": "Reportes de Inventarios",
        "method": "GET",
        "path": "/api/v1/inventarios/alertas/",
        "title": "Alertas de stock crítico",
        "description": "Productos cuya existencia disponible está por debajo del stock mínimo.",
        "required_roles": ["ADMINISTRADOR", "GERENCIA", "RESPONSABLE_INVENTARIO", "AUDITOR"],
    },
    {
        "id": "rep-health",
        "group": "Sistema",
        "method": "GET",
        "path": "/api/v1/health/",
        "title": "Healthcheck",
        "description": "Verifica estado de svc_reportes.",
        "required_roles": [],
    },
]

reportes_ui_view = make_service_dashboard_view(
    "svc_reportes/index.html",
    service_key="reportes",
    service_name="Reportes Corporativos",
    service_subtitle="KPIs federados de ventas, inventarios consolidados y alertas críticas",
    schema_name="reportes",
    endpoints=ENDPOINTS,
)
