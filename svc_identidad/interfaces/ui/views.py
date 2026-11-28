"""
Vistas Django Template para el explorador interactivo de svc_identidad.
Nota: Esta interfaz solo expone el explorador de endpoints API sin implementar
flujo de sesión/bloqueo UI; usa 'Headers opcionales' en la barra superior si
deseas enviar un Bearer JWT a los endpoints protegidos de la API.
"""
from shared_kernel.infrastructure.ui import make_service_dashboard_view

ENDPOINTS = [
    {
        "id": "id-health",
        "group": "Sistema",
        "method": "GET",
        "path": "/api/v1/health/",
        "title": "Healthcheck",
        "description": "Verifica estado de svc_identidad.",
        "required_roles": [],
    },
    {
        "id": "id-auth-login",
        "group": "Autenticación (API)",
        "method": "POST",
        "path": "/api/v1/auth/login/",
        "title": "Emitir token JWT (API)",
        "description": "Endpoint REST existente para emitir un JWT (puedes copiar el access_token en 'Headers opcionales').",
        "body_fields": [
            {"name": "nombre_usuario", "label": "Nombre usuario", "type": "text", "required": True, "placeholder": "admin"},
            {"name": "password", "label": "Password", "type": "password", "required": True, "placeholder": "********"},
            {"name": "tenant_id", "label": "Tenant ID", "type": "text", "required": False, "default": "default-tenant"},
        ],
        "required_roles": [],
    },
    {
        "id": "id-auth-verify",
        "group": "Autenticación (API)",
        "method": "GET",
        "path": "/api/v1/auth/verify/",
        "title": "Verificar token JWT",
        "description": "Valida el JWT enviado en 'Headers opcionales' y devuelve sus claims.",
        "required_roles": ["AUTENTICADO"],
    },
    {
        "id": "id-empleados-list",
        "group": "Empleados",
        "method": "GET",
        "path": "/api/v1/empleados/",
        "title": "Listar empleados",
        "description": "Lista empleados registrados (filtro opcional por sede).",
        "query_params": [{"name": "id_sede", "label": "ID Sede", "required": False, "placeholder": "1..5"}],
        "required_roles": ["ADMINISTRADOR"],
    },
    {
        "id": "id-empleados-create",
        "group": "Empleados",
        "method": "POST",
        "path": "/api/v1/empleados/",
        "title": "Registrar empleado",
        "description": "Crea un nuevo empleado asignado a una sede.",
        "body_fields": [
            {"name": "id_sede", "label": "ID Sede", "type": "integer", "required": True, "default": 1},
            {"name": "num_documento", "label": "Núm. documento", "type": "text", "required": True, "default": "1099887766"},
            {"name": "nombre_completo", "label": "Nombre completo", "type": "text", "required": True, "default": "Laura Sofía Méndez"},
            {"name": "cargo", "label": "Cargo", "type": "text", "required": True, "default": "Analista Logístico"},
            {"name": "correo", "label": "Correo", "type": "email", "required": True, "default": "laura.mendez@empresa.co"},
        ],
        "required_roles": ["ADMINISTRADOR"],
    },
    {
        "id": "id-usuarios-list",
        "group": "Usuarios",
        "method": "GET",
        "path": "/api/v1/usuarios/",
        "title": "Listar usuarios",
        "description": "Obtiene los usuarios del sistema y sus roles.",
        "required_roles": ["ADMINISTRADOR"],
    },
    {
        "id": "id-usuarios-create",
        "group": "Usuarios",
        "method": "POST",
        "path": "/api/v1/usuarios/",
        "title": "Crear usuario",
        "description": "Crea credenciales y rol para un empleado existente.",
        "body_fields": [
            {"name": "id_empleado", "label": "ID Empleado", "type": "integer", "required": True, "default": 1},
            {"name": "nombre_usuario", "label": "Nombre usuario", "type": "text", "required": True, "default": "usuario_demo"},
            {"name": "password", "label": "Password", "type": "password", "required": True, "default": "ClaveSegura2026!"},
            {
                "name": "rol",
                "label": "Rol",
                "type": "select",
                "required": True,
                "choices": [
                    "ADMINISTRADOR",
                    "GERENCIA",
                    "RESPONSABLE_INVENTARIO",
                    "RESPONSABLE_COMPRAS",
                    "VENDEDOR",
                    "AUDITOR",
                ],
                "default": "VENDEDOR",
            },
        ],
        "required_roles": ["ADMINISTRADOR"],
    },
    {
        "id": "id-auditoria-list",
        "group": "Auditoría",
        "method": "GET",
        "path": "/api/v1/auditoria/",
        "title": "Listar logs de auditoría",
        "description": "Consulta los registros forenses recientes (opcionalmente por id_usuario).",
        "query_params": [{"name": "id_usuario", "label": "ID Usuario", "required": False, "placeholder": "Ej: 1"}],
        "required_roles": ["ADMINISTRADOR", "AUDITOR"],
    },
]

identidad_ui_view = make_service_dashboard_view(
    "svc_identidad/index.html",
    service_key="identidad",
    service_name="Identidad y Accesos",
    service_subtitle="Empleados, usuarios, roles y auditoría forense",
    schema_name="identidad",
    endpoints=ENDPOINTS,
)
