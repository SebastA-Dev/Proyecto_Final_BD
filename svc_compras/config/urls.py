"""
Configuración de URLs base para svc_compras
"""
from django.urls import path, include

urlpatterns = [
    path('api/v1/', include('svc_compras.interfaces.api.urls')),
]
