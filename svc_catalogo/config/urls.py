"""
Configuración de URLs para svc_catalogo.
"""
from django.urls import include, path
from shared_kernel.infrastructure.django_middleware import make_health_view

urlpatterns = [
    path('health/', make_health_view('svc_catalogo', 'catalogo'), name='health'),
    path('api/v1/health/', make_health_view('svc_catalogo', 'catalogo'), name='api-health'),
    path('api/v1/', include('svc_catalogo.interfaces.api.urls')),
    path('', include('svc_catalogo.interfaces.ui.urls')),
]
