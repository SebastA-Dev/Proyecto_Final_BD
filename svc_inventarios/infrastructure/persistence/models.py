"""
Modelos Django ORM para el esquema 'inventarios'.
Reflejan las tablas particionadas por sede: inventarios, transferencias, detalle_transferencia y ajustes_inventario.
"""
from django.db import models
import uuid

class ItemInventarioModel(models.Model):
    id_sede = models.IntegerField(null=False)  # FHP List Partitioning
    id_almacen = models.IntegerField(null=False)  # REF infraestructura.almacenes
    id_producto = models.IntegerField(null=False)  # REF catalogo.productos
    id_ubicacion = models.IntegerField(null=False)  # REF infraestructura.ubicaciones_almacen
    existencia_fisica = models.IntegerField(default=0, null=False)
    existencia_reservada = models.IntegerField(default=0, null=False)
    stock_minimo = models.IntegerField(default=0, null=False)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'inventarios_inventarios'
        unique_together = ('id_sede', 'id_almacen', 'id_producto')
        verbose_name = 'Item de Inventario'
        verbose_name_plural = 'Items de Inventario'


class TransferenciaModel(models.Model):
    id_transferencia = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    id_relacion = models.UUIDField(null=False)  # Saga Correlation UUID
    id_almacen_origen = models.IntegerField(null=False)  # REF infraestructura.almacenes
    id_almacen_destino = models.IntegerField(null=False)  # REF infraestructura.almacenes
    id_despacho = models.UUIDField(null=False)  # REF transporte.despachos_transporte
    fecha_solicitud = models.DateField(auto_now_add=True)
    fecha_despacho = models.DateField(null=True, blank=True)
    fecha_recepcion = models.DateField(null=True, blank=True)
    estado = models.CharField(
        max_length=30,
        choices=[
            ('SOLICITADA', 'Solicitada'),
            ('EN_TRANSITO', 'En Tránsito'),
            ('RECIBIDA', 'Recibida'),
            ('RECIBIDA_CON_DIFERENCIA', 'Recibida con Diferencia'),
            ('CANCELADA', 'Cancelada'),
        ],
        default='SOLICITADA',
        null=False
    )
    rechazo = models.BooleanField(default=False, null=False)

    class Meta:
        db_table = 'inventarios_transferencias'
        verbose_name = 'Transferencia de Inventario'
        verbose_name_plural = 'Transferencias de Inventario'


class DetalleTransferenciaModel(models.Model):
    id_transferencia = models.ForeignKey(
        TransferenciaModel,
        on_delete=models.CASCADE,
        db_column='id_transferencia',
        related_name='detalles'
    )
    id_producto = models.IntegerField(null=False)  # REF catalogo.productos
    cantidad_enviada = models.IntegerField(null=False)
    cantidad_recibida = models.IntegerField(default=0, null=False)

    class Meta:
        db_table = 'inventarios_detalle_transferencia'
        unique_together = ('id_transferencia', 'id_producto')
        verbose_name = 'Detalle de Transferencia'
        verbose_name_plural = 'Detalles de Transferencia'


class AjusteInventarioModel(models.Model):
    id_ajuste = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    id_sede = models.IntegerField(null=False)  # FHP
    id_almacen = models.IntegerField(null=False)
    id_producto = models.IntegerField(null=False)
    id_empleado_autoriza = models.IntegerField(null=False)  # REF identidad.empleados
    tipo_ajuste = models.CharField(
        max_length=30,
        choices=[
            ('MERMA_AVERIA', 'Merma por Avería'),
            ('BAJA_VENCIMIENTO', 'Baja por Vencimiento'),
            ('PERDIDA_ROBO', 'Pérdida por Robo'),
            ('SOBRANTE_CONTEO', 'Sobrante de Conteo'),
            ('FALTANTE_CONTEO', 'Faltante de Conteo'),
        ],
        null=False
    )
    cantidad_ajustada = models.IntegerField(null=False)
    fecha_ajuste = models.DateTimeField(auto_now_add=True)
    justificacion = models.CharField(max_length=250, null=False)
    estado = models.CharField(
        max_length=20,
        choices=[('APLICADO', 'Aplicado'), ('ANULADO', 'Anulado')],
        default='APLICADO',
        null=False
    )
    rechazo = models.BooleanField(default=False, null=False)

    class Meta:
        db_table = 'inventarios_ajustes_inventario'
        verbose_name = 'Ajuste de Inventario'
        verbose_name_plural = 'Ajustes de Inventario'
        ordering = ['-fecha_ajuste']
