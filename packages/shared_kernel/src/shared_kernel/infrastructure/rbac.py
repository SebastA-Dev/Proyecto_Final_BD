"""
Motor RBAC jerárquico de 2 niveles (Esquemas + Tablas) basado estrictamente
en la Matriz de Roles y Privilegios de Doc.tex (Sección 11).
"""
from typing import Any, Dict, List, Optional, Tuple, Type
from rest_framework import permissions

SYSTEM_ROLES: List[Tuple[str, str, str]] = [
    ("ADMINISTRADOR", "Administrador", "Control total sobre todos los esquemas y administración de identidad."),
    ("GERENCIA", "Gerencia", "Consumo analítico de solo lectura en reportes, catálogo e infraestructura."),
    ("AUDITOR", "Auditor", "Supervisión forense de solo lectura sobre los 8 esquemas transaccionales e identidad."),
    ("RESPONSABLE_INVENTARIO", "Responsable de Inventario", "Gestión de inventarios y ubicaciones de almacén."),
    ("RESPONSABLE_COMPRAS", "Responsable de Compras", "Gestión de compras, productos/categorías y proveedores."),
    ("VENDEDOR", "Vendedor", "Gestión comercial de ventas, pagos, devoluciones, clientes y direcciones."),
    ("COORDINADOR_TRANSPORTE", "Coordinador de Transporte", "Gestión de flota transportadora, vehículos, conductores y despachos."),
]

NIVELES_ACCESO = ("NINGUNO", "LECTURA", "LECTURA_ESCRITURA", "TOTAL")

SCHEMAS_CATALOG: Dict[str, List[str]] = {
    "infraestructura": ["sedes", "horarios_operacion_sede", "almacenes", "ubicaciones_almacen"],
    "catalogo": ["paises", "categorias", "productos", "productos_importacion"],
    "terceros": ["proveedores", "producto_proveedor", "segmentos_cliente", "clientes", "direcciones_cliente"],
    "transporte": ["empresas_transporte", "vehiculos", "conductores", "despachos_transporte"],
    "compras": ["ordenes_compra", "recepciones_compra"],
    "inventarios": ["inventarios", "transferencias", "ajustes_inventario"],
    "ventas": ["pedidos_venta", "pagos", "devoluciones"],
    "identidad": ["empleados", "usuarios", "roles", "auditoria_accesos"],
    "reportes": ["vw_ventas", "vw_inventarios"],
}

# Nivel por esquema para cada rol según Doc.tex Sección 11
DEFAULT_ROLE_SCHEMAS: Dict[str, Dict[str, str]] = {
    "ADMINISTRADOR": {schema: "TOTAL" for schema in SCHEMAS_CATALOG},
    "GERENCIA": {
        "reportes": "LECTURA",
        "catalogo": "LECTURA",
        "infraestructura": "LECTURA",
    },
    "AUDITOR": {
        "infraestructura": "LECTURA",
        "catalogo": "LECTURA",
        "terceros": "LECTURA",
        "transporte": "LECTURA",
        "compras": "LECTURA",
        "inventarios": "LECTURA",
        "ventas": "LECTURA",
        "identidad": "LECTURA",
    },
    "RESPONSABLE_INVENTARIO": {
        "inventarios": "LECTURA_ESCRITURA",
        "infraestructura": "LECTURA",
        "catalogo": "LECTURA",
        "transporte": "LECTURA",
    },
    "RESPONSABLE_COMPRAS": {
        "compras": "LECTURA_ESCRITURA",
        "catalogo": "LECTURA",
        "terceros": "LECTURA",
        "infraestructura": "LECTURA",
        "transporte": "LECTURA",
    },
    "VENDEDOR": {
        "ventas": "LECTURA_ESCRITURA",
        "terceros": "LECTURA",
        "catalogo": "LECTURA",
        "inventarios": "LECTURA",
        "transporte": "LECTURA",
    },
    "COORDINADOR_TRANSPORTE": {
        "transporte": "LECTURA_ESCRITURA",
        "infraestructura": "LECTURA",
        "ventas": "LECTURA",
        "compras": "LECTURA",
        "inventarios": "LECTURA",
    },
}

# Excepciones/permisos granulares por tabla: (esquema, tabla, S, I, U, D)
DEFAULT_ROLE_TABLES: Dict[str, List[Tuple[str, str, bool, bool, bool, bool]]] = {
    "RESPONSABLE_INVENTARIO": [
        ("infraestructura", "ubicaciones_almacen", True, True, True, False),
    ],
    "RESPONSABLE_COMPRAS": [
        ("catalogo", "productos", True, True, True, False),
        ("catalogo", "categorias", True, True, True, False),
        ("terceros", "proveedores", True, True, True, False),
        ("terceros", "producto_proveedor", True, True, True, False),
    ],
    "VENDEDOR": [
        ("terceros", "clientes", True, True, True, False),
        ("terceros", "direcciones_cliente", True, True, True, False),
        # Reserva/liberación Saga durante creación y compensación de pedidos
        ("inventarios", "inventarios", True, False, True, False),
    ],
}


def build_default_policies(rol_codigo: str) -> Dict[str, Any]:
    esquemas = dict(DEFAULT_ROLE_SCHEMAS.get(rol_codigo, {}))
    tablas: Dict[str, Dict[str, bool]] = {}
    for esq, tbl, s, i, u, d in DEFAULT_ROLE_TABLES.get(rol_codigo, []):
        tablas[f"{esq}.{tbl}"] = {
            "select": s,
            "insert": i,
            "update": u,
            "delete": d,
        }
    return {"esquemas": esquemas, "tablas": tablas}


def _level_allows(nivel: str, accion: str) -> bool:
    act = accion.upper()
    if nivel == "TOTAL":
        return True
    if nivel == "LECTURA_ESCRITURA":
        return act in ("SELECT", "INSERT", "UPDATE")
    if nivel == "LECTURA":
        return act == "SELECT"
    return False


def can_access(
    claims: Optional[dict],
    esquema: str,
    tabla: Optional[str] = None,
    accion: str = "SELECT",
) -> bool:
    if not claims:
        return False
    rol = str(claims.get("rol") or "")
    if rol == "ADMINISTRADOR":
        return True

    politicas = claims.get("politicas")
    if not isinstance(politicas, dict):
        politicas = build_default_policies(rol)

    act_key = accion.lower()
    if tabla:
        tabla_rules = (politicas.get("tablas") or {}).get(f"{esquema}.{tabla}")
        if isinstance(tabla_rules, dict) and tabla_rules.get(act_key) is True:
            return True

    nivel = (politicas.get("esquemas") or {}).get(esquema, "NINGUNO")
    return _level_allows(str(nivel), accion)


def _http_method_to_action(method: str) -> str:
    m = method.upper()
    if m in permissions.SAFE_METHODS:
        return "SELECT"
    if m == "POST":
        return "INSERT"
    if m in ("PUT", "PATCH"):
        return "UPDATE"
    if m == "DELETE":
        return "DELETE"
    return "SELECT"


def require_table_access(
    esquema: str,
    tabla: Optional[str] = None,
    accion: str = "SELECT",
) -> Type[permissions.BasePermission]:
    class _TableAccessPermission(permissions.BasePermission):
        def has_permission(self, request, view) -> bool:
            claims = getattr(request, "auth_claims", None)
            return can_access(claims, esquema=esquema, tabla=tabla, accion=accion)

    _TableAccessPermission.__name__ = f"Require_{esquema}_{tabla or 'all'}_{accion}"
    return _TableAccessPermission


def method_table_permission(
    esquema: str,
    tabla: Optional[str] = None,
) -> Type[permissions.BasePermission]:
    class _MethodTablePermission(permissions.BasePermission):
        def has_permission(self, request, view) -> bool:
            claims = getattr(request, "auth_claims", None)
            accion = _http_method_to_action(request.method)
            return can_access(claims, esquema=esquema, tabla=tabla, accion=accion)

    _MethodTablePermission.__name__ = f"Method_{esquema}_{tabla or 'all'}"
    return _MethodTablePermission
