"""
Configuración de URLs para svc_catalogo.
"""
from django.urls import path, include

urlpatterns = [
    path('api/v1/', include('svc_catalogo.interfaces.api.urls')),
]
