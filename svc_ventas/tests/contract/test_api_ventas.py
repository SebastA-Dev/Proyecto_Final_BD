"""
Pruebas de Contrato y Endpoints REST para svc_ventas.
"""
import uuid
import pytest
from rest_framework.test import APIClient
from shared_kernel.infrastructure.jwt_utils import generate_jwt

from svc_ventas.infrastructure.persistence.models import MotivoDevolucionModel

pytestmark = [pytest.mark.django_db, pytest.mark.urls('svc_ventas.config.urls')]


@pytest.fixture
def client():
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


def test_crear_pedido_venta_api(client):
    payload = {
        "id_sede": 1,
        "id_relacion": str(uuid.uuid4()),
        "id_almacen": 1,
        "id_cliente": 10,
        "id_direccion_entrega": str(uuid.uuid4()),
        "id_empleado": 2,
        "items": [
            {
                "id_producto": 101,
                "cantidad": 3,
                "precio_unitario": 20000.0
            },
            {
                "id_producto": 102,
                "cantidad": 2,
                "precio_unitario": 15000.0
            }
        ]
    }
    response = client.post('/api/v1/pedidos/', payload, format='json')
    assert response.status_code == 201
    data = response.json()
    assert "id_pedido" in data
    assert data["total_registrado"] == 90000.0
    assert data["estado"] == "PENDIENTE"
    assert data["rechazo"] is False


def test_consultar_pedido_y_confirmar_api(client):
    # 1. Crear
    payload = {
        "id_sede": 2,
        "id_relacion": str(uuid.uuid4()),
        "id_almacen": 2,
        "id_cliente": 5,
        "id_direccion_entrega": str(uuid.uuid4()),
        "id_empleado": 1,
        "items": [
            {
                "id_producto": 10,
                "cantidad": 1,
                "precio_unitario": 50000.0
            }
        ]
    }
    res_crear = client.post('/api/v1/pedidos/', payload, format='json')
    assert res_crear.status_code == 201
    ped_id = res_crear.json()["id_pedido"]

    # 2. Consultar
    res_get = client.get(f'/api/v1/pedidos/{ped_id}/')
    assert res_get.status_code == 200
    assert len(res_get.json()["detalles"]) == 1

    # 3. Confirmar
    res_conf = client.post(f'/api/v1/pedidos/{ped_id}/confirmar/', {"id_sede": 2}, format='json')
    assert res_conf.status_code == 200
    assert res_conf.json()["estado"] == "CONFIRMADO"


def test_rollback_saga_compensacion_api(client):
    rel_id = str(uuid.uuid4())
    payload = {
        "id_sede": 3,
        "id_relacion": rel_id,
        "id_almacen": 1,
        "id_cliente": 1,
        "id_direccion_entrega": str(uuid.uuid4()),
        "id_empleado": 1,
        "items": [
            {"id_producto": 1, "cantidad": 10, "precio_unitario": 1000.0}
        ]
    }
    client.post('/api/v1/pedidos/', payload, format='json')

    # Ejecutar rollback de compensación por id_relacion
    rollback_res = client.post('/api/v1/pedidos/rollback/', {"id_relacion": rel_id}, format='json')
    assert rollback_res.status_code == 200
    data = rollback_res.json()
    assert data["id_relacion"] == rel_id
    assert data["estado"] == "CANCELADO"
    assert data["rechazo"] is True


def test_registrar_pago_api(client):
    payload_pedido = {
        "id_sede": 1,
        "id_relacion": str(uuid.uuid4()),
        "id_almacen": 1,
        "id_cliente": 1,
        "id_direccion_entrega": str(uuid.uuid4()),
        "id_empleado": 1,
        "items": [
            {"id_producto": 5, "cantidad": 2, "precio_unitario": 10000.0}
        ]
    }
    res_ped = client.post('/api/v1/pedidos/', payload_pedido, format='json')
    ped_id = res_ped.json()["id_pedido"]

    payload_pago = {
        "id_pedido": ped_id,
        "id_sede": 1,
        "valor": 20000.0,
        "medio_pago": "TRANSFERENCIA"
    }
    res_pago = client.post('/api/v1/pagos/', payload_pago, format='json')
    assert res_pago.status_code == 201
    assert res_pago.json()["estado"] == "CONFIRMADO"

    # Verificar que al pagar el total el pedido queda confirmado
    res_ped_check = client.get(f'/api/v1/pedidos/{ped_id}/')
    assert res_ped_check.json()["estado"] == "CONFIRMADO"


def test_registrar_devolucion_api(client):
    motivo = MotivoDevolucionModel.objects.create(
        codigo_motivo="ERR-002",
        tipo_motivo="ERROR_DESPACHO",
        descripcion="Producto no solicitado",
        afecta_inventario_disponible=True
    )

    payload_pedido = {
        "id_sede": 1,
        "id_relacion": str(uuid.uuid4()),
        "id_almacen": 1,
        "id_cliente": 1,
        "id_direccion_entrega": str(uuid.uuid4()),
        "id_empleado": 1,
        "items": [
            {"id_producto": 8, "cantidad": 1, "precio_unitario": 3000.0}
        ]
    }
    res_ped = client.post('/api/v1/pedidos/', payload_pedido, format='json')
    ped_id = res_ped.json()["id_pedido"]

    payload_dev = {
        "id_relacion": str(uuid.uuid4()),
        "id_pedido": ped_id,
        "id_sede": 1,
        "id_motivo": motivo.id_motivo,
        "items": [
            {
                "id_producto": 8,
                "cantidad": 1,
                "condicion_producto": "APTO_REVENTA"
            }
        ]
    }
    res_dev = client.post('/api/v1/devoluciones/', payload_dev, format='json')
    assert res_dev.status_code == 201
    assert res_dev.json()["estado"] == "SOLICITADA"

    # Verificar que GET sin parámetros en devoluciones y pagos retorna 200
    assert client.get('/api/v1/devoluciones/').status_code == 200
    assert len(client.get('/api/v1/devoluciones/').json()) >= 1
    assert client.get('/api/v1/pagos/').status_code == 200


def test_rbac_gerencia_no_accede_a_ventas_y_anonimo_401():
    anon = APIClient()
    assert anon.get('/api/v1/pedidos/').status_code == 401

    gerencia = APIClient()
    gerencia.credentials(
        HTTP_AUTHORIZATION="Bearer "
        + generate_jwt({"user_id": 6, "username": "ger_ricardo", "rol": "GERENCIA", "sede_id": 2})
    )
    assert gerencia.get('/api/v1/pedidos/').status_code == 403



def _client_for(rol, user_id=70):
    c = APIClient()
    c.credentials(
        HTTP_AUTHORIZATION="Bearer "
        + generate_jwt({"user_id": user_id, "username": f"u_{rol.lower()}", "rol": rol, "sede_id": 1})
    )
    return c


def test_rbac_patch_y_delete_pedido(client):
    payload = {
        "id_sede": 1,
        "id_relacion": str(uuid.uuid4()),
        "id_almacen": 1,
        "id_cliente": 1,
        "id_direccion_entrega": str(uuid.uuid4()),
        "id_empleado": 1,
        "items": [{"id_producto": 3, "cantidad": 1, "precio_unitario": 5000.0}],
    }
    ped_id = client.post('/api/v1/pedidos/', payload, format='json').json()["id_pedido"]
    url = f'/api/v1/pedidos/{ped_id}/'

    auditor = _client_for("AUDITOR")
    vendedor = _client_for("VENDEDOR")

    assert auditor.patch(url, {"estado": "CANCELADO"}, format='json').status_code == 403
    assert auditor.delete(url).status_code == 403

    res = vendedor.patch(url, {"estado": "CONFIRMADO"}, format='json')
    assert res.status_code == 200
    assert res.json()["estado"] == "CONFIRMADO"
    assert vendedor.delete(url).status_code == 403

    assert client.delete(url).status_code == 200
    assert client.get(url).status_code == 404
