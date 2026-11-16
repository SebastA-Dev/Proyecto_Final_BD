from django.apps import AppConfig

class PersistenceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'svc_reportes.infrastructure.persistence'
    label = 'reportes_persistence'
    verbose_name = 'Persistencia Reportes'
