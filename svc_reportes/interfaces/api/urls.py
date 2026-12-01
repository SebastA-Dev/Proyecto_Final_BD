"""
Enrutamiento REST para la API de Reportes.
"""
from rest_framework.routers import DefaultRouter
from .views import (
    ReportesAdministrativosViewSet,
    ReportesInventariosViewSet,
    ReportesVentasViewSet,
)

router = DefaultRouter()
router.register(r'ventas', ReportesVentasViewSet, basename='reportes-ventas')
router.register(r'inventarios', ReportesInventariosViewSet, basename='reportes-inventarios')
router.register(r'administrativos', ReportesAdministrativosViewSet, basename='reportes-administrativos')

urlpatterns = router.urls
