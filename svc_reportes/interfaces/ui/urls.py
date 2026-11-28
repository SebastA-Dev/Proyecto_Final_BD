"""
Rutas HTML (Django Templates) para svc_reportes.
"""
from django.urls import path
from .views import reportes_ui_view

urlpatterns = [
    path('', reportes_ui_view, name='reportes-ui-home'),
    path('ui/', reportes_ui_view, name='reportes-ui'),
]
