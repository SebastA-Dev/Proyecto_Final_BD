"""
Casos de uso para el microservicio de Identidad y Accesos.
"""
import uuid
from typing import List, Optional
from django.contrib.auth.hashers import make_password, check_password

from shared_kernel.infrastructure.http_client import ServiceHttpClient
from shared_kernel.infrastructure.jwt_utils import generate_jwt
from ...domain.models.entities import (
    Empleado, Usuario, AuditoriaAcceso, EstadoEmpleado, RolUsuario, EstadoUsuario, AccionAuditoria
)
from ...domain.exceptions.exceptions import (
    UsuarioNoEncontradoException, CredencialesInvalidasException,
    UsuarioBloqueadoException, EmpleadoNoEncontradoException,
    EmpleadoInactivoException, ViolacionUnicidadException
)
from ...domain.repositories.interfaces import (
    EmpleadoRepositoryInterface, UsuarioRepositoryInterface, AuditoriaRepositoryInterface
)
from ..dtos.identidad_dtos import (
    RegistrarEmpleadoDTO, EmpleadoResponseDTO,
    CrearUsuarioDTO, UsuarioResponseDTO,
    LoginDTO, TokenResponseDTO
)

class IdentidadApplicationService:
    def __init__(
        self,
        empleado_repo: EmpleadoRepositoryInterface,
        usuario_repo: UsuarioRepositoryInterface,
        auditoria_repo: AuditoriaRepositoryInterface,
        http_client: Optional[ServiceHttpClient] = None,
    ):
        self.empleado_repo = empleado_repo
        self.usuario_repo = usuario_repo
        self.auditoria_repo = auditoria_repo
        self.http_client = http_client or ServiceHttpClient()

    def registrar_empleado(self, dto: RegistrarEmpleadoDTO) -> EmpleadoResponseDTO:
        if self.http_client.is_configured("INFRAESTRUCTURA_SERVICE_URL"):
            status_code, _ = self.http_client.get(
                "INFRAESTRUCTURA_SERVICE_URL", f"/api/v1/sedes/{dto.id_sede}/"
            )
            if status_code != 200:
                raise ValueError(f"Sede {dto.id_sede} no válida en svc_infraestructura (HTTP {status_code}).")

        # Verificar unicidad
        if self.empleado_repo.buscar_por_documento(dto.num_documento):
            raise ViolacionUnicidadException(f"Ya existe un empleado con documento {dto.num_documento}")
        if self.empleado_repo.buscar_por_correo(dto.correo):
            raise ViolacionUnicidadException(f"Ya existe un empleado con correo {dto.correo}")

        empleado = Empleado(
            id_empleado=None,
            id_sede=dto.id_sede,
            num_documento=dto.num_documento,
            nombre_completo=dto.nombre_completo,
            cargo=dto.cargo,
            correo=dto.correo,
            estado=EstadoEmpleado.ACTIVO
        )
        guardado = self.empleado_repo.guardar(empleado)
        return EmpleadoResponseDTO(
            id_empleado=guardado.id_empleado or 0,
            id_sede=guardado.id_sede,
            num_documento=guardado.num_documento,
            nombre_completo=guardado.nombre_completo,
            cargo=guardado.cargo,
            correo=guardado.correo,
            estado=guardado.estado.value
        )

    def crear_usuario(self, dto: CrearUsuarioDTO) -> UsuarioResponseDTO:
        empleado = self.empleado_repo.buscar_por_id(dto.id_empleado)
        if not empleado:
            raise EmpleadoNoEncontradoException(f"No existe empleado con ID {dto.id_empleado}")
        if not empleado.esta_activo():
            raise EmpleadoInactivoException(f"El empleado {dto.id_empleado} no está activo.")

        # Verificar unicidad de username y 1:1 con empleado
        if self.usuario_repo.buscar_por_nombre_usuario(dto.nombre_usuario):
            raise ViolacionUnicidadException(f"El nombre de usuario {dto.nombre_usuario} ya está en uso.")
        if self.usuario_repo.buscar_por_empleado(dto.id_empleado):
            raise ViolacionUnicidadException(f"El empleado {dto.id_empleado} ya tiene un usuario asignado.")

        password_hash = make_password(dto.password_plana)
        usuario = Usuario(
            id_usuario=None,
            id_empleado=dto.id_empleado,
            nombre_usuario=dto.nombre_usuario,
            password_hash=password_hash,
            rol=RolUsuario(dto.rol),
            estado=EstadoUsuario.ACTIVO
        )
        guardado = self.usuario_repo.guardar(usuario)
        return UsuarioResponseDTO(
            id_usuario=guardado.id_usuario or 0,
            id_empleado=guardado.id_empleado,
            nombre_usuario=guardado.nombre_usuario,
            rol=guardado.rol.value,
            estado=guardado.estado.value,
            fecha_creacion=guardado.fecha_creacion.isoformat()
        )

    def autenticar(self, dto: LoginDTO) -> TokenResponseDTO:
        usuario = self.usuario_repo.buscar_por_nombre_usuario(dto.nombre_usuario)
        if not usuario:
            # Registrar intento fallido
            raise CredencialesInvalidasException("Nombre de usuario o contraseña incorrectos.")

        if not usuario.puede_iniciar_sesion():
            self._registrar_auditoria(usuario.id_usuario or 0, AccionAuditoria.ACCESO_DENEGADO, "LOGIN: USUARIO BLOQUEADO")
            raise UsuarioBloqueadoException("La cuenta de usuario se encuentra inactiva o bloqueada.")

        if not check_password(dto.password_plana, usuario.password_hash):
            self._registrar_auditoria(usuario.id_usuario or 0, AccionAuditoria.ACCESO_DENEGADO, "LOGIN: PASSWORD INCORRECTO")
            raise CredencialesInvalidasException("Nombre de usuario o contraseña incorrectos.")

        empleado = self.empleado_repo.buscar_por_id(usuario.id_empleado)
        sede_id = empleado.id_sede if empleado else 1

        # Registrar auditoría exitosa
        self._registrar_auditoria(usuario.id_usuario or 0, AccionAuditoria.LOGIN, "LOGIN EXITOSO")

        # Generar token JWT
        payload = {
            "user_id": usuario.id_usuario,
            "username": usuario.nombre_usuario,
            "rol": usuario.rol.value,
            "sede_id": sede_id,
            "tenant_id": dto.tenant_id,
        }
        token = generate_jwt(payload, expires_in_hours=24)

        return TokenResponseDTO(
            access_token=token,
            token_type="Bearer",
            expires_in_hours=24,
            user_id=usuario.id_usuario or 0,
            username=usuario.nombre_usuario,
            rol=usuario.rol.value,
            sede_id=sede_id,
            tenant_id=dto.tenant_id
        )

    def _registrar_auditoria(self, id_usuario: int, accion: AccionAuditoria, objeto: str):
        auditoria = AuditoriaAcceso(
            id_auditoria=str(uuid.uuid4()),
            id_usuario=id_usuario,
            accion=accion,
            objeto_consultado=objeto
        )
        self.auditoria_repo.registrar(auditoria)
