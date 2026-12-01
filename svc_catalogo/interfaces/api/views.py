"""
Controladores REST (ViewSets) para Catálogo de Productos.
"""
from rest_framework import status, viewsets
from rest_framework.response import Response
from shared_kernel.infrastructure.rbac import method_table_permission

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
