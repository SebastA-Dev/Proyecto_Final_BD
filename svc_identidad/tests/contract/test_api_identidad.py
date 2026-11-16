"""
Pruebas de Contrato y Endpoints REST para svc_identidad (IIdentidadAPI).
"""
import pytest
from rest_framework.test import APIClient
from django.contrib.auth.hashers import make_password
from svc_identidad.infrastructure.persistence.models import EmpleadoModel, UsuarioModel
from shared_kernel.infrastructure.jwt_utils import generate_jwt

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def setup_admin_user(db):
    emp = EmpleadoModel.objects.create(
        id_sede=1,
        num_documento="CC-ADMIN-01",
        nombre_completo="Super Administrador",
        cargo="SysAdmin",
        correo="admin@saas.com",
        estado="ACTIVO"
    )
    usr = UsuarioModel.objects.create(
        id_empleado=emp,
        nombre_usuario="superadmin",
        password_hash=make_password("AdminClaveSegura2026!"),
        rol="ADMINISTRADOR",
        estado="ACTIVO"
    )
    token = generate_jwt({
        "user_id": usr.id_usuario,
        "username": usr.nombre_usuario,
        "rol": usr.rol,
        "sede_id": emp.id_sede,
        "tenant_id": "tenant-empresa-a"
    })
    return {"empleado": emp, "usuario": usr, "token": token}

@pytest.fixture
def setup_seller_user(db):
    emp = EmpleadoModel.objects.create(
        id_sede=2,
        num_documento="CC-SELLER-01",
        nombre_completo="Vendedor Cali",
        cargo="Vendedor",
        correo="vendedor@saas.com",
        estado="ACTIVO"
    )
    usr = UsuarioModel.objects.create(
        id_empleado=emp,
        nombre_usuario="vendedorcali",
        password_hash=make_password("VentaClave2026!"),
        rol="VENDEDOR",
        estado="ACTIVO"
    )
    token = generate_jwt({
        "user_id": usr.id_usuario,
        "username": usr.nombre_usuario,
        "rol": usr.rol,
        "sede_id": emp.id_sede,
        "tenant_id": "tenant-empresa-a"
    })
    return {"empleado": emp, "usuario": usr, "token": token}

@pytest.mark.django_db
def test_login_exitoso(api_client, setup_admin_user):
    payload = {
        "nombre_usuario": "superadmin",
        "password": "AdminClaveSegura2026!",
        "tenant_id": "tenant-empresa-a"
    }
    response = api_client.post("/api/v1/auth/login/", payload, format="json")
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["username"] == "superadmin"
    assert data["rol"] == "ADMINISTRADOR"
    assert data["tenant_id"] == "tenant-empresa-a"

@pytest.mark.django_db
def test_login_credenciales_invalidas(api_client, setup_admin_user):
    payload = {
        "nombre_usuario": "superadmin",
        "password": "PasswordErronea",
        "tenant_id": "tenant-empresa-a"
    }
    response = api_client.post("/api/v1/auth/login/", payload, format="json")
    assert response.status_code == 401
    assert "error" in response.json()

@pytest.mark.django_db
def test_verify_token_endpoint(api_client, setup_admin_user):
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {setup_admin_user['token']}")
    response = api_client.get("/api/v1/auth/verify/")
    assert response.status_code == 200
    data = response.json()
    assert data["valid"] is True
    assert data["claims"]["username"] == "superadmin"

@pytest.mark.django_db
def test_crear_empleado_como_admin(api_client, setup_admin_user):
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {setup_admin_user['token']}")
    payload = {
        "id_sede": 1,
        "num_documento": "CC-998877",
        "nombre_completo": "Ana Lopez",
        "cargo": "Jefe de Almacén",
        "correo": "ana.lopez@saas.com"
    }
    response = api_client.post("/api/v1/empleados/", payload, format="json")
    assert response.status_code == 201
    data = response.json()
    assert data["num_documento"] == "CC-998877"

@pytest.mark.django_db
def test_rbac_vendedor_no_puede_crear_empleado(api_client, setup_seller_user):
    # Un vendedor no tiene rol ADMINISTRADOR, debe recibir 403 Forbidden
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {setup_seller_user['token']}")
    payload = {
        "id_sede": 2,
        "num_documento": "CC-HACK",
        "nombre_completo": "Intruso",
        "cargo": "N/A",
        "correo": "intruso@saas.com"
    }
    response = api_client.post("/api/v1/empleados/", payload, format="json")
    assert response.status_code == 403
