"""
Pruebas Unitarias de Dominio para svc_catalogo.
"""
import pytest
from svc_catalogo.domain.models.entities import (
    Pais, Categoria, Producto, ProductoImportacion,
    UnidadMedida, OrigenComercial, EstadoProducto
)

def test_pais_creacion_valida():
    pais = Pais(id_pais=1, codigo_iso="col", nombre="Colombia", moneda_oficial="cop")
    assert pais.codigo_iso == "COL"
    assert pais.moneda_oficial == "COP"

def test_pais_codigo_iso_longitud_invalida():
    with pytest.raises(ValueError, match="exactamente 3 caracteres"):
        Pais(1, "CO", "Colombia", "COP")

def test_categoria_creacion_valida():
    cat = Categoria(1, "Bebidas", "Líquidos embotellados")
    assert cat.nombre == "Bebidas"

def test_producto_nacional_creacion_valida():
    prod = Producto(
        id_producto=1,
        sku="BEB-AGUA-600",
        nombre="Agua Mineral 600ml",
        id_categoria=1,
        unidad_medida=UnidadMedida.UNIDAD,
        precio_lista=2500.0,
        origen_comercial=OrigenComercial.NACIONAL
    )
    assert prod.calcular_precio_final_con_arancel() == 2500.0
    assert prod.esta_disponible_para_venta() is True

def test_producto_importado_calculo_arancel():
    imp = ProductoImportacion(
        id_producto=2,
        id_pais_origen=2,
        partida_arancelaria="2201.10.00",
        porcentaje_arancel=15.0
    )
    prod = Producto(
        id_producto=2,
        sku="LIC-VINO-ESP",
        nombre="Vino Tinto Rioja",
        id_categoria=1,
        unidad_medida=UnidadMedida.UNIDAD,
        precio_lista=100000.0,
        origen_comercial=OrigenComercial.IMPORTADO,
        importacion=imp
    )
    # Precio con 15% de arancel = 115,000.0
    assert prod.calcular_precio_final_con_arancel() == 115000.0

def test_producto_importado_sin_datos_importacion_falla():
    with pytest.raises(ValueError, match="origen IMPORTADO debe contener información arancelaria"):
        Producto(
            id_producto=3,
            sku="IMP-SIN-ARANCEL",
            nombre="Producto Ilegal",
            id_categoria=1,
            unidad_medida=UnidadMedida.UNIDAD,
            precio_lista=5000.0,
            origen_comercial=OrigenComercial.IMPORTADO,
            importacion=None
        )

def test_producto_precio_negativo_falla():
    with pytest.raises(ValueError, match="precio de lista debe ser mayor a cero"):
        Producto(
            id_producto=4,
            sku="PROD-GRATIS",
            nombre="Error",
            id_categoria=1,
            unidad_medida=UnidadMedida.UNIDAD,
            precio_lista=0.0,
            origen_comercial=OrigenComercial.NACIONAL
        )
