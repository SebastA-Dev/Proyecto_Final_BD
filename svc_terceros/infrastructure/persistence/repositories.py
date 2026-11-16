"""
Implementación concreta de repositorios usando Django ORM para Terceros.
"""
from typing import List, Optional
import uuid
from ...domain.models.entities import (
    Proveedor, ProductoProveedor, SegmentoCliente, Cliente, ClienteInternacional, DireccionCliente,
    EstadoGeneral, NombreSegmento, TipoDocumento, AmbitoCliente, Incoterm
)
from ...domain.repositories.interfaces import (
    ProveedorRepositoryInterface, ProductoProveedorRepositoryInterface,
    SegmentoClienteRepositoryInterface, ClienteRepositoryInterface,
    DireccionClienteRepositoryInterface
)
from .models import (
    ProveedorModel, ProductoProveedorModel, SegmentoClienteModel,
    ClienteModel, ClienteInternacionalModel, DireccionClienteModel
)

class DjangoProveedorRepository(ProveedorRepositoryInterface):
    def _to_entity(self, model: ProveedorModel) -> Proveedor:
        return Proveedor(
            id_proveedor=model.id_proveedor,
            identificacion=model.identificacion,
            razon_social=model.razon_social,
            id_pais=model.id_pais,
            ciudad=model.ciudad,
            correo=model.correo,
            telefono=model.telefono,
            estado=EstadoGeneral(model.estado)
        )

    def guardar(self, proveedor: Proveedor) -> Proveedor:
        if proveedor.id_proveedor:
            model = ProveedorModel.objects.get(id_proveedor=proveedor.id_proveedor)
            model.identificacion = proveedor.identificacion
            model.razon_social = proveedor.razon_social
            model.id_pais = proveedor.id_pais
            model.ciudad = proveedor.ciudad
            model.correo = proveedor.correo
            model.telefono = proveedor.telefono
            model.estado = proveedor.estado.value
            model.save()
        else:
            model = ProveedorModel.objects.create(
                identificacion=proveedor.identificacion,
                razon_social=proveedor.razon_social,
                id_pais=proveedor.id_pais,
                ciudad=proveedor.ciudad,
                correo=proveedor.correo,
                telefono=proveedor.telefono,
                estado=proveedor.estado.value
            )
        return self._to_entity(model)

    def buscar_por_id(self, id_proveedor: int) -> Optional[Proveedor]:
        try:
            return self._to_entity(ProveedorModel.objects.get(id_proveedor=id_proveedor))
        except ProveedorModel.DoesNotExist:
            return None

    def buscar_por_identificacion(self, identificacion: str) -> Optional[Proveedor]:
        try:
            return self._to_entity(ProveedorModel.objects.get(identificacion=identificacion))
        except ProveedorModel.DoesNotExist:
            return None

    def listar(self) -> List[Proveedor]:
        return [self._to_entity(m) for m in ProveedorModel.objects.all()]


class DjangoProductoProveedorRepository(ProductoProveedorRepositoryInterface):
    def asociar(self, item: ProductoProveedor) -> ProductoProveedor:
        model, _ = ProductoProveedorModel.objects.update_or_create(
            id_producto=item.id_producto,
            id_proveedor_id=item.id_proveedor,
            defaults={
                'costo_referencia': item.costo_referencia,
                'plazo_entrega_dias': item.plazo_entrega_dias,
                'estado': item.estado.value
            }
        )
        return item

    def listar_por_proveedor(self, id_proveedor: int) -> List[ProductoProveedor]:
        return [
            ProductoProveedor(
                id_producto=m.id_producto,
                id_proveedor=m.id_proveedor_id,
                costo_referencia=float(m.costo_referencia),
                plazo_entrega_dias=m.plazo_entrega_dias,
                estado=EstadoGeneral(m.estado)
            )
            for m in ProductoProveedorModel.objects.filter(id_proveedor_id=id_proveedor)
        ]

    def buscar_por_producto_y_proveedor(self, id_producto: int, id_proveedor: int) -> Optional[ProductoProveedor]:
        try:
            m = ProductoProveedorModel.objects.get(id_producto=id_producto, id_proveedor_id=id_proveedor)
            return ProductoProveedor(
                id_producto=m.id_producto,
                id_proveedor=m.id_proveedor_id,
                costo_referencia=float(m.costo_referencia),
                plazo_entrega_dias=m.plazo_entrega_dias,
                estado=EstadoGeneral(m.estado)
            )
        except ProductoProveedorModel.DoesNotExist:
            return None


class DjangoSegmentoClienteRepository(SegmentoClienteRepositoryInterface):
    def _to_entity(self, model: SegmentoClienteModel) -> SegmentoCliente:
        return SegmentoCliente(
            id_segmento=model.id_segmento,
            nombre_segmento=NombreSegmento(model.nombre_segmento),
            porcentaje_descuento_base=float(model.porcentaje_descuento_base),
            dias_plazo_maximo=model.dias_plazo_maximo,
            estado=EstadoGeneral(model.estado)
        )

    def guardar(self, segmento: SegmentoCliente) -> SegmentoCliente:
        if segmento.id_segmento:
            m = SegmentoClienteModel.objects.get(id_segmento=segmento.id_segmento)
            m.nombre_segmento = segmento.nombre_segmento.value
            m.porcentaje_descuento_base = segmento.porcentaje_descuento_base
            m.dias_plazo_maximo = segmento.dias_plazo_maximo
            m.estado = segmento.estado.value
            m.save()
        else:
            m = SegmentoClienteModel.objects.create(
                nombre_segmento=segmento.nombre_segmento.value,
                porcentaje_descuento_base=segmento.porcentaje_descuento_base,
                dias_plazo_maximo=segmento.dias_plazo_maximo,
                estado=segmento.estado.value
            )
        return self._to_entity(m)

    def buscar_por_id(self, id_segmento: int) -> Optional[SegmentoCliente]:
        try:
            return self._to_entity(SegmentoClienteModel.objects.get(id_segmento=id_segmento))
        except SegmentoClienteModel.DoesNotExist:
            return None

    def listar(self) -> List[SegmentoCliente]:
        return [self._to_entity(m) for m in SegmentoClienteModel.objects.all()]


class DjangoClienteRepository(ClienteRepositoryInterface):
    def _to_entity(self, model: ClienteModel) -> Cliente:
        inter_entity = None
        if hasattr(model, 'datos_internacionales') and model.datos_internacionales is not None:
            dm = model.datos_internacionales
            inter_entity = ClienteInternacional(
                id_cliente=dm.id_cliente_id,
                id_pais_residencia=dm.id_pais_residencia,
                codigo_tax_id=dm.codigo_tax_id,
                incoterm_habitual=Incoterm(dm.incoterm_habitual),
                exento_impuestos=dm.exento_impuestos
            )

        return Cliente(
            id_cliente=model.id_cliente,
            id_segmento=model.id_segmento_id,
            tipo_documento=TipoDocumento(model.tipo_documento),
            num_documento=model.num_documento,
            nombre_completo=model.nombre_completo,
            correo=model.correo,
            telefono=model.telefono,
            ambito_cliente=AmbitoCliente(model.ambito_cliente),
            cupo_credito=float(model.cupo_credito),
            estado=EstadoGeneral(model.estado),
            datos_internacionales=inter_entity
        )

    def guardar(self, cliente: Cliente) -> Cliente:
        if cliente.id_cliente:
            m = ClienteModel.objects.get(id_cliente=cliente.id_cliente)
            m.id_segmento_id = cliente.id_segmento
            m.tipo_documento = cliente.tipo_documento.value
            m.num_documento = cliente.num_documento
            m.nombre_completo = cliente.nombre_completo
            m.correo = cliente.correo
            m.telefono = cliente.telefono
            m.ambito_cliente = cliente.ambito_cliente.value
            m.cupo_credito = cliente.cupo_credito
            m.estado = cliente.estado.value
            m.save()
        else:
            m = ClienteModel.objects.create(
                id_segmento_id=cliente.id_segmento,
                tipo_documento=cliente.tipo_documento.value,
                num_documento=cliente.num_documento,
                nombre_completo=cliente.nombre_completo,
                correo=cliente.correo,
                telefono=cliente.telefono,
                ambito_cliente=cliente.ambito_cliente.value,
                cupo_credito=cliente.cupo_credito,
                estado=cliente.estado.value
            )

        if cliente.ambito_cliente == AmbitoCliente.INTERNACIONAL and cliente.datos_internacionales:
            ClienteInternacionalModel.objects.update_or_create(
                id_cliente=m,
                defaults={
                    'id_pais_residencia': cliente.datos_internacionales.id_pais_residencia,
                    'codigo_tax_id': cliente.datos_internacionales.codigo_tax_id,
                    'incoterm_habitual': cliente.datos_internacionales.incoterm_habitual.value,
                    'exento_impuestos': cliente.datos_internacionales.exento_impuestos
                }
            )

        return self._to_entity(m)

    def buscar_por_id(self, id_cliente: int) -> Optional[Cliente]:
        try:
            m = ClienteModel.objects.select_related('datos_internacionales').get(id_cliente=id_cliente)
            return self._to_entity(m)
        except ClienteModel.DoesNotExist:
            return None

    def buscar_por_documento(self, tipo_documento: str, num_documento: str) -> Optional[Cliente]:
        try:
            m = ClienteModel.objects.select_related('datos_internacionales').get(
                tipo_documento=tipo_documento, num_documento=num_documento
            )
            return self._to_entity(m)
        except ClienteModel.DoesNotExist:
            return None

    def listar(self) -> List[Cliente]:
        return [self._to_entity(m) for m in ClienteModel.objects.select_related('datos_internacionales').all()]


class DjangoDireccionClienteRepository(DireccionClienteRepositoryInterface):
    def registrar(self, direccion: DireccionCliente) -> DireccionCliente:
        m = DireccionClienteModel.objects.create(
            id_direccion=uuid.UUID(direccion.id_direccion),
            id_cliente_id=direccion.id_cliente,
            ciudad=direccion.ciudad,
            direccion_entrega=direccion.direccion_entrega,
            nombre_sucursal=direccion.nombre_sucursal,
            es_principal=direccion.es_principal,
            estado=direccion.estado.value
        )
        return DireccionCliente(
            id_direccion=str(m.id_direccion),
            id_cliente=m.id_cliente_id,
            ciudad=m.ciudad,
            direccion_entrega=m.direccion_entrega,
            nombre_sucursal=m.nombre_sucursal,
            es_principal=m.es_principal,
            fecha_registro=m.fecha_registro,
            estado=EstadoGeneral(m.estado)
        )

    def listar_por_cliente(self, id_cliente: int) -> List[DireccionCliente]:
        return [
            DireccionCliente(
                id_direccion=str(m.id_direccion),
                id_cliente=m.id_cliente_id,
                ciudad=m.ciudad,
                direccion_entrega=m.direccion_entrega,
                nombre_sucursal=m.nombre_sucursal,
                es_principal=m.es_principal,
                fecha_registro=m.fecha_registro,
                estado=EstadoGeneral(m.estado)
            )
            for m in DireccionClienteModel.objects.filter(id_cliente_id=id_cliente)
        ]
