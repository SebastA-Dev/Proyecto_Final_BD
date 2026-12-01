"""
Controladores REST (ViewSets) para Logística y Transporte (ITransporteAPI).
"""
from rest_framework import status, viewsets
from rest_framework.response import Response
from shared_kernel.infrastructure.rbac import method_table_permission

from ..serializers.transporte_serializers import (
    EmpresaTransporteSerializer, VehiculoSerializer,
    ConductorSerializer, DespachoTransporteSerializer
)
from ...application.services.transporte_services import TransporteApplicationService
from ...application.dtos.transporte_dtos import (
    RegistrarEmpresaTransporteDTO, RegistrarVehiculoDTO,
    RegistrarConductorDTO, ProgramarDespachoDTO
)
from ...infrastructure.persistence.repositories import (
    DjangoEmpresaTransporteRepository, DjangoVehiculoRepository,
    DjangoConductorRepository, DjangoDespachoRepository
)
from ...domain.exceptions.exceptions import (
    TransportadoraNoEncontradaException, VehiculoNoEncontradoException,
    ConductorNoEncontradoException, DespachoNoEncontradoException,
    VehiculoNoDisponibleException, ViolacionUnicidadException
)

def _get_service() -> TransporteApplicationService:
    return TransporteApplicationService(
        empresa_repo=DjangoEmpresaTransporteRepository(),
        vehiculo_repo=DjangoVehiculoRepository(),
        conductor_repo=DjangoConductorRepository(),
        despacho_repo=DjangoDespachoRepository()
    )


class EmpresaTransporteViewSet(viewsets.ViewSet):
    permission_classes = [method_table_permission("transporte", "empresas_transporte")]

    def list(self, request):
        repo = DjangoEmpresaTransporteRepository()
        empresas = repo.listar()
        data = [
            {
                "id_transportadora": e.id_transportadora,
                "identificacion": e.identificacion,
                "razon_social": e.razon_social,
                "telefono": e.telefono,
                "correo": e.correo,
                "es_flota_propia": e.es_flota_propia,
                "estado": e.estado.value
            }
            for e in empresas
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = EmpresaTransporteSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = RegistrarEmpresaTransporteDTO(**serializer.validated_data)
            res = service.registrar_empresa(dto)
            return Response({
                "id_transportadora": res.id_transportadora,
                "identificacion": res.identificacion,
                "razon_social": res.razon_social,
                "telefono": res.telefono,
                "correo": res.correo,
                "es_flota_propia": res.es_flota_propia,
                "estado": res.estado.value
            }, status=status.HTTP_201_CREATED)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class VehiculoViewSet(viewsets.ViewSet):
    permission_classes = [method_table_permission("transporte", "vehiculos")]

    def list(self, request):
        transp_id = request.query_params.get("id_transportadora")
        repo = DjangoVehiculoRepository()
        vehiculos = (
            repo.listar_por_transportadora(int(transp_id))
            if transp_id
            else repo.listar()
        )
        data = [
            {
                "id_vehiculo": v.id_vehiculo,
                "id_transportadora": v.id_transportadora,
                "placa": v.placa,
                "tipo_vehiculo": v.tipo_vehiculo.value,
                "capacidad_kg": v.capacidad_kg,
                "estado": v.estado.value
            }
            for v in vehiculos
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = VehiculoSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = RegistrarVehiculoDTO(
                id_transportadora=serializer.validated_data["id_transportadora"],
                placa=serializer.validated_data["placa"],
                tipo_vehiculo=serializer.validated_data["tipo_vehiculo"],
                capacidad_kg=float(serializer.validated_data["capacidad_kg"])
            )
            res = service.registrar_vehiculo(dto)
            return Response({
                "id_vehiculo": res.id_vehiculo,
                "id_transportadora": res.id_transportadora,
                "placa": res.placa,
                "tipo_vehiculo": res.tipo_vehiculo.value,
                "capacidad_kg": res.capacidad_kg,
                "estado": res.estado.value
            }, status=status.HTTP_201_CREATED)
        except TransportadoraNoEncontradaException as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ConductorViewSet(viewsets.ViewSet):
    permission_classes = [method_table_permission("transporte", "conductores")]

    def list(self, request):
        transp_id = request.query_params.get("id_transportadora")
        repo = DjangoConductorRepository()
        conductores = (
            repo.listar_por_transportadora(int(transp_id))
            if transp_id
            else repo.listar()
        )
        data = [
            {
                "id_conductor": c.id_conductor,
                "id_transportadora": c.id_transportadora,
                "num_documento": c.num_documento,
                "nombre_completo": c.nombre_completo,
                "categoria_licencia": c.categoria_licencia.value,
                "telefono": c.telefono,
                "estado": c.estado.value
            }
            for c in conductores
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = ConductorSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = RegistrarConductorDTO(**serializer.validated_data)
            res = service.registrar_conductor(dto)
            return Response({
                "id_conductor": res.id_conductor,
                "id_transportadora": res.id_transportadora,
                "num_documento": res.num_documento,
                "nombre_completo": res.nombre_completo,
                "categoria_licencia": res.categoria_licencia.value,
                "telefono": res.telefono,
                "estado": res.estado.value
            }, status=status.HTTP_201_CREATED)
        except TransportadoraNoEncontradaException as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class DespachoViewSet(viewsets.ViewSet):
    """Endpoints de Programación y Trazabilidad de Despachos."""
    permission_classes = [method_table_permission("transporte", "despachos_transporte")]

    def list(self, request):
        repo = DjangoDespachoRepository()
        despachos = repo.listar()
        data = [
            {
                "id_despacho": d.id_despacho,
                "id_relacion": d.id_relacion,
                "id_vehiculo": d.id_vehiculo,
                "id_conductor": d.id_conductor,
                "numero_guia": d.numero_guia,
                "tipo_operacion": d.tipo_operacion.value,
                "modalidad_envio": d.modalidad_envio.value,
                "fecha_salida": d.fecha_salida.isoformat(),
                "fecha_entrega_real": d.fecha_entrega_real.isoformat() if d.fecha_entrega_real else None,
                "costo_flete": d.costo_flete,
                "estado_envio": d.estado_envio.value,
                "rechazo": d.rechazo
            }
            for d in despachos
        ]
        return Response(data, status=status.HTTP_200_OK)

    def retrieve(self, request, pk=None):
        repo = DjangoDespachoRepository()
        d = repo.buscar_por_id(pk)
        if not d:
            d = repo.buscar_por_guia(pk)
        if not d:
            return Response({"error": f"Despacho '{pk}' no encontrado."}, status=status.HTTP_404_NOT_FOUND)

        return Response({
            "id_despacho": d.id_despacho,
            "id_relacion": d.id_relacion,
            "id_vehiculo": d.id_vehiculo,
            "id_conductor": d.id_conductor,
            "numero_guia": d.numero_guia,
            "tipo_operacion": d.tipo_operacion.value,
            "modalidad_envio": d.modalidad_envio.value,
            "fecha_salida": d.fecha_salida.isoformat(),
            "fecha_entrega_real": d.fecha_entrega_real.isoformat() if d.fecha_entrega_real else None,
            "costo_flete": d.costo_flete,
            "estado_envio": d.estado_envio.value,
            "rechazo": d.rechazo
        }, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = DespachoTransporteSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = ProgramarDespachoDTO(
                id_relacion=str(serializer.validated_data["id_relacion"]),
                id_vehiculo=serializer.validated_data["id_vehiculo"],
                id_conductor=serializer.validated_data["id_conductor"],
                numero_guia=serializer.validated_data["numero_guia"],
                tipo_operacion=serializer.validated_data["tipo_operacion"],
                modalidad_envio=serializer.validated_data["modalidad_envio"],
                fecha_salida=serializer.validated_data["fecha_salida"].isoformat(),
                costo_flete=float(serializer.validated_data.get("costo_flete", 0.0))
            )
            res = service.programar_despacho(dto)
            return Response({
                "id_despacho": res.id_despacho,
                "id_relacion": res.id_relacion,
                "numero_guia": res.numero_guia,
                "estado_envio": res.estado_envio.value,
                "rechazo": res.rechazo
            }, status=status.HTTP_201_CREATED)
        except (VehiculoNoEncontradoException, ConductorNoEncontradoException) as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except VehiculoNoDisponibleException as e:
            return Response({"error": str(e)}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
