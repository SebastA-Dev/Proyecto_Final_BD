"""
Implementación concreta de repositorios usando Django ORM para Catálogo.
"""
from typing import List, Optional
from ...domain.models.entities import (
    Pais, Categoria, Producto, ProductoImportacion,
    EstadoGeneral, UnidadMedida, OrigenComercial, EstadoProducto
)
from ...domain.repositories.interfaces import (
    PaisRepositoryInterface, CategoriaRepositoryInterface, ProductoRepositoryInterface
)
from .models import PaisModel, CategoriaModel, ProductoModel, ProductoImportacionModel

class DjangoPaisRepository(PaisRepositoryInterface):
    def _to_entity(self, model: PaisModel) -> Pais:
        return Pais(
            id_pais=model.id_pais,
            codigo_iso=model.codigo_iso,
            nombre=model.nombre,
            moneda_oficial=model.moneda_oficial,
            estado=EstadoGeneral(model.estado)
        )

    def guardar(self, pais: Pais) -> Pais:
        if pais.id_pais:
            model = PaisModel.objects.get(id_pais=pais.id_pais)
            model.codigo_iso = pais.codigo_iso
            model.nombre = pais.nombre
            model.moneda_oficial = pais.moneda_oficial
            model.estado = pais.estado.value
            model.save()
        else:
            model = PaisModel.objects.create(
                codigo_iso=pais.codigo_iso,
                nombre=pais.nombre,
                moneda_oficial=pais.moneda_oficial,
                estado=pais.estado.value
            )
        return self._to_entity(model)

    def buscar_por_id(self, id_pais: int) -> Optional[Pais]:
        try:
            return self._to_entity(PaisModel.objects.get(id_pais=id_pais))
        except PaisModel.DoesNotExist:
            return None

    def buscar_por_codigo_iso(self, codigo_iso: str) -> Optional[Pais]:
        try:
            return self._to_entity(PaisModel.objects.get(codigo_iso=codigo_iso.upper()))
        except PaisModel.DoesNotExist:
            return None

    def listar(self) -> List[Pais]:
        return [self._to_entity(m) for m in PaisModel.objects.all()]


class DjangoCategoriaRepository(CategoriaRepositoryInterface):
    def _to_entity(self, model: CategoriaModel) -> Categoria:
        return Categoria(
            id_categoria=model.id_categoria,
            nombre=model.nombre,
            descripcion=model.descripcion,
            estado=EstadoGeneral(model.estado)
        )

    def guardar(self, categoria: Categoria) -> Categoria:
        if categoria.id_categoria:
            model = CategoriaModel.objects.get(id_categoria=categoria.id_categoria)
            model.nombre = categoria.nombre
            model.descripcion = categoria.descripcion
            model.estado = categoria.estado.value
            model.save()
        else:
            model = CategoriaModel.objects.create(
                nombre=categoria.nombre,
                descripcion=categoria.descripcion,
                estado=categoria.estado.value
            )
        return self._to_entity(model)

    def buscar_por_id(self, id_categoria: int) -> Optional[Categoria]:
        try:
            return self._to_entity(CategoriaModel.objects.get(id_categoria=id_categoria))
        except CategoriaModel.DoesNotExist:
            return None

    def buscar_por_nombre(self, nombre: str) -> Optional[Categoria]:
        try:
            return self._to_entity(CategoriaModel.objects.get(nombre=nombre))
        except CategoriaModel.DoesNotExist:
            return None

    def listar(self) -> List[Categoria]:
        return [self._to_entity(m) for m in CategoriaModel.objects.all()]


class DjangoProductoRepository(ProductoRepositoryInterface):
    def _to_entity(self, model: ProductoModel) -> Producto:
        importacion_entity = None
        if hasattr(model, 'importacion') and model.importacion is not None:
            imp_model = model.importacion
            importacion_entity = ProductoImportacion(
                id_producto=imp_model.id_producto_id,
                id_pais_origen=imp_model.id_pais_origen_id,
                partida_arancelaria=imp_model.partida_arancelaria,
                porcentaje_arancel=float(imp_model.porcentaje_arancel)
            )

        return Producto(
            id_producto=model.id_producto,
            sku=model.sku,
            nombre=model.nombre,
            id_categoria=model.id_categoria_id,
            unidad_medida=UnidadMedida(model.unidad_medida),
            precio_lista=float(model.precio_lista),
            origen_comercial=OrigenComercial(model.origen_comercial),
            estado=EstadoProducto(model.estado),
            importacion=importacion_entity
        )

    def guardar(self, producto: Producto) -> Producto:
        if producto.id_producto:
            model = ProductoModel.objects.get(id_producto=producto.id_producto)
            model.sku = producto.sku
            model.nombre = producto.nombre
            model.id_categoria_id = producto.id_categoria
            model.unidad_medida = producto.unidad_medida.value
            model.precio_lista = producto.precio_lista
            model.origen_comercial = producto.origen_comercial.value
            model.estado = producto.estado.value
            model.save()
        else:
            model = ProductoModel.objects.create(
                sku=producto.sku,
                nombre=producto.nombre,
                id_categoria_id=producto.id_categoria,
                unidad_medida=producto.unidad_medida.value,
                precio_lista=producto.precio_lista,
                origen_comercial=producto.origen_comercial.value,
                estado=producto.estado.value
            )

        # Manejar especialización 1:1 de importación
        if producto.origen_comercial == OrigenComercial.IMPORTADO and producto.importacion:
            ProductoImportacionModel.objects.update_or_create(
                id_producto=model,
                defaults={
                    'id_pais_origen_id': producto.importacion.id_pais_origen,
                    'partida_arancelaria': producto.importacion.partida_arancelaria,
                    'porcentaje_arancel': producto.importacion.porcentaje_arancel
                }
            )

        return self._to_entity(model)

    def buscar_por_id(self, id_producto: int) -> Optional[Producto]:
        try:
            model = ProductoModel.objects.select_related('importacion').get(id_producto=id_producto)
            return self._to_entity(model)
        except ProductoModel.DoesNotExist:
            return None

    def buscar_por_sku(self, sku: str) -> Optional[Producto]:
        try:
            model = ProductoModel.objects.select_related('importacion').get(sku=sku.upper())
            return self._to_entity(model)
        except ProductoModel.DoesNotExist:
            return None

    def listar(self, id_categoria: Optional[int] = None) -> List[Producto]:
        qs = ProductoModel.objects.select_related('importacion').all()
        if id_categoria is not None:
            qs = qs.filter(id_categoria_id=id_categoria)
        return [self._to_entity(m) for m in qs]
