"""
Casos de uso para Gestión de Terceros (Clientes y Proveedores).
"""
import uuid
from typing import List, Optional
from ..dtos.terceros_dtos import (
    RegistrarProveedorDTO, AsociarProductoProveedorDTO,
    CrearSegmentoDTO, RegistrarClienteDTO, RegistrarDireccionDTO
)
from ...domain.models.entities import (
    Proveedor, ProductoProveedor, SegmentoCliente, Cliente, ClienteInternacional, DireccionCliente,
    NombreSegmento, TipoDocumento, AmbitoCliente, Incoterm, EstadoGeneral
)
from ...domain.exceptions.exceptions import (
    ProveedorNoEncontradoException, ClienteNoEncontradoException,
    SegmentoNoEncontradoException, ViolacionUnicidadException
)
from ...domain.repositories.interfaces import (
    ProveedorRepositoryInterface, ProductoProveedorRepositoryInterface,
    SegmentoClienteRepositoryInterface, ClienteRepositoryInterface,
    DireccionClienteRepositoryInterface
)

class TercerosApplicationService:
    def __init__(
        self,
        proveedor_repo: ProveedorRepositoryInterface,
        prod_prov_repo: ProductoProveedorRepositoryInterface,
        segmento_repo: SegmentoClienteRepositoryInterface,
        cliente_repo: ClienteRepositoryInterface,
        direccion_repo: DireccionClienteRepositoryInterface
    ):
        self.proveedor_repo = proveedor_repo
        self.prod_prov_repo = prod_prov_repo
        self.segmento_repo = segmento_repo
        self.cliente_repo = cliente_repo
        self.direccion_repo = direccion_repo

    def registrar_proveedor(self, dto: RegistrarProveedorDTO) -> Proveedor:
        if self.proveedor_repo.buscar_por_identificacion(dto.identificacion):
            raise ViolacionUnicidadException(f"Ya existe un proveedor con identificación {dto.identificacion}")

        prov = Proveedor(
            id_proveedor=None,
            identificacion=dto.identificacion,
            razon_social=dto.razon_social,
            id_pais=dto.id_pais,
            ciudad=dto.ciudad,
            correo=dto.correo,
            telefono=dto.telefono
        )
        return self.proveedor_repo.guardar(prov)

    def asociar_producto_proveedor(self, dto: AsociarProductoProveedorDTO) -> ProductoProveedor:
        prov = self.proveedor_repo.buscar_por_id(dto.id_proveedor)
        if not prov:
            raise ProveedorNoEncontradoException(f"No existe proveedor con ID {dto.id_proveedor}")

        item = ProductoProveedor(
            id_producto=dto.id_producto,
            id_proveedor=dto.id_proveedor,
            costo_referencia=dto.costo_referencia,
            plazo_entrega_dias=dto.plazo_entrega_dias
        )
        return self.prod_prov_repo.asociar(item)

    def crear_segmento(self, dto: CrearSegmentoDTO) -> SegmentoCliente:
        seg = SegmentoCliente(
            id_segmento=None,
            nombre_segmento=NombreSegmento(dto.nombre_segmento),
            porcentaje_descuento_base=dto.porcentaje_descuento_base,
            dias_plazo_maximo=dto.dias_plazo_maximo
        )
        return self.segmento_repo.guardar(seg)

    def registrar_cliente(self, dto: RegistrarClienteDTO) -> Cliente:
        seg = self.segmento_repo.buscar_por_id(dto.id_segmento)
        if not seg:
            raise SegmentoNoEncontradoException(f"No existe segmento con ID {dto.id_segmento}")

        if self.cliente_repo.buscar_por_documento(dto.tipo_documento, dto.num_documento):
            raise ViolacionUnicidadException(f"Ya existe un cliente con {dto.tipo_documento} {dto.num_documento}")

        inter_entity = None
        if dto.ambito_cliente == AmbitoCliente.INTERNACIONAL.value:
            if not dto.datos_internacionales:
                raise ValueError("Para clientes INTERNACIONALES es obligatorio ingresar datos fiscales internacionales.")
            inter_entity = ClienteInternacional(
                id_cliente=None,
                id_pais_residencia=dto.datos_internacionales.id_pais_residencia,
                codigo_tax_id=dto.datos_internacionales.codigo_tax_id,
                incoterm_habitual=Incoterm(dto.datos_internacionales.incoterm_habitual),
                exento_impuestos=dto.datos_internacionales.exento_impuestos
            )

        cliente = Cliente(
            id_cliente=None,
            id_segmento=dto.id_segmento,
            tipo_documento=TipoDocumento(dto.tipo_documento),
            num_documento=dto.num_documento,
            nombre_completo=dto.nombre_completo,
            correo=dto.correo,
            telefono=dto.telefono,
            ambito_cliente=AmbitoCliente(dto.ambito_cliente),
            cupo_credito=dto.cupo_credito,
            datos_internacionales=inter_entity
        )
        return self.cliente_repo.guardar(cliente)

    def registrar_direccion(self, dto: RegistrarDireccionDTO) -> DireccionCliente:
        cliente = self.cliente_repo.buscar_por_id(dto.id_cliente)
        if not cliente:
            raise ClienteNoEncontradoException(f"No existe cliente con ID {dto.id_cliente}")

        direccion = DireccionCliente(
            id_direccion=str(uuid.uuid4()),
            id_cliente=dto.id_cliente,
            ciudad=dto.ciudad,
            direccion_entrega=dto.direccion_entrega,
            nombre_sucursal=dto.nombre_sucursal,
            es_principal=dto.es_principal
        )
        return self.direccion_repo.registrar(direccion)
