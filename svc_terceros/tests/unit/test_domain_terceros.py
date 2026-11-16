"""
Pruebas Unitarias de Dominio para svc_terceros.
"""
import pytest
from svc_terceros.domain.models.entities import (
    Proveedor, ProductoProveedor, SegmentoCliente, Cliente, ClienteInternacional, DireccionCliente,
    NombreSegmento, TipoDocumento, AmbitoCliente, Incoterm
)

def test_proveedor_creacion_valida():
    prov = Proveedor(1, "NIT-900123456", "Distribuciones Andinas SAS", 1, "Bogotá", "contacto@andinas.com", "6015554433")
    assert prov.esta_activo() is True
    assert prov.identificacion == "NIT-900123456"

def test_proveedor_correo_invalido():
    with pytest.raises(ValueError, match="correo del proveedor no tiene un formato válido"):
        Proveedor(1, "NIT-900", "Andinas", 1, "Bogotá", "invalido", "123")

def test_producto_proveedor_costo_negativo():
    with pytest.raises(ValueError, match="costo de referencia debe ser positivo"):
        ProductoProveedor(1, 1, -100.0, 5)

def test_segmento_descuento_fuera_de_rango():
    with pytest.raises(ValueError, match="entre 0 y 100"):
        SegmentoCliente(1, NombreSegmento.MAYORISTA, 120.0, 30)

def test_cliente_nacional_cupo_credito_disponible():
    cli = Cliente(
        id_cliente=1,
        id_segmento=1,
        tipo_documento=TipoDocumento.NIT,
        num_documento="900998877",
        nombre_completo="Supermercados La 14",
        correo="compras@la14.com",
        telefono="3115556677",
        ambito_cliente=AmbitoCliente.NACIONAL,
        cupo_credito=50000000.0
    )
    # Cupo disponible para compra de 20M con deuda de 10M (50M - 10M >= 20M)
    assert cli.tiene_cupo_disponible(monto_solicitado=20000000.0, saldo_actual_deuda=10000000.0) is True
    # Cupo insuficiente para compra de 45M con deuda de 10M
    assert cli.tiene_cupo_disponible(monto_solicitado=45000000.0, saldo_actual_deuda=10000000.0) is False

def test_cliente_internacional_sin_datos_falla():
    with pytest.raises(ValueError, match="datos aduaneros internacionales"):
        Cliente(
            id_cliente=2,
            id_segmento=1,
            tipo_documento=TipoDocumento.TAX_ID,
            num_documento="US-12345678",
            nombre_completo="Global Foods Inc",
            correo="info@globalfoods.com",
            telefono="+1 305 1234567",
            ambito_cliente=AmbitoCliente.INTERNACIONAL,
            cupo_credito=10000.0,
            datos_internacionales=None
        )
