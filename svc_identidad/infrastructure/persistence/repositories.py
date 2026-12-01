"""
Implementación concreta de repositorios usando Django ORM.
"""
from datetime import datetime
from typing import List, Optional
import uuid

from django.db import connection
from django.db.models import Q

from ...domain.models.entities import (
    Empleado, Usuario, AuditoriaAcceso, SesionUsuario, PasswordResetToken, Rol, RolTablaRegla,
    EstadoEmpleado, RolUsuario, EstadoUsuario, AccionAuditoria
)
from ...domain.repositories.interfaces import (
    EmpleadoRepositoryInterface, UsuarioRepositoryInterface, AuditoriaRepositoryInterface,
    SesionRepositoryInterface, PasswordResetRepositoryInterface, RolRepositoryInterface
)
from .models import (
    EmpleadoModel, UsuarioModel, AuditoriaAccesoModel,
    SesionUsuarioModel, PasswordResetTokenModel, RolModel, RolEsquemaModel, RolTablaModel
)

class DjangoEmpleadoRepository(EmpleadoRepositoryInterface):
    def _to_entity(self, model: EmpleadoModel) -> Empleado:
        return Empleado(
            id_empleado=model.id_empleado,
            id_sede=model.id_sede,
            num_documento=model.num_documento,
            nombre_completo=model.nombre_completo,
            cargo=model.cargo,
            correo=model.correo,
            estado=EstadoEmpleado(model.estado)
        )

    def guardar(self, empleado: Empleado) -> Empleado:
        if empleado.id_empleado:
            model = EmpleadoModel.objects.get(id_empleado=empleado.id_empleado)
            model.id_sede = empleado.id_sede
            model.num_documento = empleado.num_documento
            model.nombre_completo = empleado.nombre_completo
            model.cargo = empleado.cargo
            model.correo = empleado.correo
            model.estado = empleado.estado.value
            model.save()
        else:
            model = EmpleadoModel.objects.create(
                id_sede=empleado.id_sede,
                num_documento=empleado.num_documento,
                nombre_completo=empleado.nombre_completo,
                cargo=empleado.cargo,
                correo=empleado.correo,
                estado=empleado.estado.value
            )
        return self._to_entity(model)

    def buscar_por_id(self, id_empleado: int) -> Optional[Empleado]:
        try:
            model = EmpleadoModel.objects.get(id_empleado=id_empleado)
            return self._to_entity(model)
        except EmpleadoModel.DoesNotExist:
            return None

    def buscar_por_documento(self, num_documento: str) -> Optional[Empleado]:
        try:
            model = EmpleadoModel.objects.get(num_documento=num_documento)
            return self._to_entity(model)
        except EmpleadoModel.DoesNotExist:
            return None

    def buscar_por_correo(self, correo: str) -> Optional[Empleado]:
        try:
            model = EmpleadoModel.objects.get(correo=correo)
            return self._to_entity(model)
        except EmpleadoModel.DoesNotExist:
            return None

    def listar(
        self,
        id_sede: Optional[int] = None,
        estado: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[Empleado]:
        qs = EmpleadoModel.objects.all().order_by("id_empleado")
        if id_sede is not None:
            qs = qs.filter(id_sede=id_sede)
        if estado:
            qs = qs.filter(estado=estado)
        if search:
            qs = qs.filter(
                Q(nombre_completo__icontains=search)
                | Q(num_documento__icontains=search)
                | Q(correo__icontains=search)
                | Q(cargo__icontains=search)
            )
        return [self._to_entity(m) for m in qs]


class DjangoUsuarioRepository(UsuarioRepositoryInterface):
    def _to_entity(self, model: UsuarioModel) -> Usuario:
        return Usuario(
            id_usuario=model.id_usuario,
            id_empleado=model.id_empleado_id,
            nombre_usuario=model.nombre_usuario,
            password_hash=model.password_hash,
            rol=RolUsuario(model.rol),
            estado=EstadoUsuario(model.estado),
            fecha_creacion=model.fecha_creacion
        )

    def guardar(self, usuario: Usuario) -> Usuario:
        rol_obj = RolModel.objects.filter(codigo=usuario.rol.value).first()
        if usuario.id_usuario:
            model = UsuarioModel.objects.get(id_usuario=usuario.id_usuario)
            model.nombre_usuario = usuario.nombre_usuario
            model.password_hash = usuario.password_hash
            model.rol = usuario.rol.value
            model.id_rol = rol_obj
            model.estado = usuario.estado.value
            model.save()
        else:
            model = UsuarioModel.objects.create(
                id_empleado_id=usuario.id_empleado,
                nombre_usuario=usuario.nombre_usuario,
                password_hash=usuario.password_hash,
                rol=usuario.rol.value,
                id_rol=rol_obj,
                estado=usuario.estado.value
            )
        return self._to_entity(model)

    def buscar_por_id(self, id_usuario: int) -> Optional[Usuario]:
        try:
            model = UsuarioModel.objects.get(id_usuario=id_usuario)
            return self._to_entity(model)
        except UsuarioModel.DoesNotExist:
            return None

    def buscar_por_nombre_usuario(self, nombre_usuario: str) -> Optional[Usuario]:
        try:
            model = UsuarioModel.objects.get(nombre_usuario=nombre_usuario)
            return self._to_entity(model)
        except UsuarioModel.DoesNotExist:
            return None

    def buscar_por_empleado(self, id_empleado: int) -> Optional[Usuario]:
        try:
            model = UsuarioModel.objects.get(id_empleado_id=id_empleado)
            return self._to_entity(model)
        except UsuarioModel.DoesNotExist:
            return None

    def listar(
        self,
        rol: Optional[str] = None,
        estado: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[Usuario]:
        qs = UsuarioModel.objects.select_related("id_empleado").all().order_by("id_usuario")
        if rol:
            qs = qs.filter(rol=rol)
        if estado:
            qs = qs.filter(estado=estado)
        if search:
            qs = qs.filter(
                Q(nombre_usuario__icontains=search)
                | Q(id_empleado__nombre_completo__icontains=search)
                | Q(id_empleado__correo__icontains=search)
            )
        return [self._to_entity(m) for m in qs]

    def contar_admins_activos(self) -> int:
        return UsuarioModel.objects.filter(
            rol="ADMINISTRADOR",
            estado="ACTIVO",
        ).count()


class DjangoAuditoriaRepository(AuditoriaRepositoryInterface):
    def _to_entity(self, model: AuditoriaAccesoModel) -> AuditoriaAcceso:
        return AuditoriaAcceso(
            id_auditoria=str(model.id_auditoria),
            id_usuario=model.id_usuario_id,
            accion=AccionAuditoria(model.accion),
            objeto_consultado=model.objeto_consultado,
            fecha_hora=model.fecha_hora
        )

    def registrar(self, auditoria: AuditoriaAcceso) -> AuditoriaAcceso:
        import uuid
        model = AuditoriaAccesoModel.objects.create(
            id_auditoria=uuid.UUID(auditoria.id_auditoria),
            id_usuario_id=auditoria.id_usuario,
            accion=auditoria.accion.value,
            objeto_consultado=auditoria.objeto_consultado
        )
        return self._to_entity(model)

    def listar_recientes(
        self,
        limite: int = 100,
        id_usuario: Optional[int] = None,
        accion: Optional[str] = None,
        objeto: Optional[str] = None,
        fecha_desde: Optional[datetime] = None,
        fecha_hasta: Optional[datetime] = None,
    ) -> List[AuditoriaAcceso]:
        qs = AuditoriaAccesoModel.objects.all()
        if id_usuario is not None:
            qs = qs.filter(id_usuario_id=id_usuario)
        if accion:
            qs = qs.filter(accion=accion)
        if objeto:
            qs = qs.filter(objeto_consultado__icontains=objeto)
        if fecha_desde is not None:
            qs = qs.filter(fecha_hora__gte=fecha_desde)
        if fecha_hasta is not None:
            qs = qs.filter(fecha_hora__lte=fecha_hasta)
        return [self._to_entity(m) for m in qs[:limite]]

    def listar_por_usuario(self, id_usuario: int) -> List[AuditoriaAcceso]:
        return [self._to_entity(m) for m in AuditoriaAccesoModel.objects.filter(id_usuario_id=id_usuario)]


class DjangoSesionRepository(SesionRepositoryInterface):
    def _to_entity(self, model: SesionUsuarioModel) -> SesionUsuario:
        return SesionUsuario(
            id_sesion=str(model.id_sesion),
            id_usuario=model.id_usuario_id,
            token_hash=model.token_hash,
            tenant_id=model.tenant_id,
            user_agent=model.user_agent,
            ip_origen=model.ip_origen,
            creada_en=model.creada_en,
            expira_en=model.expira_en,
            revocado_en=model.revocado_en,
        )

    def crear(self, sesion: SesionUsuario) -> SesionUsuario:
        model = SesionUsuarioModel.objects.create(
            id_sesion=uuid.UUID(sesion.id_sesion),
            id_usuario_id=sesion.id_usuario,
            token_hash=sesion.token_hash,
            tenant_id=sesion.tenant_id,
            user_agent=sesion.user_agent[:255],
            ip_origen=sesion.ip_origen[:64],
            expira_en=sesion.expira_en,
            revocado_en=sesion.revocado_en,
        )
        return self._to_entity(model)

    def buscar_por_token_hash(self, token_hash: str) -> Optional[SesionUsuario]:
        try:
            model = SesionUsuarioModel.objects.get(token_hash=token_hash)
            return self._to_entity(model)
        except SesionUsuarioModel.DoesNotExist:
            return None

    def revocar(self, id_sesion: str, when: datetime) -> None:
        SesionUsuarioModel.objects.filter(
            id_sesion=uuid.UUID(id_sesion),
            revocado_en__isnull=True,
        ).update(revocado_en=when)

    def revocar_todas_por_usuario(self, id_usuario: int, when: datetime) -> int:
        return SesionUsuarioModel.objects.filter(
            id_usuario_id=id_usuario,
            revocado_en__isnull=True,
        ).update(revocado_en=when)


class DjangoPasswordResetRepository(PasswordResetRepositoryInterface):
    def _to_entity(self, model: PasswordResetTokenModel) -> PasswordResetToken:
        return PasswordResetToken(
            id_token=str(model.id_token),
            id_usuario=model.id_usuario_id,
            token_hash=model.token_hash,
            creado_en=model.creado_en,
            expira_en=model.expira_en,
            usado_en=model.usado_en,
        )

    def crear(self, reset_token: PasswordResetToken) -> PasswordResetToken:
        model = PasswordResetTokenModel.objects.create(
            id_token=uuid.UUID(reset_token.id_token),
            id_usuario_id=reset_token.id_usuario,
            token_hash=reset_token.token_hash,
            expira_en=reset_token.expira_en,
            usado_en=reset_token.usado_en,
        )
        return self._to_entity(model)

    def buscar_por_token_hash(self, token_hash: str) -> Optional[PasswordResetToken]:
        try:
            model = PasswordResetTokenModel.objects.get(token_hash=token_hash)
            return self._to_entity(model)
        except PasswordResetTokenModel.DoesNotExist:
            return None

    def marcar_usado(self, id_token: str, when: datetime) -> None:
        PasswordResetTokenModel.objects.filter(
            id_token=uuid.UUID(id_token),
            usado_en__isnull=True,
        ).update(usado_en=when)

    def invalidar_activos_por_usuario(self, id_usuario: int, when: datetime) -> int:
        return PasswordResetTokenModel.objects.filter(
            id_usuario_id=id_usuario,
            usado_en__isnull=True,
        ).update(usado_en=when)


class DjangoRolRepository(RolRepositoryInterface):
    def _to_rol_entity(self, model: RolModel) -> Rol:
        esquemas = {
            re.esquema: re.nivel_acceso
            for re in RolEsquemaModel.objects.filter(id_rol=model)
        }
        tablas = [
            RolTablaRegla(
                esquema=rt.esquema,
                tabla=rt.tabla,
                puede_select=rt.puede_select,
                puede_insert=rt.puede_insert,
                puede_update=rt.puede_update,
                puede_delete=rt.puede_delete,
            )
            for rt in RolTablaModel.objects.filter(id_rol=model)
        ]
        return Rol(
            id_rol=model.id_rol,
            codigo=model.codigo,
            nombre=model.nombre,
            descripcion=model.descripcion,
            es_sistema=model.es_sistema,
            estado=model.estado,
            esquemas=esquemas,
            tablas=tablas,
        )

    def listar_roles(self) -> List[Rol]:
        return [self._to_rol_entity(m) for m in RolModel.objects.all().order_by("id_rol")]

    def buscar_rol_por_id(self, id_rol: int) -> Optional[Rol]:
        try:
            return self._to_rol_entity(RolModel.objects.get(id_rol=id_rol))
        except RolModel.DoesNotExist:
            return None

    def buscar_rol_por_codigo(self, codigo: str) -> Optional[Rol]:
        try:
            return self._to_rol_entity(RolModel.objects.get(codigo=codigo))
        except RolModel.DoesNotExist:
            return None

    def guardar_rol(self, rol: Rol) -> Rol:
        if rol.id_rol:
            model = RolModel.objects.get(id_rol=rol.id_rol)
            model.codigo = rol.codigo
            model.nombre = rol.nombre
            model.descripcion = rol.descripcion
            model.es_sistema = rol.es_sistema
            model.estado = rol.estado
            model.save()
        else:
            model = RolModel.objects.create(
                codigo=rol.codigo,
                nombre=rol.nombre,
                descripcion=rol.descripcion,
                es_sistema=rol.es_sistema,
                estado=rol.estado,
            )
        return self._to_rol_entity(model)

    def eliminar_rol(self, id_rol: int) -> None:
        RolModel.objects.filter(id_rol=id_rol).delete()

    def contar_usuarios_por_rol_codigo(self, codigo: str) -> int:
        return UsuarioModel.objects.filter(rol=codigo).count()

    def asignar_politicas(
        self,
        id_rol: int,
        esquemas: dict[str, str],
        tablas: List[RolTablaRegla],
    ) -> Rol:
        rol_m = RolModel.objects.get(id_rol=id_rol)
        RolEsquemaModel.objects.filter(id_rol=rol_m).delete()
        for esq, nivel in esquemas.items():
            if nivel and nivel != "NINGUNO":
                RolEsquemaModel.objects.create(id_rol=rol_m, esquema=esq, nivel_acceso=nivel)

        RolTablaModel.objects.filter(id_rol=rol_m).delete()
        for rt in tablas:
            RolTablaModel.objects.create(
                id_rol=rol_m,
                esquema=rt.esquema,
                tabla=rt.tabla,
                puede_select=rt.puede_select,
                puede_insert=rt.puede_insert,
                puede_update=rt.puede_update,
                puede_delete=rt.puede_delete,
            )
        return self._to_rol_entity(rol_m)

    def obtener_politicas_por_rol_codigo(self, codigo: str) -> Optional[dict]:
        rol = self.buscar_rol_por_codigo(codigo)
        if not rol:
            return None
        return {
            "esquemas": dict(rol.esquemas),
            "tablas": {
                f"{t.esquema}.{t.tabla}": {
                    "select": t.puede_select,
                    "insert": t.puede_insert,
                    "update": t.puede_update,
                    "delete": t.puede_delete,
                }
                for t in rol.tablas
            },
        }
