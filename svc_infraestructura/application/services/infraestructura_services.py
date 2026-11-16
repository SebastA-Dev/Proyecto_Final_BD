"""
Casos de uso para Infraestructura y Sedes.
"""
from datetime import time
from typing import List, Optional
from ..dtos.infraestructura_dtos import (
    CrearSedeDTO, SedeResponseDTO,
    AsignarHorarioDTO,
    CrearAlmacenDTO, AlmacenResponseDTO,
    CrearUbicacionDTO, UbicacionResponseDTO
)
from ...domain.models.entities import Sede, HorarioOperacion, Almacen, UbicacionAlmacen, TipoSede, TipoAlmacen, TipoZona
from ...domain.exceptions.exceptions import (
    SedeNoEncontradaException, AlmacenNoEncontradoException,
    ViolacionUnicidadException, HorarioInvalidoException
)
from ...domain.repositories.interfaces import (
    SedeRepositoryInterface, HorarioRepositoryInterface,
    AlmacenRepositoryInterface, UbicacionRepositoryInterface
)

class InfraestructuraApplicationService:
    def __init__(
        self,
        sede_repo: SedeRepositoryInterface,
        horario_repo: HorarioRepositoryInterface,
        almacen_repo: AlmacenRepositoryInterface,
        ubicacion_repo: UbicacionRepositoryInterface
    ):
        self.sede_repo = sede_repo
        self.horario_repo = horario_repo
        self.almacen_repo = almacen_repo
        self.ubicacion_repo = ubicacion_repo

    def crear_sede(self, dto: CrearSedeDTO) -> SedeResponseDTO:
        if self.sede_repo.buscar_por_nombre(dto.nombre):
            raise ViolacionUnicidadException(f"Ya existe una sede con el nombre '{dto.nombre}'")

        sede = Sede(
            id_sede=None,
            nombre=dto.nombre,
            ciudad=dto.ciudad,
            direccion=dto.direccion,
            tipo_sede=TipoSede(dto.tipo_sede),
            telefono_contacto=dto.telefono_contacto
        )
        guardada = self.sede_repo.guardar(sede)
        return SedeResponseDTO(
            id_sede=guardada.id_sede or 0,
            nombre=guardada.nombre,
            ciudad=guardada.ciudad,
            direccion=guardada.direccion,
            tipo_sede=guardada.tipo_sede.value,
            telefono_contacto=guardada.telefono_contacto,
            estado=guardada.estado.value
        )

    def asignar_horario(self, dto: AsignarHorarioDTO) -> HorarioOperacion:
        sede = self.sede_repo.buscar_por_id(dto.id_sede)
        if not sede:
            raise SedeNoEncontradaException(f"No existe sede con ID {dto.id_sede}")

        if self.horario_repo.buscar_por_sede_y_dia(dto.id_sede, dto.dia_semana):
            raise ViolacionUnicidadException(f"La sede {dto.id_sede} ya tiene un horario configurado para el día {dto.dia_semana}")

        apertura = time.fromisoformat(dto.hora_apertura)
        cierre = time.fromisoformat(dto.hora_cierre)

        horario = HorarioOperacion(
            id_horario=None,
            id_sede=dto.id_sede,
            dia_semana=dto.dia_semana,
            hora_apertura=apertura,
            hora_cierre=cierre,
            permite_recepcion_carga=dto.permite_recepcion_carga
        )
        return self.horario_repo.guardar(horario)

    def crear_almacen(self, dto: CrearAlmacenDTO) -> AlmacenResponseDTO:
        sede = self.sede_repo.buscar_por_id(dto.id_sede)
        if not sede:
            raise SedeNoEncontradaException(f"No existe sede con ID {dto.id_sede}")

        if self.almacen_repo.buscar_por_sede_y_nombre(dto.id_sede, dto.nombre):
            raise ViolacionUnicidadException(f"Ya existe un almacén con nombre '{dto.nombre}' en la sede {dto.id_sede}")

        almacen = Almacen(
            id_almacen=None,
            id_sede=dto.id_sede,
            nombre=dto.nombre,
            tipo_almacen=TipoAlmacen(dto.tipo_almacen),
            area_metros_cuadrados=dto.area_metros_cuadrados
        )
        guardado = self.almacen_repo.guardar(almacen)
        return AlmacenResponseDTO(
            id_almacen=guardado.id_almacen or 0,
            id_sede=guardado.id_sede,
            nombre=guardado.nombre,
            tipo_almacen=guardado.tipo_almacen.value,
            area_metros_cuadrados=guardado.area_metros_cuadrados,
            estado=guardado.estado.value
        )

    def crear_ubicacion(self, dto: CrearUbicacionDTO) -> UbicacionResponseDTO:
        almacen = self.almacen_repo.buscar_por_id(dto.id_almacen)
        if not almacen:
            raise AlmacenNoEncontradoException(f"No existe almacén con ID {dto.id_almacen}")

        if self.ubicacion_repo.buscar_por_almacen_y_codigo(dto.id_almacen, dto.codigo_pasillo_estante):
            raise ViolacionUnicidadException(
                f"El código '{dto.codigo_pasillo_estante}' ya existe en el almacén {dto.id_almacen}"
            )

        ubicacion = UbicacionAlmacen(
            id_ubicacion=None,
            id_almacen=dto.id_almacen,
            codigo_pasillo_estante=dto.codigo_pasillo_estante,
            tipo_zona=TipoZona(dto.tipo_zona),
            capacidad_maxima_volumen=dto.capacidad_maxima_volumen
        )
        guardada = self.ubicacion_repo.guardar(ubicacion)
        return UbicacionResponseDTO(
            id_ubicacion=guardada.id_ubicacion or 0,
            id_almacen=guardada.id_almacen,
            codigo_pasillo_estante=guardada.codigo_pasillo_estante,
            tipo_zona=guardada.tipo_zona.value,
            capacidad_maxima_volumen=guardada.capacidad_maxima_volumen,
            estado=guardada.estado.value
        )
