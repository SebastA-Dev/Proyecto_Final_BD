"""
Pruebas de Contrato y Endpoints REST para svc_inventarios (IInventariosAPI).
"""
import pytest
from rest_framework.test import APIClient
from shared_kernel.infrastructure.jwt_utils import generate_jwt
from svc_inventarios.infrastructure.persistence.models import ItemInventarioModel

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


@pytest.mark.django_db
def test_rbac_vendedor_saga_si_pero_escritura_inventario_403(inventario_fixture):
    vendedor = APIClient()
    vendedor.credentials(
        HTTP_AUTHORIZATION="Bearer "
        + generate_jwt({"user_id": 3, "username": "vend_inv", "rol": "VENDEDOR", "sede_id": 1})
    )
    assert vendedor.get("/api/v1/inventarios/?id_sede=1").status_code == 200
    assert (
        vendedor.post(
            "/api/v1/inventarios/reservar/",
            {
                "id_sede": 1,
                "id_almacen": 1,
                "id_producto": 100,
                "cantidad": 5,
                "id_relacion": "123e4567-e89b-12d3-a456-426614174099",
            },
            format="json",
        ).status_code
        == 200
    )
    assert (
        vendedor.post(
            "/api/v1/inventarios/liberar/",
            {
                "id_sede": 1,
                "id_almacen": 1,
                "id_producto": 100,
                "cantidad": 5,
                "id_relacion": "123e4567-e89b-12d3-a456-426614174099",
            },
            format="json",
        ).status_code
        == 200
    )
    assert (
        vendedor.post(
            "/api/v1/inventarios/",
            {
                "id_sede": 1,
                "id_almacen": 1,
                "id_producto": 999,
                "id_ubicacion": 1,
                "existencia_fisica": 10,
            },
            format="json",
        ).status_code
        == 403
    )
    assert (
        vendedor.post(
            "/api/v1/ajustes/",
            {
                "id_sede": 1,
                "id_almacen": 1,
                "id_producto": 100,
                "id_empleado_autoriza": 3,
                "tipo_ajuste": "MERMA_AVERIA",
                "cantidad_ajustada": 1,
                "justificacion": "No permitido para vendedor",
            },
            format="json",
        ).status_code
        == 403
    )


@pytest.mark.django_db
def test_inventarios_list_usa_sede_por_defecto(api_client, inventario_fixture):
    res = api_client.get("/api/v1/inventarios/")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 1
    assert data[0]["id_sede"] == 1
    assert data[0]["id_producto"] == 100

    res_ajustes = api_client.get("/api/v1/ajustes/")
    assert res_ajustes.status_code == 200
    assert res_ajustes.json() == []



def _client_for(rol, user_id=60):
    c = APIClient()
    c.credentials(
        HTTP_AUTHORIZATION="Bearer "
        + generate_jwt({"user_id": user_id, "username": f"u_{rol.lower()}", "rol": rol, "sede_id": 1})
    )
    return c


@pytest.mark.django_db
def test_rbac_patch_y_delete_inventario_llave_compuesta(api_client, inventario_fixture):
    url = "/api/v1/inventarios/1/1/100/"
    auditor = _client_for("AUDITOR")
    resp_inv = _client_for("RESPONSABLE_INVENTARIO")

    # Solo lectura: 403 en ambos
    assert auditor.patch(url, {"stock_minimo": 1}, format="json").status_code == 403
    assert auditor.delete(url).status_code == 403

    # LECTURA_ESCRITURA: puede actualizar, no eliminar
    res = resp_inv.patch(url, {"stock_minimo": 25, "existencia_fisica": 90}, format="json")
    assert res.status_code == 200
    assert res.json()["stock_minimo"] == 25
    assert res.json()["existencia_disponible"] == 70
    assert resp_inv.delete(url).status_code == 403

    # ADMINISTRADOR: puede eliminar
    assert api_client.delete(url).status_code == 200
    assert not ItemInventarioModel.objects.filter(id_sede=1, id_almacen=1, id_producto=100).exists()
    assert api_client.patch(url, {"stock_minimo": 1}, format="json").status_code == 404
