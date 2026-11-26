"""
Utilidades transversales de configuración de base de datos PostgreSQL / Supabase
para los 9 microservicios del monorepo.
"""
import os
import re
import sys
from typing import Dict, Optional
from urllib.parse import parse_qs, unquote, urlparse

_SEARCH_PATH_RECEIVER_REGISTERED = False


def is_testing() -> bool:
    """Determina si el proceso se ejecuta bajo pytest o modo de pruebas."""
    return "pytest" in sys.modules or os.environ.get("DJANGO_TEST") == "True"


def _ensure_pooler_search_path_signal() -> None:
    """Registra de forma idempotente un hook para configurar search_path en Supavisor port 6543."""
    global _SEARCH_PATH_RECEIVER_REGISTERED
    if _SEARCH_PATH_RECEIVER_REGISTERED:
        return

    from django.db.backends.signals import connection_created

    def _set_search_path_on_connect(sender, connection, **kwargs):
        if connection.vendor != "postgresql":
            return
        port = str(connection.settings_dict.get("PORT", ""))
        schema = connection.settings_dict.get("SCHEMA_NAME")
        if port == "6543" and schema and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", schema):
            with connection.cursor() as cursor:
                cursor.execute(f"SET search_path TO {schema}, public;")

    connection_created.connect(
        _set_search_path_on_connect,
        dispatch_uid="shared_kernel_supabase_pooler_search_path",
    )
    _SEARCH_PATH_RECEIVER_REGISTERED = True


def parse_database_url(db_url: str, schema_name: str) -> Dict:
    """
    Parsea una URL PostgreSQL/Supabase (directa o Session/Transaction Pooler)
    a un diccionario de configuración DATABASES de Django.
    """
    parsed = urlparse(db_url.strip())
    if not parsed.scheme.startswith("postgres"):
        raise ValueError(f"Esquema de DATABASE_URL no soportado: {parsed.scheme}")

    query_params = parse_qs(parsed.query)
    port = str(parsed.port or 5432)
    db_name = unquote(parsed.path.lstrip("/")) or "postgres"
    user = unquote(parsed.username or "postgres")
    password = unquote(parsed.password or "")
    host = parsed.hostname or "localhost"

    options: Dict[str, str] = {}
    if "sslmode" in query_params and query_params["sslmode"]:
        options["sslmode"] = query_params["sslmode"][0]
    elif "supabase." in host:
        options["sslmode"] = "require"

    if port != "6543":
        options["options"] = f"-c search_path={schema_name},public"
    else:
        _ensure_pooler_search_path_signal()

    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": db_name,
        "USER": user,
        "PASSWORD": password,
        "HOST": host,
        "PORT": port,
        "CONN_MAX_AGE": int(os.environ.get("DB_CONN_MAX_AGE", "60")),
        "CONN_HEALTH_CHECKS": True,
        "SCHEMA_NAME": schema_name,
        "OPTIONS": options,
    }


def build_database_config(
    default_schema: str,
    env_var: str = "DATABASE_URL",
    schema_override: Optional[str] = None,
) -> Dict:
    """
    Construye el diccionario DATABASES['default'] (u otro alias) respetando:
    1) Modo testing -> SQLite en memoria
    2) Variable DATABASE_URL (o env_var específica) -> Supabase/PostgreSQL con SSL y search_path
    3) Variables clásicas DB_NAME/DB_USER/DB_PASSWORD/DB_HOST/DB_PORT -> Fallback local
    """
    if is_testing():
        return {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
        }

    schema = schema_override or os.environ.get("SCHEMA_NAME") or default_schema
    raw_url = os.environ.get(env_var, "").strip()
    if raw_url:
        return parse_database_url(raw_url, schema)

    port = str(os.environ.get("DB_PORT", "5432"))
    options: Dict[str, str] = {}
    sslmode = os.environ.get("DB_SSLMODE", "").strip()
    if sslmode:
        options["sslmode"] = sslmode
    if port != "6543":
        options["options"] = f"-c search_path={schema},public"
    else:
        _ensure_pooler_search_path_signal()

    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("DB_NAME", "ProyectoBD"),
        "USER": os.environ.get("DB_USER", "postgres"),
        "PASSWORD": os.environ.get("DB_PASSWORD", "postgres"),
        "HOST": os.environ.get("DB_HOST", "localhost"),
        "PORT": port,
        "CONN_MAX_AGE": int(os.environ.get("DB_CONN_MAX_AGE", "60")),
        "CONN_HEALTH_CHECKS": True,
        "SCHEMA_NAME": schema,
        "OPTIONS": options,
    }
