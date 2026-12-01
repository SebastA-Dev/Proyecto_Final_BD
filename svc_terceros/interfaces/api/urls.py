"""
Rutas de API REST para Gestión de Terceros.
"""
from django.urls import path
from .views import (
    ProveedorViewSet, ProductoProveedorViewSet,
    SegmentoClienteViewSet, ClienteViewSet, DireccionClienteViewSet
)

urlpatterns = [
    # Proveedores
    path('proveedores/', ProveedorViewSet.as_view({'get': 'list', 'post': 'create'}), name='proveedores-list'),
    path('proveedores/<int:pk>/', ProveedorViewSet.as_view({'patch': 'partial_update', 'delete': 'destroy'}), name='proveedores-detail'),
    path('proveedores/productos/', ProductoProveedorViewSet.as_view({'get': 'list', 'post': 'create'}), name='prod-prov-list'),

    # Segmentos
    path('segmentos/', SegmentoClienteViewSet.as_view({'get': 'list', 'post': 'create'}), name='segmentos-list'),

    # Clientes
    path('clientes/', ClienteViewSet.as_view({'get': 'list', 'post': 'create'}), name='clientes-list'),
    path('clientes/<int:pk>/', ClienteViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update', 'delete': 'destroy'}), name='clientes-detail'),

    # Direcciones
    path('direcciones/', DireccionClienteViewSet.as_view({'get': 'list', 'post': 'create'}), name='direcciones-list'),
]
