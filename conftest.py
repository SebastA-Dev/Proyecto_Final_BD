"""Configuración global de fixtures para pruebas de microservicios (pytest-django)."""
import pytest
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'svc_identidad.config.settings')
django.setup()

@pytest.fixture
def tenant_context():
    """Fixture estándar para simular contexto de inquilino (Tenant) en pruebas multi-tenant."""
    return {
        'tenant_id': 'tenant-test-001',
        'sede_id': 1
    }
