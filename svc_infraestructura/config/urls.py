"""
Configuración de URLs para svc_infraestructura.
"""
from django.urls import include, path
from shared_kernel.infrastructure.django_middleware import make_health_view

urlpatterns = [
    path('health/', make_health_view('svc_infraestructura', 'infraestructura'), name='health'),
    path('api/v1/health/', make_health_view('svc_infraestructura', 'infraestructura'), name='api-health'),
    path('api/v1/', include('svc_infraestructura.interfaces.api.urls')),
    path('', include('svc_infraestructura.interfaces.ui.urls')),
]
