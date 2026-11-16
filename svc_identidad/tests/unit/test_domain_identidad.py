"""
Pruebas Unitarias de Dominio para svc_identidad.
"""
import pytest
from svc_identidad.domain.models.entities import (
    Empleado, Usuario, AuditoriaAcceso, EstadoEmpleado, RolUsuario, EstadoUsuario, AccionAuditoria
)

def test_empleado_creacion_valida():
    emp = Empleado(
        id_empleado=1,
        id_sede=1,
        num_documento="10203040",
        nombre_completo="Carlos Ruiz",
        cargo="Administrador del Sistema",
        correo="carlos.ruiz@saas.com"
    )
    assert emp.esta_activo() is True
    assert emp.num_documento == "10203040"

def test_empleado_documento_invalido():
    with pytest.raises(ValueError, match="El número de documento es obligatorio"):
        Empleado(
            id_empleado=1,
            id_sede=1,
            num_documento="",
            nombre_completo="Carlos",
            cargo="Admin",
            correo="carlos@saas.com"
        )

def test_empleado_correo_invalido():
    with pytest.raises(ValueError, match="El correo electrónico no tiene un formato válido"):
        Empleado(
            id_empleado=1,
            id_sede=1,
            num_documento="12345",
            nombre_completo="Carlos",
            cargo="Admin",
            correo="correo_invalido"
        )

def test_empleado_transiciones_estado():
    emp = Empleado(1, 1, "123", "Carlos", "Admin", "carlos@saas.com")
    emp.suspender()
    assert emp.estado == EstadoEmpleado.SUSPENDIDO
    assert emp.esta_activo() is False

    emp.reactivar()
    assert emp.estado == EstadoEmpleado.ACTIVO

    emp.retirar()
    assert emp.estado == EstadoEmpleado.RETIRADO

def test_usuario_creacion_valida():
    usr = Usuario(
        id_usuario=1,
        id_empleado=1,
        nombre_usuario="cruiz",
        password_hash="pbkdf2_sha256$600000$xyz",
        rol=RolUsuario.ADMINISTRADOR
    )
    assert usr.puede_iniciar_sesion() is True
    assert usr.rol == RolUsuario.ADMINISTRADOR

def test_usuario_username_corto():
    with pytest.raises(ValueError, match="al menos 3 caracteres"):
        Usuario(1, 1, "ab", "hash", RolUsuario.ADMINISTRADOR)

def test_usuario_bloqueo():
    usr = Usuario(1, 1, "cruiz", "hash", RolUsuario.VENDEDOR)
    usr.bloquear()
    assert usr.puede_iniciar_sesion() is False
    assert usr.estado == EstadoUsuario.BLOQUEADO

def test_auditoria_acceso_valida():
    audit = AuditoriaAcceso(
        id_auditoria="550e8400-e29b-41d4-a716-446655440000",
        id_usuario=1,
        accion=AccionAuditoria.LOGIN,
        objeto_consultado="SISTEMA"
    )
    assert audit.accion == AccionAuditoria.LOGIN
    assert audit.id_usuario == 1
