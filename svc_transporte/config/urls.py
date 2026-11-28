"""
Configuración de URLs para svc_transporte.
"""
from django.urls import include, path
from shared_kernel.infrastructure.django_middleware import make_health_view

urlpatterns = [
    path('health/', make_health_view('svc_transporte', 'transporte'), name='health'),
    path('api/v1/health/', make_health_view('svc_transporte', 'transporte'), name='api-health'),
    path('api/v1/', include('svc_transporte.interfaces.api.urls')),
    path('', include('svc_transporte.interfaces.ui.urls')),
]
