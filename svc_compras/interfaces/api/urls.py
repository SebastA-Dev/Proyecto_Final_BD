"""
Rutas de API REST para Compras y Abastecimiento.
"""
from django.urls import path
from .views import OrdenCompraViewSet, RecepcionCompraViewSet

urlpatterns = [
    # Órdenes de compra
    path('ordenes/', OrdenCompraViewSet.as_view({'get': 'list', 'post': 'create'}), name='ordenes-list'),
    path('ordenes/<str:pk>/', OrdenCompraViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update', 'delete': 'destroy'}), name='ordenes-detail'),

    # Recepciones
    path('recepciones/', RecepcionCompraViewSet.as_view({'get': 'list', 'post': 'create'}), name='recepciones-list'),
    path('recepciones/<str:pk>/', RecepcionCompraViewSet.as_view({'patch': 'partial_update', 'delete': 'destroy'}), name='recepciones-detail'),
]
