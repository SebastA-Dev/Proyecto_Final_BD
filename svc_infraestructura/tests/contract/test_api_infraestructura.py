"""
Pruebas de Contrato y Endpoints REST para svc_infraestructura (IInfraestructuraAPI).
"""
import pytest
from rest_framework.test import APIClient
from svc_infraestructura.infrastructure.persistence.models import SedeModel, AlmacenModel

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def sede_fixture(db):
    return SedeModel.objects.create(
        nombre="Sede Medellín",
        ciudad="Medellín",
        direccion="Carrera 43A # 1-50",
        tipo_sede="PUNTO_VENTA",
        telefono_contacto="6044445566",
        estado="ACTIVA"
    )

pytestmark = [pytest.mark.urls('svc_infraestructura.config.urls')]

@pytest.mark.django_db
def test_crear_sede_via_api(api_client):
    payload = {
        "nombre": "Sede Bucaramanga",
        "ciudad": "Bucaramanga",
        "direccion": "Calle 35 # 19-40",
        "tipo_sede": "PUNTO_VENTA",
        "telefono_contacto": "6076332211"
    }
    response = api_client.post("/api/v1/sedes/", payload, format="json")
    assert response.status_code == 201
    data = response.json()
    assert data["nombre"] == "Sede Bucaramanga"
    assert "id_sede" in data

@pytest.mark.django_db
def test_consultar_sedes_list(api_client, sede_fixture):
    response = api_client.get("/api/v1/sedes/")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert any(s["nombre"] == "Sede Medellín" for s in data)

@pytest.mark.django_db
def test_asignar_horario_via_api(api_client, sede_fixture):
    payload = {
        "id_sede": sede_fixture.id_sede,
        "dia_semana": 2,
        "hora_apertura": "08:30:00",
        "hora_cierre": "17:30:00",
        "permite_recepcion_carga": True
    }
    response = api_client.post("/api/v1/horarios/", payload, format="json")
    assert response.status_code == 201
    data = response.json()
    assert data["dia_semana"] == 2
    assert data["hora_apertura"] == "08:30:00"

@pytest.mark.django_db
def test_crear_almacen_y_slotting_via_api(api_client, sede_fixture):
    almacen_payload = {
        "id_sede": sede_fixture.id_sede,
        "nombre": "Bodega Principal Medellín",
        "tipo_almacen": "PRINCIPAL",
        "area_metros_cuadrados": "1250.75"
    }
    resp_alm = api_client.post("/api/v1/almacenes/", almacen_payload, format="json")
    assert resp_alm.status_code == 201
    almacen_id = resp_alm.json()["id_almacen"]

    ubicacion_payload = {
        "id_almacen": almacen_id,
        "codigo_pasillo_estante": "SEC-01-EST-04",
        "tipo_zona": "SECO",
        "capacidad_maxima_volumen": "45.00"
    }
    resp_ubi = api_client.post("/api/v1/ubicaciones/", ubicacion_payload, format="json")
    assert resp_ubi.status_code == 201
    assert resp_ubi.json()["codigo_pasillo_estante"] == "SEC-01-EST-04"
