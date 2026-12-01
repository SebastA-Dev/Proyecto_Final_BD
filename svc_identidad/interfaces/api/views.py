"""
Controladores REST (ViewSets y APIViews) para Identidad y Accesos.
"""
from datetime import datetime
import os

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from shared_kernel.infrastructure.rbac import method_table_permission, require_table_access
from ...application.dtos.identidad_dtos import (
    ActualizarEmpleadoDTO,
    ActualizarPerfilDTO,
    ActualizarUsuarioDTO,
    CambiarPasswordDTO,
    ConfirmarResetPasswordDTO,
    CrearUsuarioDTO,
    LoginDTO,
    RegistrarEmpleadoDTO,
)
from ...application.services.identidad_services import IdentidadApplicationService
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
from ...infrastructure.persistence.repositories import (
    DjangoAuditoriaRepository,
    DjangoEmpleadoRepository,
    DjangoPasswordResetRepository,
    DjangoRolRepository,
    DjangoSesionRepository,
    DjangoUsuarioRepository,
)
from ..middleware.auth import IsAuthenticatedTenant
from ..serializers.identidad_serializers import (
    ActualizarEmpleadoSerializer,
    ActualizarPerfilSerializer,
    ActualizarRolSerializer,
    ActualizarUsuarioSerializer,
    AsignarPoliticasRolSerializer,
    CambiarPasswordSerializer,
    ConfirmarResetPasswordSerializer,
    EmpleadoSerializer,
    LoginRequestSerializer,
    LogoutRequestSerializer,
    RefreshTokenRequestSerializer,
    RolSerializer,
    SolicitarResetPasswordSerializer,
    TokenResponseSerializer,
    UsuarioSerializer,
)

REFRESH_COOKIE_NAME = "refresh_token"


def _get_service() -> IdentidadApplicationService:
    return IdentidadApplicationService(
        empleado_repo=DjangoEmpleadoRepository(),
        usuario_repo=DjangoUsuarioRepository(),
        auditoria_repo=DjangoAuditoriaRepository(),
        sesion_repo=DjangoSesionRepository(),
        reset_repo=DjangoPasswordResetRepository(),
        rol_repo=DjangoRolRepository(),
    )


def _client_meta(request) -> tuple[str, str]:
    user_agent = request.headers.get("User-Agent", "")
    xff = request.headers.get("X-Forwarded-For", "")
    ip = xff.split(",")[0].strip() if xff else request.META.get("REMOTE_ADDR", "")
    return user_agent, ip


def _set_refresh_cookie(response: Response, refresh_token: str, max_age_hours: int) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=max_age_hours * 3600,
        httponly=True,
        samesite="Lax",
        secure=os.environ.get("AUTH_COOKIE_SECURE", "False") == "True",
        path="/",
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path="/", samesite="Lax")


def _paginate_optional(request, data: list):
    page_raw = request.query_params.get("page")
    if page_raw is None:
        return data
    page = max(1, int(page_raw))
    page_size = min(100, max(1, int(request.query_params.get("page_size", "20"))))
    start = (page - 1) * page_size
    end = start + page_size
    return {
        "count": len(data),
        "page": page,
        "page_size": page_size,
        "results": data[start:end],
    }


def _actor_id(request) -> int:
    claims = getattr(request, "auth_claims", None) or {}
    return int(claims.get("user_id") or 0)


class LoginAPIView(APIView):
    """POST /api/v1/auth/login/ - Autenticación y emisión de JWT + Refresh Token."""
    permission_classes = []

    def post(self, request):
        serializer = LoginRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        user_agent, ip = _client_meta(request)
        try:
            dto = LoginDTO(
                nombre_usuario=serializer.validated_data["nombre_usuario"],
                password_plana=serializer.validated_data["password"],
                tenant_id=serializer.validated_data.get("tenant_id", "default-tenant"),
            )
            result = service.autenticar(dto, user_agent=user_agent, ip_origen=ip)
            response_serializer = TokenResponseSerializer(result)
            resp = Response(response_serializer.data, status=status.HTTP_200_OK)
            if result.refresh_token:
                _set_refresh_cookie(resp, result.refresh_token, result.expires_in_hours)
            return resp
        except CredencialesInvalidasException as e:
            return Response({"error": str(e)}, status=status.HTTP_401_UNAUTHORIZED)
        except UsuarioBloqueadoException as e:
            return Response({"error": str(e)}, status=status.HTTP_403_FORBIDDEN)
        except Exception as e:
            return Response({"error": f"Error interno: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class RefreshTokenAPIView(APIView):
    """POST /api/v1/auth/refresh/ - Rota refresh token (body o cookie HttpOnly)."""
    permission_classes = []

    def post(self, request):
        serializer = RefreshTokenRequestSerializer(data=request.data or {})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        raw_refresh = (
            serializer.validated_data.get("refresh_token")
            or request.COOKIES.get(REFRESH_COOKIE_NAME, "")
        )
        service = _get_service()
        user_agent, ip = _client_meta(request)
        try:
            result = service.refrescar_sesion(raw_refresh, user_agent=user_agent, ip_origen=ip)
            resp = Response(TokenResponseSerializer(result).data, status=status.HTTP_200_OK)
            _set_refresh_cookie(resp, result.refresh_token, result.expires_in_hours)
            return resp
        except SesionInvalidaException as e:
            resp = Response({"error": str(e)}, status=status.HTTP_401_UNAUTHORIZED)
            _clear_refresh_cookie(resp)
            return resp
        except UsuarioBloqueadoException as e:
            resp = Response({"error": str(e)}, status=status.HTTP_403_FORBIDDEN)
            _clear_refresh_cookie(resp)
            return resp


class LogoutAPIView(APIView):
    """POST /api/v1/auth/logout/ - Revoca sesión actual y limpia cookie."""
    permission_classes = []

    def post(self, request):
        serializer = LogoutRequestSerializer(data=request.data or {})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        raw_refresh = (
            serializer.validated_data.get("refresh_token")
            or request.COOKIES.get(REFRESH_COOKIE_NAME, "")
        )
        service = _get_service()
        revoked = service.cerrar_sesion(raw_refresh)
        resp = Response({"logged_out": True, "revoked": revoked}, status=status.HTTP_200_OK)
        _clear_refresh_cookie(resp)
        return resp


class LogoutAllAPIView(APIView):
    """POST /api/v1/auth/logout-all/ - Revoca todas las sesiones del usuario autenticado."""
    permission_classes = [IsAuthenticatedTenant]

    def post(self, request):
        service = _get_service()
        count = service.cerrar_todas_las_sesiones(_actor_id(request))
        resp = Response({"logged_out_all": True, "revoked_count": count}, status=status.HTTP_200_OK)
        _clear_refresh_cookie(resp)
        return resp


class VerifyTokenAPIView(APIView):
    """GET /api/v1/auth/verify/ - Verifica validez del token y estado activo en BD."""
    permission_classes = [IsAuthenticatedTenant]

    def get(self, request):
        service = _get_service()
        uid = _actor_id(request)
        if not service.verificar_usuario_activo(uid):
            return Response(
                {"error": "Usuario o empleado inactivo o bloqueado."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        return Response({"valid": True, "claims": request.auth_claims}, status=status.HTTP_200_OK)


class MeProfileAPIView(APIView):
    """GET/PATCH /api/v1/auth/me/ - Consulta y actualiza el perfil propio."""
    permission_classes = [IsAuthenticatedTenant]

    def get(self, request):
        service = _get_service()
        tenant_id = getattr(request, "tenant_id", "default-tenant")
        try:
            perfil = service.obtener_perfil(_actor_id(request), tenant_id)
            return Response(perfil.__dict__, status=status.HTTP_200_OK)
        except (UsuarioNoEncontradoException, EmpleadoNoEncontradoException) as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)

    def patch(self, request):
        serializer = ActualizarPerfilSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        tenant_id = getattr(request, "tenant_id", "default-tenant")
        try:
            dto = ActualizarPerfilDTO(
                nombre_completo=serializer.validated_data.get("nombre_completo"),
                correo=serializer.validated_data.get("correo"),
            )
            perfil = service.actualizar_perfil(_actor_id(request), dto, tenant_id)
            return Response(perfil.__dict__, status=status.HTTP_200_OK)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ChangePasswordAPIView(APIView):
    """POST /api/v1/auth/change-password/ - Cambia contraseña propia y revoca sesiones."""
    permission_classes = [IsAuthenticatedTenant]

    def post(self, request):
        serializer = CambiarPasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = CambiarPasswordDTO(
                current_password=serializer.validated_data["current_password"],
                new_password=serializer.validated_data["new_password"],
            )
            service.cambiar_password(_actor_id(request), dto)
            resp = Response({"password_changed": True}, status=status.HTTP_200_OK)
            _clear_refresh_cookie(resp)
            return resp
        except CredencialesInvalidasException as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class PasswordResetRequestAPIView(APIView):
    """POST /api/v1/auth/password-reset/request/ - Solicita enlace de restablecimiento."""
    permission_classes = []

    def post(self, request):
        serializer = SolicitarResetPasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        service.solicitar_reset_password(serializer.validated_data["correo"])
        return Response(
            {
                "message": "Si el correo está asociado a una cuenta activa, recibirás instrucciones para restablecer tu contraseña."
            },
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmAPIView(APIView):
    """POST /api/v1/auth/password-reset/confirm/ - Confirma restablecimiento con token."""
    permission_classes = []

    def post(self, request):
        serializer = ConfirmarResetPasswordSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = ConfirmarResetPasswordDTO(
                token=serializer.validated_data["token"],
                new_password=serializer.validated_data["new_password"],
            )
            service.confirmar_reset_password(dto)
            return Response({"password_reset": True}, status=status.HTTP_200_OK)
        except TokenResetInvalidoException as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except UsuarioBloqueadoException as e:
            return Response({"error": str(e)}, status=status.HTTP_403_FORBIDDEN)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class EmpleadoViewSet(viewsets.ViewSet):
    """CRUD de Empleados (lectura Admin/Auditor, escritura Admin)."""
    permission_classes = [method_table_permission("identidad", "empleados")]

    def _serialize(self, e) -> dict:
        return {
            "id_empleado": e.id_empleado,
            "id_sede": e.id_sede,
            "num_documento": e.num_documento,
            "nombre_completo": e.nombre_completo,
            "cargo": e.cargo,
            "correo": e.correo,
            "estado": e.estado.value,
        }

    def list(self, request):
        repo = DjangoEmpleadoRepository()
        sede_id = request.query_params.get("id_sede")
        sede_param = int(sede_id) if sede_id else None
        estado = request.query_params.get("estado") or None
        search = request.query_params.get("search") or None
        empleados = repo.listar(id_sede=sede_param, estado=estado, search=search)
        data = [self._serialize(e) for e in empleados]
        return Response(_paginate_optional(request, data), status=status.HTTP_200_OK)

    def retrieve(self, request, pk=None):
        repo = DjangoEmpleadoRepository()
        empleado = repo.buscar_por_id(int(pk))
        if not empleado:
            return Response({"error": f"Empleado {pk} no encontrado."}, status=status.HTTP_404_NOT_FOUND)
        return Response(self._serialize(empleado), status=status.HTTP_200_OK)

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

    def partial_update(self, request, pk=None):
        serializer = ActualizarEmpleadoSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = ActualizarEmpleadoDTO(
                id_sede=serializer.validated_data.get("id_sede"),
                nombre_completo=serializer.validated_data.get("nombre_completo"),
                cargo=serializer.validated_data.get("cargo"),
                correo=serializer.validated_data.get("correo"),
                estado=serializer.validated_data.get("estado"),
            )
            res = service.actualizar_empleado(int(pk), dto, actor_id=_actor_id(request))
            return Response(res.__dict__, status=status.HTTP_200_OK)
        except EmpleadoNoEncontradoException as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class UsuarioViewSet(viewsets.ViewSet):
    """Gestión de Usuarios y Roles (lectura Admin/Auditor, escritura Admin)."""
    permission_classes = [method_table_permission("identidad", "usuarios")]

    def _serialize(self, u) -> dict:
        return {
            "id_usuario": u.id_usuario,
            "id_empleado": u.id_empleado,
            "nombre_usuario": u.nombre_usuario,
            "rol": u.rol.value,
            "estado": u.estado.value,
            "fecha_creacion": u.fecha_creacion.isoformat(),
        }

    def list(self, request):
        repo = DjangoUsuarioRepository()
        rol = request.query_params.get("rol") or None
        estado = request.query_params.get("estado") or None
        search = request.query_params.get("search") or None
        usuarios = repo.listar(rol=rol, estado=estado, search=search)
        data = [self._serialize(u) for u in usuarios]
        return Response(_paginate_optional(request, data), status=status.HTTP_200_OK)

    def retrieve(self, request, pk=None):
        repo = DjangoUsuarioRepository()
        usuario = repo.buscar_por_id(int(pk))
        if not usuario:
            return Response({"error": f"Usuario {pk} no encontrado."}, status=status.HTTP_404_NOT_FOUND)
        return Response(self._serialize(usuario), status=status.HTTP_200_OK)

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
                rol=serializer.validated_data["rol"],
            )
            res = service.crear_usuario(dto)
            return Response(res.__dict__, status=status.HTTP_201_CREATED)
        except (EmpleadoNoEncontradoException, EmpleadoInactivoException) as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, pk=None):
        serializer = ActualizarUsuarioSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = ActualizarUsuarioDTO(
                rol=serializer.validated_data.get("rol"),
                estado=serializer.validated_data.get("estado"),
                password_plana=serializer.validated_data.get("password"),
            )
            res = service.actualizar_usuario(int(pk), dto, actor_id=_actor_id(request))
            return Response(res.__dict__, status=status.HTTP_200_OK)
        except UsuarioNoEncontradoException as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except (OperacionNoPermitidaException, ValueError) as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=["post"], url_path="reset-password")
    def force_reset(self, request, pk=None):
        service = _get_service()
        try:
            service.forzar_reset_usuario(int(pk), actor_id=_actor_id(request))
            return Response({"reset_requested": True}, status=status.HTTP_200_OK)
        except (UsuarioNoEncontradoException, EmpleadoNoEncontradoException) as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)


class AuditoriaViewSet(viewsets.ViewSet):
    """Consulta de logs forenses de auditoría (Acceso restringido a Auditor y Administrador)."""
    permission_classes = [require_table_access("identidad", "auditoria_accesos", "SELECT")]

    def list(self, request):
        repo = DjangoAuditoriaRepository()
        user_id = request.query_params.get("id_usuario")
        accion = request.query_params.get("accion") or None
        objeto = request.query_params.get("objeto") or None
        fecha_desde_raw = request.query_params.get("fecha_desde")
        fecha_hasta_raw = request.query_params.get("fecha_hasta")
        try:
            fecha_desde = datetime.fromisoformat(fecha_desde_raw) if fecha_desde_raw else None
            fecha_hasta = datetime.fromisoformat(fecha_hasta_raw) if fecha_hasta_raw else None
        except ValueError:
            return Response(
                {"error": "Formato de fecha inválido (use ISO-8601)."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        limite = min(500, max(1, int(request.query_params.get("limite", "100"))))
        auditorias = repo.listar_recientes(
            limite=limite,
            id_usuario=int(user_id) if user_id else None,
            accion=accion,
            objeto=objeto,
            fecha_desde=fecha_desde,
            fecha_hasta=fecha_hasta,
        )

        data = [
            {
                "id_auditoria": a.id_auditoria,
                "id_usuario": a.id_usuario,
                "accion": a.accion.value,
                "objeto_consultado": a.objeto_consultado,
                "fecha_hora": a.fecha_hora.isoformat(),
            }
            for a in auditorias
        ]
        return Response(_paginate_optional(request, data), status=status.HTTP_200_OK)


class RolViewSet(viewsets.ViewSet):
    """Administración de roles RBAC y políticas por esquema y tabla."""
    permission_classes = [method_table_permission("identidad", "roles")]

    def _serialize(self, r) -> dict:
        return {
            "id_rol": r.id_rol,
            "codigo": r.codigo,
            "nombre": r.nombre,
            "descripcion": r.descripcion,
            "es_sistema": r.es_sistema,
            "estado": r.estado,
            "esquemas": r.esquemas,
            "tablas": [
                {
                    "esquema": t.esquema,
                    "tabla": t.tabla,
                    "puede_select": t.puede_select,
                    "puede_insert": t.puede_insert,
                    "puede_update": t.puede_update,
                    "puede_delete": t.puede_delete,
                }
                for t in r.tablas
            ],
        }

    def list(self, request):
        service = _get_service()
        roles = service.listar_roles()
        return Response([self._serialize(r) for r in roles], status=status.HTTP_200_OK)

    def retrieve(self, request, pk=None):
        service = _get_service()
        try:
            rol = service.obtener_rol(int(pk))
            return Response(self._serialize(rol), status=status.HTTP_200_OK)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)

    def create(self, request):
        serializer = RolSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        service = _get_service()
        try:
            rol = service.crear_rol(
                codigo=serializer.validated_data["codigo"],
                nombre=serializer.validated_data["nombre"],
                descripcion=serializer.validated_data.get("descripcion", ""),
                actor_id=_actor_id(request),
            )
            return Response(self._serialize(rol), status=status.HTTP_201_CREATED)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, pk=None):
        serializer = ActualizarRolSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        service = _get_service()
        try:
            rol = service.actualizar_rol(
                id_rol=int(pk),
                nombre=serializer.validated_data.get("nombre"),
                descripcion=serializer.validated_data.get("descripcion"),
                estado=serializer.validated_data.get("estado"),
                actor_id=_actor_id(request),
            )
            return Response(self._serialize(rol), status=status.HTTP_200_OK)
        except OperacionNoPermitidaException as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)

    def destroy(self, request, pk=None):
        service = _get_service()
        try:
            service.eliminar_rol(int(pk), actor_id=_actor_id(request))
            return Response({"deleted": True}, status=status.HTTP_200_OK)
        except OperacionNoPermitidaException as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=True, methods=["put"], url_path="politicas")
    def set_politicas(self, request, pk=None):
        serializer = AsignarPoliticasRolSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        service = _get_service()
        try:
            rol = service.asignar_politicas_rol(
                id_rol=int(pk),
                esquemas=serializer.validated_data["esquemas"],
                tablas=serializer.validated_data.get("tablas", []),
                actor_id=_actor_id(request),
            )
            return Response(self._serialize(rol), status=status.HTTP_200_OK)
        except OperacionNoPermitidaException as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except ValueError as e:
            msg = str(e)
            code = status.HTTP_404_NOT_FOUND if "no encontrado" in msg.lower() else status.HTTP_400_BAD_REQUEST
            return Response({"error": msg}, status=code)


class EsquemaCatalogoViewSet(viewsets.ViewSet):
    """Catálogo jerárquico de esquemas y tablas disponibles para configurar RBAC."""
    permission_classes = [require_table_access("identidad", "roles", "SELECT")]

    def list(self, request):
        service = _get_service()
        return Response(service.listar_esquemas_catalogo(), status=status.HTTP_200_OK)
