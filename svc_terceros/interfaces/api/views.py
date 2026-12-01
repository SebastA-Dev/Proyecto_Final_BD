"""
Controladores REST (ViewSets) para Gestión de Terceros (ITercerosAPI).
"""
from django.db import IntegrityError
from rest_framework import status, viewsets
from rest_framework.response import Response
from shared_kernel.infrastructure.rbac import method_table_permission

from ...infrastructure.persistence.models import ClienteModel, ProveedorModel

from ..serializers.terceros_serializers import (
    ProveedorSerializer, ProductoProveedorSerializer,
    SegmentoClienteSerializer, ClienteSerializer, DireccionClienteSerializer
)
from ...application.services.terceros_services import TercerosApplicationService
from ...application.dtos.terceros_dtos import (
    RegistrarProveedorDTO, AsociarProductoProveedorDTO,
    CrearSegmentoDTO, RegistrarClienteDTO, DatosInternacionalesDTO, RegistrarDireccionDTO
)
from ...infrastructure.persistence.repositories import (
    DjangoProveedorRepository, DjangoProductoProveedorRepository,
    DjangoSegmentoClienteRepository, DjangoClienteRepository,
    DjangoDireccionClienteRepository
)
from ...domain.exceptions.exceptions import (
    ProveedorNoEncontradoException, ClienteNoEncontradoException,
    SegmentoNoEncontradoException, ViolacionUnicidadException
)

def _get_service() -> TercerosApplicationService:
    return TercerosApplicationService(
        proveedor_repo=DjangoProveedorRepository(),
        prod_prov_repo=DjangoProductoProveedorRepository(),
        segmento_repo=DjangoSegmentoClienteRepository(),
        cliente_repo=DjangoClienteRepository(),
        direccion_repo=DjangoDireccionClienteRepository()
    )


class ProveedorViewSet(viewsets.ViewSet):
    """Endpoints de administración de Proveedores."""
    permission_classes = [method_table_permission("terceros", "proveedores")]

    def list(self, request):
        repo = DjangoProveedorRepository()
        proveedores = repo.listar()
        data = [
            {
                "id_proveedor": p.id_proveedor,
                "identificacion": p.identificacion,
                "razon_social": p.razon_social,
                "id_pais": p.id_pais,
                "ciudad": p.ciudad,
                "correo": p.correo,
                "telefono": p.telefono,
                "estado": p.estado.value
            }
            for p in proveedores
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = ProveedorSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = RegistrarProveedorDTO(**serializer.validated_data)
            res = service.registrar_proveedor(dto)
            return Response({
                "id_proveedor": res.id_proveedor,
                "identificacion": res.identificacion,
                "razon_social": res.razon_social,
                "id_pais": res.id_pais,
                "ciudad": res.ciudad,
                "correo": res.correo,
                "telefono": res.telefono,
                "estado": res.estado.value
            }, status=status.HTTP_201_CREATED)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, pk=None):
        try:
            obj = ProveedorModel.objects.get(id_proveedor=pk)
        except (ProveedorModel.DoesNotExist, ValueError):
            return Response({"error": "Proveedor no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        for field in ("identificacion", "razon_social", "id_pais", "ciudad", "correo", "telefono", "estado"):
            if field in request.data:
                setattr(obj, field, request.data[field])
        try:
            obj.save()
        except IntegrityError as e:
            return Response({"error": f"Conflicto de integridad: {e}"}, status=status.HTTP_409_CONFLICT)
        return Response({
            "id_proveedor": obj.id_proveedor,
            "identificacion": obj.identificacion,
            "razon_social": obj.razon_social,
            "id_pais": obj.id_pais,
            "ciudad": obj.ciudad,
            "correo": obj.correo,
            "telefono": obj.telefono,
            "estado": obj.estado,
        })

    def destroy(self, request, pk=None):
        try:
            obj = ProveedorModel.objects.get(id_proveedor=pk)
        except (ProveedorModel.DoesNotExist, ValueError):
            return Response({"error": "Proveedor no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        try:
            obj.delete()
        except IntegrityError:
            return Response(
                {"error": "No se puede eliminar el proveedor porque tiene órdenes de compra o catálogo asociado."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response({"deleted": True}, status=status.HTTP_200_OK)


class ProductoProveedorViewSet(viewsets.ViewSet):
    """Endpoints de Catálogo Cruzado Producto-Proveedor."""
    permission_classes = [method_table_permission("terceros", "producto_proveedor")]

    def list(self, request):
        prov_id = request.query_params.get("id_proveedor")
        target_prov = int(prov_id) if prov_id else 1
        repo = DjangoProductoProveedorRepository()
        items = repo.listar_por_proveedor(target_prov)
        data = [
            {
                "id_producto": i.id_producto,
                "id_proveedor": i.id_proveedor,
                "costo_referencia": i.costo_referencia,
                "plazo_entrega_dias": i.plazo_entrega_dias,
                "estado": i.estado.value
            }
            for i in items
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = ProductoProveedorSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = AsociarProductoProveedorDTO(
                id_producto=serializer.validated_data["id_producto"],
                id_proveedor=serializer.validated_data["id_proveedor"],
                costo_referencia=float(serializer.validated_data["costo_referencia"]),
                plazo_entrega_dias=serializer.validated_data["plazo_entrega_dias"]
            )
            res = service.asociar_producto_proveedor(dto)
            return Response({
                "id_producto": res.id_producto,
                "id_proveedor": res.id_proveedor,
                "costo_referencia": res.costo_referencia,
                "plazo_entrega_dias": res.plazo_entrega_dias,
                "estado": res.estado.value
            }, status=status.HTTP_201_CREATED)
        except ProveedorNoEncontradoException as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class SegmentoClienteViewSet(viewsets.ViewSet):
    """Endpoints de Segmentos de Clientes."""
    permission_classes = [method_table_permission("terceros", "segmentos_cliente")]

    def list(self, request):
        repo = DjangoSegmentoClienteRepository()
        segmentos = repo.listar()
        data = [
            {
                "id_segmento": s.id_segmento,
                "nombre_segmento": s.nombre_segmento.value,
                "porcentaje_descuento_base": s.porcentaje_descuento_base,
                "dias_plazo_maximo": s.dias_plazo_maximo,
                "estado": s.estado.value
            }
            for s in segmentos
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = SegmentoClienteSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = CrearSegmentoDTO(
                nombre_segmento=serializer.validated_data["nombre_segmento"],
                porcentaje_descuento_base=float(serializer.validated_data["porcentaje_descuento_base"]),
                dias_plazo_maximo=serializer.validated_data["dias_plazo_maximo"]
            )
            res = service.crear_segmento(dto)
            return Response({
                "id_segmento": res.id_segmento,
                "nombre_segmento": res.nombre_segmento.value,
                "porcentaje_descuento_base": res.porcentaje_descuento_base,
                "dias_plazo_maximo": res.dias_plazo_maximo,
                "estado": res.estado.value
            }, status=status.HTTP_201_CREATED)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ClienteViewSet(viewsets.ViewSet):
    """Endpoints de Clientes (Nacionales e Internacionales)."""
    permission_classes = [method_table_permission("terceros", "clientes")]

    def list(self, request):
        repo = DjangoClienteRepository()
        clientes = repo.listar()
        data = []
        for c in clientes:
            item = {
                "id_cliente": c.id_cliente,
                "id_segmento": c.id_segmento,
                "tipo_documento": c.tipo_documento.value,
                "num_documento": c.num_documento,
                "nombre_completo": c.nombre_completo,
                "correo": c.correo,
                "telefono": c.telefono,
                "ambito_cliente": c.ambito_cliente.value,
                "cupo_credito": c.cupo_credito,
                "estado": c.estado.value
            }
            if c.datos_internacionales:
                item["datos_internacionales"] = {
                    "id_pais_residencia": c.datos_internacionales.id_pais_residencia,
                    "codigo_tax_id": c.datos_internacionales.codigo_tax_id,
                    "incoterm_habitual": c.datos_internacionales.incoterm_habitual.value,
                    "exento_impuestos": c.datos_internacionales.exento_impuestos
                }
            data.append(item)
        return Response(data, status=status.HTTP_200_OK)

    def retrieve(self, request, pk=None):
        repo = DjangoClienteRepository()
        cliente = repo.buscar_por_id(int(pk))
        if not cliente:
            return Response({"error": f"Cliente con ID {pk} no encontrado."}, status=status.HTTP_404_NOT_FOUND)

        data = {
            "id_cliente": cliente.id_cliente,
            "id_segmento": cliente.id_segmento,
            "tipo_documento": cliente.tipo_documento.value,
            "num_documento": cliente.num_documento,
            "nombre_completo": cliente.nombre_completo,
            "correo": cliente.correo,
            "telefono": cliente.telefono,
            "ambito_cliente": cliente.ambito_cliente.value,
            "cupo_credito": cliente.cupo_credito,
            "estado": cliente.estado.value
        }
        if cliente.datos_internacionales:
            data["datos_internacionales"] = {
                "id_pais_residencia": cliente.datos_internacionales.id_pais_residencia,
                "codigo_tax_id": cliente.datos_internacionales.codigo_tax_id,
                "incoterm_habitual": cliente.datos_internacionales.incoterm_habitual.value,
                "exento_impuestos": cliente.datos_internacionales.exento_impuestos
            }
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = ClienteSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            inter_dto = None
            raw_inter = serializer.validated_data.get("datos_internacionales")
            if raw_inter:
                inter_dto = DatosInternacionalesDTO(
                    id_pais_residencia=raw_inter["id_pais_residencia"],
                    codigo_tax_id=raw_inter["codigo_tax_id"],
                    incoterm_habitual=raw_inter["incoterm_habitual"],
                    exento_impuestos=raw_inter.get("exento_impuestos", True)
                )

            dto = RegistrarClienteDTO(
                id_segmento=serializer.validated_data["id_segmento"],
                tipo_documento=serializer.validated_data["tipo_documento"],
                num_documento=serializer.validated_data["num_documento"],
                nombre_completo=serializer.validated_data["nombre_completo"],
                correo=serializer.validated_data["correo"],
                telefono=serializer.validated_data["telefono"],
                ambito_cliente=serializer.validated_data["ambito_cliente"],
                cupo_credito=float(serializer.validated_data.get("cupo_credito", 0.0)),
                datos_internacionales=inter_dto
            )
            res = service.registrar_cliente(dto)
            data = {
                "id_cliente": res.id_cliente,
                "id_segmento": res.id_segmento,
                "tipo_documento": res.tipo_documento.value,
                "num_documento": res.num_documento,
                "nombre_completo": res.nombre_completo,
                "correo": res.correo,
                "telefono": res.telefono,
                "ambito_cliente": res.ambito_cliente.value,
                "cupo_credito": res.cupo_credito,
                "estado": res.estado.value
            }
            if res.datos_internacionales:
                data["datos_internacionales"] = {
                    "id_pais_residencia": res.datos_internacionales.id_pais_residencia,
                    "codigo_tax_id": res.datos_internacionales.codigo_tax_id,
                    "incoterm_habitual": res.datos_internacionales.incoterm_habitual.value,
                    "exento_impuestos": res.datos_internacionales.exento_impuestos
                }
            return Response(data, status=status.HTTP_201_CREATED)
        except SegmentoNoEncontradoException as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except ViolacionUnicidadException as e:
            return Response({"error": str(e)}, status=status.HTTP_409_CONFLICT)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    def partial_update(self, request, pk=None):
        cli = ClienteModel.objects.filter(id_cliente=int(pk)).first()
        if not cli:
            return Response({"error": f"Cliente {pk} no encontrado."}, status=status.HTTP_404_NOT_FOUND)
        for field in ("nombre_completo", "correo", "telefono", "ambito_cliente", "cupo_credito", "estado"):
            if field in request.data and request.data[field] is not None:
                setattr(cli, field, request.data[field])
        if "id_segmento" in request.data and request.data["id_segmento"] is not None:
            cli.id_segmento_id = int(request.data["id_segmento"])
        try:
            cli.save()
        except IntegrityError as exc:
            return Response({"error": f"Conflicto de integridad: {exc}"}, status=status.HTTP_409_CONFLICT)
        return Response({
            "id_cliente": cli.id_cliente,
            "id_segmento": cli.id_segmento_id,
            "tipo_documento": cli.tipo_documento,
            "num_documento": cli.num_documento,
            "nombre_completo": cli.nombre_completo,
            "correo": cli.correo,
            "telefono": cli.telefono,
            "ambito_cliente": cli.ambito_cliente,
            "cupo_credito": float(cli.cupo_credito),
            "estado": cli.estado,
        }, status=status.HTTP_200_OK)

    def destroy(self, request, pk=None):
        cli = ClienteModel.objects.filter(id_cliente=int(pk)).first()
        if not cli:
            return Response({"error": f"Cliente {pk} no encontrado."}, status=status.HTTP_404_NOT_FOUND)
        try:
            cli.delete()
        except IntegrityError:
            return Response({"error": "No se puede eliminar el cliente porque tiene direcciones o pedidos asociados."}, status=status.HTTP_409_CONFLICT)
        return Response({"deleted": True}, status=status.HTTP_200_OK)


class DireccionClienteViewSet(viewsets.ViewSet):
    """Endpoints de libreta de direcciones inmutable (UUIDv7)."""
    permission_classes = [method_table_permission("terceros", "direcciones_cliente")]

    def list(self, request):
        cli_id = request.query_params.get("id_cliente")
        target_cli = int(cli_id) if cli_id else 1
        repo = DjangoDireccionClienteRepository()
        direcciones = repo.listar_por_cliente(target_cli)
        data = [
            {
                "id_direccion": d.id_direccion,
                "id_cliente": d.id_cliente,
                "ciudad": d.ciudad,
                "direccion_entrega": d.direccion_entrega,
                "nombre_sucursal": d.nombre_sucursal,
                "es_principal": d.es_principal,
                "fecha_registro": d.fecha_registro.isoformat(),
                "estado": d.estado.value
            }
            for d in direcciones
        ]
        return Response(data, status=status.HTTP_200_OK)

    def create(self, request):
        serializer = DireccionClienteSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        service = _get_service()
        try:
            dto = RegistrarDireccionDTO(
                id_cliente=serializer.validated_data["id_cliente"],
                ciudad=serializer.validated_data["ciudad"],
                direccion_entrega=serializer.validated_data["direccion_entrega"],
                nombre_sucursal=serializer.validated_data["nombre_sucursal"],
                es_principal=serializer.validated_data.get("es_principal", False)
            )
            res = service.registrar_direccion(dto)
            return Response({
                "id_direccion": res.id_direccion,
                "id_cliente": res.id_cliente,
                "ciudad": res.ciudad,
                "direccion_entrega": res.direccion_entrega,
                "nombre_sucursal": res.nombre_sucursal,
                "es_principal": res.es_principal,
                "fecha_registro": res.fecha_registro.isoformat(),
                "estado": res.estado.value
            }, status=status.HTTP_201_CREATED)
        except ClienteNoEncontradoException as e:
            return Response({"error": str(e)}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
