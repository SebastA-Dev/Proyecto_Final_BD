"""
Controladores REST (ViewSets y APIViews) para Identidad y Accesos.
"""
from rest_framework import status, viewsets
from rest_framework.views import APIView
from rest_framework.response import Response

from ..serializers.identidad_serializers import (
    LoginRequestSerializer, TokenResponseSerializer,
    EmpleadoSerializer, UsuarioSerializer, AuditoriaAccesoSerializer
)
from ..middleware.auth import IsAdministrator, IsAuditor, IsAuthenticatedTenant
from ...application.services.identidad_services import IdentidadApplicationService
from ...application.dtos.identidad_dtos import RegistrarEmpleadoDTO, CrearUsuarioDTO, LoginDTO
from ...infrastructure.persistence.repositories import (
    DjangoEmpleadoRepository, DjangoUsuarioRepository, DjangoAuditoriaRepository
)
from ...domain.exceptions.exceptions import (
    DominioIdentidadException, CredencialesInvalidasException,
    UsuarioBloqueadoException, ViolacionUnicidadException,
    EmpleadoNoEncontradoException, EmpleadoInactivoException
)

def _get_service() -> IdentidadApplicationService:
    return IdentidadApplicationService(
        empleado_repo=DjangoEmpleadoRepository(),
        usuario_repo=DjangoUsuarioRepository(),
        auditoria_repo=DjangoAuditoriaRepository()
    )


class LoginAPIView(APIView):
    """POST /api/v1/auth/login/ - Autenticación y emisión de JWT."""
    permission_classes = []

    def post(self, request):
        serializer = LoginRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = LoginDTO(
                nombre_usuario=serializer.validated_data["nombre_usuario"],
                password_plana=serializer.validated_data["password"],
                tenant_id=serializer.validated_data.get("tenant_id", "default-tenant")
            )
            result = service.autenticar(dto)
            response_serializer = TokenResponseSerializer(result)
            return Response(response_serializer.data, status=status.HTTP_200_OK)
        except CredencialesInvalidasException as e:
            return Response({"error": str(e)}, status=status.HTTP_401_UNAUTHORIZED)
        except UsuarioBloqueadoException as e:
            return Response({"error": str(e)}, status=status.HTTP_403_FORBIDDEN)
        except Exception as e:
            return Response({"error": f"Error interno: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class VerifyTokenAPIView(APIView):
    """GET /api/v1/auth/verify/ - Verifica validez del token y retorna claims."""
    permission_classes = [IsAuthenticatedTenant]

    def get(self, request):
        return Response({
            "valid": True,
            "claims": request.auth_claims
        }, status=status.HTTP_200_OK)


class EmpleadoViewSet(viewsets.ViewSet):
    """CRUD de Empleados (Acceso restringido a Administrador)."""
    permission_classes = [IsAdministrator]

    def list(self, request):
        repo = DjangoEmpleadoRepository()
        sede_id = request.query_params.get("id_sede")
        sede_param = int(sede_id) if sede_id else None
        empleados = repo.listar(id_sede=sede_param)
        data = [
            {
                "id_empleado": e.id_empleado,
                "id_sede": e.id_sede,
                "num_documento": e.num_documento,
                "nombre_completo": e.nombre_completo,
                "cargo": e.cargo,
                "correo": e.correo,
                "estado": e.estado.value
            }
            for e in empleados
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = EmpleadoSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = RegistrarEmpleadoDTO(**serializer.validated_data)
            res = service.registrar_empleado(dto)
            return Response(res.__dict__, status=status.HTTP_201_CREATED)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class UsuarioViewSet(viewsets.ViewSet):
    """Gestión de Usuarios y Roles (Acceso restringido a Administrador)."""
    permission_classes = [IsAdministrator]

    def list(self, request):
        repo = DjangoUsuarioRepository()
        usuarios = repo.listar()
        data = [
            {
                "id_usuario": u.id_usuario,
                "id_empleado": u.id_empleado,
                "nombre_usuario": u.nombre_usuario,
                "rol": u.rol.value,
                "estado": u.estado.value,
                "fecha_creacion": u.fecha_creacion.isoformat()
            }
            for u in usuarios
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = UsuarioSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = CrearUsuarioDTO(
                id_empleado=serializer.validated_data["id_empleado"],
                nombre_usuario=serializer.validated_data["nombre_usuario"],
                password_plana=serializer.validated_data["password"],
                rol=serializer.validated_data["rol"]
            )
            res = service.crear_usuario(dto)
            return Response(res.__dict__, status=status.HTTP_201_CREATED)
        except (EmpleadoNoEncontradoException, EmpleadoInactivoException) as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class AuditoriaViewSet(viewsets.ViewSet):
    """Consulta de logs forenses de auditoría (Acceso restringido a Auditor y Administrador)."""
    permission_classes = [IsAuditor]

    def list(self, request):
        repo = DjangoAuditoriaRepository()
        user_id = request.query_params.get("id_usuario")
        if user_id:
            auditorias = repo.listar_por_usuario(int(user_id))
        else:
            auditorias = repo.listar_recientes(100)

        data = [
            {
                "id_auditoria": a.id_auditoria,
                "id_usuario": a.id_usuario,
                "accion": a.accion.value,
                "objeto_consultado": a.objeto_consultado,
                "fecha_hora": a.fecha_hora.isoformat()
            }
            for a in auditorias
        ]
        return Response(data, status=status.HTTP_200_OK)
