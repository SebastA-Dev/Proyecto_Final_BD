"""
Aplica el DDL incremental de Fase 1 (sesiones y password_reset_tokens) en Supabase.
"""
from pathlib import Path
import os
import sys
from urllib.parse import urlparse

import psycopg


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
    repo_root = Path(__file__).resolve().parent.parent
    db_url = _load_env_var("IDENTIDAD_DB_URL", repo_root / ".env")
    if not db_url:
        print("ERROR: IDENTIDAD_DB_URL no está configurada.", file=sys.stderr)
        return 1

    sql_path = repo_root / "scripts" / "sql_por_microservicio" / "03b_identidad_fase1_sesiones_reset.sql"
    sql_script = sql_path.read_text(encoding="utf-8")

    conn, fallback_host = _connect_with_fallback(db_url)
    with conn:
        with conn.cursor() as cur:
            cur.execute(sql_script)
            cur.execute(
                "SELECT to_regclass('identidad.sesiones'), to_regclass('identidad.password_reset_tokens')"
            )
            sesiones_tbl, reset_tbl = cur.fetchone()
        conn.commit()

    if fallback_host:
        print(f"AVISO: Conectado usando host fallback '{fallback_host}'.")
    print(f"Tabla identidad.sesiones: {sesiones_tbl}")
    print(f"Tabla identidad.password_reset_tokens: {reset_tbl}")
    return 0 if (sesiones_tbl and reset_tbl) else 2


if __name__ == "__main__":
    raise SystemExit(main())
