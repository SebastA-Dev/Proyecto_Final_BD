"""
Configuración de URLs para svc_infraestructura.
"""
from django.urls import path, include

urlpatterns = [
    path('api/v1/', include('svc_infraestructura.interfaces.api.urls')),
]
