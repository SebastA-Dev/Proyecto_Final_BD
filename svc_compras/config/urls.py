"""
Configuración de URLs base para svc_compras.
"""
from django.urls import include, path
from shared_kernel.infrastructure.django_middleware import make_health_view

urlpatterns = [
    path('health/', make_health_view('svc_compras', 'compras'), name='health'),
    path('api/v1/health/', make_health_view('svc_compras', 'compras'), name='api-health'),
    path('api/v1/', include('svc_compras.interfaces.api.urls')),
    path('', include('svc_compras.interfaces.ui.urls')),
]
