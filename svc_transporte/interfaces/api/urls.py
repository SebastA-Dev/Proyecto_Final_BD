"""
Rutas de API REST para Logística y Transporte.
"""
from django.urls import path
from .views import (
    EmpresaTransporteViewSet, VehiculoViewSet,
    ConductorViewSet, DespachoViewSet
)

urlpatterns = [
    # Empresas
    path('empresas/', EmpresaTransporteViewSet.as_view({'get': 'list', 'post': 'create'}), name='empresas-list'),
    path('empresas/<int:pk>/', EmpresaTransporteViewSet.as_view({'patch': 'partial_update', 'delete': 'destroy'}), name='empresas-detail'),

    # Vehículos
    path('vehiculos/', VehiculoViewSet.as_view({'get': 'list', 'post': 'create'}), name='vehiculos-list'),
    path('vehiculos/<int:pk>/', VehiculoViewSet.as_view({'patch': 'partial_update', 'delete': 'destroy'}), name='vehiculos-detail'),

    # Conductores
    path('conductores/', ConductorViewSet.as_view({'get': 'list', 'post': 'create'}), name='conductores-list'),
    path('conductores/<int:pk>/', ConductorViewSet.as_view({'patch': 'partial_update', 'delete': 'destroy'}), name='conductores-detail'),

    # Despachos
    path('despachos/', DespachoViewSet.as_view({'get': 'list', 'post': 'create'}), name='despachos-list'),
    path('despachos/<str:pk>/', DespachoViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update', 'delete': 'destroy'}), name='despachos-detail'),
]
