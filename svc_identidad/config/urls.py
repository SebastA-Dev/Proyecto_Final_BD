"""
Configuración de URLs para svc_identidad.
"""
from django.urls import path, include

urlpatterns = [
    path('api/v1/', include('svc_identidad.interfaces.api.urls')),
]
