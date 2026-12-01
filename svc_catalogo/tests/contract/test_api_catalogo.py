"""
Pruebas de Contrato y Endpoints REST para svc_catalogo (ICatalogoAPI).
"""
import pytest
from rest_framework.test import APIClient
from shared_kernel.infrastructure.jwt_utils import generate_jwt
from svc_catalogo.infrastructure.persistence.models import PaisModel, CategoriaModel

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
def base_fixtures(db):
    pais = PaisModel.objects.create(codigo_iso="MEX", nombre="México", moneda_oficial="MXN", estado="ACTIVO")
    cat = CategoriaModel.objects.create(nombre="Salsas y Condimentos", descripcion="Salsas picantes", estado="ACTIVO")
    return {"pais": pais, "categoria": cat}

pytestmark = [pytest.mark.urls('svc_catalogo.config.urls')]

@pytest.mark.django_db
def test_crear_pais_via_api(api_client):
    payload = {
        "codigo_iso": "ESP",
        "nombre": "España",
        "moneda_oficial": "EUR"
    }
    response = api_client.post("/api/v1/paises/", payload, format="json")
    assert response.status_code == 201
    data = response.json()
    assert data["codigo_iso"] == "ESP"

@pytest.mark.django_db
def test_crear_producto_nacional_via_api(api_client, base_fixtures):
    payload = {
        "sku": "SAL-HAB-200",
        "nombre": "Salsa Habanero 200ml",
        "id_categoria": base_fixtures["categoria"].id_categoria,
        "unidad_medida": "UNIDAD",
        "precio_lista": "8500.00",
        "origen_comercial": "NACIONAL"
    }
    response = api_client.post("/api/v1/productos/", payload, format="json")
    assert response.status_code == 201
    data = response.json()
    assert data["sku"] == "SAL-HAB-200"
    assert data["precio_final_arancelado"] == 8500.0

@pytest.mark.django_db
def test_crear_producto_importado_con_arancel_via_api(api_client, base_fixtures):
    payload = {
        "sku": "SAL-CHIP-MEX",
        "nombre": "Salsa Chipotle Auténtica",
        "id_categoria": base_fixtures["categoria"].id_categoria,
        "unidad_medida": "UNIDAD",
        "precio_lista": "10000.00",
        "origen_comercial": "IMPORTADO",
        "importacion": {
            "id_pais_origen": base_fixtures["pais"].id_pais,
            "partida_arancelaria": "2103.90.10",
            "porcentaje_arancel": "10.00"
        }
    }
    response = api_client.post("/api/v1/productos/", payload, format="json")
    assert response.status_code == 201
    data = response.json()
    assert data["sku"] == "SAL-CHIP-MEX"
    # Precio con 10% arancel = 11000.0
    assert data["precio_final_arancelado"] == 11000.0
    assert data["arancel_info"]["porcentaje_arancel"] == 10.0

@pytest.mark.django_db
def test_consultar_producto_por_sku(api_client, base_fixtures):
    # Crear primero
    payload = {
        "sku": "SAL-VERD-150",
        "nombre": "Salsa Verde Mexicana",
        "id_categoria": base_fixtures["categoria"].id_categoria,
        "unidad_medida": "UNIDAD",
        "precio_lista": "7000.00",
        "origen_comercial": "NACIONAL"
    }
    api_client.post("/api/v1/productos/", payload, format="json")

    # Consultar por SKU
    response = api_client.get("/api/v1/productos/SAL-VERD-150/")
    assert response.status_code == 200
    data = response.json()
    assert data["sku"] == "SAL-VERD-150"
    assert data["nombre"] == "Salsa Verde Mexicana"
