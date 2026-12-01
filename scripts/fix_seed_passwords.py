"""
Script idempotente para migrar hashes placeholder de identidad.usuarios en Supabase
hacia hashes pbkdf2_sha256 compatibles con django.contrib.auth.hashers.check_password().
"""
from pathlib import Path
import os
import sys
from urllib.parse import urlparse

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
import psycopg

PLACEHOLDER_PREFIX = "scrypt:32768:8:1$saltedhash$"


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


def _configure_django_hashers() -> None:
    if not settings.configured:
        settings.configure(
            PASSWORD_HASHERS=[
                "django.contrib.auth.hashers.PBKDF2PasswordHasher",
            ]
        )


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
    _configure_django_hashers()
    repo_root = Path(__file__).resolve().parent.parent
    db_url = _load_env_var("IDENTIDAD_DB_URL", repo_root / ".env")
    if not db_url:
        print("ERROR: IDENTIDAD_DB_URL no está configurada en el entorno ni en .env.", file=sys.stderr)
        return 1

    updated = 0
    total_checked = 0
    fallback_host = None

    try:
        conn, fallback_host = _connect_with_fallback(db_url)
    except psycopg.OperationalError as exc:
        print(f"ERROR_CONEXION_SUPABASE: {exc}", file=sys.stderr)
        return 1

    with conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id_usuario, nombre_usuario, password_hash FROM identidad.usuarios ORDER BY id_usuario"
            )
            rows = cur.fetchall()
            total_checked = len(rows)

            for id_usuario, _username, current_hash in rows:
                if current_hash and current_hash.startswith(PLACEHOLDER_PREFIX):
                    plain_password = current_hash[len(PLACEHOLDER_PREFIX):]
                    if not plain_password:
                        continue
                    django_hash = make_password(plain_password)
                    cur.execute(
                        "UPDATE identidad.usuarios SET password_hash = %s WHERE id_usuario = %s",
                        (django_hash, id_usuario),
                    )
                    updated += 1

            cur.execute(
                "SELECT password_hash FROM identidad.usuarios WHERE nombre_usuario = %s",
                ("admin_carlos",),
            )
            admin_row = cur.fetchone()
        conn.commit()

    verified_admin = bool(admin_row and check_password("pass1", admin_row[0]))
    if fallback_host:
        print(
            f"AVISO: El host original en .env falló con ENOTFOUND; la conexión funcionó con '{fallback_host}'. Actualiza IDENTIDAD_DB_URL en .env."
        )
    print(f"Usuarios inspeccionados: {total_checked}")
    print(f"Hashes migrados a Django pbkdf2_sha256: {updated}")
    print(f"Verificación admin_carlos (check_password): {verified_admin}")
    return 0 if verified_admin else 2


if __name__ == "__main__":
    raise SystemExit(main())
