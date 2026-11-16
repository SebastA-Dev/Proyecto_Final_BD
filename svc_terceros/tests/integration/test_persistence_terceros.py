"""
Pruebas de Integración con Django ORM para svc_terceros.
"""
import pytest
from svc_terceros.domain.models.entities import (
    Proveedor, ProductoProveedor, SegmentoCliente, Cliente, ClienteInternacional, DireccionCliente,
    NombreSegmento, TipoDocumento, AmbitoCliente, Incoterm
)
from svc_terceros.infrastructure.persistence.repositories import (
    DjangoProveedorRepository, DjangoProductoProveedorRepository,
    DjangoSegmentoClienteRepository, DjangoClienteRepository,
    DjangoDireccionClienteRepository
)

@pytest.mark.django_db
def test_proveedor_y_producto_proveedor_persistencia():
    prov_repo = DjangoProveedorRepository()
    prov = Proveedor(None, "NIT-800112233", "Alimentos Polar", 1, "Medellín", "ventas@polar.com", "6043332211")
    guardado_prov = prov_repo.guardar(prov)
    assert guardado_prov.id_proveedor is not None

    prod_prov_repo = DjangoProductoProveedorRepository()
    item = ProductoProveedor(id_producto=101, id_proveedor=guardado_prov.id_proveedor, costo_referencia=1500.0, plazo_entrega_dias=3)
    asociado = prod_prov_repo.asociar(item)
    assert asociado.id_producto == 101

    recuperado = prod_prov_repo.buscar_por_producto_y_proveedor(101, guardado_prov.id_proveedor)
    assert recuperado is not None
    assert recuperado.costo_referencia == 1500.0

@pytest.mark.django_db
def test_cliente_nacional_e_internacional_persistencia():
    seg_repo = DjangoSegmentoClienteRepository()
    seg = seg_repo.guardar(SegmentoCliente(None, NombreSegmento.DISTRIBUIDOR, 15.0, 45))

    cli_repo = DjangoClienteRepository()

    # 1. Cliente Internacional
    inter = ClienteInternacional(None, 2, "US-99887766", Incoterm.FOB, True)
    cli_inter = Cliente(
        None, seg.id_segmento, TipoDocumento.TAX_ID, "US-99887766",
        "Miami Imports LLC", "buyer@miamiimports.com", "+1 305 999",
        AmbitoCliente.INTERNACIONAL, 100000.0, datos_internacionales=inter
    )
    guardado_inter = cli_repo.guardar(cli_inter)
    assert guardado_inter.id_cliente is not None

    recuperado_inter = cli_repo.buscar_por_id(guardado_inter.id_cliente)
    assert recuperado_inter is not None
    assert recuperado_inter.datos_internacionales is not None
    assert recuperado_inter.datos_internacionales.codigo_tax_id == "US-99887766"

@pytest.mark.django_db
def test_direccion_cliente_inmutable():
    seg_repo = DjangoSegmentoClienteRepository()
    seg = seg_repo.guardar(SegmentoCliente(None, NombreSegmento.MINORISTA, 0.0, 0))

    cli_repo = DjangoClienteRepository()
    cli = cli_repo.guardar(Cliente(
        None, seg.id_segmento, TipoDocumento.CC, "79888999", "Pedro Alarcón",
        "pedro@gmail.com", "3004445566", AmbitoCliente.NACIONAL, 500000.0
    ))

    dir_repo = DjangoDireccionClienteRepository()
    dir1 = DireccionCliente(
        id_direccion="",
        id_cliente=cli.id_cliente,
        ciudad="Bogotá",
        direccion_entrega="Carrera 7 # 72-10",
        nombre_sucursal="Oficina Central",
        es_principal=True
    )
    guardada = dir_repo.registrar(dir1)
    assert len(guardada.id_direccion) == 36  # UUID válido

    direcciones = dir_repo.listar_por_cliente(cli.id_cliente)
    assert len(direcciones) == 1
    assert direcciones[0].direccion_entrega == "Carrera 7 # 72-10"
