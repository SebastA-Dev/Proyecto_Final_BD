"""
Suscriptor único del canal Pub/Sub `reportes:cambios` dentro de svc_reportes.

Cuando cualquier microservicio operativo publica un evento de mutación en Redis
Pub/Sub, este suscriptor:
1. Registra la notificación en el historial administrativo de refrescos.
2. Ejecuta en PostgreSQL `reportes.fn_refrescar_vistas_administrativas(...)` para
   mantener actualizadas las vistas materializadas administrativas y su bitácora.
3. Invalida cualquier caché de KPIs en svc_reportes.
"""
from __future__ import annotations

import logging
import threading
import time
import uuid
from collections import deque
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List, Optional

from django.core.cache import cache
from django.db import connection
from shared_kernel.infrastructure.redis_pubsub import (
    REPORTES_PUBSUB_CHANNEL,
    RedisReportesEventBus,
    ReporteChangeEvent,
    get_reportes_event_bus,
)

logger = logging.getLogger(__name__)

_HISTORY_LOCK = threading.Lock()
_LOCAL_REFRESH_HISTORY: Deque[Dict[str, Any]] = deque(maxlen=200)


class ReportesPubSubSubscriber:
    """Consumidor único de eventos de cambio para mantener sincronizado reportes."""

    CHANNEL = REPORTES_PUBSUB_CHANNEL

    def handle_event(self, event: ReporteChangeEvent) -> Dict[str, Any]:
        record: Dict[str, Any] = {
            "id_evento": str(uuid.uuid4()),
            "servicio": event.servicio,
            "esquema_origen": event.servicio.replace("svc_", ""),
            "tabla_origen": event.entidad,
            "operacion": event.operacion,
            "recurso": event.recurso,
            "tenant_id": event.tenant_id,
            "id_sede": event.id_sede,
            "fecha_disparo": event.timestamp or datetime.now(timezone.utc).isoformat(),
            "origen": event.origen,
            "estado": "PROCESADO",
        }

        with _HISTORY_LOCK:
            _LOCAL_REFRESH_HISTORY.appendleft(record)

        self._invalidate_cache()
        self._refresh_postgres_views(record)
        return record

    @staticmethod
    def _invalidate_cache() -> None:
        try:
            cache.clear()
        except Exception as exc:
            logger.debug("No se pudo limpiar cache Django: %s", exc)

    @staticmethod
    def _refresh_postgres_views(record: Dict[str, Any]) -> None:
        if connection.vendor != "postgresql":
            return
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT reportes.fn_refrescar_vistas_administrativas(%s, %s, %s);",
                    [
                        record["esquema_origen"][:40],
                        record["tabla_origen"][:80],
                        record["operacion"][:20],
                    ],
                )
        except Exception as exc:
            logger.warning(
                "No se pudo invocar fn_refrescar_vistas_administrativas en PostgreSQL: %s",
                exc,
            )

    def bind_in_memory_bus(self) -> None:
        """Suscribe este consumidor al bus activo en memoria/local del proceso."""
        bus = get_reportes_event_bus()
        bus.subscribe(self.handle_event)

    def run_forever(self, stop_event: Optional[threading.Event] = None) -> None:
        """Bucle bloqueante del daemon conectado a Redis Pub/Sub."""
        logger.info("Iniciando suscriptor único de reportes en canal %s", self.CHANNEL)
        while not (stop_event and stop_event.is_set()):
            bus = get_reportes_event_bus()
            if not isinstance(bus, RedisReportesEventBus):
                logger.warning("REDIS_URL no configurado; esperando 5s antes de reintentar...")
                time.sleep(5)
                continue

            pubsub = None
            try:
                pubsub = bus.create_pubsub()
                logger.info("Suscrito exitosamente a Redis Pub/Sub (%s)", self.CHANNEL)
                while not (stop_event and stop_event.is_set()):
                    message = pubsub.get_message(timeout=1.0)
                    if message and message.get("type") == "message":
                        event = ReporteChangeEvent.from_json(message["data"])
                        self.handle_event(event)
            except Exception as exc:
                logger.error("Conexión Redis Pub/Sub interrumpida (%s). Reintentando en 3s...", exc)
                time.sleep(3)
            finally:
                if pubsub is not None:
                    try:
                        pubsub.close()
                    except Exception:
                        pass


def get_recent_refresh_events(limit: int = 50) -> List[Dict[str, Any]]:
    """
    Obtiene los eventos recientes de actualización desde PostgreSQL (si aplica),
    Redis Pub/Sub y el historial local del proceso.
    """
    events: List[Dict[str, Any]] = []

    if connection.vendor == "postgresql":
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id_evento::text, esquema_origen, tabla_origen, operacion,
                           fecha_disparo, estado
                    FROM reportes.eventos_refresco_vistas
                    ORDER BY fecha_disparo DESC
                    LIMIT %s;
                    """,
                    [limit],
                )
                for row in cursor.fetchall():
                    events.append(
                        {
                            "id_evento": row[0],
                            "esquema_origen": row[1],
                            "tabla_origen": row[2],
                            "operacion": row[3],
                            "fecha_disparo": row[4].isoformat() if hasattr(row[4], "isoformat") else str(row[4]),
                            "estado": row[5],
                            "origen": "postgres_trigger",
                        }
                    )
        except Exception as exc:
            logger.debug("Tabla reportes.eventos_refresco_vistas aún no disponible: %s", exc)

    # Completar con eventos recientes de Redis / memoria
    try:
        bus_events = get_reportes_event_bus().get_recent_events(limit=limit)
        for ev in bus_events:
            events.append(
                {
                    "id_evento": f"pubsub-{ev.get('timestamp', '')}-{ev.get('servicio', '')}",
                    "esquema_origen": str(ev.get("servicio", "")).replace("svc_", ""),
                    "tabla_origen": ev.get("entidad", "recurso"),
                    "operacion": ev.get("operacion", "UPDATE"),
                    "recurso": ev.get("recurso", ""),
                    "fecha_disparo": ev.get("timestamp", ""),
                    "estado": "PUBLICADO",
                    "origen": ev.get("origen", "redis_pubsub"),
                }
            )
    except Exception:
        pass

    with _HISTORY_LOCK:
        for loc in list(_LOCAL_REFRESH_HISTORY):
            events.append(dict(loc))

    # Deduplicar manteniendo orden cronológico aproximado descendente
    seen = set()
    unique: List[Dict[str, Any]] = []
    for item in events:
        key = (
            item.get("id_evento"),
            item.get("esquema_origen"),
            item.get("tabla_origen"),
            item.get("fecha_disparo"),
        )
        if key not in seen:
            seen.add(key)
            unique.append(item)

    unique.sort(key=lambda x: str(x.get("fecha_disparo", "")), reverse=True)
    return unique[:limit]


def clear_local_refresh_history() -> None:
    with _HISTORY_LOCK:
        _LOCAL_REFRESH_HISTORY.clear()
