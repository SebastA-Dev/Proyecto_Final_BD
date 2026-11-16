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

    # Vehículos
    path('vehiculos/', VehiculoViewSet.as_view({'get': 'list', 'post': 'create'}), name='vehiculos-list'),

    # Conductores
    path('conductores/', ConductorViewSet.as_view({'get': 'list', 'post': 'create'}), name='conductores-list'),

    # Despachos
    path('despachos/', DespachoViewSet.as_view({'get': 'list', 'post': 'create'}), name='despachos-list'),
    path('despachos/<str:pk>/', DespachoViewSet.as_view({'get': 'retrieve'}), name='despachos-detail'),
]
