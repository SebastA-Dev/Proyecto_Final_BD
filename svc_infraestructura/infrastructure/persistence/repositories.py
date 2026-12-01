"""
Implementación concreta de repositorios usando Django ORM para Infraestructura.
"""
from typing import List, Optional
from ...domain.models.entities import (
    Sede, HorarioOperacion, Almacen, UbicacionAlmacen,
    TipoSede, EstadoSede, EstadoGeneral, TipoAlmacen, TipoZona
)
from ...domain.repositories.interfaces import (
    SedeRepositoryInterface, HorarioRepositoryInterface,
    AlmacenRepositoryInterface, UbicacionRepositoryInterface
)
from .models import SedeModel, HorarioOperacionModel, AlmacenModel, UbicacionAlmacenModel

class DjangoSedeRepository(SedeRepositoryInterface):
    def _to_entity(self, model: SedeModel) -> Sede:
        return Sede(
            id_sede=model.id_sede,
            nombre=model.nombre,
            ciudad=model.ciudad,
            direccion=model.direccion,
            tipo_sede=TipoSede(model.tipo_sede),
            telefono_contacto=model.telefono_contacto,
            estado=EstadoSede(model.estado)
        )

    def guardar(self, sede: Sede) -> Sede:
        if sede.id_sede:
            model = SedeModel.objects.get(id_sede=sede.id_sede)
            model.nombre = sede.nombre
            model.ciudad = sede.ciudad
            model.direccion = sede.direccion
            model.tipo_sede = sede.tipo_sede.value
            model.telefono_contacto = sede.telefono_contacto
            model.estado = sede.estado.value
            model.save()
        else:
            model = SedeModel.objects.create(
                nombre=sede.nombre,
                ciudad=sede.ciudad,
                direccion=sede.direccion,
                tipo_sede=sede.tipo_sede.value,
                telefono_contacto=sede.telefono_contacto,
                estado=sede.estado.value
            )
        return self._to_entity(model)

    def buscar_por_id(self, id_sede: int) -> Optional[Sede]:
        try:
            return self._to_entity(SedeModel.objects.get(id_sede=id_sede))
        except SedeModel.DoesNotExist:
            return None

    def buscar_por_nombre(self, nombre: str) -> Optional[Sede]:
        try:
            return self._to_entity(SedeModel.objects.get(nombre=nombre))
        except SedeModel.DoesNotExist:
            return None

    def listar(self) -> List[Sede]:
        return [self._to_entity(m) for m in SedeModel.objects.all()]


class DjangoHorarioRepository(HorarioRepositoryInterface):
    def _to_entity(self, model: HorarioOperacionModel) -> HorarioOperacion:
        return HorarioOperacion(
            id_horario=model.id_horario,
            id_sede=model.id_sede_id,
            dia_semana=model.dia_semana,
            hora_apertura=model.hora_apertura,
            hora_cierre=model.hora_cierre,
            permite_recepcion_carga=model.permite_recepcion_carga,
            estado=EstadoGeneral(model.estado)
        )

    def guardar(self, horario: HorarioOperacion) -> HorarioOperacion:
        if horario.id_horario:
            model = HorarioOperacionModel.objects.get(id_horario=horario.id_horario)
            model.dia_semana = horario.dia_semana
            model.hora_apertura = horario.hora_apertura
            model.hora_cierre = horario.hora_cierre
            model.permite_recepcion_carga = horario.permite_recepcion_carga
            model.estado = horario.estado.value
            model.save()
        else:
            model = HorarioOperacionModel.objects.create(
                id_sede_id=horario.id_sede,
                dia_semana=horario.dia_semana,
                hora_apertura=horario.hora_apertura,
                hora_cierre=horario.hora_cierre,
                permite_recepcion_carga=horario.permite_recepcion_carga,
                estado=horario.estado.value
            )
        return self._to_entity(model)

    def buscar_por_sede_y_dia(self, id_sede: int, dia_semana: int) -> Optional[HorarioOperacion]:
        try:
            return self._to_entity(HorarioOperacionModel.objects.get(id_sede_id=id_sede, dia_semana=dia_semana))
        except HorarioOperacionModel.DoesNotExist:
            return None

    def listar_por_sede(self, id_sede: int) -> List[HorarioOperacion]:
        return [self._to_entity(m) for m in HorarioOperacionModel.objects.filter(id_sede_id=id_sede)]


class DjangoAlmacenRepository(AlmacenRepositoryInterface):
    def _to_entity(self, model: AlmacenModel) -> Almacen:
        return Almacen(
            id_almacen=model.id_almacen,
            id_sede=model.id_sede_id,
            nombre=model.nombre,
            tipo_almacen=TipoAlmacen(model.tipo_almacen),
            area_metros_cuadrados=float(model.area_metros_cuadrados),
            estado=EstadoGeneral(model.estado)
        )

    def guardar(self, almacen: Almacen) -> Almacen:
        if almacen.id_almacen:
            model = AlmacenModel.objects.get(id_almacen=almacen.id_almacen)
            model.nombre = almacen.nombre
            model.tipo_almacen = almacen.tipo_almacen.value
            model.area_metros_cuadrados = almacen.area_metros_cuadrados
            model.estado = almacen.estado.value
            model.save()
        else:
            model = AlmacenModel.objects.create(
                id_sede_id=almacen.id_sede,
                nombre=almacen.nombre,
                tipo_almacen=almacen.tipo_almacen.value,
                area_metros_cuadrados=almacen.area_metros_cuadrados,
                estado=almacen.estado.value
            )
        return self._to_entity(model)

    def buscar_por_id(self, id_almacen: int) -> Optional[Almacen]:
        try:
            return self._to_entity(AlmacenModel.objects.get(id_almacen=id_almacen))
        except AlmacenModel.DoesNotExist:
            return None

    def buscar_por_sede_y_nombre(self, id_sede: int, nombre: str) -> Optional[Almacen]:
        try:
            return self._to_entity(AlmacenModel.objects.get(id_sede_id=id_sede, nombre=nombre))
        except AlmacenModel.DoesNotExist:
            return None

    def listar_por_sede(self, id_sede: int) -> List[Almacen]:
        return [self._to_entity(m) for m in AlmacenModel.objects.filter(id_sede_id=id_sede)]

    def listar(self) -> List[Almacen]:
        return [self._to_entity(m) for m in AlmacenModel.objects.all()]


class DjangoUbicacionRepository(UbicacionRepositoryInterface):
    def _to_entity(self, model: UbicacionAlmacenModel) -> UbicacionAlmacen:
        return UbicacionAlmacen(
            id_ubicacion=model.id_ubicacion,
            id_almacen=model.id_almacen_id,
            codigo_pasillo_estante=model.codigo_pasillo_estante,
            tipo_zona=TipoZona(model.tipo_zona),
            capacidad_maxima_volumen=float(model.capacidad_maxima_volumen),
            estado=EstadoGeneral(model.estado)
        )

    def guardar(self, ubicacion: UbicacionAlmacen) -> UbicacionAlmacen:
        if ubicacion.id_ubicacion:
            model = UbicacionAlmacenModel.objects.get(id_ubicacion=ubicacion.id_ubicacion)
            model.codigo_pasillo_estante = ubicacion.codigo_pasillo_estante
            model.tipo_zona = ubicacion.tipo_zona.value
            model.capacidad_maxima_volumen = ubicacion.capacidad_maxima_volumen
            model.estado = ubicacion.estado.value
            model.save()
        else:
            model = UbicacionAlmacenModel.objects.create(
                id_almacen_id=ubicacion.id_almacen,
                codigo_pasillo_estante=ubicacion.codigo_pasillo_estante,
                tipo_zona=ubicacion.tipo_zona.value,
                capacidad_maxima_volumen=ubicacion.capacidad_maxima_volumen,
                estado=ubicacion.estado.value
            )
        return self._to_entity(model)

    def buscar_por_id(self, id_ubicacion: int) -> Optional[UbicacionAlmacen]:
        try:
            return self._to_entity(UbicacionAlmacenModel.objects.get(id_ubicacion=id_ubicacion))
        except UbicacionAlmacenModel.DoesNotExist:
            return None

    def buscar_por_almacen_y_codigo(self, id_almacen: int, codigo: str) -> Optional[UbicacionAlmacen]:
        try:
            return self._to_entity(UbicacionAlmacenModel.objects.get(id_almacen_id=id_almacen, codigo_pasillo_estante=codigo))
        except UbicacionAlmacenModel.DoesNotExist:
            return None

    def listar_por_almacen(self, id_almacen: int) -> List[UbicacionAlmacen]:
        return [self._to_entity(m) for m in UbicacionAlmacenModel.objects.filter(id_almacen_id=id_almacen)]
