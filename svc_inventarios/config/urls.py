"""
Configuración de URLs para svc_inventarios.
"""
from django.urls import include, path
from shared_kernel.infrastructure.django_middleware import make_health_view

urlpatterns = [
    path('health/', make_health_view('svc_inventarios', 'inventarios'), name='health'),
    path('api/v1/health/', make_health_view('svc_inventarios', 'inventarios'), name='api-health'),
    path('api/v1/', include('svc_inventarios.interfaces.api.urls')),
    path('', include('svc_inventarios.interfaces.ui.urls')),
]
