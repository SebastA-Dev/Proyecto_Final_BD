"""
Configuración de URLs para svc_identidad.
"""
from django.urls import include, path
from shared_kernel.infrastructure.django_middleware import make_health_view

urlpatterns = [
    path('health/', make_health_view('svc_identidad', 'identidad'), name='health'),
    path('api/v1/health/', make_health_view('svc_identidad', 'identidad'), name='api-health'),
    path('api/v1/', include('svc_identidad.interfaces.api.urls')),
    path('', include('svc_identidad.interfaces.ui.urls')),
]
