"""
Rutas HTML (Django Templates) para svc_inventarios.
"""
from django.urls import path
from .views import inventarios_ui_view

urlpatterns = [
    path('', inventarios_ui_view, name='inventarios-ui-home'),
    path('ui/', inventarios_ui_view, name='inventarios-ui'),
]
