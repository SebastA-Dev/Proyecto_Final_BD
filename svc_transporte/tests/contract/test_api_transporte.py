"""
Pruebas de Contrato y Endpoints REST para svc_transporte (ITransporteAPI).
"""
from datetime import datetime, timezone
import pytest
from rest_framework.test import APIClient
from shared_kernel.infrastructure.jwt_utils import generate_jwt
from svc_transporte.infrastructure.persistence.models import (
    EmpresaTransporteModel, VehiculoModel, ConductorModel
)

@pytest.fixture
def api_client():
    c = APIClient()
    token = generate_jwt({
        "user_id": 1,
        "username": "admin_test",
        "rol": "ADMINISTRADOR",
        "sede_id": 1,
        "tenant_id": "tenant-test",
    })
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return c

@pytest.fixture
def transporte_fixtures(db):
    emp = EmpresaTransporteModel.objects.create(
        identificacion="NIT-888999",
        razon_social="Transportadora Nacional Express",
        telefono="6014445566",
        correo="operaciones@nacionalexpress.com",
        es_flota_propia=False,
        estado="ACTIVO"
    )
    veh = VehiculoModel.objects.create(
        id_transportadora=emp,
        placa="TRN-555",
        tipo_vehiculo="CAMION_SENCILLO",
        capacidad_kg="8500.00",
        estado="ACTIVO"
    )
    cond = ConductorModel.objects.create(
        id_transportadora=emp,
        num_documento="79111222",
        nombre_completo="Hernando Gomez",
        categoria_licencia="C2",
        telefono="3124445566",
        estado="ACTIVO"
    )
    return {"empresa": emp, "vehiculo": veh, "conductor": cond}

pytestmark = [pytest.mark.urls('svc_transporte.config.urls')]

@pytest.mark.django_db
def test_crear_empresa_via_api(api_client):
    payload = {
        "identificacion": "NIT-900888777",
        "razon_social": "Logística Integral SAS",
        "telefono": "6025556677",
        "correo": "contacto@logisticaintegral.com",
        "es_flota_propia": True
    }
    response = api_client.post("/api/v1/empresas/", payload, format="json")
    assert response.status_code == 201
    data = response.json()
    assert data["identificacion"] == "NIT-900888777"

@pytest.mark.django_db
def test_programar_despacho_via_api(api_client, transporte_fixtures):
    payload = {
        "id_relacion": "123e4567-e89b-12d3-a456-426614174000",
        "id_vehiculo": transporte_fixtures["vehiculo"].id_vehiculo,
        "id_conductor": transporte_fixtures["conductor"].id_conductor,
        "numero_guia": "GUIA-EXP-1001",
        "tipo_operacion": "DESPACHO_VENTA",
        "modalidad_envio": "TERRESTRE_URBANO",
        "fecha_salida": datetime.now(timezone.utc).isoformat(),
        "costo_flete": "120000.00"
    }
    response = api_client.post("/api/v1/despachos/", payload, format="json")
    assert response.status_code == 201
    data = response.json()
    assert "id_despacho" in data
    assert data["numero_guia"] == "GUIA-EXP-1001"
    assert data["estado_envio"] == "PROGRAMADO"
    assert data["rechazo"] is False

@pytest.mark.django_db
def test_consultar_despacho_por_guia(api_client, transporte_fixtures):
    # 1. Programar
    payload = {
        "id_relacion": "123e4567-e89b-12d3-a456-426614174000",
        "id_vehiculo": transporte_fixtures["vehiculo"].id_vehiculo,
        "id_conductor": transporte_fixtures["conductor"].id_conductor,
        "numero_guia": "GUIA-BUSQUEDA-01",
        "tipo_operacion": "TRANSFERENCIA_SEDE",
        "modalidad_envio": "TERRESTRE_NACIONAL",
        "fecha_salida": datetime.now(timezone.utc).isoformat(),
        "costo_flete": "350000.00"
    }
    api_client.post("/api/v1/despachos/", payload, format="json")

    # 2. Consultar
    response = api_client.get("/api/v1/despachos/GUIA-BUSQUEDA-01/")
    assert response.status_code == 200
    data = response.json()
    assert data["numero_guia"] == "GUIA-BUSQUEDA-01"
    assert data["tipo_operacion"] == "TRANSFERENCIA_SEDE"


@pytest.mark.django_db
def test_rbac_coordinador_transporte_y_vendedor():
    coord = APIClient()
    coord.credentials(
        HTTP_AUTHORIZATION="Bearer "
        + generate_jwt({"user_id": 20, "username": "coord_t", "rol": "COORDINADOR_TRANSPORTE", "sede_id": 5})
    )
    res_create = coord.post(
        "/api/v1/empresas/",
        {
            "identificacion": "NIT-777111",
            "razon_social": "Flota CEDI",
            "telefono": "6011234567",
            "correo": "flota@cedi.co",
            "es_flota_propia": True,
        },
        format="json",
    )
    assert res_create.status_code == 201

    vendedor = APIClient()
    vendedor.credentials(
        HTTP_AUTHORIZATION="Bearer "
        + generate_jwt({"user_id": 3, "username": "vend_t", "rol": "VENDEDOR", "sede_id": 1})
    )
    assert vendedor.get("/api/v1/despachos/").status_code == 200
    assert (
        vendedor.post(
            "/api/v1/empresas/",
            {
                "identificacion": "NIT-888111",
                "razon_social": "No Permitida",
                "telefono": "6019999999",
                "correo": "no@permitida.co",
            },
            format="json",
        ).status_code
        == 403
    )
