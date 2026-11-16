"""
Pruebas Unitarias de Dominio para svc_inventarios.
"""
import pytest
from svc_inventarios.domain.models.entities import (
    ItemInventario, Transferencia, DetalleTransferencia, AjusteInventario,
    EstadoTransferencia, TipoAjuste, EstadoAjuste
)

def test_inventario_regla_de_oro_disponible():
    item = ItemInventario(
        id_sede=1,
        id_almacen=1,
        id_producto=10,
        id_ubicacion=5,
        existencia_fisica=100,
        existencia_reservada=20
    )
    assert item.existencia_disponible == 80

def test_inventario_reserva_exitosa_y_bloqueo_por_insuficiencia():
    item = ItemInventario(1, 1, 10, 5, existencia_fisica=50, existencia_reservada=0)
    item.reservar(30)
    assert item.existencia_reservada == 30
    assert item.existencia_disponible == 20

    # No se puede reservar más del disponible
    with pytest.raises(ValueError, match="Stock insuficiente"):
        item.reservar(25)

def test_inventario_liberacion_y_despacho():
    item = ItemInventario(1, 1, 10, 5, existencia_fisica=50, existencia_reservada=30)
    # Liberar 10
    item.liberar_reserva(10)
    assert item.existencia_reservada == 20
    assert item.existencia_disponible == 30

    # Confirmar despacho de 20
    item.confirmar_despacho_reserva(20)
    assert item.existencia_fisica == 30
    assert item.existencia_reservada == 0
    assert item.existencia_disponible == 30

def test_transferencia_mismo_origen_destino_falla():
    with pytest.raises(ValueError, match="origen y destino no pueden ser el mismo"):
        Transferencia(
            id_transferencia="",
            id_relacion="123e4567-e89b-12d3-a456-426614174000",
            id_almacen_origen=1,
            id_almacen_destino=1,
            id_despacho="123e4567-e89b-12d3-a456-426614174001"
        )

def test_transferencia_rollback_saga():
    t = Transferencia(
        id_transferencia="",
        id_relacion="123e4567-e89b-12d3-a456-426614174000",
        id_almacen_origen=1,
        id_almacen_destino=2,
        id_despacho="123e4567-e89b-12d3-a456-426614174001"
    )
    t.cancelar_con_rollback()
    assert t.estado == EstadoTransferencia.CANCELADA
    assert t.rechazo is True
