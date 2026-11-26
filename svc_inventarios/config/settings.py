"""
Django settings para svc_inventarios.
Arquitectura DDD - SaaS Multi-tenant.
Esquema de BD asignado: inventarios.
"""
import os
from pathlib import Path

from shared_kernel.infrastructure.db_config import build_database_config

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'django-insecure-inventarios-secret-2026')
DEBUG = os.environ.get('DJANGO_DEBUG', 'True') == 'True'
ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'rest_framework',
    'svc_inventarios.infrastructure.persistence.apps.PersistenceConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'shared_kernel.infrastructure.django_middleware.UnifiedTenantAuthMiddleware',
]

ROOT_URLCONF = 'svc_inventarios.config.urls'

WSGI_APPLICATION = 'svc_inventarios.config.wsgi.application'
ASGI_APPLICATION = 'svc_inventarios.config.asgi.application'

DATABASES = {
    'default': build_database_config('inventarios')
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
