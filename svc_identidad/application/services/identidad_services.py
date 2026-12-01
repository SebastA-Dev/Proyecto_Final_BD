"""
Casos de uso para el microservicio de Identidad y Accesos.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import os
import secrets
from typing import Optional
import uuid

from django.contrib.auth.hashers import check_password, make_password

from shared_kernel.infrastructure.http_client import ServiceHttpClient
from shared_kernel.infrastructure.jwt_utils import generate_jwt
from shared_kernel.infrastructure.rbac import (
    NIVELES_ACCESO,
    SCHEMAS_CATALOG,
    build_default_policies,
)
from ...domain.exceptions.exceptions import (
    CredencialesInvalidasException,
    EmpleadoInactivoException,
    EmpleadoNoEncontradoException,
    OperacionNoPermitidaException,
    SesionInvalidaException,
    TokenResetInvalidoException,
    UsuarioBloqueadoException,
    UsuarioNoEncontradoException,
    ViolacionUnicidadException,
)
from ...domain.models.entities import (
    AccionAuditoria,
    AuditoriaAcceso,
    Empleado,
    EstadoEmpleado,
    EstadoUsuario,
    PasswordResetToken,
    Rol,
    RolTablaRegla,
    RolUsuario,
    SesionUsuario,
    Usuario,
)
from ...domain.repositories.interfaces import (
    AuditoriaRepositoryInterface,
    EmpleadoRepositoryInterface,
    PasswordResetRepositoryInterface,
    RolRepositoryInterface,
    SesionRepositoryInterface,
    UsuarioRepositoryInterface,
)
from ...infrastructure.email.sender import EmailSenderInterface, get_email_sender
from ...infrastructure.persistence.repositories import (
    DjangoPasswordResetRepository,
    DjangoRolRepository,
    DjangoSesionRepository,
)
from ..dtos.identidad_dtos import (
    ActualizarEmpleadoDTO,
    ActualizarPerfilDTO,
    ActualizarUsuarioDTO,
    CambiarPasswordDTO,
    ConfirmarResetPasswordDTO,
    CrearUsuarioDTO,
    EmpleadoResponseDTO,
    LoginDTO,
    PerfilResponseDTO,
    RegistrarEmpleadoDTO,
    TokenResponseDTO,
    UsuarioResponseDTO,
)


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _access_minutes() -> int:
    return max(1, int(os.environ.get("JWT_ACCESS_MINUTES", "30")))


def _refresh_hours() -> int:
    return max(1, int(os.environ.get("JWT_REFRESH_HOURS", "24")))


def _reset_minutes() -> int:
    return max(5, int(os.environ.get("PASSWORD_RESET_MINUTES", "30")))


class IdentidadApplicationService:
    def __init__(
        self,
        empleado_repo: EmpleadoRepositoryInterface,
        usuario_repo: UsuarioRepositoryInterface,
        auditoria_repo: AuditoriaRepositoryInterface,
        http_client: Optional[ServiceHttpClient] = None,
        sesion_repo: Optional[SesionRepositoryInterface] = None,
        reset_repo: Optional[PasswordResetRepositoryInterface] = None,
        email_sender: Optional[EmailSenderInterface] = None,
        rol_repo: Optional[RolRepositoryInterface] = None,
    ):
        self.empleado_repo = empleado_repo
        self.usuario_repo = usuario_repo
        self.auditoria_repo = auditoria_repo
        self.http_client = http_client or ServiceHttpClient()
        self.sesion_repo = sesion_repo or DjangoSesionRepository()
        self.reset_repo = reset_repo or DjangoPasswordResetRepository()
        self.email_sender = email_sender or get_email_sender()
        self.rol_repo = rol_repo or DjangoRolRepository()

    def _resolver_politicas(self, rol_codigo: str) -> dict:
        if rol_codigo == RolUsuario.ADMINISTRADOR.value:
            return build_default_policies(rol_codigo)
        politicas = self.rol_repo.obtener_politicas_por_rol_codigo(rol_codigo)
        if politicas is not None:
            return politicas
        return build_default_policies(rol_codigo)

    def _to_empleado_dto(self, emp: Empleado) -> EmpleadoResponseDTO:
        return EmpleadoResponseDTO(
            id_empleado=emp.id_empleado or 0,
            id_sede=emp.id_sede,
            num_documento=emp.num_documento,
            nombre_completo=emp.nombre_completo,
            cargo=emp.cargo,
            correo=emp.correo,
            estado=emp.estado.value,
        )

    def _to_usuario_dto(self, usr: Usuario) -> UsuarioResponseDTO:
        return UsuarioResponseDTO(
            id_usuario=usr.id_usuario or 0,
            id_empleado=usr.id_empleado,
            nombre_usuario=usr.nombre_usuario,
            rol=usr.rol.value,
            estado=usr.estado.value,
            fecha_creacion=usr.fecha_creacion.isoformat(),
        )

    def _validar_sede_remota(self, id_sede: int) -> None:
        if self.http_client.is_configured("INFRAESTRUCTURA_SERVICE_URL"):
            status_code, _ = self.http_client.get(
                "INFRAESTRUCTURA_SERVICE_URL", f"/api/v1/sedes/{id_sede}/"
            )
            if status_code != 200:
                raise ValueError(f"Sede {id_sede} no válida en svc_infraestructura (HTTP {status_code}).")

    def _generar_par_tokens(
        self,
        usuario: Usuario,
        sede_id: int,
        tenant_id: str,
        user_agent: str = "",
        ip_origen: str = "",
    ) -> TokenResponseDTO:
        access_mins = _access_minutes()
        refresh_hrs = _refresh_hours()
        politicas = self._resolver_politicas(usuario.rol.value)
        payload = {
            "user_id": usuario.id_usuario,
            "username": usuario.nombre_usuario,
            "rol": usuario.rol.value,
            "sede_id": sede_id,
            "tenant_id": tenant_id,
            "politicas": politicas,
        }
        access_token = generate_jwt(payload, expires_in_minutes=access_mins)

        raw_refresh = secrets.token_urlsafe(48)
        now = datetime.now(timezone.utc)
        sesion = SesionUsuario(
            id_sesion=str(uuid.uuid4()),
            id_usuario=usuario.id_usuario or 0,
            token_hash=_hash_token(raw_refresh),
            tenant_id=tenant_id,
            user_agent=user_agent,
            ip_origen=ip_origen,
            creada_en=now,
            expira_en=now + timedelta(hours=refresh_hrs),
        )
        self.sesion_repo.crear(sesion)

        return TokenResponseDTO(
            access_token=access_token,
            token_type="Bearer",
            expires_in_hours=refresh_hrs,
            user_id=usuario.id_usuario or 0,
            username=usuario.nombre_usuario,
            rol=usuario.rol.value,
            sede_id=sede_id,
            tenant_id=tenant_id,
            refresh_token=raw_refresh,
            expires_in_seconds=access_mins * 60,
            politicas=politicas,
        )

    def registrar_empleado(self, dto: RegistrarEmpleadoDTO) -> EmpleadoResponseDTO:
        self._validar_sede_remota(dto.id_sede)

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
            estado=EstadoEmpleado.ACTIVO,
        )
        guardado = self.empleado_repo.guardar(empleado)
        return self._to_empleado_dto(guardado)

    def actualizar_empleado(
        self, id_empleado: int, dto: ActualizarEmpleadoDTO, actor_id: int
    ) -> EmpleadoResponseDTO:
        empleado = self.empleado_repo.buscar_por_id(id_empleado)
        if not empleado:
            raise EmpleadoNoEncontradoException(f"No existe empleado con ID {id_empleado}")

        if dto.id_sede is not None and dto.id_sede != empleado.id_sede:
            if dto.id_sede <= 0:
                raise ValueError("El id_sede debe ser un identificador positivo.")
            self._validar_sede_remota(dto.id_sede)
            empleado.id_sede = dto.id_sede

        if dto.nombre_completo is not None:
            if not dto.nombre_completo.strip():
                raise ValueError("El nombre completo es obligatorio.")
            empleado.nombre_completo = dto.nombre_completo.strip()

        if dto.cargo is not None:
            if not dto.cargo.strip():
                raise ValueError("El cargo es obligatorio.")
            empleado.cargo = dto.cargo.strip()

        if dto.correo is not None and dto.correo != empleado.correo:
            if "@" not in dto.correo:
                raise ValueError("El correo electrónico no tiene un formato válido.")
            existente = self.empleado_repo.buscar_por_correo(dto.correo)
            if existente and existente.id_empleado != id_empleado:
                raise ViolacionUnicidadException(f"Ya existe un empleado con correo {dto.correo}")
            empleado.correo = dto.correo

        if dto.estado is not None:
            nuevo_estado = EstadoEmpleado(dto.estado)
            empleado.estado = nuevo_estado
            if nuevo_estado != EstadoEmpleado.ACTIVO:
                usuario_vinc = self.usuario_repo.buscar_por_empleado(id_empleado)
                if usuario_vinc and usuario_vinc.id_usuario:
                    self.sesion_repo.revocar_todas_por_usuario(
                        usuario_vinc.id_usuario, datetime.now(timezone.utc)
                    )

        guardado = self.empleado_repo.guardar(empleado)
        self._registrar_auditoria(actor_id, AccionAuditoria.UPDATE, f"EMPLEADO:{id_empleado}")
        return self._to_empleado_dto(guardado)

    def crear_usuario(self, dto: CrearUsuarioDTO) -> UsuarioResponseDTO:
        empleado = self.empleado_repo.buscar_por_id(dto.id_empleado)
        if not empleado:
            raise EmpleadoNoEncontradoException(f"No existe empleado con ID {dto.id_empleado}")
        if not empleado.esta_activo():
            raise EmpleadoInactivoException(f"El empleado {dto.id_empleado} no está activo.")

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
            estado=EstadoUsuario.ACTIVO,
        )
        guardado = self.usuario_repo.guardar(usuario)
        return self._to_usuario_dto(guardado)

    def actualizar_usuario(
        self, id_usuario: int, dto: ActualizarUsuarioDTO, actor_id: int
    ) -> UsuarioResponseDTO:
        usuario = self.usuario_repo.buscar_por_id(id_usuario)
        if not usuario:
            raise UsuarioNoEncontradoException(f"No existe usuario con ID {id_usuario}")

        era_admin_activo = (
            usuario.rol == RolUsuario.ADMINISTRADOR and usuario.estado == EstadoUsuario.ACTIVO
        )
        nuevo_rol = RolUsuario(dto.rol) if dto.rol is not None else usuario.rol
        nuevo_estado = EstadoUsuario(dto.estado) if dto.estado is not None else usuario.estado
        seguira_admin_activo = (
            nuevo_rol == RolUsuario.ADMINISTRADOR and nuevo_estado == EstadoUsuario.ACTIVO
        )

        if era_admin_activo and not seguira_admin_activo:
            if self.usuario_repo.contar_admins_activos() <= 1:
                raise OperacionNoPermitidaException(
                    "No se puede bloquear, inactivar ni degradar al último administrador activo."
                )

        revocar_sesiones = False
        if dto.rol is not None and nuevo_rol != usuario.rol:
            usuario.rol = nuevo_rol
            revocar_sesiones = True

        if dto.estado is not None and nuevo_estado != usuario.estado:
            usuario.estado = nuevo_estado
            if nuevo_estado != EstadoUsuario.ACTIVO:
                revocar_sesiones = True

        if dto.password_plana is not None:
            if len(dto.password_plana) < 8:
                raise ValueError("La contraseña debe tener al menos 8 caracteres.")
            usuario.password_hash = make_password(dto.password_plana)
            revocar_sesiones = True

        guardado = self.usuario_repo.guardar(usuario)
        if revocar_sesiones:
            self.sesion_repo.revocar_todas_por_usuario(id_usuario, datetime.now(timezone.utc))
        self._registrar_auditoria(actor_id, AccionAuditoria.UPDATE, f"USUARIO:{id_usuario}")
        return self._to_usuario_dto(guardado)

    def autenticar(
        self, dto: LoginDTO, user_agent: str = "", ip_origen: str = ""
    ) -> TokenResponseDTO:
        usuario = self.usuario_repo.buscar_por_nombre_usuario(dto.nombre_usuario)
        if not usuario:
            raise CredencialesInvalidasException("Nombre de usuario o contraseña incorrectos.")

        if not usuario.puede_iniciar_sesion():
            self._registrar_auditoria(
                usuario.id_usuario or 0, AccionAuditoria.ACCESO_DENEGADO, "LOGIN: USUARIO BLOQUEADO"
            )
            raise UsuarioBloqueadoException("La cuenta de usuario se encuentra inactiva o bloqueada.")

        if not check_password(dto.password_plana, usuario.password_hash):
            self._registrar_auditoria(
                usuario.id_usuario or 0, AccionAuditoria.ACCESO_DENEGADO, "LOGIN: PASSWORD INCORRECTO"
            )
            raise CredencialesInvalidasException("Nombre de usuario o contraseña incorrectos.")

        empleado = self.empleado_repo.buscar_por_id(usuario.id_empleado)
        if empleado is not None and not empleado.esta_activo():
            self._registrar_auditoria(
                usuario.id_usuario or 0,
                AccionAuditoria.ACCESO_DENEGADO,
                f"LOGIN: EMPLEADO {empleado.estado.value}",
            )
            raise UsuarioBloqueadoException("El empleado asociado a esta cuenta se encuentra suspendido o retirado.")

        sede_id = empleado.id_sede if empleado else 1
        self._registrar_auditoria(usuario.id_usuario or 0, AccionAuditoria.LOGIN, "LOGIN EXITOSO")

        return self._generar_par_tokens(
            usuario=usuario,
            sede_id=sede_id,
            tenant_id=dto.tenant_id,
            user_agent=user_agent,
            ip_origen=ip_origen,
        )

    def refrescar_sesion(
        self, refresh_token: str, user_agent: str = "", ip_origen: str = ""
    ) -> TokenResponseDTO:
        if not refresh_token or not refresh_token.strip():
            raise SesionInvalidaException("Refresh token requerido.")

        sesion = self.sesion_repo.buscar_por_token_hash(_hash_token(refresh_token.strip()))
        if not sesion or not sesion.esta_vigente():
            raise SesionInvalidaException("Sesión inválida, revocada o expirada.")

        usuario = self.usuario_repo.buscar_por_id(sesion.id_usuario)
        if not usuario or not usuario.puede_iniciar_sesion():
            self.sesion_repo.revocar(sesion.id_sesion, datetime.now(timezone.utc))
            raise UsuarioBloqueadoException("La cuenta de usuario se encuentra inactiva o bloqueada.")

        empleado = self.empleado_repo.buscar_por_id(usuario.id_empleado)
        if empleado is not None and not empleado.esta_activo():
            self.sesion_repo.revocar(sesion.id_sesion, datetime.now(timezone.utc))
            raise UsuarioBloqueadoException("El empleado asociado a esta cuenta se encuentra suspendido o retirado.")

        self.sesion_repo.revocar(sesion.id_sesion, datetime.now(timezone.utc))
        sede_id = empleado.id_sede if empleado else 1
        return self._generar_par_tokens(
            usuario=usuario,
            sede_id=sede_id,
            tenant_id=sesion.tenant_id,
            user_agent=user_agent,
            ip_origen=ip_origen,
        )

    def cerrar_sesion(self, refresh_token: str) -> bool:
        if not refresh_token or not refresh_token.strip():
            return False
        sesion = self.sesion_repo.buscar_por_token_hash(_hash_token(refresh_token.strip()))
        if not sesion:
            return False
        self.sesion_repo.revocar(sesion.id_sesion, datetime.now(timezone.utc))
        return True

    def cerrar_todas_las_sesiones(self, id_usuario: int) -> int:
        revoked = self.sesion_repo.revocar_todas_por_usuario(id_usuario, datetime.now(timezone.utc))
        self._registrar_auditoria(id_usuario, AccionAuditoria.UPDATE, "LOGOUT_ALL")
        return revoked

    def verificar_usuario_activo(self, id_usuario: int) -> bool:
        usuario = self.usuario_repo.buscar_por_id(id_usuario)
        if not usuario or not usuario.puede_iniciar_sesion():
            return False
        empleado = self.empleado_repo.buscar_por_id(usuario.id_empleado)
        if empleado is not None and not empleado.esta_activo():
            return False
        return True

    def obtener_perfil(self, id_usuario: int, tenant_id: str) -> PerfilResponseDTO:
        usuario = self.usuario_repo.buscar_por_id(id_usuario)
        if not usuario:
            raise UsuarioNoEncontradoException(f"Usuario {id_usuario} no encontrado.")
        empleado = self.empleado_repo.buscar_por_id(usuario.id_empleado)
        if not empleado:
            raise EmpleadoNoEncontradoException(f"Empleado {usuario.id_empleado} no encontrado.")

        return PerfilResponseDTO(
            user_id=usuario.id_usuario or 0,
            username=usuario.nombre_usuario,
            rol=usuario.rol.value,
            estado_usuario=usuario.estado.value,
            tenant_id=tenant_id,
            id_empleado=empleado.id_empleado or 0,
            id_sede=empleado.id_sede,
            num_documento=empleado.num_documento,
            nombre_completo=empleado.nombre_completo,
            cargo=empleado.cargo,
            correo=empleado.correo,
            estado_empleado=empleado.estado.value,
            fecha_creacion=usuario.fecha_creacion.isoformat(),
            politicas=self._resolver_politicas(usuario.rol.value),
        )

    def actualizar_perfil(
        self, id_usuario: int, dto: ActualizarPerfilDTO, tenant_id: str
    ) -> PerfilResponseDTO:
        usuario = self.usuario_repo.buscar_por_id(id_usuario)
        if not usuario:
            raise UsuarioNoEncontradoException(f"Usuario {id_usuario} no encontrado.")
        empleado = self.empleado_repo.buscar_por_id(usuario.id_empleado)
        if not empleado:
            raise EmpleadoNoEncontradoException(f"Empleado {usuario.id_empleado} no encontrado.")

        if dto.nombre_completo is not None:
            if not dto.nombre_completo.strip():
                raise ValueError("El nombre completo es obligatorio.")
            empleado.nombre_completo = dto.nombre_completo.strip()

        if dto.correo is not None and dto.correo != empleado.correo:
            if "@" not in dto.correo:
                raise ValueError("El correo electrónico no tiene un formato válido.")
            existente = self.empleado_repo.buscar_por_correo(dto.correo)
            if existente and existente.id_empleado != empleado.id_empleado:
                raise ViolacionUnicidadException(f"Ya existe un empleado con correo {dto.correo}")
            empleado.correo = dto.correo

        self.empleado_repo.guardar(empleado)
        self._registrar_auditoria(id_usuario, AccionAuditoria.UPDATE, "PERFIL_PROPIO")
        return self.obtener_perfil(id_usuario, tenant_id)

    def cambiar_password(self, id_usuario: int, dto: CambiarPasswordDTO) -> None:
        usuario = self.usuario_repo.buscar_por_id(id_usuario)
        if not usuario:
            raise UsuarioNoEncontradoException(f"Usuario {id_usuario} no encontrado.")
        if not check_password(dto.current_password, usuario.password_hash):
            raise CredencialesInvalidasException("La contraseña actual es incorrecta.")
        if len(dto.new_password) < 8:
            raise ValueError("La nueva contraseña debe tener al menos 8 caracteres.")

        usuario.password_hash = make_password(dto.new_password)
        self.usuario_repo.guardar(usuario)
        self.sesion_repo.revocar_todas_por_usuario(id_usuario, datetime.now(timezone.utc))
        self._registrar_auditoria(id_usuario, AccionAuditoria.UPDATE, "PASSWORD_CHANGE")

    def _emitir_token_reset(self, empleado: Empleado, usuario: Usuario) -> str:
        now = datetime.now(timezone.utc)
        self.reset_repo.invalidar_activos_por_usuario(usuario.id_usuario or 0, now)

        raw_token = secrets.token_urlsafe(32)
        reset_token = PasswordResetToken(
            id_token=str(uuid.uuid4()),
            id_usuario=usuario.id_usuario or 0,
            token_hash=_hash_token(raw_token),
            creado_en=now,
            expira_en=now + timedelta(minutes=_reset_minutes()),
        )
        self.reset_repo.crear(reset_token)

        base_ui_url = os.environ.get("FRONTEND_BASE_URL", "http://localhost:8080").rstrip("/")
        reset_url = f"{base_ui_url}/reset-password?token={raw_token}"
        self.email_sender.send_password_reset(
            to_email=empleado.correo,
            username=usuario.nombre_usuario,
            token=raw_token,
            reset_url=reset_url,
        )
        return raw_token

    def solicitar_reset_password(self, correo: str) -> None:
        empleado = self.empleado_repo.buscar_por_correo(correo.strip())
        if not empleado or not empleado.esta_activo():
            return
        usuario = self.usuario_repo.buscar_por_empleado(empleado.id_empleado or 0)
        if not usuario or not usuario.puede_iniciar_sesion():
            return

        self._emitir_token_reset(empleado, usuario)
        self._registrar_auditoria(
            usuario.id_usuario or 0, AccionAuditoria.UPDATE, "PASSWORD_RESET_REQUEST"
        )

    def confirmar_reset_password(self, dto: ConfirmarResetPasswordDTO) -> None:
        if len(dto.new_password) < 8:
            raise ValueError("La nueva contraseña debe tener al menos 8 caracteres.")
        if not dto.token or not dto.token.strip():
            raise TokenResetInvalidoException("Token de restablecimiento inválido o expirado.")

        token_ent = self.reset_repo.buscar_por_token_hash(_hash_token(dto.token.strip()))
        if not token_ent or not token_ent.esta_vigente():
            raise TokenResetInvalidoException("Token de restablecimiento inválido o expirado.")

        usuario = self.usuario_repo.buscar_por_id(token_ent.id_usuario)
        if not usuario or not usuario.puede_iniciar_sesion():
            raise UsuarioBloqueadoException("La cuenta de usuario no está activa.")

        now = datetime.now(timezone.utc)
        usuario.password_hash = make_password(dto.new_password)
        self.usuario_repo.guardar(usuario)
        self.reset_repo.marcar_usado(token_ent.id_token, now)
        self.sesion_repo.revocar_todas_por_usuario(usuario.id_usuario or 0, now)
        self._registrar_auditoria(
            usuario.id_usuario or 0, AccionAuditoria.UPDATE, "PASSWORD_RESET_CONFIRM"
        )

    def forzar_reset_usuario(self, id_usuario: int, actor_id: int) -> None:
        usuario = self.usuario_repo.buscar_por_id(id_usuario)
        if not usuario:
            raise UsuarioNoEncontradoException(f"No existe usuario con ID {id_usuario}")
        empleado = self.empleado_repo.buscar_por_id(usuario.id_empleado)
        if not empleado:
            raise EmpleadoNoEncontradoException(f"No existe empleado con ID {usuario.id_empleado}")

        self._emitir_token_reset(empleado, usuario)
        self.sesion_repo.revocar_todas_por_usuario(id_usuario, datetime.now(timezone.utc))
        self._registrar_auditoria(actor_id, AccionAuditoria.UPDATE, f"ADMIN_RESET_PASSWORD:{id_usuario}")

    def _registrar_auditoria(self, id_usuario: int, accion: AccionAuditoria, objeto: str):
        auditoria = AuditoriaAcceso(
            id_auditoria=str(uuid.uuid4()),
            id_usuario=id_usuario,
            accion=accion,
            objeto_consultado=objeto,
        )
        self.auditoria_repo.registrar(auditoria)

    # --- RBAC: Roles y Permisos ---

    def listar_roles(self) -> list[Rol]:
        return self.rol_repo.listar_roles()

    def obtener_rol(self, id_rol: int) -> Rol:
        rol = self.rol_repo.buscar_rol_por_id(id_rol)
        if not rol:
            raise ValueError(f"Rol {id_rol} no encontrado.")
        return rol

    def crear_rol(self, codigo: str, nombre: str, descripcion: str, actor_id: int) -> Rol:
        norm_code = codigo.strip().upper()
        if self.rol_repo.buscar_rol_por_codigo(norm_code):
            raise ViolacionUnicidadException(f"Ya existe un rol con código {norm_code}")
        rol = Rol(
            id_rol=None,
            codigo=norm_code,
            nombre=nombre.strip(),
            descripcion=descripcion.strip(),
            es_sistema=False,
            estado="ACTIVO",
        )
        guardado = self.rol_repo.guardar_rol(rol)
        self._registrar_auditoria(actor_id, AccionAuditoria.INSERT, f"ROL:{guardado.codigo}")
        return guardado

    def actualizar_rol(
        self, id_rol: int, nombre: Optional[str], descripcion: Optional[str], estado: Optional[str], actor_id: int
    ) -> Rol:
        rol = self.obtener_rol(id_rol)
        if nombre is not None:
            if not nombre.strip():
                raise ValueError("El nombre del rol es obligatorio.")
            rol.nombre = nombre.strip()
        if descripcion is not None:
            rol.descripcion = descripcion.strip()
        if estado is not None:
            if rol.es_sistema and estado != "ACTIVO":
                raise OperacionNoPermitidaException("No se puede inactivar un rol del sistema.")
            rol.estado = estado
        guardado = self.rol_repo.guardar_rol(rol)
        self._registrar_auditoria(actor_id, AccionAuditoria.UPDATE, f"ROL:{guardado.codigo}")
        return guardado

    def eliminar_rol(self, id_rol: int, actor_id: int) -> None:
        rol = self.obtener_rol(id_rol)
        if rol.es_sistema:
            raise OperacionNoPermitidaException("No se puede eliminar un rol del sistema.")
        if self.rol_repo.contar_usuarios_por_rol_codigo(rol.codigo) > 0:
            raise OperacionNoPermitidaException("No se puede eliminar un rol con usuarios asignados.")
        self.rol_repo.eliminar_rol(id_rol)
        self._registrar_auditoria(actor_id, AccionAuditoria.DELETE, f"ROL:{rol.codigo}")

    def asignar_politicas_rol(
        self,
        id_rol: int,
        esquemas: dict[str, str],
        tablas: list[dict],
        actor_id: int,
    ) -> Rol:
        rol = self.obtener_rol(id_rol)
        if rol.codigo == RolUsuario.ADMINISTRADOR.value:
            raise OperacionNoPermitidaException("Las políticas del rol ADMINISTRADOR no pueden restringirse.")

        esquemas_limpios: dict[str, str] = {}
        for esq, nivel in esquemas.items():
            if esq not in SCHEMAS_CATALOG:
                raise ValueError(f"Esquema desconocido: {esq}")
            if nivel not in NIVELES_ACCESO:
                raise ValueError(f"Nivel de acceso inválido '{nivel}' para esquema {esq}")
            esquemas_limpios[esq] = nivel

        reglas_tabla: list[RolTablaRegla] = []
        for t in tablas:
            esq = t.get("esquema", "")
            tbl = t.get("tabla", "")
            if esq not in SCHEMAS_CATALOG or tbl not in SCHEMAS_CATALOG[esq]:
                raise ValueError(f"Tabla desconocida: {esq}.{tbl}")
            reglas_tabla.append(
                RolTablaRegla(
                    esquema=esq,
                    tabla=tbl,
                    puede_select=bool(t.get("puede_select", False)),
                    puede_insert=bool(t.get("puede_insert", False)),
                    puede_update=bool(t.get("puede_update", False)),
                    puede_delete=bool(t.get("puede_delete", False)),
                )
            )

        actualizado = self.rol_repo.asignar_politicas(id_rol, esquemas_limpios, reglas_tabla)
        now = datetime.now(timezone.utc)
        for u in self.usuario_repo.listar(rol=rol.codigo):
            if u.id_usuario:
                self.sesion_repo.revocar_todas_por_usuario(u.id_usuario, now)
        self._registrar_auditoria(actor_id, AccionAuditoria.UPDATE, f"ROL_POLITICAS:{rol.codigo}")
        return actualizado

    def listar_esquemas_catalogo(self) -> dict[str, list[str]]:
        return {k: list(v) for k, v in SCHEMAS_CATALOG.items()}
