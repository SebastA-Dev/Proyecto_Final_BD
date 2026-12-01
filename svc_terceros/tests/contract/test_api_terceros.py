"""
Pruebas de Contrato y Endpoints REST para svc_terceros (ITercerosAPI).
"""
import pytest
from rest_framework.test import APIClient
from shared_kernel.infrastructure.jwt_utils import generate_jwt
from svc_terceros.infrastructure.persistence.models import SegmentoClienteModel, ClienteModel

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
def segmento_fixture(db):
    return SegmentoClienteModel.objects.create(
        nombre_segmento="CORPORATIVO",
        porcentaje_descuento_base="12.50",
        dias_plazo_maximo=60,
        estado="ACTIVO"
    )

pytestmark = [pytest.mark.urls('svc_terceros.config.urls')]

@pytest.mark.django_db
def test_crear_proveedor_via_api(api_client):
    payload = {
        "identificacion": "NIT-900555666",
        "razon_social": "Envases del Valle",
        "id_pais": 1,
        "ciudad": "Cali",
        "correo": "ventas@envasesvalle.com",
        "telefono": "6028889900"
    }
    response = api_client.post("/api/v1/proveedores/", payload, format="json")
    assert response.status_code == 201
    data = response.json()
    assert data["identificacion"] == "NIT-900555666"

@pytest.mark.django_db
def test_crear_cliente_via_api(api_client, segmento_fixture):
    payload = {
        "id_segmento": segmento_fixture.id_segmento,
        "tipo_documento": "NIT",
        "num_documento": "901234567",
        "nombre_completo": "Industrias Metalmecánicas SA",
        "correo": "contacto@metalmecanicas.com",
        "telefono": "6017778899",
        "ambito_cliente": "NACIONAL",
        "cupo_credito": "80000000.00"
    }
    response = api_client.post("/api/v1/clientes/", payload, format="json")
    assert response.status_code == 201
    data = response.json()
    assert data["num_documento"] == "901234567"
    assert "id_cliente" in data

@pytest.mark.django_db
def test_registrar_direccion_inmutable_via_api(api_client, segmento_fixture):
    # 1. Crear cliente
    cli = ClienteModel.objects.create(
        id_segmento=segmento_fixture,
        tipo_documento="CC",
        num_documento="52333444",
        nombre_completo="Laura Restrepo",
        correo="laura@restrepo.com",
        telefono="3159998877",
        ambito_cliente="NACIONAL",
        cupo_credito="5000000.00",
        estado="ACTIVO"
    )

    # 2. Registrar dirección
    payload = {
        "id_cliente": cli.id_cliente,
        "ciudad": "Medellín",
        "direccion_entrega": "Circular 4 # 73-20",
        "nombre_sucursal": "Sede Laureles",
        "es_principal": True
    }
    response = api_client.post("/api/v1/direcciones/", payload, format="json")
    assert response.status_code == 201
    data = response.json()
    assert "id_direccion" in data
    assert len(data["id_direccion"]) == 36  # UUID
    assert data["nombre_sucursal"] == "Sede Laureles"
