"""
Implementación concreta de repositorios usando Django ORM.
"""
from typing import List, Optional
from ...domain.models.entities import (
    Empleado, Usuario, AuditoriaAcceso, EstadoEmpleado, RolUsuario, EstadoUsuario, AccionAuditoria
)
from ...domain.repositories.interfaces import (
    EmpleadoRepositoryInterface, UsuarioRepositoryInterface, AuditoriaRepositoryInterface
)
from .models import EmpleadoModel, UsuarioModel, AuditoriaAccesoModel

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

    def listar(self, id_sede: Optional[int] = None) -> List[Empleado]:
        qs = EmpleadoModel.objects.all()
        if id_sede is not None:
            qs = qs.filter(id_sede=id_sede)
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
        if usuario.id_usuario:
            model = UsuarioModel.objects.get(id_usuario=usuario.id_usuario)
            model.nombre_usuario = usuario.nombre_usuario
            model.password_hash = usuario.password_hash
            model.rol = usuario.rol.value
            model.estado = usuario.estado.value
            model.save()
        else:
            model = UsuarioModel.objects.create(
                id_empleado_id=usuario.id_empleado,
                nombre_usuario=usuario.nombre_usuario,
                password_hash=usuario.password_hash,
                rol=usuario.rol.value,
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

    def listar(self) -> List[Usuario]:
        return [self._to_entity(m) for m in UsuarioModel.objects.all()]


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

    def listar_recientes(self, limite: int = 100) -> List[AuditoriaAcceso]:
        return [self._to_entity(m) for m in AuditoriaAccesoModel.objects.all()[:limite]]

    def listar_por_usuario(self, id_usuario: int) -> List[AuditoriaAcceso]:
        return [self._to_entity(m) for m in AuditoriaAccesoModel.objects.filter(id_usuario_id=id_usuario)]
