"""
Rutas HTML (Django Templates) para svc_compras.
"""
from django.urls import path
from .views import compras_ui_view

urlpatterns = [
    path('', compras_ui_view, name='compras-ui-home'),
    path('ui/', compras_ui_view, name='compras-ui'),
]
