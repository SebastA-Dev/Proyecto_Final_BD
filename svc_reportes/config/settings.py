"""
Django settings base para svc_reportes
Arquitectura DDD - SaaS Multi-tenant
Esquema de BD asignado: reportes (con federación opcional a los 8 servicios restantes)
"""
import os
from pathlib import Path

from shared_kernel.infrastructure.db_config import build_database_config, is_testing

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'django-insecure-scaffolding-svc_reportes')
DEBUG = os.environ.get('DJANGO_DEBUG', 'True') == 'True'
ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'rest_framework',
    'svc_reportes.infrastructure.persistence.apps.PersistenceConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'shared_kernel.infrastructure.django_middleware.UnifiedTenantAuthMiddleware',
]

ROOT_URLCONF = 'svc_reportes.config.urls'

TEMPLATES = []
WSGI_APPLICATION = 'svc_reportes.config.wsgi.application'
ASGI_APPLICATION = 'svc_reportes.config.asgi.application'

DATABASES = {
    'default': build_database_config('reportes', 'DATABASE_URL')
}

if not is_testing():
    _FEDERATED_DB_ENVS = {
        'infraestructura': 'INFRAESTRUCTURA_DB_URL',
        'catalogo': 'CATALOGO_DB_URL',
        'terceros': 'TERCEROS_DB_URL',
        'transporte': 'TRANSPORTE_DB_URL',
        'compras': 'COMPRAS_DB_URL',
        'inventarios': 'INVENTARIOS_DB_URL',
        'ventas': 'VENTAS_DB_URL',
        'identidad': 'IDENTIDAD_DB_URL',
    }
    for _alias, _env_var in _FEDERATED_DB_ENVS.items():
        if os.environ.get(_env_var, '').strip():
            DATABASES[_alias] = build_database_config(_alias, _env_var, schema_override=_alias)

REST_FRAMEWORK = {
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
    ],
}

USE_X_FORWARDED_HOST = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

LANGUAGE_CODE = 'es-co'
TIME_ZONE = 'America/Bogota'
USE_I18N = True
USE_TZ = True
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
