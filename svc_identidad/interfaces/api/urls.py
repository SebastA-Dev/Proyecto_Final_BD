"""
Rutas de API REST para Identidad y Accesos.
"""
from django.urls import path
from .views import (
    LoginAPIView, VerifyTokenAPIView,
    EmpleadoViewSet, UsuarioViewSet, AuditoriaViewSet
)

urlpatterns = [
    # Autenticación
    path('auth/login/', LoginAPIView.as_view(), name='login'),
    path('auth/verify/', VerifyTokenAPIView.as_view(), name='verify-token'),

    # Empleados
    path('empleados/', EmpleadoViewSet.as_view({'get': 'list', 'post': 'create'}), name='empleados-list'),

    # Usuarios
    path('usuarios/', UsuarioViewSet.as_view({'get': 'list', 'post': 'create'}), name='usuarios-list'),

    # Auditoría
    path('auditoria/', AuditoriaViewSet.as_view({'get': 'list'}), name='auditoria-list'),
]
