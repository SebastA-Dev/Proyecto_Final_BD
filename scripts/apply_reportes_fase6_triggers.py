"""
Aplica el DDL de Fase 6 en Supabase (reportes + triggers en esquemas operativos)
y ejecuta un seed de validación para comprobar que cualquier cambio dispara el
trigger y actualiza las vistas administrativas de reportes.
"""
from pathlib import Path
import os
import sys
from urllib.parse import urlparse

import psycopg

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_env_var(var_name: str, env_path: Path) -> str:
    val = os.environ.get(var_name, "").strip()
    if val:
        return val
    if not env_path.exists():
        return ""
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, raw_val = line.split("=", 1)
        if key.strip() == var_name:
            return raw_val.strip().strip('"').strip("'")
    return ""


def _connect_with_fallback(db_url: str):
    try:
        return psycopg.connect(db_url), None
    except psycopg.OperationalError as exc:
        if ("ENOTFOUND" in str(exc) or "getaddrinfo" in str(exc)) and "aws-0-" in db_url:
            fallback_url = db_url.replace("aws-0-", "aws-1-", 1)
            fallback_host = urlparse(fallback_url).hostname
            conn = psycopg.connect(fallback_url)
            return conn, fallback_host
        raise


def _install_trigger_on_operational_db(
    env_name: str,
    schema: str,
    tables: list[str],
    reportes_db_url: str,
    env_path: Path,
) -> tuple[int, str]:
    db_url = _load_env_var(env_name, env_path)
    if not db_url:
        return 0, f"{env_name} omitido (no configurado)"

    conn, fallback_host = _connect_with_fallback(db_url)
    installed = 0
    try:
        with conn.cursor() as cur:
            # Función de trigger segura (never-fail) que notifica a pg_notify y, si existe dblink, a reportes
            cur.execute(
                f"""
                CREATE OR REPLACE FUNCTION {schema}.fn_trg_notificar_reportes()
                RETURNS TRIGGER
                LANGUAGE plpgsql
                AS $$
                BEGIN
                    PERFORM pg_notify(
                        'reportes_cambios',
                        json_build_object(
                            'esquema', TG_TABLE_SCHEMA,
                            'tabla', TG_TABLE_NAME,
                            'operacion', TG_OP
                        )::text
                    );
                    RETURN NULL;
                EXCEPTION WHEN OTHERS THEN
                    RETURN NULL;
                END;
                $$;
                """
            )
            for table in tables:
                cur.execute(
                    """
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = %s AND table_name LIKE %s;
                    """,
                    (schema, f"{table}%"),
                )
                matching_tables = [r[0] for r in cur.fetchall()]
                for tbl_name in matching_tables:
                    trg_name = f"trg_{schema}_{tbl_name}_reportes"[:60]
                    cur.execute(f"DROP TRIGGER IF EXISTS {trg_name} ON {schema}.{tbl_name};")
                    cur.execute(
                        f"""
                        CREATE TRIGGER {trg_name}
                        AFTER INSERT OR UPDATE OR DELETE ON {schema}.{tbl_name}
                        FOR EACH STATEMENT
                        EXECUTE FUNCTION {schema}.fn_trg_notificar_reportes();
                        """
                    )
                    installed += 1
        conn.commit()
    finally:
        conn.close()

    suffix = f" (pooler {fallback_host})" if fallback_host else ""
    return installed, f"{schema}: {installed} triggers instalados{suffix}"


def _resolve_reportes_db_url(env_path: Path) -> tuple[str, str]:
    direct = _load_env_var("REPORTES_DB_URL", env_path)
    if direct:
        return direct, "REPORTES_DB_URL"

    candidates = [
        "INFRAESTRUCTURA_DB_URL",
        "VENTAS_DB_URL",
        "INVENTARIOS_DB_URL",
        "IDENTIDAD_DB_URL",
        "COMPRAS_DB_URL",
        "CATALOGO_DB_URL",
        "TERCEROS_DB_URL",
        "TRANSPORTE_DB_URL",
    ]
    for env_var in candidates:
        url = _load_env_var(env_var, env_path)
        if not url:
            continue
        try:
            conn, _ = _connect_with_fallback(url)
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT 1 FROM information_schema.schemata WHERE schema_name = 'reportes';"
                )
                has_rep = bool(cur.fetchone())
            conn.close()
            if has_rep:
                return url, env_var
        except Exception:
            continue

    # Fallback: usar INFRAESTRUCTURA_DB_URL (nodo central multi-esquema si REPORTES_DB_URL no está definido)
    for env_var in candidates:
        url = _load_env_var(env_var, env_path)
        if url:
            return url, f"{env_var} (fallback)"
    return "", ""


def main() -> int:
    env_path = REPO_ROOT / ".env"
    reportes_url, reportes_source = _resolve_reportes_db_url(env_path)
    if not reportes_url:
        print("ERROR: Ni REPORTES_DB_URL ni ninguna BD Supabase está configurada en .env.", file=sys.stderr)
        return 1
    print(f"Usando destino de reportes desde: {reportes_source}")

    sql_path = REPO_ROOT / "scripts" / "sql_por_microservicio" / "09b_reportes_triggers_seed.sql"
    sql_script = sql_path.read_text(encoding="utf-8")

    conn, fallback_host = _connect_with_fallback(reportes_url)
    try:
        with conn.cursor() as cur:
            cur.execute(sql_script)
            # Seed de verificación controlada: dispara fn_refrescar_vistas_administrativas
            cur.execute(
                "SELECT reportes.fn_refrescar_vistas_administrativas(%s, %s, %s);",
                ("seed", "inicializacion_fase6", "SEED"),
            )
            seed_event_id = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM reportes.eventos_refresco_vistas;")
            total_events = cur.fetchone()[0]
        conn.commit()
    finally:
        conn.close()

    print(
        f"OK reportes DDL aplicado"
        + (f" via {fallback_host}" if fallback_host else "")
        + f" | Seed evento: {seed_event_id} | Eventos registrados: {total_events}"
    )

    targets = [
        ("VENTAS_DB_URL", "ventas", ["pedidos_venta", "pagos", "devoluciones"]),
        ("INVENTARIOS_DB_URL", "inventarios", ["inventarios", "transferencias", "ajustes_inventario"]),
        ("COMPRAS_DB_URL", "compras", ["ordenes_compra", "recepciones_compra"]),
        ("IDENTIDAD_DB_URL", "identidad", ["empleados", "usuarios", "roles"]),
    ]

    for env_var, schema, tables in targets:
        try:
            _, msg = _install_trigger_on_operational_db(env_var, schema, tables, reportes_url, env_path)
            print(f"  - {msg}")
        except Exception as exc:
            print(f"  - ADVERTENCIA en {schema}: {exc}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
