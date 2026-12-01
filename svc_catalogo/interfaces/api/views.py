"""
Controladores REST (ViewSets) para Catálogo de Productos.
"""
from django.db import IntegrityError
from rest_framework import status, viewsets
from rest_framework.response import Response
from shared_kernel.infrastructure.rbac import method_table_permission

from ...infrastructure.persistence.models import CategoriaModel, PaisModel, ProductoModel

from ..serializers.catalogo_serializers import (
    PaisSerializer, CategoriaSerializer, ProductoSerializer
)
from ...application.services.catalogo_services import CatalogoApplicationService
from ...application.dtos.catalogo_dtos import (
    RegistrarPaisDTO, CrearCategoriaDTO, CrearProductoDTO, ImportacionInputDTO
)
from ...infrastructure.persistence.repositories import (
    DjangoPaisRepository, DjangoCategoriaRepository, DjangoProductoRepository
)
from ...domain.exceptions.exceptions import (
    ProductoNoEncontradoException, CategoriaNoEncontradaException,
    PaisNoEncontradoException, ViolacionUnicidadException
)

def _get_service() -> CatalogoApplicationService:
    return CatalogoApplicationService(
        pais_repo=DjangoPaisRepository(),
        categoria_repo=DjangoCategoriaRepository(),
        producto_repo=DjangoProductoRepository()
    )


class PaisViewSet(viewsets.ViewSet):
    """Endpoints de Países y Monedas ISO."""
    permission_classes = [method_table_permission("catalogo", "paises")]

    def list(self, request):
        repo = DjangoPaisRepository()
        paises = repo.listar()
        data = [
            {
                "id_pais": p.id_pais,
                "codigo_iso": p.codigo_iso,
                "nombre": p.nombre,
                "moneda_oficial": p.moneda_oficial,
                "estado": p.estado.value
            }
            for p in paises
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = PaisSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = RegistrarPaisDTO(**serializer.validated_data)
            res = service.registrar_pais(dto)
            return Response(res.__dict__, status=status.HTTP_201_CREATED)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, pk=None):
        try:
            obj = PaisModel.objects.get(id_pais=pk)
        except (PaisModel.DoesNotExist, ValueError):
            return Response({"error": "País no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        for field in ("codigo_iso", "nombre", "moneda_oficial", "estado"):
            if field in request.data and request.data[field] is not None:
                setattr(obj, field, request.data[field])
        try:
            obj.save()
        except IntegrityError as exc:
            return Response({"error": f"Conflicto de integridad: {exc}"}, status=status.HTTP_409_CONFLICT)
        return Response({
            "id_pais": obj.id_pais,
            "codigo_iso": obj.codigo_iso,
            "nombre": obj.nombre,
            "moneda_oficial": obj.moneda_oficial,
            "estado": obj.estado,
        }, status=status.HTTP_200_OK)

    def destroy(self, request, pk=None):
        try:
            obj = PaisModel.objects.get(id_pais=pk)
        except (PaisModel.DoesNotExist, ValueError):
            return Response({"error": "País no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        try:
            obj.delete()
        except IntegrityError:
            return Response({"error": "No se puede eliminar el país porque está referenciado por productos o proveedores."}, status=status.HTTP_409_CONFLICT)
        return Response({"deleted": True}, status=status.HTTP_200_OK)


class CategoriaViewSet(viewsets.ViewSet):
    """Endpoints de Categorías de Catálogo."""
    permission_classes = [method_table_permission("catalogo", "categorias")]

    def list(self, request):
        repo = DjangoCategoriaRepository()
        categorias = repo.listar()
        data = [
            {
                "id_categoria": c.id_categoria,
                "nombre": c.nombre,
                "descripcion": c.descripcion,
                "estado": c.estado.value
            }
            for c in categorias
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = CategoriaSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = CrearCategoriaDTO(**serializer.validated_data)
            res = service.crear_categoria(dto)
            return Response(res.__dict__, status=status.HTTP_201_CREATED)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, pk=None):
        try:
            obj = CategoriaModel.objects.get(id_categoria=pk)
        except (CategoriaModel.DoesNotExist, ValueError):
            return Response({"error": "Categoría no encontrada"}, status=status.HTTP_404_NOT_FOUND)
        for field in ("nombre", "descripcion", "estado"):
            if field in request.data and request.data[field] is not None:
                setattr(obj, field, request.data[field])
        try:
            obj.save()
        except IntegrityError as exc:
            return Response({"error": f"Conflicto de integridad: {exc}"}, status=status.HTTP_409_CONFLICT)
        return Response({
            "id_categoria": obj.id_categoria,
            "nombre": obj.nombre,
            "descripcion": obj.descripcion,
            "estado": obj.estado,
        }, status=status.HTTP_200_OK)

    def destroy(self, request, pk=None):
        try:
            obj = CategoriaModel.objects.get(id_categoria=pk)
        except (CategoriaModel.DoesNotExist, ValueError):
            return Response({"error": "Categoría no encontrada"}, status=status.HTTP_404_NOT_FOUND)
        try:
            obj.delete()
        except IntegrityError:
            return Response({"error": "No se puede eliminar la categoría porque tiene productos asociados."}, status=status.HTTP_409_CONFLICT)
        return Response({"deleted": True}, status=status.HTTP_200_OK)


class ProductoViewSet(viewsets.ViewSet):
    """Endpoints de Productos (Nacionales e Importados con Arancel)."""
    permission_classes = [method_table_permission("catalogo", "productos")]

    def list(self, request):
        repo = DjangoProductoRepository()
        cat_id = request.query_params.get("id_categoria")
        cat_param = int(cat_id) if cat_id else None
        productos = repo.listar(id_categoria=cat_param)
        data = []
        for p in productos:
            item = {
                "id_producto": p.id_producto,
                "sku": p.sku,
                "nombre": p.nombre,
                "id_categoria": p.id_categoria,
                "unidad_medida": p.unidad_medida.value,
                "precio_lista": p.precio_lista,
                "origen_comercial": p.origen_comercial.value,
                "estado": p.estado.value,
                "precio_final_arancelado": p.calcular_precio_final_con_arancel()
            }
            if p.importacion:
                item["importacion"] = {
                    "id_pais_origen": p.importacion.id_pais_origen,
                    "partida_arancelaria": p.importacion.partida_arancelaria,
                    "porcentaje_arancel": p.importacion.porcentaje_arancel
                }
            data.append(item)
        return Response(data, status=status.HTTP_200_OK)

    def retrieve(self, request, pk=None):
        # Permite buscar tanto por ID numérico como por SKU alfanumérico
        service = _get_service()
        try:
            if pk and pk.isdigit():
                repo = DjangoProductoRepository()
                p = repo.buscar_por_id(int(pk))
                if not p:
                    return Response({"error": f"Producto con ID {pk} no encontrado."}, status=status.HTTP_404_NOT_FOUND)
                res = service.consultar_por_sku(p.sku)
            else:
                res = service.consultar_por_sku(pk)
            return Response(res.__dict__, status=status.HTTP_200_OK)
        except ProductoNoEncontradoException as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)

    def create(self, request):
        serializer = ProductoSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            imp_dto = None
            raw_imp = serializer.validated_data.get("importacion")
            if raw_imp:
                imp_dto = ImportacionInputDTO(
                    id_pais_origen=raw_imp["id_pais_origen"],
                    partida_arancelaria=raw_imp["partida_arancelaria"],
                    porcentaje_arancel=float(raw_imp["porcentaje_arancel"])
                )

            dto = CrearProductoDTO(
                sku=serializer.validated_data["sku"],
                nombre=serializer.validated_data["nombre"],
                id_categoria=serializer.validated_data["id_categoria"],
                unidad_medida=serializer.validated_data["unidad_medida"],
                precio_lista=float(serializer.validated_data["precio_lista"]),
                origen_comercial=serializer.validated_data["origen_comercial"],
                importacion=imp_dto
            )
            res = service.crear_producto(dto)
            return Response(res.__dict__, status=status.HTTP_201_CREATED)
        except (CategoriaNoEncontradaException, PaisNoEncontradoException) as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def _find_producto(self, pk):
        if pk and str(pk).isdigit():
            return ProductoModel.objects.filter(id_producto=int(pk)).first()
        return ProductoModel.objects.filter(sku=pk).first()

    def partial_update(self, request, pk=None):
        prod = self._find_producto(pk)
        if not prod:
            return Response({"error": f"Producto {pk} no encontrado."}, status=status.HTTP_404_NOT_FOUND)
        for field in ("sku", "nombre", "unidad_medida", "precio_lista", "origen_comercial", "estado"):
            if field in request.data and request.data[field] is not None:
                setattr(prod, field, request.data[field])
        if "id_categoria" in request.data and request.data["id_categoria"] is not None:
            prod.id_categoria_id = int(request.data["id_categoria"])
        try:
            prod.save()
        except IntegrityError as exc:
            return Response({"error": f"Conflicto de integridad: {exc}"}, status=status.HTTP_409_CONFLICT)
        return Response({
            "id_producto": prod.id_producto,
            "sku": prod.sku,
            "nombre": prod.nombre,
            "id_categoria": prod.id_categoria_id,
            "unidad_medida": prod.unidad_medida,
            "precio_lista": float(prod.precio_lista),
            "origen_comercial": prod.origen_comercial,
            "estado": prod.estado,
        }, status=status.HTTP_200_OK)

    def destroy(self, request, pk=None):
        prod = self._find_producto(pk)
        if not prod:
            return Response({"error": f"Producto {pk} no encontrado."}, status=status.HTTP_404_NOT_FOUND)
        try:
            prod.delete()
        except IntegrityError:
            return Response({"error": "No se puede eliminar el producto porque tiene movimientos o registros asociados."}, status=status.HTTP_409_CONFLICT)
        return Response({"deleted": True}, status=status.HTTP_200_OK)
