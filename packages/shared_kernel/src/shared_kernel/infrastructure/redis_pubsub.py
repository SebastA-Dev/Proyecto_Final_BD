"""
Bus de eventos Pub/Sub basado en Redis (con respaldo en memoria para pruebas/dev local)
para notificar mutaciones de los microservicios operativos hacia svc_reportes.

Patrón Pub/Sub:
- Publicadores: Todos los microservicios transaccionales y de identidad al realizar
  operaciones de escritura (POST/PUT/PATCH/DELETE).
- Suscriptor único: svc_reportes, escuchando el canal `reportes:cambios`.
"""
from __future__ import annotations

import json
import logging
import os
import threading
from collections import deque
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Deque, Dict, List, Optional

logger = logging.getLogger(__name__)

REPORTES_PUBSUB_CHANNEL = "reportes:cambios"
REPORTES_EVENTS_LIST_KEY = "reportes:eventos_recientes"


@dataclass
class ReporteChangeEvent:
    servicio: str
    entidad: str
    operacion: str
    recurso: str
    tenant_id: str = "default-tenant"
    id_sede: Optional[int] = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    origen: str = "middleware"
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_json(cls, raw: str | bytes) -> "ReporteChangeEvent":
        text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
        data = json.loads(text)
        return cls(
            servicio=str(data.get("servicio", "desconocido")),
            entidad=str(data.get("entidad", "recurso")),
            operacion=str(data.get("operacion", "UPDATE")),
            recurso=str(data.get("recurso", "/")),
            tenant_id=str(data.get("tenant_id", "default-tenant")),
            id_sede=data.get("id_sede"),
            timestamp=str(data.get("timestamp") or datetime.now(timezone.utc).isoformat()),
            origen=str(data.get("origen", "redis_pubsub")),
            metadata=dict(data.get("metadata") or {}),
        )


class BaseReportesEventBus:
    def publish(self, event: ReporteChangeEvent) -> bool:
        raise NotImplementedError

    def subscribe(self, callback: Callable[[ReporteChangeEvent], None]) -> None:
        raise NotImplementedError

    def get_recent_events(self, limit: int = 50) -> List[Dict[str, Any]]:
        raise NotImplementedError


class InMemoryReportesEventBus(BaseReportesEventBus):
    """Bus Pub/Sub en memoria seguro para hilos (usado en pruebas o sin Redis)."""

    def __init__(self, maxlen: int = 200):
        self._lock = threading.Lock()
        self._subscribers: List[Callable[[ReporteChangeEvent], None]] = []
        self._history: Deque[Dict[str, Any]] = deque(maxlen=maxlen)

    def subscribe(self, callback: Callable[[ReporteChangeEvent], None]) -> None:
        with self._lock:
            if callback not in self._subscribers:
                self._subscribers.append(callback)

    def unsubscribe(self, callback: Callable[[ReporteChangeEvent], None]) -> None:
        with self._lock:
            if callback in self._subscribers:
                self._subscribers.remove(callback)

    def publish(self, event: ReporteChangeEvent) -> bool:
        payload = event.to_dict()
        with self._lock:
            self._history.appendleft(payload)
            subs = list(self._subscribers)

        for cb in subs:
            try:
                cb(event)
            except Exception as exc:
                logger.warning("Error ejecutando suscriptor en memoria de reportes: %s", exc)
        return True

    def get_recent_events(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._history)[:limit]


class RedisReportesEventBus(BaseReportesEventBus):
    """Bus Pub/Sub real sobre Redis con historial acotado en lista LPUSH/LTRIM."""

    def __init__(self, redis_url: str, fallback: Optional[InMemoryReportesEventBus] = None):
        self.redis_url = redis_url
        self._fallback = fallback or InMemoryReportesEventBus()
        self._client = None

    def _get_client(self):
        if self._client is not None:
            return self._client
        import redis  # type: ignore

        self._client = redis.Redis.from_url(
            self.redis_url,
            decode_responses=True,
            socket_connect_timeout=1.5,
            socket_timeout=1.5,
        )
        return self._client

    def subscribe(self, callback: Callable[[ReporteChangeEvent], None]) -> None:
        self._fallback.subscribe(callback)

    def create_pubsub(self):
        client = self._get_client()
        ps = client.pubsub(ignore_subscribe_messages=True)
        ps.subscribe(REPORTES_PUBSUB_CHANNEL)
        return ps

    def publish(self, event: ReporteChangeEvent) -> bool:
        encoded = event.to_json()
        try:
            client = self._get_client()
            pipe = client.pipeline()
            pipe.publish(REPORTES_PUBSUB_CHANNEL, encoded)
            pipe.lpush(REPORTES_EVENTS_LIST_KEY, encoded)
            pipe.ltrim(REPORTES_EVENTS_LIST_KEY, 0, 199)
            pipe.execute()
            # Notificar también suscriptores locales registrados en el proceso
            self._fallback.publish(event)
            return True
        except Exception as exc:
            logger.debug("Redis no disponible al publicar evento de reportes (%s); usando respaldo.", exc)
            return self._fallback.publish(event)

    def get_recent_events(self, limit: int = 50) -> List[Dict[str, Any]]:
        try:
            client = self._get_client()
            raw_items = client.lrange(REPORTES_EVENTS_LIST_KEY, 0, max(0, limit - 1))
            if raw_items:
                return [ReporteChangeEvent.from_json(item).to_dict() for item in raw_items]
        except Exception as exc:
            logger.debug("No se pudo leer historial desde Redis (%s); usando respaldo en memoria.", exc)
        return self._fallback.get_recent_events(limit=limit)


_bus_lock = threading.Lock()
_active_bus: Optional[BaseReportesEventBus] = None
_active_redis_url: Optional[str] = None


def get_reportes_event_bus() -> BaseReportesEventBus:
    global _active_bus, _active_redis_url
    redis_url = os.environ.get("REDIS_URL", "").strip()
    with _bus_lock:
        if _active_bus is None or _active_redis_url != redis_url:
            _active_redis_url = redis_url
            if redis_url:
                _active_bus = RedisReportesEventBus(redis_url)
            else:
                _active_bus = InMemoryReportesEventBus()
        return _active_bus


def set_reportes_event_bus(bus: Optional[BaseReportesEventBus]) -> None:
    """Permite inyectar un bus controlado en pruebas unitarias/integración."""
    global _active_bus, _active_redis_url
    with _bus_lock:
        _active_bus = bus
        _active_redis_url = os.environ.get("REDIS_URL", "").strip()


def publish_reportes_change(
    *,
    servicio: str,
    entidad: str,
    operacion: str,
    recurso: str,
    tenant_id: str = "default-tenant",
    id_sede: Optional[int] = None,
    origen: str = "middleware",
    metadata: Optional[Dict[str, Any]] = None,
) -> bool:
    event = ReporteChangeEvent(
        servicio=servicio,
        entidad=entidad,
        operacion=operacion,
        recurso=recurso,
        tenant_id=tenant_id,
        id_sede=id_sede,
        origen=origen,
        metadata=metadata or {},
    )
    try:
        return get_reportes_event_bus().publish(event)
    except Exception as exc:
        logger.warning("Fallo inesperado publicando evento de reportes: %s", exc)
        return False
