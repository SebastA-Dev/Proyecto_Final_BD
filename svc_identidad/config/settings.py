"""
Django settings para svc_identidad.
Arquitectura DDD - SaaS Multi-tenant.
Esquema de BD asignado: identidad.
"""
import os
import sys
from pathlib import Path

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

if 'pytest' in sys.modules or os.environ.get('DJANGO_TEST') == 'True':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': ':memory:',
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.environ.get('DB_NAME', 'ProyectoBD'),
            'USER': os.environ.get('DB_USER', 'postgres'),
            'PASSWORD': os.environ.get('DB_PASSWORD', 'postgres'),
            'HOST': os.environ.get('DB_HOST', 'localhost'),
            'PORT': os.environ.get('DB_PORT', '5432'),
            'OPTIONS': {
                'options': '-c search_path=identidad,public'
            }
        }
    }

REST_FRAMEWORK = {
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
    ],
}

LANGUAGE_CODE = 'es-co'
TIME_ZONE = 'America/Bogota'
USE_I18N = True
USE_TZ = True
