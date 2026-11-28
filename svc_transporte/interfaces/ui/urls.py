"""
Rutas HTML (Django Templates) para svc_transporte.
"""
from django.urls import path
from .views import transporte_ui_view

urlpatterns = [
    path('', transporte_ui_view, name='transporte-ui-home'),
    path('ui/', transporte_ui_view, name='transporte-ui'),
]
