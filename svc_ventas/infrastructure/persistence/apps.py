from django.apps import AppConfig

class PersistenceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'svc_ventas.infrastructure.persistence'
    label = 'ventas_persistence'
    verbose_name = 'Persistencia Ventas'
