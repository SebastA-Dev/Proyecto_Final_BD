"""
Modelos ORM de Django para el Esquema ventas.
Mapeo exacto con DDLTablas.sql y DDLFragmentacionHorizontal.sql (Sedes 1 a 5).
"""
from datetime import date
import os
import sys
import uuid
from django.db import models

IS_TESTING = 'pytest' in sys.modules or os.environ.get('DJANGO_TEST') == 'True'


class PedidoVentaModel(models.Model):
    id_pedido = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    id_sede = models.IntegerField()
    id_relacion = models.UUIDField()
    id_almacen = models.IntegerField()
    id_cliente = models.IntegerField()
    id_direccion_entrega = models.UUIDField()
    id_empleado = models.IntegerField()
    id_despacho = models.UUIDField(null=True, blank=True)
    fecha_pedido = models.DateField(default=date.today)
    estado = models.CharField(max_length=20, default='PENDIENTE')
    total_registrado = models.DecimalField(max_digits=14, decimal_places=2)
    rechazo = models.BooleanField(default=False)

    class Meta:
        managed = IS_TESTING
        db_table = "pedidos_venta"
        verbose_name = "Pedido de Venta"
        verbose_name_plural = "Pedidos de Venta"
        indexes = [
            models.Index(fields=['id_relacion']),
            models.Index(fields=['id_sede', 'fecha_pedido']),
        ]

    def __str__(self):
        return f"Pedido {self.id_pedido} (Sede {self.id_sede}) - {self.estado}"


class DetallePedidoModel(models.Model):
    pk = models.CompositePrimaryKey('pedido', 'id_sede', 'id_producto')
    pedido = models.ForeignKey(
        PedidoVentaModel,
        on_delete=models.CASCADE,
        db_column='id_pedido',
        related_name='detalles'
    )
    id_sede = models.IntegerField()
    id_producto = models.IntegerField()
    cantidad = models.IntegerField()
    precio_unitario = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        managed = IS_TESTING
        db_table = "detalle_pedido"

    def __str__(self):
        return f"Detalle {self.pedido_id} - Prod {self.id_producto} x {self.cantidad}"


class PagoModel(models.Model):
    id_pago = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pedido = models.ForeignKey(
        PedidoVentaModel,
        on_delete=models.RESTRICT,
        db_column='id_pedido',
        related_name='pagos'
    )
    id_sede = models.IntegerField()
    fecha_pago = models.DateField(default=date.today)
    valor = models.DecimalField(max_digits=14, decimal_places=2)
    medio_pago = models.CharField(max_length=30)
    estado = models.CharField(max_length=20, default='PENDIENTE')
    rechazo = models.BooleanField(default=False)

    class Meta:
        managed = IS_TESTING
        db_table = "pagos"

    def __str__(self):
        return f"Pago {self.id_pago} - {self.valor} ({self.medio_pago})"


class MotivoDevolucionModel(models.Model):
    id_motivo = models.AutoField(primary_key=True)
    codigo_motivo = models.CharField(max_length=20, unique=True)
    tipo_motivo = models.CharField(max_length=50, unique=True)
    descripcion = models.CharField(max_length=200)
    afecta_inventario_disponible = models.BooleanField()
    estado = models.CharField(max_length=20, default='ACTIVO')

    class Meta:
        managed = IS_TESTING
        db_table = "motivos_devolucion"

    def __str__(self):
        return f"{self.codigo_motivo} - {self.descripcion}"


class DevolucionModel(models.Model):
    id_devolucion = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    id_relacion = models.UUIDField()
    pedido = models.ForeignKey(
        PedidoVentaModel,
        on_delete=models.RESTRICT,
        db_column='id_pedido',
        related_name='devoluciones'
    )
    id_sede = models.IntegerField()
    motivo = models.ForeignKey(
        MotivoDevolucionModel,
        on_delete=models.RESTRICT,
        db_column='id_motivo'
    )
    fecha_solicitud = models.DateField(default=date.today)
    estado = models.CharField(max_length=20, default='SOLICITADA')
    rechazo = models.BooleanField(default=False)

    class Meta:
        managed = IS_TESTING
        db_table = "devoluciones"

    def __str__(self):
        return f"Devolucion {self.id_devolucion} - Pedido {self.pedido_id}"


class DetalleDevolucionModel(models.Model):
    pk = models.CompositePrimaryKey('devolucion', 'id_producto')
    devolucion = models.ForeignKey(
        DevolucionModel,
        on_delete=models.CASCADE,
        db_column='id_devolucion',
        related_name='detalles'
    )
    id_producto = models.IntegerField()
    cantidad = models.IntegerField()
    condicion_producto = models.CharField(max_length=30)

    class Meta:
        managed = IS_TESTING
        db_table = "detalle_devolucion"

    def __str__(self):
        return f"DetalleDev {self.devolucion_id} - Prod {self.id_producto} x {self.cantidad}"
