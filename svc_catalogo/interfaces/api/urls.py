"""
Rutas de API REST para Catálogo de Productos.
"""
from django.urls import path
from .views import PaisViewSet, CategoriaViewSet, ProductoViewSet

urlpatterns = [
    # Países
    path('paises/', PaisViewSet.as_view({'get': 'list', 'post': 'create'}), name='paises-list'),

    # Categorías
    path('categorias/', CategoriaViewSet.as_view({'get': 'list', 'post': 'create'}), name='categorias-list'),

    # Productos
    path('productos/', ProductoViewSet.as_view({'get': 'list', 'post': 'create'}), name='productos-list'),
    path('productos/<str:pk>/', ProductoViewSet.as_view({'get': 'retrieve'}), name='productos-detail'),
]
