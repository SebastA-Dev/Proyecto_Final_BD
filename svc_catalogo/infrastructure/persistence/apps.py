from django.apps import AppConfig

class PersistenceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'svc_catalogo.infrastructure.persistence'
    label = 'catalogo_persistence'
