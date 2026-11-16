from django.apps import AppConfig

class PersistenceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'svc_terceros.infrastructure.persistence'
    label = 'terceros_persistence'
