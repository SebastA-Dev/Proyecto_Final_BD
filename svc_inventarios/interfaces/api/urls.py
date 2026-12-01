"""
Rutas de API REST para Inventarios y Transferencias.
"""
from django.urls import path
from .views import (
    InventarioViewSet, ReservarStockAPIView,
    LiberarStockAPIView, TransferenciaViewSet, AjusteViewSet
)

urlpatterns = [
    # Inventario
    path('inventarios/', InventarioViewSet.as_view({'get': 'list', 'post': 'create'}), name='inventarios-list'),
    path('inventarios/<int:id_sede>/<int:id_almacen>/<int:id_producto>/', InventarioViewSet.as_view({'patch': 'partial_update', 'delete': 'destroy'}), name='inventarios-detail'),
    path('inventarios/reservar/', ReservarStockAPIView.as_view(), name='inventarios-reservar'),
    path('inventarios/liberar/', LiberarStockAPIView.as_view(), name='inventarios-liberar'),

    # Transferencias
    path('transferencias/', TransferenciaViewSet.as_view({'get': 'list', 'post': 'create'}), name='transferencias-list'),
    path('transferencias/<str:pk>/', TransferenciaViewSet.as_view({'patch': 'partial_update', 'delete': 'destroy'}), name='transferencias-detail'),

    # Ajustes
    path('ajustes/', AjusteViewSet.as_view({'get': 'list', 'post': 'create'}), name='ajustes-list'),
]
