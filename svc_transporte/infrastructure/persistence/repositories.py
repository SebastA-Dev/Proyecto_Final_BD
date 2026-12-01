"""
Implementación concreta de repositorios usando Django ORM para Transporte.
"""
from typing import List, Optional
import uuid
from ...domain.models.entities import (
    EmpresaTransporte, Vehiculo, Conductor, DespachoTransporte,
    EstadoGeneral, TipoVehiculo, EstadoVehiculo, CategoriaLicencia,
    TipoOperacion, ModalidadEnvio, EstadoEnvio
)
from ...domain.repositories.interfaces import (
    EmpresaTransporteRepositoryInterface, VehiculoRepositoryInterface,
    ConductorRepositoryInterface, DespachoRepositoryInterface
)
from .models import (
    EmpresaTransporteModel, VehiculoModel, ConductorModel, DespachoTransporteModel
)

class DjangoEmpresaTransporteRepository(EmpresaTransporteRepositoryInterface):
    def _to_entity(self, model: EmpresaTransporteModel) -> EmpresaTransporte:
        return EmpresaTransporte(
            id_transportadora=model.id_transportadora,
            identificacion=model.identificacion,
            razon_social=model.razon_social,
            telefono=model.telefono,
            correo=model.correo,
            es_flota_propia=model.es_flota_propia,
            estado=EstadoGeneral(model.estado)
        )

    def guardar(self, empresa: EmpresaTransporte) -> EmpresaTransporte:
        if empresa.id_transportadora:
            m = EmpresaTransporteModel.objects.get(id_transportadora=empresa.id_transportadora)
            m.identificacion = empresa.identificacion
            m.razon_social = empresa.razon_social
            m.telefono = empresa.telefono
            m.correo = empresa.correo
            m.es_flota_propia = empresa.es_flota_propia
            m.estado = empresa.estado.value
            m.save()
        else:
            m = EmpresaTransporteModel.objects.create(
                identificacion=empresa.identificacion,
                razon_social=empresa.razon_social,
                telefono=empresa.telefono,
                correo=empresa.correo,
                es_flota_propia=empresa.es_flota_propia,
                estado=empresa.estado.value
            )
        return self._to_entity(m)

    def buscar_por_id(self, id_transportadora: int) -> Optional[EmpresaTransporte]:
        try:
            return self._to_entity(EmpresaTransporteModel.objects.get(id_transportadora=id_transportadora))
        except EmpresaTransporteModel.DoesNotExist:
            return None

    def buscar_por_identificacion(self, identificacion: str) -> Optional[EmpresaTransporte]:
        try:
            return self._to_entity(EmpresaTransporteModel.objects.get(identificacion=identificacion))
        except EmpresaTransporteModel.DoesNotExist:
            return None

    def listar(self) -> List[EmpresaTransporte]:
        return [self._to_entity(m) for m in EmpresaTransporteModel.objects.all()]


class DjangoVehiculoRepository(VehiculoRepositoryInterface):
    def _to_entity(self, model: VehiculoModel) -> Vehiculo:
        return Vehiculo(
            id_vehiculo=model.id_vehiculo,
            id_transportadora=model.id_transportadora_id,
            placa=model.placa,
            tipo_vehiculo=TipoVehiculo(model.tipo_vehiculo),
            capacidad_kg=float(model.capacidad_kg),
            estado=EstadoVehiculo(model.estado)
        )

    def guardar(self, vehiculo: Vehiculo) -> Vehiculo:
        if vehiculo.id_vehiculo:
            m = VehiculoModel.objects.get(id_vehiculo=vehiculo.id_vehiculo)
            m.id_transportadora_id = vehiculo.id_transportadora
            m.placa = vehiculo.placa
            m.tipo_vehiculo = vehiculo.tipo_vehiculo.value
            m.capacidad_kg = vehiculo.capacidad_kg
            m.estado = vehiculo.estado.value
            m.save()
        else:
            m = VehiculoModel.objects.create(
                id_transportadora_id=vehiculo.id_transportadora,
                placa=vehiculo.placa,
                tipo_vehiculo=vehiculo.tipo_vehiculo.value,
                capacidad_kg=vehiculo.capacidad_kg,
                estado=vehiculo.estado.value
            )
        return self._to_entity(m)

    def buscar_por_id(self, id_vehiculo: int) -> Optional[Vehiculo]:
        try:
            return self._to_entity(VehiculoModel.objects.get(id_vehiculo=id_vehiculo))
        except VehiculoModel.DoesNotExist:
            return None

    def buscar_por_placa(self, placa: str) -> Optional[Vehiculo]:
        try:
            return self._to_entity(VehiculoModel.objects.get(placa=placa.upper()))
        except VehiculoModel.DoesNotExist:
            return None

    def listar(self) -> List[Vehiculo]:
        return [self._to_entity(m) for m in VehiculoModel.objects.all()]

    def listar_por_transportadora(self, id_transportadora: int) -> List[Vehiculo]:
        return [self._to_entity(m) for m in VehiculoModel.objects.filter(id_transportadora_id=id_transportadora)]


class DjangoConductorRepository(ConductorRepositoryInterface):
    def _to_entity(self, model: ConductorModel) -> Conductor:
        return Conductor(
            id_conductor=model.id_conductor,
            id_transportadora=model.id_transportadora_id,
            num_documento=model.num_documento,
            nombre_completo=model.nombre_completo,
            categoria_licencia=CategoriaLicencia(model.categoria_licencia),
            telefono=model.telefono,
            estado=EstadoGeneral(model.estado)
        )

    def guardar(self, conductor: Conductor) -> Conductor:
        if conductor.id_conductor:
            m = ConductorModel.objects.get(id_conductor=conductor.id_conductor)
            m.id_transportadora_id = conductor.id_transportadora
            m.num_documento = conductor.num_documento
            m.nombre_completo = conductor.nombre_completo
            m.categoria_licencia = conductor.categoria_licencia.value
            m.telefono = conductor.telefono
            m.estado = conductor.estado.value
            m.save()
        else:
            m = ConductorModel.objects.create(
                id_transportadora_id=conductor.id_transportadora,
                num_documento=conductor.num_documento,
                nombre_completo=conductor.nombre_completo,
                categoria_licencia=conductor.categoria_licencia.value,
                telefono=conductor.telefono,
                estado=conductor.estado.value
            )
        return self._to_entity(m)

    def buscar_por_id(self, id_conductor: int) -> Optional[Conductor]:
        try:
            return self._to_entity(ConductorModel.objects.get(id_conductor=id_conductor))
        except ConductorModel.DoesNotExist:
            return None

    def buscar_por_documento(self, num_documento: str) -> Optional[Conductor]:
        try:
            return self._to_entity(ConductorModel.objects.get(num_documento=num_documento))
        except ConductorModel.DoesNotExist:
            return None

    def listar(self) -> List[Conductor]:
        return [self._to_entity(m) for m in ConductorModel.objects.all()]

    def listar_por_transportadora(self, id_transportadora: int) -> List[Conductor]:
        return [self._to_entity(m) for m in ConductorModel.objects.filter(id_transportadora_id=id_transportadora)]


class DjangoDespachoRepository(DespachoRepositoryInterface):
    def _to_entity(self, model: DespachoTransporteModel) -> DespachoTransporte:
        return DespachoTransporte(
            id_despacho=str(model.id_despacho),
            id_relacion=str(model.id_relacion),
            id_vehiculo=model.id_vehiculo_id,
            id_conductor=model.id_conductor_id,
            numero_guia=model.numero_guia,
            tipo_operacion=TipoOperacion(model.tipo_operacion),
            modalidad_envio=ModalidadEnvio(model.modalidad_envio),
            fecha_salida=model.fecha_salida,
            fecha_entrega_real=model.fecha_entrega_real,
            costo_flete=float(model.costo_flete),
            estado_envio=EstadoEnvio(model.estado_envio),
            rechazo=model.rechazo
        )

    def guardar(self, despacho: DespachoTransporte) -> DespachoTransporte:
        d_uuid = uuid.UUID(despacho.id_despacho)
        r_uuid = uuid.UUID(despacho.id_relacion)

        m, _ = DespachoTransporteModel.objects.update_or_create(
            id_despacho=d_uuid,
            defaults={
                'id_relacion': r_uuid,
                'id_vehiculo_id': despacho.id_vehiculo,
                'id_conductor_id': despacho.id_conductor,
                'numero_guia': despacho.numero_guia,
                'tipo_operacion': despacho.tipo_operacion.value,
                'modalidad_envio': despacho.modalidad_envio.value,
                'fecha_salida': despacho.fecha_salida,
                'fecha_entrega_real': despacho.fecha_entrega_real,
                'costo_flete': despacho.costo_flete,
                'estado_envio': despacho.estado_envio.value,
                'rechazo': despacho.rechazo
            }
        )
        return self._to_entity(m)

    def buscar_por_id(self, id_despacho: str) -> Optional[DespachoTransporte]:
        try:
            m = DespachoTransporteModel.objects.get(id_despacho=uuid.UUID(id_despacho))
            return self._to_entity(m)
        except (DespachoTransporteModel.DoesNotExist, ValueError):
            return None

    def buscar_por_guia(self, numero_guia: str) -> Optional[DespachoTransporte]:
        try:
            m = DespachoTransporteModel.objects.get(numero_guia=numero_guia)
            return self._to_entity(m)
        except DespachoTransporteModel.DoesNotExist:
            return None

    def buscar_por_relacion(self, id_relacion: str) -> Optional[DespachoTransporte]:
        try:
            m = DespachoTransporteModel.objects.filter(id_relacion=uuid.UUID(id_relacion)).first()
            return self._to_entity(m) if m else None
        except Exception:
            return None

    def listar(self) -> List[DespachoTransporte]:
        return [self._to_entity(m) for m in DespachoTransporteModel.objects.all()]
