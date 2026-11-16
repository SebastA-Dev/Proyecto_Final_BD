from django.apps import AppConfig

class PersistenceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'svc_identidad.infrastructure.persistence'
    label = 'identidad_persistence'
