"""
Enrutamiento REST para la API de Reportes.
"""
from rest_framework.routers import DefaultRouter
from .views import ReportesVentasViewSet, ReportesInventariosViewSet

router = DefaultRouter()
router.register(r'ventas', ReportesVentasViewSet, basename='reportes-ventas')
router.register(r'inventarios', ReportesInventariosViewSet, basename='reportes-inventarios')

urlpatterns = router.urls
