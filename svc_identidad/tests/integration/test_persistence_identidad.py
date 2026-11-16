"""
Pruebas de Integración con Django ORM y Repositorios para svc_identidad.
"""
import pytest
from django.contrib.auth.hashers import make_password
from svc_identidad.domain.models.entities import Empleado, Usuario, AuditoriaAcceso, RolUsuario, AccionAuditoria
from svc_identidad.infrastructure.persistence.repositories import (
    DjangoEmpleadoRepository, DjangoUsuarioRepository, DjangoAuditoriaRepository
)
from svc_identidad.infrastructure.persistence.models import EmpleadoModel, UsuarioModel, AuditoriaAccesoModel

@pytest.mark.django_db
def test_guardar_y_recuperar_empleado():
    repo = DjangoEmpleadoRepository()
    emp = Empleado(
        id_empleado=None,
        id_sede=1,
        num_documento="CC-987654321",
        nombre_completo="María Gómez",
        cargo="Responsable de Compras",
        correo="maria.gomez@saas.com"
    )
    guardado = repo.guardar(emp)
    assert guardado.id_empleado is not None
    assert guardado.num_documento == "CC-987654321"

    recuperado = repo.buscar_por_id(guardado.id_empleado)
    assert recuperado is not None
    assert recuperado.nombre_completo == "María Gómez"

    por_correo = repo.buscar_por_correo("maria.gomez@saas.com")
    assert por_correo is not None
    assert por_correo.id_empleado == guardado.id_empleado

@pytest.mark.django_db
def test_guardar_y_recuperar_usuario():
    emp_repo = DjangoEmpleadoRepository()
    emp = emp_repo.guardar(Empleado(None, 1, "CC-111", "Juan Perez", "Vendedor", "juan@saas.com"))

    usr_repo = DjangoUsuarioRepository()
    usr = Usuario(
        id_usuario=None,
        id_empleado=emp.id_empleado,
        nombre_usuario="jperez",
        password_hash=make_password("Secreto123*"),
        rol=RolUsuario.VENDEDOR
    )
    guardado = usr_repo.guardar(usr)
    assert guardado.id_usuario is not None
    assert guardado.rol == RolUsuario.VENDEDOR

    por_username = usr_repo.buscar_por_nombre_usuario("jperez")
    assert por_username is not None
    assert por_username.id_empleado == emp.id_empleado

@pytest.mark.django_db
def test_auditoria_registro():
    emp_repo = DjangoEmpleadoRepository()
    emp = emp_repo.guardar(Empleado(None, 1, "CC-222", "Auditor General", "Auditor", "auditor@saas.com"))

    usr_repo = DjangoUsuarioRepository()
    usr = usr_repo.guardar(Usuario(None, emp.id_empleado, "auditor1", make_password("pwd"), RolUsuario.AUDITOR))

    audit_repo = DjangoAuditoriaRepository()
    aud = AuditoriaAcceso(
        id_auditoria="11111111-2222-3333-4444-555555555555",
        id_usuario=usr.id_usuario,
        accion=AccionAuditoria.LOGIN,
        objeto_consultado="API_GATEWAY"
    )
    audit_repo.registrar(aud)

    recientes = audit_repo.listar_recientes(10)
    assert len(recientes) >= 1
    assert recientes[0].objeto_consultado == "API_GATEWAY"
