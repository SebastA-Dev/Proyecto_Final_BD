"""
Configuración de URLs para svc_transporte.
"""
from django.urls import path, include

urlpatterns = [
    path('api/v1/', include('svc_transporte.interfaces.api.urls')),
]
