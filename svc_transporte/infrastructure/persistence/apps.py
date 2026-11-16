from django.apps import AppConfig

class PersistenceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'svc_transporte.infrastructure.persistence'
    label = 'transporte_persistence'
