"""
Enrutamiento REST para la API de Ventas.
"""
from rest_framework.routers import DefaultRouter
from .views import PedidoVentaViewSet, PagoViewSet, DevolucionViewSet

router = DefaultRouter()
router.register(r'pedidos', PedidoVentaViewSet, basename='pedidos')
router.register(r'pagos', PagoViewSet, basename='pagos')
router.register(r'devoluciones', DevolucionViewSet, basename='devoluciones')

urlpatterns = router.urls
