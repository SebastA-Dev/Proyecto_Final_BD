"""
Configuración de URLs base para svc_ventas.
"""
from django.urls import path, include

urlpatterns = [
    path('api/v1/', include('svc_ventas.interfaces.api.urls')),
]
