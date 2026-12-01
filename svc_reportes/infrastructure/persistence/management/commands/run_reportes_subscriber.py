"""Comando Django para ejecutar el suscriptor único de reportes en Redis Pub/Sub."""
from django.core.management.base import BaseCommand

from svc_reportes.infrastructure.messaging.subscriber import ReportesPubSubSubscriber


class Command(BaseCommand):
    help = "Inicia el suscriptor Redis Pub/Sub de svc_reportes en el canal reportes:cambios."

    def handle(self, *args, **options):
        subscriber = ReportesPubSubSubscriber()
        self.stdout.write(
            self.style.SUCCESS(f"Escuchando eventos Pub/Sub en {subscriber.CHANNEL}...")
        )
        subscriber.run_forever()
