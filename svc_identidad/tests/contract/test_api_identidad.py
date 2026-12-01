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


@pytest.mark.django_db
def test_endpoints_protegidos_retornan_401_sin_token_o_invalido(api_client):
    assert api_client.get("/api/v1/auth/verify/").status_code == 401
    assert api_client.get("/api/v1/empleados/").status_code == 401

    api_client.credentials(HTTP_AUTHORIZATION="Bearer token.invalido.jwt")
    assert api_client.get("/api/v1/auth/verify/").status_code == 401
    assert api_client.get("/api/v1/empleados/").status_code == 401


@pytest.mark.django_db
def test_login_empleado_suspendido_o_retirado_retorna_403_y_audita(api_client, db):
    from svc_identidad.infrastructure.persistence.models import AuditoriaAccesoModel

    emp = EmpleadoModel.objects.create(
        id_sede=1,
        num_documento="CC-SUSP-01",
        nombre_completo="Empleado Suspendido",
        cargo="Vendedor",
        correo="suspendido@saas.com",
        estado="SUSPENDIDO",
    )
    usr = UsuarioModel.objects.create(
        id_empleado=emp,
        nombre_usuario="usr_suspendido",
        password_hash=make_password("Clave123!"),
        rol="VENDEDOR",
        estado="ACTIVO",
    )

    response = api_client.post(
        "/api/v1/auth/login/",
        {"nombre_usuario": "usr_suspendido", "password": "Clave123!", "tenant_id": "default-tenant"},
        format="json",
    )
    assert response.status_code == 403
    assert AuditoriaAccesoModel.objects.filter(
        id_usuario=usr,
        accion="ACCESO_DENEGADO",
        objeto_consultado="LOGIN: EMPLEADO SUSPENDIDO",
    ).exists()

    emp.estado = "RETIRADO"
    emp.save()
    response_ret = api_client.post(
        "/api/v1/auth/login/",
        {"nombre_usuario": "usr_suspendido", "password": "Clave123!", "tenant_id": "default-tenant"},
        format="json",
    )
    assert response_ret.status_code == 403


@pytest.mark.django_db
def test_refresh_rotation_y_logout_flow(api_client, setup_admin_user):
    login_resp = api_client.post(
        "/api/v1/auth/login/",
        {
            "nombre_usuario": "superadmin",
            "password": "AdminClaveSegura2026!",
            "tenant_id": "tenant-empresa-a",
        },
        format="json",
    )
    assert login_resp.status_code == 200
    data = login_resp.json()
    refresh_1 = data["refresh_token"]
    assert refresh_1
    assert "refresh_token" in login_resp.cookies
    assert login_resp.cookies["refresh_token"]["httponly"] is True

    # Rotar usando refresh token
    refresh_resp = api_client.post(
        "/api/v1/auth/refresh/",
        {"refresh_token": refresh_1},
        format="json",
    )
    assert refresh_resp.status_code == 200
    refresh_2 = refresh_resp.json()["refresh_token"]
    assert refresh_2 and refresh_2 != refresh_1

    # Reutilizar refresh_1 debe fallar con 401
    replay_resp = api_client.post(
        "/api/v1/auth/refresh/",
        {"refresh_token": refresh_1},
        format="json",
    )
    assert replay_resp.status_code == 401

    # Logout revoca refresh_2
    logout_resp = api_client.post(
        "/api/v1/auth/logout/",
        {"refresh_token": refresh_2},
        format="json",
    )
    assert logout_resp.status_code == 200
    assert logout_resp.json()["revoked"] is True

    after_logout = api_client.post(
        "/api/v1/auth/refresh/",
        {"refresh_token": refresh_2},
        format="json",
    )
    assert after_logout.status_code == 401


@pytest.mark.django_db
def test_perfil_propio_y_cambio_de_password_y_logout_all(api_client, setup_seller_user):
    # Login real para obtener sesion activa
    login_resp = api_client.post(
        "/api/v1/auth/login/",
        {
            "nombre_usuario": "vendedorcali",
            "password": "VentaClave2026!",
            "tenant_id": "tenant-empresa-a",
        },
        format="json",
    )
    assert login_resp.status_code == 200
    access = login_resp.json()["access_token"]
    refresh = login_resp.json()["refresh_token"]

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    me_resp = api_client.get("/api/v1/auth/me/")
    assert me_resp.status_code == 200
    assert me_resp.json()["username"] == "vendedorcali"
    assert me_resp.json()["correo"] == "vendedor@saas.com"

    patch_resp = api_client.patch(
        "/api/v1/auth/me/",
        {"nombre_completo": "Vendedor Cali Actualizado"},
        format="json",
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["nombre_completo"] == "Vendedor Cali Actualizado"

    # Cambio de contraseña incorrecta -> 400
    bad_pwd = api_client.post(
        "/api/v1/auth/change-password/",
        {"current_password": "incorrecta", "new_password": "NuevaClaveSegura2026!"},
        format="json",
    )
    assert bad_pwd.status_code == 400

    # Cambio de contraseña correcto -> revoca sesiones
    ok_pwd = api_client.post(
        "/api/v1/auth/change-password/",
        {"current_password": "VentaClave2026!", "new_password": "NuevaClaveSegura2026!"},
        format="json",
    )
    assert ok_pwd.status_code == 200
    assert api_client.post("/api/v1/auth/refresh/", {"refresh_token": refresh}, format="json").status_code == 401

    # Login con nueva contraseña + logout-all
    relogin = api_client.post(
        "/api/v1/auth/login/",
        {"nombre_usuario": "vendedorcali", "password": "NuevaClaveSegura2026!"},
        format="json",
    )
    assert relogin.status_code == 200
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {relogin.json()['access_token']}")
    lall = api_client.post("/api/v1/auth/logout-all/", {}, format="json")
    assert lall.status_code == 200
    assert lall.json()["revoked_count"] >= 1


@pytest.mark.django_db
def test_password_reset_request_y_confirm(api_client, setup_seller_user):
    from svc_identidad.infrastructure.email.sender import ConsoleEmailSender

    ConsoleEmailSender.last_sent = None
    # Correo inexistente: anti-enumeración retorna 200 sin enviar correo
    r_missing = api_client.post(
        "/api/v1/auth/password-reset/request/",
        {"correo": "noexiste@saas.com"},
        format="json",
    )
    assert r_missing.status_code == 200
    assert ConsoleEmailSender.last_sent is None

    # Correo existente: genera token y envía correo simulado
    r_ok = api_client.post(
        "/api/v1/auth/password-reset/request/",
        {"correo": "vendedor@saas.com"},
        format="json",
    )
    assert r_ok.status_code == 200
    assert ConsoleEmailSender.last_sent is not None
    reset_token = ConsoleEmailSender.last_sent["token"]

    r_confirm = api_client.post(
        "/api/v1/auth/password-reset/confirm/",
        {"token": reset_token, "new_password": "ResetClave2026!"},
        format="json",
    )
    assert r_confirm.status_code == 200

    # Reutilizar token -> 400
    r_reuse = api_client.post(
        "/api/v1/auth/password-reset/confirm/",
        {"token": reset_token, "new_password": "OtraClave2026!"},
        format="json",
    )
    assert r_reuse.status_code == 400

    # Nuevo login funciona con la clave restablecida
    r_login = api_client.post(
        "/api/v1/auth/login/",
        {"nombre_usuario": "vendedorcali", "password": "ResetClave2026!"},
        format="json",
    )
    assert r_login.status_code == 200


@pytest.mark.django_db
def test_admin_crud_empleados_usuarios_filtros_paginacion_y_proteccion_ultimo_admin(
    api_client, setup_admin_user, setup_seller_user
):
    from svc_identidad.infrastructure.email.sender import ConsoleEmailSender

    # Seller inicia sesión para probar revocación al suspender empleado
    seller_login = api_client.post(
        "/api/v1/auth/login/",
        {"nombre_usuario": "vendedorcali", "password": "VentaClave2026!"},
        format="json",
    )
    seller_refresh = seller_login.json()["refresh_token"]

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {setup_admin_user['token']}")

    # Filtros y paginación opcional
    r_list = api_client.get("/api/v1/usuarios/?rol=VENDEDOR&page=1&page_size=1")
    assert r_list.status_code == 200
    assert r_list.json()["count"] == 1
    assert len(r_list.json()["results"]) == 1

    # Último administrador activo protegido contra bloqueo o degradación
    admin_id = setup_admin_user["usuario"].id_usuario
    r_block_last = api_client.patch(
        f"/api/v1/usuarios/{admin_id}/",
        {"estado": "BLOQUEADO"},
        format="json",
    )
    assert r_block_last.status_code == 400

    # Suspender empleado revoca sesiones del usuario vinculado
    seller_emp_id = setup_seller_user["empleado"].id_empleado
    r_emp_patch = api_client.patch(
        f"/api/v1/empleados/{seller_emp_id}/",
        {"estado": "SUSPENDIDO", "cargo": "Vendedor Senior"},
        format="json",
    )
    assert r_emp_patch.status_code == 200
    assert r_emp_patch.json()["estado"] == "SUSPENDIDO"

    # Refresh del seller ahora falla con 401 porque su sesión fue revocada al suspender el empleado
    assert (
        api_client.post("/api/v1/auth/refresh/", {"refresh_token": seller_refresh}, format="json").status_code
        == 401
    )

    # Verify del seller con su access token ahora devuelve 401
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {setup_seller_user['token']}")
    assert api_client.get("/api/v1/auth/verify/").status_code == 401

    # Admin cambia rol de usuario y fuerza reset
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {setup_admin_user['token']}")
    seller_usr_id = setup_seller_user["usuario"].id_usuario
    r_usr_patch = api_client.patch(
        f"/api/v1/usuarios/{seller_usr_id}/",
        {"rol": "AUDITOR"},
        format="json",
    )
    assert r_usr_patch.status_code == 200
    assert r_usr_patch.json()["rol"] == "AUDITOR"

    ConsoleEmailSender.last_sent = None
    r_force_reset = api_client.post(f"/api/v1/usuarios/{seller_usr_id}/reset-password/", {}, format="json")
    assert r_force_reset.status_code == 200
    assert ConsoleEmailSender.last_sent is not None


@pytest.mark.django_db
def test_rbac_roles_permisos_auditor_y_coordinador_transporte(api_client, setup_admin_user, setup_seller_user):
    from svc_identidad.infrastructure.persistence.models import RolModel

    rol_sys = RolModel.objects.create(
        codigo="VENDEDOR",
        nombre="Vendedor",
        descripcion="Rol sistema",
        es_sistema=True,
    )

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {setup_admin_user['token']}")

    # Listar catálogo jerárquico de esquemas y tablas
    r_esquemas = api_client.get("/api/v1/esquemas/")
    assert r_esquemas.status_code == 200
    assert "ventas" in r_esquemas.json()
    assert "inventarios" in r_esquemas.json()

    # Asignar políticas (esquemas + tablas) a rol VENDEDOR y verificar revocación de sesiones previas
    seller_login = api_client.post(
        "/api/v1/auth/login/",
        {"nombre_usuario": "vendedorcali", "password": "VentaClave2026!"},
        format="json",
    )
    seller_refresh = seller_login.json()["refresh_token"]

    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {setup_admin_user['token']}")
    r_assign = api_client.put(
        f"/api/v1/roles/{rol_sys.id_rol}/politicas/",
        {
            "esquemas": {"ventas": "LECTURA_ESCRITURA", "catalogo": "LECTURA"},
            "tablas": [
                {
                    "esquema": "inventarios",
                    "tabla": "inventarios",
                    "puede_select": True,
                    "puede_insert": False,
                    "puede_update": True,
                    "puede_delete": False,
                }
            ],
        },
        format="json",
    )
    assert r_assign.status_code == 200
    assert r_assign.json()["esquemas"]["ventas"] == "LECTURA_ESCRITURA"
    assert len(r_assign.json()["tablas"]) == 1
    assert api_client.post("/api/v1/auth/refresh/", {"refresh_token": seller_refresh}, format="json").status_code == 401

    # No se puede eliminar rol del sistema
    assert api_client.delete(f"/api/v1/roles/{rol_sys.id_rol}/").status_code == 400

    # Crear y eliminar rol personalizado
    r_custom = api_client.post(
        "/api/v1/roles/",
        {"codigo": "SUPERVISOR_ZONA", "nombre": "Supervisor Zona", "descripcion": "Custom"},
        format="json",
    )
    assert r_custom.status_code == 201
    custom_id = r_custom.json()["id_rol"]
    assert api_client.delete(f"/api/v1/roles/{custom_id}/").status_code == 200

    # Crear empleado y usuario con rol COORDINADOR_TRANSPORTE
    r_emp = api_client.post(
        "/api/v1/empleados/",
        {
            "id_sede": 5,
            "num_documento": "CC-COORD-01",
            "nombre_completo": "Diego Marin",
            "cargo": "Jefe Transporte",
            "correo": "coord@saas.com",
        },
        format="json",
    )
    assert r_emp.status_code == 201
    r_usr = api_client.post(
        "/api/v1/usuarios/",
        {
            "id_empleado": r_emp.json()["id_empleado"],
            "nombre_usuario": "coord_diego",
            "password": "CoordClave2026!",
            "rol": "COORDINADOR_TRANSPORTE",
        },
        format="json",
    )
    assert r_usr.status_code == 201
    assert r_usr.json()["rol"] == "COORDINADOR_TRANSPORTE"

    # AUDITOR puede leer empleados, usuarios y auditoría filtrada, pero NO escribir
    aud_token = generate_jwt({
        "user_id": 18,
        "username": "audit_diana",
        "rol": "AUDITOR",
        "sede_id": 5,
        "tenant_id": "tenant-empresa-a",
    })
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {aud_token}")
    assert api_client.get("/api/v1/empleados/").status_code == 200
    assert api_client.get("/api/v1/usuarios/").status_code == 200
    assert api_client.get("/api/v1/auditoria/?accion=LOGIN").status_code == 200
    assert api_client.post(
        "/api/v1/empleados/",
        {
            "id_sede": 1,
            "num_documento": "CC-NO",
            "nombre_completo": "No",
            "cargo": "No",
            "correo": "no@saas.com",
        },
        format="json",
    ).status_code == 403
