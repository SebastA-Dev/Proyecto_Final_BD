"""
Modelos Django ORM para el esquema 'terceros'.
Reflejan las tablas: proveedores, producto_proveedor, segmentos_cliente, clientes, clientes_internacionales y direcciones_cliente.
"""
import os
import sys
import uuid
from django.db import models

IS_TESTING = 'pytest' in sys.modules or os.environ.get('DJANGO_TEST') == 'True'


class ProveedorModel(models.Model):
    id_proveedor = models.AutoField(primary_key=True)
    identificacion = models.CharField(max_length=30, unique=True, null=False)
    razon_social = models.CharField(max_length=150, null=False)
    id_pais = models.IntegerField(null=False)  # REF catalogo.paises
    ciudad = models.CharField(max_length=80, null=False)
    correo = models.EmailField(max_length=120, unique=True, null=False)
    telefono = models.CharField(max_length=25, null=False)
    estado = models.CharField(
        max_length=20,
        choices=[('ACTIVO', 'Activo'), ('INACTIVO', 'Inactivo')],
        default='ACTIVO',
        null=False
    )

    class Meta:
        managed = IS_TESTING
        db_table = 'proveedores'
        verbose_name = 'Proveedor'
        verbose_name_plural = 'Proveedores'


class ProductoProveedorModel(models.Model):
    pk = models.CompositePrimaryKey('id_producto', 'id_proveedor')
    id_producto = models.IntegerField(null=False)  # REF catalogo.productos
    id_proveedor = models.ForeignKey(
        ProveedorModel,
        on_delete=models.CASCADE,
        db_column='id_proveedor',
        related_name='productos_ofrecidos'
    )
    costo_referencia = models.DecimalField(max_digits=12, decimal_places=2, null=False)
    plazo_entrega_dias = models.IntegerField(null=False)
    estado = models.CharField(
        max_length=20,
        choices=[('ACTIVO', 'Activo'), ('INACTIVO', 'Inactivo')],
        default='ACTIVO',
        null=False
    )

    class Meta:
        managed = IS_TESTING
        db_table = 'producto_proveedor'
        verbose_name = 'Producto por Proveedor'
        verbose_name_plural = 'Productos por Proveedor'


class SegmentoClienteModel(models.Model):
    id_segmento = models.AutoField(primary_key=True)
    nombre_segmento = models.CharField(
        max_length=30,
        choices=[
            ('MINORISTA', 'Minorista'),
            ('MAYORISTA', 'Mayorista'),
            ('CORPORATIVO', 'Corporativo'),
            ('DISTRIBUIDOR', 'Distribuidor'),
        ],
        unique=True,
        null=False
    )
    porcentaje_descuento_base = models.DecimalField(max_digits=5, decimal_places=2, null=False)
    dias_plazo_maximo = models.IntegerField(null=False)
    estado = models.CharField(
        max_length=20,
        choices=[('ACTIVO', 'Activo'), ('INACTIVO', 'Inactivo')],
        default='ACTIVO',
        null=False
    )

    class Meta:
        managed = IS_TESTING
        db_table = 'segmentos_cliente'
        verbose_name = 'Segmento de Cliente'
        verbose_name_plural = 'Segmentos de Cliente'


class ClienteModel(models.Model):
    id_cliente = models.AutoField(primary_key=True)
    id_segmento = models.ForeignKey(
        SegmentoClienteModel,
        on_delete=models.RESTRICT,
        db_column='id_segmento',
        related_name='clientes'
    )
    tipo_documento = models.CharField(
        max_length=20,
        choices=[
            ('CC', 'Cédula de Ciudadanía'),
            ('NIT', 'Número de Identificación Tributaria'),
            ('CE', 'Cédula de Extranjería'),
            ('PASAPORTE', 'Pasaporte'),
            ('TAX_ID', 'Tax ID Internacional'),
        ],
        null=False
    )
    num_documento = models.CharField(max_length=30, null=False)
    nombre_completo = models.CharField(max_length=150, null=False)
    correo = models.EmailField(max_length=120, unique=True, null=False)
    telefono = models.CharField(max_length=25, null=False)
    ambito_cliente = models.CharField(
        max_length=20,
        choices=[('NACIONAL', 'Nacional'), ('INTERNACIONAL', 'Internacional')],
        null=False
    )
    cupo_credito = models.DecimalField(max_digits=14, decimal_places=2, default=0.00, null=False)
    estado = models.CharField(
        max_length=20,
        choices=[('ACTIVO', 'Activo'), ('INACTIVO', 'Inactivo')],
        default='ACTIVO',
        null=False
    )

    class Meta:
        managed = IS_TESTING
        db_table = 'clientes'
        unique_together = ('tipo_documento', 'num_documento')
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'


class ClienteInternacionalModel(models.Model):
    id_cliente = models.OneToOneField(
        ClienteModel,
        on_delete=models.CASCADE,
        primary_key=True,
        db_column='id_cliente',
        related_name='datos_internacionales'
    )
    id_pais_residencia = models.IntegerField(null=False)  # REF catalogo.paises
    codigo_tax_id = models.CharField(max_length=40, unique=True, null=False)
    incoterm_habitual = models.CharField(
        max_length=10,
        choices=[
            ('EXW', 'Ex Works'),
            ('FOB', 'Free on Board'),
            ('CIF', 'Cost, Insurance and Freight'),
            ('DAP', 'Delivered at Place'),
            ('DDP', 'Delivered Duty Paid'),
        ],
        null=False
    )
    exento_impuestos = models.BooleanField(default=True, null=False)

    class Meta:
        managed = IS_TESTING
        db_table = 'clientes_internacionales'
        verbose_name = 'Cliente Internacional'
        verbose_name_plural = 'Clientes Internacionales'


class DireccionClienteModel(models.Model):
    id_direccion = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    id_cliente = models.ForeignKey(
        ClienteModel,
        on_delete=models.RESTRICT,
        db_column='id_cliente',
        related_name='direcciones'
    )
    ciudad = models.CharField(max_length=80, null=False)
    direccion_entrega = models.CharField(max_length=150, null=False)
    nombre_sucursal = models.CharField(max_length=80, null=False)
    es_principal = models.BooleanField(default=False, null=False)
    fecha_registro = models.DateTimeField(auto_now_add=True)
    estado = models.CharField(
        max_length=20,
        choices=[('ACTIVO', 'Activo'), ('INACTIVO', 'Inactivo')],
        default='ACTIVO',
        null=False
    )

    class Meta:
        managed = IS_TESTING
        db_table = 'direcciones_cliente'
        verbose_name = 'Dirección de Cliente'
        verbose_name_plural = 'Direcciones de Cliente'
        ordering = ['-fecha_registro']
