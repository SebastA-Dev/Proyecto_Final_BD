"""
Configuración de URLs base para svc_reportes.
"""
from django.urls import path, include

urlpatterns = [
    path('api/v1/', include('svc_reportes.interfaces.api.urls')),
]
