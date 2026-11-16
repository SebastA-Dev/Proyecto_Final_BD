"""
Pruebas de Integración con Django ORM para svc_catalogo.
"""
import pytest
from svc_catalogo.domain.models.entities import (
    Pais, Categoria, Producto, ProductoImportacion,
    UnidadMedida, OrigenComercial
)
from svc_catalogo.infrastructure.persistence.repositories import (
    DjangoPaisRepository, DjangoCategoriaRepository, DjangoProductoRepository
)

@pytest.mark.django_db
def test_pais_persistencia():
    repo = DjangoPaisRepository()
    pais = Pais(None, "USA", "Estados Unidos", "USD")
    guardado = repo.guardar(pais)
    assert guardado.id_pais is not None

    recuperado = repo.buscar_por_codigo_iso("USA")
    assert recuperado is not None
    assert recuperado.nombre == "Estados Unidos"

@pytest.mark.django_db
def test_categoria_persistencia():
    repo = DjangoCategoriaRepository()
    cat = Categoria(None, "Lácteos", "Productos derivados de la leche")
    guardada = repo.guardar(cat)
    assert guardada.id_categoria is not None

    por_nombre = repo.buscar_por_nombre("Lácteos")
    assert por_nombre is not None
    assert por_nombre.id_categoria == guardada.id_categoria

@pytest.mark.django_db
def test_producto_nacional_e_importado_persistencia():
    pais_repo = DjangoPaisRepository()
    pais = pais_repo.guardar(Pais(None, "FRA", "Francia", "EUR"))

    cat_repo = DjangoCategoriaRepository()
    cat = cat_repo.guardar(Categoria(None, "Gourmet", "Alimentos selectos"))

    prod_repo = DjangoProductoRepository()

    # 1. Producto Nacional
    prod_nac = Producto(
        id_producto=None,
        sku="QSO-CAMP-500",
        nombre="Queso Campesino 500g",
        id_categoria=cat.id_categoria,
        unidad_medida=UnidadMedida.UNIDAD,
        precio_lista=12000.0,
        origen_comercial=OrigenComercial.NACIONAL
    )
    guardado_nac = prod_repo.guardar(prod_nac)
    assert guardado_nac.id_producto is not None

    # 2. Producto Importado
    imp = ProductoImportacion(
        id_producto=None,
        id_pais_origen=pais.id_pais,
        partida_arancelaria="0406.90.00",
        porcentaje_arancel=20.0
    )
    prod_imp = Producto(
        id_producto=None,
        sku="QSO-BRIE-FRA",
        nombre="Queso Brie Francés",
        id_categoria=cat.id_categoria,
        unidad_medida=UnidadMedida.UNIDAD,
        precio_lista=45000.0,
        origen_comercial=OrigenComercial.IMPORTADO,
        importacion=imp
    )
    guardado_imp = prod_repo.guardar(prod_imp)
    assert guardado_imp.id_producto is not None
    assert guardado_imp.importacion is not None
    assert guardado_imp.importacion.porcentaje_arancel == 20.0

    # Recuperación con join select_related
    recuperado_imp = prod_repo.buscar_por_sku("QSO-BRIE-FRA")
    assert recuperado_imp is not None
    assert recuperado_imp.calcular_precio_final_con_arancel() == 54000.0  # 45000 * 1.20
