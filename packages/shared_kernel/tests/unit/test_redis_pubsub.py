from shared_kernel.infrastructure.redis_pubsub import (
    InMemoryReportesEventBus,
    ReporteChangeEvent,
    publish_reportes_change,
    set_reportes_event_bus,
)


def test_reporte_change_event_roundtrip():
    original = ReporteChangeEvent(
        servicio="svc_ventas",
        entidad="pedidos",
        operacion="INSERT",
        recurso="/api/v1/pedidos/",
        tenant_id="tenant-a",
        id_sede=2,
        origen="redis_pubsub",
        metadata={"status_code": 201},
    )
    decoded = ReporteChangeEvent.from_json(original.to_json())
    assert decoded.servicio == "svc_ventas"
    assert decoded.entidad == "pedidos"
    assert decoded.operacion == "INSERT"
    assert decoded.id_sede == 2
    assert decoded.metadata["status_code"] == 201


def test_pubsub_unique_subscriber_receives_published_changes():
    bus = InMemoryReportesEventBus()
    set_reportes_event_bus(bus)
    received = []
    bus.subscribe(lambda evt: received.append(evt))

    try:
        ok = publish_reportes_change(
            servicio="svc_inventarios",
            entidad="ajustes",
            operacion="INSERT",
            recurso="/api/v1/ajustes/",
            id_sede=1,
        )
        assert ok is True
        assert len(received) == 1
        assert received[0].servicio == "svc_inventarios"
        assert received[0].entidad == "ajustes"
        assert len(bus.get_recent_events(limit=10)) == 1
    finally:
        set_reportes_event_bus(None)
