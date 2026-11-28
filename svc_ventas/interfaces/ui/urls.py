"""
Rutas HTML (Django Templates) para svc_ventas.
"""
from django.urls import path
from .views import ventas_ui_view

urlpatterns = [
    path('', ventas_ui_view, name='ventas-ui-home'),
    path('ui/', ventas_ui_view, name='ventas-ui'),
]
