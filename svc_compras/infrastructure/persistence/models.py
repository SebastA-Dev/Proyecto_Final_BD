"""
Modelos Django ORM para el esquema 'compras'.
Reflejan las tablas: ordenes_compra, detalle_orden_compra, recepciones_compra y detalle_recepcion.
"""
import os
import sys
import uuid
from django.db import models

IS_TESTING = 'pytest' in sys.modules or os.environ.get('DJANGO_TEST') == 'True'


class OrdenCompraModel(models.Model):
    id_orden_compra = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    id_relacion = models.UUIDField(null=False)  # Saga Correlation UUID
    id_proveedor = models.IntegerField(null=False)  # REF terceros.proveedores
    id_almacen_destino = models.IntegerField(null=False)  # REF infraestructura.almacenes
    id_empleado = models.IntegerField(null=False)  # REF identidad.empleados
    fecha_orden = models.DateField(auto_now_add=True)
    fecha_estimada = models.DateField(null=False)
    estado = models.CharField(
        max_length=30,
        choices=[
            ('EMITIDA', 'Emitida'),
            ('RECIBIDA_PARCIAL', 'Recibida Parcial'),
            ('COMPLETADA', 'Completada'),
            ('CANCELADA', 'Cancelada'),
        ],
        default='EMITIDA',
        null=False
    )
    rechazo = models.BooleanField(default=False, null=False)

    class Meta:
        managed = IS_TESTING
        db_table = 'ordenes_compra'
        verbose_name = 'Orden de Compra'
        verbose_name_plural = 'Órdenes de Compra'
        ordering = ['-fecha_orden']


class DetalleOrdenCompraModel(models.Model):
    pk = models.CompositePrimaryKey('id_orden_compra', 'id_producto')
    id_orden_compra = models.ForeignKey(
        OrdenCompraModel,
        on_delete=models.CASCADE,
        db_column='id_orden_compra',
        related_name='detalles'
    )
    id_producto = models.IntegerField(null=False)  # REF catalogo.productos
    cantidad_solicitada = models.IntegerField(null=False)
    costo_unitario = models.DecimalField(max_digits=12, decimal_places=2, null=False)

    class Meta:
        managed = IS_TESTING
        db_table = 'detalle_orden_compra'
        verbose_name = 'Detalle de Orden de Compra'
        verbose_name_plural = 'Detalles de Orden de Compra'


class RecepcionCompraModel(models.Model):
    id_recepcion = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    id_relacion = models.UUIDField(null=False)  # Saga Correlation UUID
    id_orden_compra = models.ForeignKey(
        OrdenCompraModel,
        on_delete=models.RESTRICT,
        db_column='id_orden_compra',
        related_name='recepciones'
    )
    id_despacho = models.UUIDField(null=False)  # REF transporte.despachos_transporte
    fecha_recepcion = models.DateField(auto_now_add=True)
    estado = models.CharField(
        max_length=30,
        choices=[
            ('ACEPTADA_TOTAL', 'Aceptada Total'),
            ('ACEPTADA_PARCIAL', 'Aceptada Parcial'),
            ('RECHAZADA', 'Rechazada'),
        ],
        default='ACEPTADA_TOTAL',
        null=False
    )
    rechazo = models.BooleanField(default=False, null=False)

    class Meta:
        managed = IS_TESTING
        db_table = 'recepciones_compra'
        verbose_name = 'Recepción de Compra'
        verbose_name_plural = 'Recepciones de Compra'
        ordering = ['-fecha_recepcion']


class DetalleRecepcionModel(models.Model):
    pk = models.CompositePrimaryKey('id_recepcion', 'id_producto')
    id_recepcion = models.ForeignKey(
        RecepcionCompraModel,
        on_delete=models.CASCADE,
        db_column='id_recepcion',
        related_name='detalles'
    )
    id_producto = models.IntegerField(null=False)  # REF catalogo.productos
    cantidad_recibida = models.IntegerField(null=False)

    class Meta:
        managed = IS_TESTING
        db_table = 'detalle_recepcion'
        verbose_name = 'Detalle de Recepción'
        verbose_name_plural = 'Detalles de Recepción'
