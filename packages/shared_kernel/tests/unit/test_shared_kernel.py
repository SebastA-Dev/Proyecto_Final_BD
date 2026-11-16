"""
Pruebas unitarias para Shared Kernel (Value Objects, JWT, Tenant Context y Eventos).
"""
import pytest
from shared_kernel.domain.value_objects import TenantId, CorrelationId, Dinero
from shared_kernel.domain.events import SagaDomainEvent
from shared_kernel.infrastructure.tenant_context import (
    set_current_tenant, get_current_tenant, clear_current_tenant,
    set_current_sede, get_current_sede, clear_current_sede
)
from shared_kernel.infrastructure.jwt_utils import generate_jwt, verify_jwt
from shared_kernel.infrastructure.aws_messaging import InMemoryEventPublisher

def test_tenant_id_valid():
    tid = TenantId("tenant-alpha")
    assert str(tid) == "tenant-alpha"

def test_tenant_id_invalid():
    with pytest.raises(ValueError):
        TenantId("")
    with pytest.raises(ValueError):
        TenantId("ab")

def test_correlation_id_generation():
    cid = CorrelationId.generate()
    assert len(str(cid)) == 36
    # Validates as UUID
    cid2 = CorrelationId(str(cid))
    assert str(cid2) == str(cid)

def test_dinero_operations():
    d1 = Dinero(100.50, "COP")
    d2 = Dinero(50.25, "COP")
    d3 = d1 + d2
    assert d3.monto == 150.75
    assert d3.moneda == "COP"

    d4 = d1 * 2
    assert d4.monto == 201.00

def test_dinero_invalid_currency_sum():
    d1 = Dinero(100, "COP")
    d2 = Dinero(100, "USD")
    with pytest.raises(ValueError):
        _ = d1 + d2

def test_saga_domain_event():
    event = SagaDomainEvent(
        id_relacion="123e4567-e89b-12d3-a456-426614174000",
        rechazo=False,
        tenant_id="tenant-01"
    )
    d = event.to_dict()
    assert d["id_relacion"] == "123e4567-e89b-12d3-a456-426614174000"
    assert d["rechazo"] is False
    assert d["tenant_id"] == "tenant-01"

def test_tenant_context():
    clear_current_tenant()
    assert get_current_tenant() is None
    set_current_tenant("tenant-xyz")
    assert get_current_tenant() == "tenant-xyz"
    clear_current_tenant()
    assert get_current_tenant() is None

def test_jwt_generation_and_verification():
    payload = {
        "tenant_id": "tenant-001",
        "user_id": 42,
        "rol": "ADMINISTRADOR",
        "sede_id": 1
    }
    token = generate_jwt(payload, secret_key="test-secret")
    verified = verify_jwt(token, secret_key="test-secret")
    assert verified is not None
    assert verified["tenant_id"] == "tenant-001"
    assert verified["user_id"] == 42
    assert verified["rol"] == "ADMINISTRADOR"

def test_jwt_invalid_signature():
    payload = {"tenant_id": "tenant-001"}
    token = generate_jwt(payload, secret_key="secret-1")
    assert verify_jwt(token, secret_key="secret-2") is None

def test_in_memory_event_publisher():
    publisher = InMemoryEventPublisher()
    publisher.publish("orders.fifo", {"order_id": 1}, message_group_id="group-1", deduplication_id="dedup-1")
    assert len(publisher.published_events) == 1
    assert publisher.published_events[0]["topic"] == "orders.fifo"
