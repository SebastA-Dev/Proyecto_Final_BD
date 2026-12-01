"""
Rutas de API REST para Identidad y Accesos.
"""
from django.urls import path
from .views import (
    AuditoriaViewSet,
    ChangePasswordAPIView,
    EmpleadoViewSet,
    EsquemaCatalogoViewSet,
    LoginAPIView,
    LogoutAllAPIView,
    LogoutAPIView,
    MeProfileAPIView,
    PasswordResetConfirmAPIView,
    PasswordResetRequestAPIView,
    RefreshTokenAPIView,
    RolViewSet,
    UsuarioViewSet,
    VerifyTokenAPIView,
)

urlpatterns = [
    # Autenticación y sesiones
    path('auth/login/', LoginAPIView.as_view(), name='login'),
    path('auth/refresh/', RefreshTokenAPIView.as_view(), name='refresh-token'),
    path('auth/logout/', LogoutAPIView.as_view(), name='logout'),
    path('auth/logout-all/', LogoutAllAPIView.as_view(), name='logout-all'),
    path('auth/verify/', VerifyTokenAPIView.as_view(), name='verify-token'),

    # Perfil y recuperación de contraseña
    path('auth/me/', MeProfileAPIView.as_view(), name='me-profile'),
    path('auth/change-password/', ChangePasswordAPIView.as_view(), name='change-password'),
    path('auth/password-reset/request/', PasswordResetRequestAPIView.as_view(), name='password-reset-request'),
    path('auth/password-reset/confirm/', PasswordResetConfirmAPIView.as_view(), name='password-reset-confirm'),

    # Empleados
    path('empleados/', EmpleadoViewSet.as_view({'get': 'list', 'post': 'create'}), name='empleados-list'),
    path('empleados/<int:pk>/', EmpleadoViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update'}), name='empleados-detail'),

    # Usuarios
    path('usuarios/', UsuarioViewSet.as_view({'get': 'list', 'post': 'create'}), name='usuarios-list'),
    path('usuarios/<int:pk>/', UsuarioViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update'}), name='usuarios-detail'),
    path('usuarios/<int:pk>/reset-password/', UsuarioViewSet.as_view({'post': 'force_reset'}), name='usuarios-reset-password'),

    # Roles y políticas RBAC (Esquemas + Tablas)
    path('roles/', RolViewSet.as_view({'get': 'list', 'post': 'create'}), name='roles-list'),
    path('roles/<int:pk>/', RolViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update', 'delete': 'destroy'}), name='roles-detail'),
    path('roles/<int:pk>/politicas/', RolViewSet.as_view({'put': 'set_politicas'}), name='roles-politicas'),
    path('esquemas/', EsquemaCatalogoViewSet.as_view({'get': 'list'}), name='esquemas-list'),

    # Auditoría
    path('auditoria/', AuditoriaViewSet.as_view({'get': 'list'}), name='auditoria-list'),
]
