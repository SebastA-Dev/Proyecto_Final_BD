"""
Rutas de API REST para Infraestructura y Sedes.
"""
from django.urls import path
from .views import (
    SedeViewSet, HorarioOperacionViewSet,
    AlmacenViewSet, UbicacionAlmacenViewSet
)

urlpatterns = [
    # Sedes
    path('sedes/', SedeViewSet.as_view({'get': 'list', 'post': 'create'}), name='sedes-list'),
    path('sedes/<int:pk>/', SedeViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update', 'delete': 'destroy'}), name='sedes-detail'),

    # Horarios
    path('horarios/', HorarioOperacionViewSet.as_view({'get': 'list', 'post': 'create'}), name='horarios-list'),

    # Almacenes
    path('almacenes/', AlmacenViewSet.as_view({'get': 'list', 'post': 'create'}), name='almacenes-list'),
    path('almacenes/<int:pk>/', AlmacenViewSet.as_view({'patch': 'partial_update', 'delete': 'destroy'}), name='almacenes-detail'),

    # Ubicaciones / Slotting
    path('ubicaciones/', UbicacionAlmacenViewSet.as_view({'get': 'list', 'post': 'create'}), name='ubicaciones-list'),
]
