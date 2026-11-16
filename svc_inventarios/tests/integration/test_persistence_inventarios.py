"""
Pruebas de Integración con Django ORM para svc_inventarios.
"""
import pytest
from svc_inventarios.domain.models.entities import (
    ItemInventario, Transferencia, DetalleTransferencia, AjusteInventario, TipoAjuste
)
from svc_inventarios.infrastructure.persistence.repositories import (
    DjangoInventarioRepository, DjangoTransferenciaRepository, DjangoAjusteRepository
)

@pytest.mark.django_db
def test_inventario_persistencia_fhp():
    repo = DjangoInventarioRepository()
    # Sede 1 (Bogotá)
    item1 = ItemInventario(id_sede=1, id_almacen=1, id_producto=50, id_ubicacion=10, existencia_fisica=200, existencia_reservada=40)
    guardado1 = repo.guardar(item1)
    assert guardado1.existencia_disponible == 160

    # Sede 2 (Cali) - partición horizontal
    item2 = ItemInventario(id_sede=2, id_almacen=2, id_producto=50, id_ubicacion=11, existencia_fisica=100, existencia_reservada=10)
    guardado2 = repo.guardar(item2)
    assert guardado2.existencia_disponible == 90

    recup_sede1 = repo.buscar(1, 1, 50)
    assert recup_sede1 is not None
    assert recup_sede1.existencia_fisica == 200

@pytest.mark.django_db
def test_transferencia_con_detalles_persistencia():
    t_repo = DjangoTransferenciaRepository()
    item_transf = DetalleTransferencia(id_transferencia="", id_producto=50, cantidad_enviada=25)
    transf = Transferencia(
        id_transferencia="",
        id_relacion="123e4567-e89b-12d3-a456-426614174000",
        id_almacen_origen=1,
        id_almacen_destino=2,
        id_despacho="123e4567-e89b-12d3-a456-426614174001",
        items=[item_transf]
    )
    guardada = t_repo.guardar(transf)
    assert len(guardada.id_transferencia) == 36

    recuperada = t_repo.buscar_por_id(guardada.id_transferencia)
    assert recuperada is not None
    assert len(recuperada.items) == 1
    assert recuperada.items[0].cantidad_enviada == 25

@pytest.mark.django_db
def test_ajuste_inventario_persistencia():
    aj_repo = DjangoAjusteRepository()
    ajuste = AjusteInventario(
        id_ajuste="",
        id_sede=1,
        id_almacen=1,
        id_producto=50,
        id_empleado_autoriza=5,
        tipo_ajuste=TipoAjuste.MERMA_AVERIA,
        cantidad_ajustada=3,
        justificacion="Avería por humedad en estantería"
    )
    guardado = aj_repo.registrar(ajuste)
    assert len(guardado.id_ajuste) == 36

    ajustes_sede = aj_repo.listar_por_sede(1)
    assert len(ajustes_sede) >= 1
    assert ajustes_sede[0].justificacion == "Avería por humedad en estantería"
