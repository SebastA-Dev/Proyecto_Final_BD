"""
Configuración de URLs para svc_terceros.
"""
from django.urls import path, include

urlpatterns = [
    path('api/v1/', include('svc_terceros.interfaces.api.urls')),
]
