"""
Modelos Django ORM para el esquema 'catalogo'.
Reflejan con exactitud las tablas: paises, categorias, productos y productos_importacion.
"""
import os
import sys
from django.db import models

IS_TESTING = 'pytest' in sys.modules or os.environ.get('DJANGO_TEST') == 'True'


class PaisModel(models.Model):
    id_pais = models.AutoField(primary_key=True)
    codigo_iso = models.CharField(max_length=3, unique=True, null=False)
    nombre = models.CharField(max_length=80, unique=True, null=False)
    moneda_oficial = models.CharField(max_length=3, null=False)
    estado = models.CharField(
        max_length=20,
        choices=[
            ('ACTIVO', 'Activo'),
            ('INACTIVO', 'Inactivo'),
        ],
        default='ACTIVO',
        null=False
    )

    class Meta:
        managed = IS_TESTING
        db_table = 'paises'
        verbose_name = 'País'
        verbose_name_plural = 'Países'


class CategoriaModel(models.Model):
    id_categoria = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=80, unique=True, null=False)
    descripcion = models.CharField(max_length=250, null=False)
    estado = models.CharField(
        max_length=20,
        choices=[
            ('ACTIVO', 'Activo'),
            ('INACTIVO', 'Inactivo'),
        ],
        default='ACTIVO',
        null=False
    )

    class Meta:
        managed = IS_TESTING
        db_table = 'categorias'
        verbose_name = 'Categoría'
        verbose_name_plural = 'Categorías'


class ProductoModel(models.Model):
    id_producto = models.AutoField(primary_key=True)
    sku = models.CharField(max_length=40, unique=True, null=False)
    nombre = models.CharField(max_length=150, null=False)
    id_categoria = models.ForeignKey(
        CategoriaModel,
        on_delete=models.RESTRICT,
        db_column='id_categoria',
        related_name='productos'
    )
    unidad_medida = models.CharField(
        max_length=20,
        choices=[
            ('UNIDAD', 'Unidad'),
            ('CAJA', 'Caja'),
            ('KG', 'Kilogramo'),
            ('LITRO', 'Litro'),
            ('PALLET', 'Pallet'),
        ],
        null=False
    )
    precio_lista = models.DecimalField(max_digits=12, decimal_places=2, null=False)
    origen_comercial = models.CharField(
        max_length=20,
        choices=[
            ('NACIONAL', 'Nacional'),
            ('IMPORTADO', 'Importado'),
        ],
        null=False
    )
    estado = models.CharField(
        max_length=20,
        choices=[
            ('ACTIVO', 'Activo'),
            ('INACTIVO', 'Inactivo'),
            ('DESCONTINUADO', 'Descontinuado'),
        ],
        default='ACTIVO',
        null=False
    )

    class Meta:
        managed = IS_TESTING
        db_table = 'productos'
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'


class ProductoImportacionModel(models.Model):
    id_producto = models.OneToOneField(
        ProductoModel,
        on_delete=models.CASCADE,
        primary_key=True,
        db_column='id_producto',
        related_name='importacion'
    )
    id_pais_origen = models.ForeignKey(
        PaisModel,
        on_delete=models.RESTRICT,
        db_column='id_pais_origen',
        related_name='productos_importados'
    )
    partida_arancelaria = models.CharField(max_length=20, null=False)
    porcentaje_arancel = models.DecimalField(max_digits=5, decimal_places=2, null=False)

    class Meta:
        managed = IS_TESTING
        db_table = 'productos_importacion'
        verbose_name = 'Producto de Importación'
        verbose_name_plural = 'Productos de Importación'
