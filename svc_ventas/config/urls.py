"""
Configuración de URLs base para svc_ventas.
"""
from django.urls import include, path
from shared_kernel.infrastructure.django_middleware import make_health_view

urlpatterns = [
    path('health/', make_health_view('svc_ventas', 'ventas'), name='health'),
    path('api/v1/health/', make_health_view('svc_ventas', 'ventas'), name='api-health'),
    path('api/v1/', include('svc_ventas.interfaces.api.urls')),
    path('', include('svc_ventas.interfaces.ui.urls')),
]
