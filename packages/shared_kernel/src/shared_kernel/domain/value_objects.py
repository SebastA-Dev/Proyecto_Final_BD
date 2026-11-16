"""
Value Objects transversales de la arquitectura DDD.
"""
from dataclasses import dataclass
import re
from typing import Optional
import uuid

@dataclass(frozen=True)
class TenantId:
    """Identificador inmutable de Inquilino SaaS."""
    value: str

    def __post_init__(self):
        if not self.value or not isinstance(self.value, str):
            raise ValueError("TenantId debe ser una cadena no vacía.")
        if len(self.value.strip()) < 3:
            raise ValueError("TenantId debe tener al menos 3 caracteres.")

    def __str__(self) -> str:
        return self.value


@dataclass(frozen=True)
class CorrelationId:
    """Identificador global de cadena transaccional (UUID / UUIDv7)."""
    value: str

    def __post_init__(self):
        if not self.value:
            raise ValueError("CorrelationId no puede ser vacío.")
        try:
            uuid.UUID(str(self.value))
        except ValueError as exc:
            raise ValueError(f"CorrelationId no es un UUID válido: {self.value}") from exc

    def __str__(self) -> str:
        return str(self.value)

    @classmethod
    def generate(cls) -> "CorrelationId":
        """Genera un nuevo CorrelationId."""
        return cls(value=str(uuid.uuid4()))


@dataclass(frozen=True)
class Dinero:
    """Value Object para magnitudes monetarias y cálculos sin redondeo espurio."""
    monto: float
    moneda: str = "COP"

    def __post_init__(self):
        if self.monto < 0:
            raise ValueError("El monto no puede ser negativo.")
        if len(self.moneda) != 3:
            raise ValueError("La moneda debe ser un código ISO de 3 caracteres (ej. COP, USD).")

    def __add__(self, other: "Dinero") -> "Dinero":
        if self.moneda != other.moneda:
            raise ValueError(f"No se pueden sumar montos de monedas distintas: {self.moneda} y {other.moneda}")
        return Dinero(monto=round(self.monto + other.monto, 2), moneda=self.moneda)

    def __mul__(self, factor: float) -> "Dinero":
        if factor < 0:
            raise ValueError("El factor multiplicador no puede ser negativo.")
        return Dinero(monto=round(self.monto * factor, 2), moneda=self.moneda)
