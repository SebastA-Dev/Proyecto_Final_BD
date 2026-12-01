"""
Controladores REST (ViewSets) para Infraestructura y Sedes.
"""
from django.db import IntegrityError
from rest_framework import status, viewsets
from rest_framework.response import Response
from shared_kernel.infrastructure.rbac import method_table_permission

from ...infrastructure.persistence.models import AlmacenModel, SedeModel

from ..serializers.infraestructura_serializers import (
    SedeSerializer, HorarioOperacionSerializer,
    AlmacenSerializer, UbicacionAlmacenSerializer
)
from ...application.services.infraestructura_services import InfraestructuraApplicationService
from ...application.dtos.infraestructura_dtos import (
    CrearSedeDTO, AsignarHorarioDTO, CrearAlmacenDTO, CrearUbicacionDTO
)
from ...infrastructure.persistence.repositories import (
    DjangoSedeRepository, DjangoHorarioRepository,
    DjangoAlmacenRepository, DjangoUbicacionRepository
)
from ...domain.exceptions.exceptions import (
    SedeNoEncontradaException, AlmacenNoEncontradoException,
    ViolacionUnicidadException, HorarioInvalidoException
)

def _get_service() -> InfraestructuraApplicationService:
    return InfraestructuraApplicationService(
        sede_repo=DjangoSedeRepository(),
        horario_repo=DjangoHorarioRepository(),
        almacen_repo=DjangoAlmacenRepository(),
        ubicacion_repo=DjangoUbicacionRepository()
    )


class SedeViewSet(viewsets.ViewSet):
    """Endpoints de administración de Sedes."""
    permission_classes = [method_table_permission("infraestructura", "sedes")]

    def list(self, request):
        repo = DjangoSedeRepository()
        sedes = repo.listar()
        data = [
            {
                "id_sede": s.id_sede,
                "nombre": s.nombre,
                "ciudad": s.ciudad,
                "direccion": s.direccion,
                "tipo_sede": s.tipo_sede.value,
                "telefono_contacto": s.telefono_contacto,
                "estado": s.estado.value
            }
            for s in sedes
        ]
        return Response(data, status=status.HTTP_200_OK)

    def retrieve(self, request, pk=None):
        repo = DjangoSedeRepository()
        sede = repo.buscar_por_id(int(pk))
        if not sede:
            return Response({"error": f"Sede con ID {pk} no encontrada."}, status=status.HTTP_404_NOT_FOUND)
        return Response({
            "id_sede": sede.id_sede,
            "nombre": sede.nombre,
            "ciudad": sede.ciudad,
            "direccion": sede.direccion,
            "tipo_sede": sede.tipo_sede.value,
            "telefono_contacto": sede.telefono_contacto,
            "estado": sede.estado.value
        }, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = SedeSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = CrearSedeDTO(**serializer.validated_data)
            res = service.crear_sede(dto)
            return Response(res.__dict__, status=status.HTTP_201_CREATED)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, pk=None):
        sede = SedeModel.objects.filter(id_sede=int(pk)).first()
        if not sede:
            return Response({"error": f"Sede {pk} no encontrada."}, status=status.HTTP_404_NOT_FOUND)
        for field in ("nombre", "ciudad", "direccion", "tipo_sede", "telefono_contacto", "estado"):
            if field in request.data and request.data[field] is not None:
                setattr(sede, field, request.data[field])
        try:
            sede.save()
        except IntegrityError as exc:
            return Response({"error": f"Conflicto de integridad: {exc}"}, status=status.HTTP_409_CONFLICT)
        return Response({
            "id_sede": sede.id_sede,
            "nombre": sede.nombre,
            "ciudad": sede.ciudad,
            "direccion": sede.direccion,
            "tipo_sede": sede.tipo_sede,
            "telefono_contacto": sede.telefono_contacto,
            "estado": sede.estado,
        }, status=status.HTTP_200_OK)

    def destroy(self, request, pk=None):
        sede = SedeModel.objects.filter(id_sede=int(pk)).first()
        if not sede:
            return Response({"error": f"Sede {pk} no encontrada."}, status=status.HTTP_404_NOT_FOUND)
        try:
            sede.delete()
        except IntegrityError:
            return Response({"error": "No se puede eliminar la sede porque tiene almacenes u operaciones asociadas."}, status=status.HTTP_409_CONFLICT)
        return Response({"deleted": True}, status=status.HTTP_200_OK)


class HorarioOperacionViewSet(viewsets.ViewSet):
    """Endpoints de Horarios de Operación."""
    permission_classes = [method_table_permission("infraestructura", "horarios_operacion_sede")]

    def list(self, request):
        sede_id = request.query_params.get("id_sede")
        default_sede = int((getattr(request, "auth_claims", None) or {}).get("sede_id") or 1)
        target_sede = int(sede_id) if sede_id else default_sede
        repo = DjangoHorarioRepository()
        horarios = repo.listar_por_sede(target_sede)
        data = [
            {
                "id_horario": h.id_horario,
                "id_sede": h.id_sede,
                "dia_semana": h.dia_semana,
                "hora_apertura": h.hora_apertura.strftime("%H:%M:%S"),
                "hora_cierre": h.hora_cierre.strftime("%H:%M:%S"),
                "permite_recepcion_carga": h.permite_recepcion_carga,
                "estado": h.estado.value
            }
            for h in horarios
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = HorarioOperacionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = AsignarHorarioDTO(
                id_sede=serializer.validated_data["id_sede"],
                dia_semana=serializer.validated_data["dia_semana"],
                hora_apertura=serializer.validated_data["hora_apertura"].strftime("%H:%M:%S"),
                hora_cierre=serializer.validated_data["hora_cierre"].strftime("%H:%M:%S"),
                permite_recepcion_carga=serializer.validated_data.get("permite_recepcion_carga", True)
            )
            res = service.asignar_horario(dto)
            return Response({
                "id_horario": res.id_horario,
                "id_sede": res.id_sede,
                "dia_semana": res.dia_semana,
                "hora_apertura": res.hora_apertura.strftime("%H:%M:%S"),
                "hora_cierre": res.hora_cierre.strftime("%H:%M:%S"),
                "permite_recepcion_carga": res.permite_recepcion_carga,
                "estado": res.estado.value
            }, status=status.HTTP_201_CREATED)
        except SedeNoEncontradaException as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class AlmacenViewSet(viewsets.ViewSet):
    """Endpoints de administración de Almacenes."""
    permission_classes = [method_table_permission("infraestructura", "almacenes")]

    def list(self, request):
        sede_id = request.query_params.get("id_sede")
        repo = DjangoAlmacenRepository()
        if sede_id:
            almacenes = repo.listar_por_sede(int(sede_id))
        else:
            almacenes = repo.listar()
        data = [
            {
                "id_almacen": a.id_almacen,
                "id_sede": a.id_sede,
                "nombre": a.nombre,
                "tipo_almacen": a.tipo_almacen.value,
                "area_metros_cuadrados": a.area_metros_cuadrados,
                "estado": a.estado.value
            }
            for a in almacenes
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = AlmacenSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = CrearAlmacenDTO(
                id_sede=serializer.validated_data["id_sede"],
                nombre=serializer.validated_data["nombre"],
                tipo_almacen=serializer.validated_data["tipo_almacen"],
                area_metros_cuadrados=float(serializer.validated_data["area_metros_cuadrados"])
            )
            res = service.crear_almacen(dto)
            return Response(res.__dict__, status=status.HTTP_201_CREATED)
        except SedeNoEncontradaException as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, pk=None):
        almacen = AlmacenModel.objects.filter(id_almacen=int(pk)).first()
        if not almacen:
            return Response({"error": f"Almacén {pk} no encontrado."}, status=status.HTTP_404_NOT_FOUND)
        for field in ("nombre", "tipo_almacen", "area_metros_cuadrados", "estado"):
            if field in request.data and request.data[field] is not None:
                setattr(almacen, field, request.data[field])
        try:
            almacen.save()
        except IntegrityError as exc:
            return Response({"error": f"Conflicto de integridad: {exc}"}, status=status.HTTP_409_CONFLICT)
        return Response({
            "id_almacen": almacen.id_almacen,
            "id_sede": almacen.id_sede_id,
            "nombre": almacen.nombre,
            "tipo_almacen": almacen.tipo_almacen,
            "area_metros_cuadrados": float(almacen.area_metros_cuadrados),
            "estado": almacen.estado,
        }, status=status.HTTP_200_OK)

    def destroy(self, request, pk=None):
        almacen = AlmacenModel.objects.filter(id_almacen=int(pk)).first()
        if not almacen:
            return Response({"error": f"Almacén {pk} no encontrado."}, status=status.HTTP_404_NOT_FOUND)
        try:
            almacen.delete()
        except IntegrityError:
            return Response({"error": "No se puede eliminar el almacén porque tiene inventario o ubicaciones asociadas."}, status=status.HTTP_409_CONFLICT)
        return Response({"deleted": True}, status=status.HTTP_200_OK)


class UbicacionAlmacenViewSet(viewsets.ViewSet):
    """Endpoints de Slotting y Ubicaciones en Almacén."""
    permission_classes = [method_table_permission("infraestructura", "ubicaciones_almacen")]

    def list(self, request):
        almacen_id = request.query_params.get("id_almacen")
        target_almacen = int(almacen_id) if almacen_id else 1
        repo = DjangoUbicacionRepository()
        ubicaciones = repo.listar_por_almacen(target_almacen)
        data = [
            {
                "id_ubicacion": u.id_ubicacion,
                "id_almacen": u.id_almacen,
                "codigo_pasillo_estante": u.codigo_pasillo_estante,
                "tipo_zona": u.tipo_zona.value,
                "capacidad_maxima_volumen": u.capacidad_maxima_volumen,
                "estado": u.estado.value
            }
            for u in ubicaciones
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = UbicacionAlmacenSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = CrearUbicacionDTO(
                id_almacen=serializer.validated_data["id_almacen"],
                codigo_pasillo_estante=serializer.validated_data["codigo_pasillo_estante"],
                tipo_zona=serializer.validated_data["tipo_zona"],
                capacidad_maxima_volumen=float(serializer.validated_data["capacidad_maxima_volumen"])
            )
            res = service.crear_ubicacion(dto)
            return Response(res.__dict__, status=status.HTTP_201_CREATED)
        except AlmacenNoEncontradoException as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
