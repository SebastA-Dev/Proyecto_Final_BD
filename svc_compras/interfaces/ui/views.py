"""
Vistas Django Template para el explorador interactivo de svc_compras.
"""
from shared_kernel.infrastructure.ui import make_service_dashboard_view

ENDPOINTS = [
    {
        "id": "cmp-ordenes-list",
        "group": "Órdenes de Compra",
        "method": "GET",
        "path": "/api/v1/ordenes/",
        "title": "Listar órdenes de compra",
        "description": "Obtiene todas las órdenes de compra emitidas.",
        "required_roles": ["ADMINISTRADOR", "GERENCIA", "RESPONSABLE_COMPRAS", "AUDITOR"],
    },
    {
        "id": "cmp-ordenes-detail",
        "group": "Órdenes de Compra",
        "method": "GET",
        "path": "/api/v1/ordenes/{id_orden_compra}/",
        "title": "Detalle de orden de compra",
        "description": "Consulta una orden de compra con sus líneas de detalle.",
        "path_params": [{"name": "id_orden_compra", "label": "UUID Orden de Compra", "placeholder": "018f0000-..."}],
        "required_roles": ["ADMINISTRADOR", "GERENCIA", "RESPONSABLE_COMPRAS", "AUDITOR"],
    },
    {
        "id": "cmp-ordenes-create",
        "group": "Órdenes de Compra",
        "method": "POST",
        "path": "/api/v1/ordenes/",
        "title": "Emitir orden de compra",
        "description": "Emite una nueva orden de compra con uno o más productos.",
        "body_fields": [
            {"name": "id_relacion", "label": "ID Relación (UUID)", "type": "uuid", "required": True},
            {"name": "id_proveedor", "label": "ID Proveedor", "type": "integer", "required": True, "default": 1},
            {"name": "id_almacen_destino", "label": "ID Almacén destino", "type": "integer", "required": True, "default": 5},
            {"name": "id_empleado", "label": "ID Empleado", "type": "integer", "required": True, "default": 1},
            {"name": "fecha_estimada", "label": "Fecha estimada", "type": "date", "required": True, "default": "2026-12-15"},
            {
                "name": "items",
                "label": "Ítems (JSON)",
                "type": "json",
                "required": True,
                "default": [{"id_producto": 1, "cantidad_solicitada": 10, "costo_unitario": 45000.00}],
            },
        ],
        "required_roles": ["ADMINISTRADOR", "RESPONSABLE_COMPRAS"],
    },
    {
        "id": "cmp-recepciones-create",
        "group": "Recepciones de Compra",
        "method": "POST",
        "path": "/api/v1/recepciones/",
        "title": "Registrar recepción en rampa",
        "description": "Registra la recepción física de una orden de compra (Saga Compras -> Inventarios).",
        "body_fields": [
            {"name": "id_relacion", "label": "ID Relación (UUID)", "type": "uuid", "required": True},
            {"name": "id_orden_compra", "label": "ID Orden de compra (UUID)", "type": "uuid", "required": True},
            {"name": "id_despacho", "label": "ID Despacho (UUID)", "type": "uuid", "required": True},
            {
                "name": "estado",
                "label": "Estado recepción",
                "type": "select",
                "required": True,
                "choices": ["ACEPTADA_TOTAL", "ACEPTADA_PARCIAL", "RECHAZADA"],
                "default": "ACEPTADA_TOTAL",
            },
            {
                "name": "items",
                "label": "Ítems recibidos (JSON)",
                "type": "json",
                "required": True,
                "default": [{"id_producto": 1, "cantidad_recibida": 10}],
            },
        ],
        "required_roles": ["ADMINISTRADOR", "RESPONSABLE_COMPRAS", "RESPONSABLE_INVENTARIO"],
    },
    {
        "id": "cmp-health",
        "group": "Sistema",
        "method": "GET",
        "path": "/api/v1/health/",
        "title": "Healthcheck",
        "description": "Verifica estado de svc_compras.",
        "required_roles": [],
    },
]

compras_ui_view = make_service_dashboard_view(
    "svc_compras/index.html",
    service_key="compras",
    service_name="Compras y Abastecimiento",
    service_subtitle="Órdenes de compra y recepciones en rampa",
    schema_name="compras",
    endpoints=ENDPOINTS,
)
