"""
Rutas HTML (Django Templates) para svc_terceros.
"""
from django.urls import path
from .views import terceros_ui_view

urlpatterns = [
    path('', terceros_ui_view, name='terceros-ui-home'),
    path('ui/', terceros_ui_view, name='terceros-ui'),
]
