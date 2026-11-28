"""
Rutas HTML (Django Templates) para svc_infraestructura.
"""
from django.urls import path
from .views import infraestructura_ui_view

urlpatterns = [
    path('', infraestructura_ui_view, name='infraestructura-ui-home'),
    path('ui/', infraestructura_ui_view, name='infraestructura-ui'),
]
