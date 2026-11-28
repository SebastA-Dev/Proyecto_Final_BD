"""
Rutas HTML (Django Templates) para svc_identidad.
"""
from django.urls import path
from .views import identidad_ui_view

urlpatterns = [
    path('', identidad_ui_view, name='identidad-ui-home'),
    path('ui/', identidad_ui_view, name='identidad-ui'),
]
