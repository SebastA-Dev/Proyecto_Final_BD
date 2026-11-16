"""
Pruebas Unitarias de Dominio para svc_transporte.
"""
from datetime import datetime, timezone, timedelta
import pytest
from svc_transporte.domain.models.entities import (
    EmpresaTransporte, Vehiculo, Conductor, DespachoTransporte,
    TipoVehiculo, EstadoVehiculo, CategoriaLicencia, TipoOperacion, ModalidadEnvio, EstadoEnvio
)

def test_empresa_transporte_valida():
    emp = EmpresaTransporte(1, "NIT-890123456", "Transportes Rápidos SA", "6019998877", "contacto@rapidos.com", True)
    assert emp.es_flota_propia is True
    assert emp.identificacion == "NIT-890123456"

def test_vehiculo_capacidad_invalida():
    with pytest.raises(ValueError, match="capacidad en kg debe ser positiva"):
        Vehiculo(1, 1, "WXYZ-123", TipoVehiculo.FURGON, -500.0)

def test_vehiculo_disponibilidad():
    v1 = Vehiculo(1, 1, "ABC-123", TipoVehiculo.TRACTOCAMION, 30000.0, EstadoVehiculo.ACTIVO)
    assert v1.esta_disponible() is True
    v1.estado = EstadoVehiculo.EN_MANTENIMIENTO
    assert v1.esta_disponible() is False

def test_despacho_fechas_invalidas():
    now = datetime.now(timezone.utc)
    salida = now + timedelta(days=2)
    entrega_invalida = now  # Anterior a la salida
    with pytest.raises(ValueError, match="entrega real no puede ser anterior"):
        DespachoTransporte(
            id_despacho="",
            id_relacion="123e4567-e89b-12d3-a456-426614174000",
            id_vehiculo=1,
            id_conductor=1,
            numero_guia="GUIA-001",
            tipo_operacion=TipoOperacion.DESPACHO_VENTA,
            modalidad_envio=ModalidadEnvio.TERRESTRE_NACIONAL,
            fecha_salida=salida,
            fecha_entrega_real=entrega_invalida
        )

def test_despacho_ciclo_de_vida_y_compensacion_rollback():
    now = datetime.now(timezone.utc)
    d = DespachoTransporte(
        id_despacho="",
        id_relacion="123e4567-e89b-12d3-a456-426614174000",
        id_vehiculo=1,
        id_conductor=1,
        numero_guia="GUIA-002",
        tipo_operacion=TipoOperacion.TRANSFERENCIA_SEDE,
        modalidad_envio=ModalidadEnvio.TERRESTRE_URBANO,
        fecha_salida=now
    )
    assert d.estado_envio == EstadoEnvio.PROGRAMADO
    d.marcar_en_transito()
    assert d.estado_envio == EstadoEnvio.EN_TRANSITO

    # Compensación Saga ante rechazo
    d.cancelar_por_rechazo()
    assert d.estado_envio == EstadoEnvio.CANCELADO
    assert d.rechazo is True
