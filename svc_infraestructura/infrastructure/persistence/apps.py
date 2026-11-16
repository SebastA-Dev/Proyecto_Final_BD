from django.apps import AppConfig

class PersistenceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'svc_infraestructura.infrastructure.persistence'
    label = 'infraestructura_persistence'
