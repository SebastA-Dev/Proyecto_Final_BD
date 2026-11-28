"""
Configuración de URLs base para svc_reportes.
"""
from django.urls import include, path
from shared_kernel.infrastructure.django_middleware import make_health_view

urlpatterns = [
    path('health/', make_health_view('svc_reportes', 'reportes'), name='health'),
    path('api/v1/health/', make_health_view('svc_reportes', 'reportes'), name='api-health'),
    path('api/v1/', include('svc_reportes.interfaces.api.urls')),
    path('', include('svc_reportes.interfaces.ui.urls')),
]
