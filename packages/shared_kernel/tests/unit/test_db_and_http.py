"""
Pruebas unitarias para db_config, ServiceHttpClient y UnifiedTenantAuthMiddleware.
"""
import io
import json
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

import pytest
from django.http import HttpResponse
from django.test import RequestFactory

from shared_kernel.infrastructure.db_config import build_database_config, parse_database_url
from shared_kernel.infrastructure.django_middleware import (
    UnifiedTenantAuthMiddleware,
    make_health_view,
)
from shared_kernel.infrastructure.http_client import ServiceHttpClient
from shared_kernel.infrastructure.jwt_utils import generate_jwt
from shared_kernel.infrastructure.tenant_context import (
    clear_current_tenant,
    clear_current_token,
    get_current_tenant,
    get_current_token,
    set_current_tenant,
    set_current_token,
)


class TestDbConfig:
    def test_parse_supabase_direct_url_with_special_password(self):
        url = "postgresql://postgres:2k26Animogok.@db.ijxqrhcvitukgepnoabd.supabase.co:5432/postgres?sslmode=require"
        cfg = parse_database_url(url, "ventas")
        assert cfg["ENGINE"] == "django.db.backends.postgresql"
        assert cfg["USER"] == "postgres"
        assert cfg["PASSWORD"] == "2k26Animogok."
        assert cfg["HOST"] == "db.ijxqrhcvitukgepnoabd.supabase.co"
        assert cfg["PORT"] == "5432"
        assert cfg["NAME"] == "postgres"
        assert cfg["OPTIONS"]["sslmode"] == "require"
        assert cfg["OPTIONS"]["options"] == "-c search_path=ventas,public"

    def test_parse_supabase_supavisor_session_pooler_url(self):
        url = "postgresql://postgres.bmczssqghdhbdgljqrmi:2k26Animogok.@aws-0-us-east-1.pooler.supabase.com:5432/postgres?sslmode=require"
        cfg = parse_database_url(url, "infraestructura")
        assert cfg["USER"] == "postgres.bmczssqghdhbdgljqrmi"
        assert cfg["HOST"] == "aws-0-us-east-1.pooler.supabase.com"
        assert cfg["PORT"] == "5432"
        assert cfg["OPTIONS"]["options"] == "-c search_path=infraestructura,public"

    def test_parse_supabase_transaction_pooler_port_6543_omits_startup_options(self):
        url = "postgresql://postgres.bmczssqghdhbdgljqrmi:secret@aws-0-us-east-1.pooler.supabase.com:6543/postgres?sslmode=require"
        cfg = parse_database_url(url, "compras")
        assert cfg["PORT"] == "6543"
        assert cfg["SCHEMA_NAME"] == "compras"
        assert "options" not in cfg["OPTIONS"]
        assert cfg["OPTIONS"]["sslmode"] == "require"

    def test_build_database_config_uses_sqlite_in_test_mode(self):
        cfg = build_database_config("ventas")
        assert cfg["ENGINE"] == "django.db.backends.sqlite3"
        assert cfg["NAME"] == ":memory:"

    def test_build_database_config_reads_database_url_when_not_testing(self, monkeypatch):
        monkeypatch.setattr("shared_kernel.infrastructure.db_config.is_testing", lambda: False)
        monkeypatch.setenv(
            "DATABASE_URL",
            "postgresql://postgres.ref:pass@aws-0-us-east-1.pooler.supabase.com:5432/postgres?sslmode=require",
        )
        cfg = build_database_config("inventarios")
        assert cfg["ENGINE"] == "django.db.backends.postgresql"
        assert cfg["OPTIONS"]["options"] == "-c search_path=inventarios,public"


class TestServiceHttpClient:
    def test_post_sends_tenant_and_bearer_headers(self, monkeypatch):
        monkeypatch.setenv("INVENTARIOS_SERVICE_URL", "http://inventarios:8006")
        set_current_tenant("tenant-acme")
        set_current_token("jwt-token-xyz")

        mock_resp = MagicMock()
        mock_resp.status = 200
        mock_resp.read.return_value = json.dumps({"estado_reserva": "CONFIRMADA"}).encode("utf-8")
        mock_resp.__enter__.return_value = mock_resp
        mock_resp.__exit__.return_value = False

        captured = {}

        def fake_urlopen(req, timeout=5.0):
            captured["url"] = req.full_url
            captured["headers"] = {k.lower(): v for k, v in req.header_items()}
            return mock_resp

        try:
            with patch("shared_kernel.infrastructure.http_client.request.urlopen", side_effect=fake_urlopen):
                client = ServiceHttpClient()
                status_code, body = client.post(
                    "INVENTARIOS_SERVICE_URL",
                    "/api/v1/inventarios/reservar/",
                    {"id_producto": 1},
                )
            assert status_code == 200
            assert body == {"estado_reserva": "CONFIRMADA"}
            assert captured["url"] == "http://inventarios:8006/api/v1/inventarios/reservar/"
            assert captured["headers"]["x-tenant-id"] == "tenant-acme"
            assert captured["headers"]["authorization"] == "Bearer jwt-token-xyz"
        finally:
            clear_current_tenant()
            clear_current_token()

    def test_http_error_returns_status_and_parsed_json(self, monkeypatch):
        monkeypatch.setenv("INVENTARIOS_SERVICE_URL", "http://inventarios:8006")
        err = HTTPError(
            url="http://inventarios:8006/api/v1/inventarios/reservar/",
            code=409,
            msg="Conflict",
            hdrs=None,
            fp=io.BytesIO(json.dumps({"error": "Stock insuficiente", "rechazo": True}).encode("utf-8")),
        )
        with patch("shared_kernel.infrastructure.http_client.request.urlopen", side_effect=err):
            client = ServiceHttpClient()
            status_code, body = client.post("INVENTARIOS_SERVICE_URL", "/api/v1/inventarios/reservar/", {})
        assert status_code == 409
        assert body["rechazo"] is True


class TestUnifiedMiddlewareAndHealth:
    def test_middleware_extracts_claims_and_clears_context(self):
        token = generate_jwt({"user_id": 1, "rol": "VENDEDOR", "sede_id": 2, "tenant_id": "t-01"})
        rf = RequestFactory()
        req = rf.get("/api/v1/pedidos/", HTTP_AUTHORIZATION=f"Bearer {token}")

        observed = {}

        def inner_view(request):
            observed["claims"] = request.auth_claims
            observed["tenant"] = get_current_tenant()
            observed["token"] = get_current_token()
            return HttpResponse("ok")

        mw = UnifiedTenantAuthMiddleware(inner_view)
        resp = mw(req)
        assert resp.status_code == 200
        assert observed["claims"]["rol"] == "VENDEDOR"
        assert observed["tenant"] == "t-01"
        assert observed["token"] == token
        assert get_current_tenant() is None
        assert get_current_token() is None

    def test_make_health_view(self):
        view = make_health_view("svc_ventas", "ventas")
        req = RequestFactory().get("/health/")
        resp = view(req)
        assert resp.status_code == 200
        assert json.loads(resp.content) == {"status": "ok", "service": "svc_ventas", "schema": "ventas"}
