"""
Configuración de URLs para svc_inventarios.
"""
from django.urls import path, include

urlpatterns = [
    path('api/v1/', include('svc_inventarios.interfaces.api.urls')),
]
