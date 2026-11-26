"""
Django settings para svc_identidad.
Arquitectura DDD - SaaS Multi-tenant.
Esquema de BD asignado: identidad.
"""
import os
from pathlib import Path

from shared_kernel.infrastructure.db_config import build_database_config, is_testing

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'django-insecure-identidad-secret-2026')
DEBUG = os.environ.get('DJANGO_DEBUG', 'True') == 'True'
ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'rest_framework',
    'svc_identidad.infrastructure.persistence.apps.PersistenceConfig',
]

if is_testing():
    INSTALLED_APPS += [
        'svc_infraestructura.infrastructure.persistence.apps.PersistenceConfig',
        'svc_catalogo.infrastructure.persistence.apps.PersistenceConfig',
        'svc_terceros.infrastructure.persistence.apps.PersistenceConfig',
        'svc_transporte.infrastructure.persistence.apps.PersistenceConfig',
        'svc_inventarios.infrastructure.persistence.apps.PersistenceConfig',
        'svc_compras.infrastructure.persistence.apps.PersistenceConfig',
        'svc_ventas.infrastructure.persistence.apps.PersistenceConfig',
        'svc_reportes.infrastructure.persistence.apps.PersistenceConfig',
    ]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'svc_identidad.interfaces.middleware.auth.TenantAndAuthContextMiddleware',
]

ROOT_URLCONF = 'svc_identidad.config.urls'

WSGI_APPLICATION = 'svc_identidad.config.wsgi.application'
ASGI_APPLICATION = 'svc_identidad.config.asgi.application'

DATABASES = {
    'default': build_database_config('identidad')
}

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
