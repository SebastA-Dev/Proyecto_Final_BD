"""
Rutas HTML (Django Templates) para svc_catalogo.
"""
from django.urls import path
from .views import catalogo_ui_view

urlpatterns = [
    path('', catalogo_ui_view, name='catalogo-ui-home'),
    path('ui/', catalogo_ui_view, name='catalogo-ui'),
]
