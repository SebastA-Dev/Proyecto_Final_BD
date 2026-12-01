"""
Rutas de API REST para Catálogo de Productos.
"""
from django.urls import path
from .views import PaisViewSet, CategoriaViewSet, ProductoViewSet

urlpatterns = [
    # Países
    path('paises/', PaisViewSet.as_view({'get': 'list', 'post': 'create'}), name='paises-list'),
    path('paises/<int:pk>/', PaisViewSet.as_view({'patch': 'partial_update', 'delete': 'destroy'}), name='paises-detail'),

    # Categorías
    path('categorias/', CategoriaViewSet.as_view({'get': 'list', 'post': 'create'}), name='categorias-list'),
    path('categorias/<int:pk>/', CategoriaViewSet.as_view({'patch': 'partial_update', 'delete': 'destroy'}), name='categorias-detail'),

    # Productos
    path('productos/', ProductoViewSet.as_view({'get': 'list', 'post': 'create'}), name='productos-list'),
    path('productos/<str:pk>/', ProductoViewSet.as_view({'get': 'retrieve', 'patch': 'partial_update', 'delete': 'destroy'}), name='productos-detail'),
]
