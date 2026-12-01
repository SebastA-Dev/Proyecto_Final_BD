"""
Aplica el DDL de Fase 2 (Idea 2: rol_esquemas + rol_tablas) en Supabase
y siembra los 7 roles de Doc.tex con sus reglas compactas por esquema y tabla.
"""
from pathlib import Path
import os
import sys
from urllib.parse import urlparse

import psycopg

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "packages" / "shared_kernel" / "src"))

from shared_kernel.infrastructure.rbac import (  # noqa: E402
    DEFAULT_ROLE_SCHEMAS,
    DEFAULT_ROLE_TABLES,
    SYSTEM_ROLES,
)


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
        if "ENOTFOUND" in str(exc) and "aws-0-" in db_url:
            fallback_url = db_url.replace("aws-0-", "aws-1-", 1)
            fallback_host = urlparse(fallback_url).hostname
            conn = psycopg.connect(fallback_url)
            return conn, fallback_host
        raise


def main() -> int:
    db_url = _load_env_var("IDENTIDAD_DB_URL", REPO_ROOT / ".env")
    if not db_url:
        print("ERROR: IDENTIDAD_DB_URL no está configurada.", file=sys.stderr)
        return 1

    sql_path = REPO_ROOT / "scripts" / "sql_por_microservicio" / "03c_identidad_fase2_rbac.sql"
    sql_script = sql_path.read_text(encoding="utf-8")

    conn, fallback_host = _connect_with_fallback(db_url)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute(
            "ALTER TYPE identidad.rol_usuario_enum ADD VALUE IF NOT EXISTS 'COORDINADOR_TRANSPORTE';"
        )
    conn.autocommit = False

    with conn:
        with conn.cursor() as cur:
            cur.execute(sql_script)

            for codigo, nombre, desc in SYSTEM_ROLES:
                cur.execute(
                    """
                    INSERT INTO identidad.roles (codigo, nombre, descripcion, es_sistema, estado)
                    VALUES (%s, %s, %s, TRUE, 'ACTIVO')
                    ON CONFLICT (codigo) DO UPDATE
                    SET nombre = EXCLUDED.nombre, descripcion = EXCLUDED.descripcion, es_sistema = TRUE
                    """,
                    (codigo, nombre, desc),
                )

            cur.execute("SELECT id_rol, codigo FROM identidad.roles")
            role_ids = {code: rid for rid, code in cur.fetchall()}

            for role_code, schemas_map in DEFAULT_ROLE_SCHEMAS.items():
                rid = role_ids.get(role_code)
                if not rid:
                    continue
                for esquema, nivel in schemas_map.items():
                    cur.execute(
                        """
                        INSERT INTO identidad.rol_esquemas (id_rol, esquema, nivel_acceso)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (id_rol, esquema) DO UPDATE
                        SET nivel_acceso = EXCLUDED.nivel_acceso
                        """,
                        (rid, esquema, nivel),
                    )

            for role_code, table_rules in DEFAULT_ROLE_TABLES.items():
                rid = role_ids.get(role_code)
                if not rid:
                    continue
                for esquema, tabla, s, i, u, d in table_rules:
                    cur.execute(
                        """
                        INSERT INTO identidad.rol_tablas
                            (id_rol, esquema, tabla, puede_select, puede_insert, puede_update, puede_delete)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (id_rol, esquema, tabla) DO UPDATE
                        SET puede_select = EXCLUDED.puede_select,
                            puede_insert = EXCLUDED.puede_insert,
                            puede_update = EXCLUDED.puede_update,
                            puede_delete = EXCLUDED.puede_delete
                        """,
                        (rid, esquema, tabla, s, i, u, d),
                    )

            cur.execute(
                """
                UPDATE identidad.usuarios u
                SET id_rol = r.id_rol
                FROM identidad.roles r
                WHERE r.codigo = u.rol::text AND u.id_rol IS NULL
                """
            )

            cur.execute("SELECT COUNT(*) FROM identidad.roles")
            roles_cnt = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM identidad.rol_esquemas")
            esq_cnt = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM identidad.rol_tablas")
            tbl_cnt = cur.fetchone()[0]
        conn.commit()

    if fallback_host:
        print(f"AVISO: Conectado usando host fallback '{fallback_host}'.")
    print(f"Roles sembrados: {roles_cnt}")
    print(f"Reglas rol_esquemas: {esq_cnt}")
    print(f"Excepciones rol_tablas: {tbl_cnt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
