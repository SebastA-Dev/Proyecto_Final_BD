"""
Casos de uso para Catálogo de Productos.
"""
from typing import List, Optional
from ..dtos.catalogo_dtos import (
    RegistrarPaisDTO, PaisResponseDTO,
    CrearCategoriaDTO, CategoriaResponseDTO,
    CrearProductoDTO, ProductoResponseDTO
)
from ...domain.models.entities import (
    Pais, Categoria, Producto, ProductoImportacion,
    UnidadMedida, OrigenComercial, EstadoProducto
)
from ...domain.exceptions.exceptions import (
    ProductoNoEncontradoException, CategoriaNoEncontradaException,
    PaisNoEncontradoException, ViolacionUnicidadException
)
from ...domain.repositories.interfaces import (
    PaisRepositoryInterface, CategoriaRepositoryInterface, ProductoRepositoryInterface
)

class CatalogoApplicationService:
    def __init__(
        self,
        pais_repo: PaisRepositoryInterface,
        categoria_repo: CategoriaRepositoryInterface,
        producto_repo: ProductoRepositoryInterface
    ):
        self.pais_repo = pais_repo
        self.categoria_repo = categoria_repo
        self.producto_repo = producto_repo

    def registrar_pais(self, dto: RegistrarPaisDTO) -> PaisResponseDTO:
        if self.pais_repo.buscar_por_codigo_iso(dto.codigo_iso):
            raise ViolacionUnicidadException(f"Ya existe un país con código ISO {dto.codigo_iso}")

        pais = Pais(
            id_pais=None,
            codigo_iso=dto.codigo_iso,
            nombre=dto.nombre,
            moneda_oficial=dto.moneda_oficial
        )
        guardado = self.pais_repo.guardar(pais)
        return PaisResponseDTO(
            id_pais=guardado.id_pais or 0,
            codigo_iso=guardado.codigo_iso,
            nombre=guardado.nombre,
            moneda_oficial=guardado.moneda_oficial,
            estado=guardado.estado.value
        )

    def crear_categoria(self, dto: CrearCategoriaDTO) -> CategoriaResponseDTO:
        if self.categoria_repo.buscar_por_nombre(dto.nombre):
            raise ViolacionUnicidadException(f"Ya existe una categoría con nombre '{dto.nombre}'")

        categoria = Categoria(
            id_categoria=None,
            nombre=dto.nombre,
            descripcion=dto.descripcion
        )
        guardada = self.categoria_repo.guardar(categoria)
        return CategoriaResponseDTO(
            id_categoria=guardada.id_categoria or 0,
            nombre=guardada.nombre,
            descripcion=guardada.descripcion,
            estado=guardada.estado.value
        )

    def crear_producto(self, dto: CrearProductoDTO) -> ProductoResponseDTO:
        # Validar existencia de categoría
        categoria = self.categoria_repo.buscar_por_id(dto.id_categoria)
        if not categoria:
            raise CategoriaNoEncontradaException(f"No existe categoría con ID {dto.id_categoria}")

        # Validar unicidad de SKU
        if self.producto_repo.buscar_por_sku(dto.sku):
            raise ViolacionUnicidadException(f"El SKU '{dto.sku.upper()}' ya existe en el catálogo.")

        importacion_entity = None
        if dto.origen_comercial == OrigenComercial.IMPORTADO.value:
            if not dto.importacion:
                raise ValueError("Para productos IMPORTADOS es obligatorio proporcionar datos de importación.")
            pais = self.pais_repo.buscar_por_id(dto.importacion.id_pais_origen)
            if not pais:
                raise PaisNoEncontradoException(f"No existe país de origen con ID {dto.importacion.id_pais_origen}")

            importacion_entity = ProductoImportacion(
                id_producto=None,
                id_pais_origen=dto.importacion.id_pais_origen,
                partida_arancelaria=dto.importacion.partida_arancelaria,
                porcentaje_arancel=dto.importacion.porcentaje_arancel
            )

        producto = Producto(
            id_producto=None,
            sku=dto.sku,
            nombre=dto.nombre,
            id_categoria=dto.id_categoria,
            unidad_medida=UnidadMedida(dto.unidad_medida),
            precio_lista=dto.precio_lista,
            origen_comercial=OrigenComercial(dto.origen_comercial),
            importacion=importacion_entity
        )

        guardado = self.producto_repo.guardar(producto)
        arancel_dict = None
        if guardado.importacion:
            arancel_dict = {
                "id_pais_origen": guardado.importacion.id_pais_origen,
                "partida_arancelaria": guardado.importacion.partida_arancelaria,
                "porcentaje_arancel": guardado.importacion.porcentaje_arancel
            }

        return ProductoResponseDTO(
            id_producto=guardado.id_producto or 0,
            sku=guardado.sku,
            nombre=guardado.nombre,
            id_categoria=guardado.id_categoria,
            unidad_medida=guardado.unidad_medida.value,
            precio_lista=guardado.precio_lista,
            origen_comercial=guardado.origen_comercial.value,
            estado=guardado.estado.value,
            precio_final_arancelado=guardado.calcular_precio_final_con_arancel(),
            arancel_info=arancel_dict
        )

    def consultar_por_sku(self, sku: str) -> ProductoResponseDTO:
        producto = self.producto_repo.buscar_por_sku(sku)
        if not producto:
            raise ProductoNoEncontradoException(f"No se encontró producto con SKU '{sku}'")

        arancel_dict = None
        if producto.importacion:
            arancel_dict = {
                "id_pais_origen": producto.importacion.id_pais_origen,
                "partida_arancelaria": producto.importacion.partida_arancelaria,
                "porcentaje_arancel": producto.importacion.porcentaje_arancel
            }

        return ProductoResponseDTO(
            id_producto=producto.id_producto or 0,
            sku=producto.sku,
            nombre=producto.nombre,
            id_categoria=producto.id_categoria,
            unidad_medida=producto.unidad_medida.value,
            precio_lista=producto.precio_lista,
            origen_comercial=producto.origen_comercial.value,
            estado=producto.estado.value,
            precio_final_arancelado=producto.calcular_precio_final_con_arancel(),
            arancel_info=arancel_dict
        )
