from django.apps import AppConfig

class PersistenceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'svc_compras.infrastructure.persistence'
    label = 'compras_persistence'
