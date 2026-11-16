"""
Eventos de Dominio y Base para Coreografía Saga.
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
from typing import Any, Dict
import uuid

@dataclass
class DomainEvent:
    """Evento base de dominio."""
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    occurred_on: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_id": self.event_id,
            "event_type": self.__class__.__name__,
            "occurred_on": self.occurred_on,
        }


@dataclass
class SagaDomainEvent(DomainEvent):
    """
    Evento de dominio para Cadenas Transaccionales Distribuidas.
    Incluye id_relacion (UUID) y bandera de rechazo (bool) para compensación.
    """
    id_relacion: str = ""
    rechazo: bool = False
    tenant_id: str = ""

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data.update({
            "id_relacion": self.id_relacion,
            "rechazo": self.rechazo,
            "tenant_id": self.tenant_id,
        })
        return data

    def to_json(self) -> str:
        return json.dumps(self.to_dict())
