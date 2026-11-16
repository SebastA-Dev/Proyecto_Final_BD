"""
Casos de uso para Logística y Transporte.
"""
from datetime import datetime, timezone
import uuid
from typing import List, Optional
from ..dtos.transporte_dtos import (
    RegistrarEmpresaTransporteDTO, RegistrarVehiculoDTO,
    RegistrarConductorDTO, ProgramarDespachoDTO
)
from ...domain.models.entities import (
    EmpresaTransporte, Vehiculo, Conductor, DespachoTransporte,
    TipoVehiculo, CategoriaLicencia, TipoOperacion, ModalidadEnvio, EstadoEnvio, EstadoGeneral
)
from ...domain.exceptions.exceptions import (
    TransportadoraNoEncontradaException, VehiculoNoEncontradoException,
    ConductorNoEncontradoException, DespachoNoEncontradoException,
    VehiculoNoDisponibleException, ViolacionUnicidadException
)
from ...domain.repositories.interfaces import (
    EmpresaTransporteRepositoryInterface, VehiculoRepositoryInterface,
    ConductorRepositoryInterface, DespachoRepositoryInterface
)

class TransporteApplicationService:
    def __init__(
        self,
        empresa_repo: EmpresaTransporteRepositoryInterface,
        vehiculo_repo: VehiculoRepositoryInterface,
        conductor_repo: ConductorRepositoryInterface,
        despacho_repo: DespachoRepositoryInterface
    ):
        self.empresa_repo = empresa_repo
        self.vehiculo_repo = vehiculo_repo
        self.conductor_repo = conductor_repo
        self.despacho_repo = despacho_repo

    def registrar_empresa(self, dto: RegistrarEmpresaTransporteDTO) -> EmpresaTransporte:
        if self.empresa_repo.buscar_por_identificacion(dto.identificacion):
            raise ViolacionUnicidadException(f"Ya existe una empresa transportadora con identificación {dto.identificacion}")

        empresa = EmpresaTransporte(
            id_transportadora=None,
            identificacion=dto.identificacion,
            razon_social=dto.razon_social,
            telefono=dto.telefono,
            correo=dto.correo,
            es_flota_propia=dto.es_flota_propia
        )
        return self.empresa_repo.guardar(empresa)

    def registrar_vehiculo(self, dto: RegistrarVehiculoDTO) -> Vehiculo:
        empresa = self.empresa_repo.buscar_por_id(dto.id_transportadora)
        if not empresa:
            raise TransportadoraNoEncontradaException(f"No existe transportadora con ID {dto.id_transportadora}")

        if self.vehiculo_repo.buscar_por_placa(dto.placa):
            raise ViolacionUnicidadException(f"La placa {dto.placa.upper()} ya está registrada.")

        vehiculo = Vehiculo(
            id_vehiculo=None,
            id_transportadora=dto.id_transportadora,
            placa=dto.placa,
            tipo_vehiculo=TipoVehiculo(dto.tipo_vehiculo),
            capacidad_kg=dto.capacidad_kg
        )
        return self.vehiculo_repo.guardar(vehiculo)

    def registrar_conductor(self, dto: RegistrarConductorDTO) -> Conductor:
        empresa = self.empresa_repo.buscar_por_id(dto.id_transportadora)
        if not empresa:
            raise TransportadoraNoEncontradaException(f"No existe transportadora con ID {dto.id_transportadora}")

        if self.conductor_repo.buscar_por_documento(dto.num_documento):
            raise ViolacionUnicidadException(f"El conductor con documento {dto.num_documento} ya está registrado.")

        conductor = Conductor(
            id_conductor=None,
            id_transportadora=dto.id_transportadora,
            num_documento=dto.num_documento,
            nombre_completo=dto.nombre_completo,
            categoria_licencia=CategoriaLicencia(dto.categoria_licencia),
            telefono=dto.telefono
        )
        return self.conductor_repo.guardar(conductor)

    def programar_despacho(self, dto: ProgramarDespachoDTO) -> DespachoTransporte:
        vehiculo = self.vehiculo_repo.buscar_por_id(dto.id_vehiculo)
        if not vehiculo:
            raise VehiculoNoEncontradoException(f"No existe vehículo con ID {dto.id_vehiculo}")
        if not vehiculo.esta_disponible():
            raise VehiculoNoDisponibleException(f"El vehículo {vehiculo.placa} no está disponible (estado: {vehiculo.estado.value})")

        conductor = self.conductor_repo.buscar_por_id(dto.id_conductor)
        if not conductor:
            raise ConductorNoEncontradoException(f"No existe conductor con ID {dto.id_conductor}")
        if not conductor.esta_activo():
            raise ValueError(f"El conductor {conductor.nombre_completo} no está activo.")

        if self.despacho_repo.buscar_por_guia(dto.numero_guia):
            raise ViolacionUnicidadException(f"El número de guía {dto.numero_guia} ya existe.")

        fecha_salida = datetime.fromisoformat(dto.fecha_salida)

        despacho = DespachoTransporte(
            id_despacho=str(uuid.uuid4()),
            id_relacion=dto.id_relacion,
            id_vehiculo=dto.id_vehiculo,
            id_conductor=dto.id_conductor,
            numero_guia=dto.numero_guia,
            tipo_operacion=TipoOperacion(dto.tipo_operacion),
            modalidad_envio=ModalidadEnvio(dto.modalidad_envio),
            fecha_salida=fecha_salida,
            costo_flete=dto.costo_flete,
            estado_envio=EstadoEnvio.PROGRAMADO,
            rechazo=False
        )
        return self.despacho_repo.guardar(despacho)

    def ejecutar_rollback_compensacion(self, id_relacion: str) -> Optional[DespachoTransporte]:
        """Caso de uso de compensación Saga: cancela el despacho y marca rechazo = TRUE."""
        despacho = self.despacho_repo.buscar_por_relacion(id_relacion)
        if not despacho:
            return None

        despacho.cancelar_por_rechazo()
        return self.despacho_repo.guardar(despacho)
