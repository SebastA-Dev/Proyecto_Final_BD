"""
Pruebas de Contrato y Endpoints REST para svc_inventarios (IInventariosAPI).
"""
import pytest
from rest_framework.test import APIClient
from svc_inventarios.infrastructure.persistence.models import ItemInventarioModel

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def inventario_fixture(db):
    return ItemInventarioModel.objects.create(
        id_sede=1,
        id_almacen=1,
        id_producto=100,
        id_ubicacion=2,
        existencia_fisica=80,
        existencia_reservada=20,
        stock_minimo=10
    )

pytestmark = [pytest.mark.urls('svc_inventarios.config.urls')]

@pytest.mark.django_db
def test_inicializar_stock_via_api(api_client):
    payload = {
        "id_sede": 1,
        "id_almacen": 1,
        "id_producto": 105,
        "id_ubicacion": 3,
        "existencia_fisica": 150,
        "stock_minimo": 20
    }
    response = api_client.post("/api/v1/inventarios/", payload, format="json")
    assert response.status_code == 201
    data = response.json()
    assert data["existencia_fisica"] == 150
    assert data["existencia_disponible"] == 150

@pytest.mark.django_db
def test_saga_reserva_stock_exitosa_y_compensacion_liberar(api_client, inventario_fixture):
    # Disponible inicial: 80 - 20 = 60
    reserva_payload = {
        "id_sede": 1,
        "id_almacen": 1,
        "id_producto": 100,
        "cantidad": 30,
        "id_relacion": "123e4567-e89b-12d3-a456-426614174000"
    }
    resp_res = api_client.post("/api/v1/inventarios/reservar/", reserva_payload, format="json")
    assert resp_res.status_code == 200
    data_res = resp_res.json()
    assert data_res["existencia_reservada"] == 50  # 20 + 30
    assert data_res["existencia_disponible"] == 30  # 80 - 50

    # Compensación (liberación) ante fallo en pago o transporte
    liberar_payload = {
        "id_sede": 1,
        "id_almacen": 1,
        "id_producto": 100,
        "cantidad": 30,
        "id_relacion": "123e4567-e89b-12d3-a456-426614174000"
    }
    resp_lib = api_client.post("/api/v1/inventarios/liberar/", liberar_payload, format="json")
    assert resp_lib.status_code == 200
    data_lib = resp_lib.json()
    assert data_lib["existencia_reservada"] == 20  # Vuelve a 20
    assert data_lib["existencia_disponible"] == 60  # Vuelve a 60

@pytest.mark.django_db
def test_reserva_stock_insuficiente_marca_rechazo(api_client, inventario_fixture):
    # Intentar reservar 70 cuando solo hay 60 disponibles
    reserva_payload = {
        "id_sede": 1,
        "id_almacen": 1,
        "id_producto": 100,
        "cantidad": 70,
        "id_relacion": "123e4567-e89b-12d3-a456-426614174000"
    }
    response = api_client.post("/api/v1/inventarios/reservar/", reserva_payload, format="json")
    assert response.status_code == 409
    data = response.json()
    assert data["rechazo"] is True
    assert "Stock insuficiente" in data["error"]
