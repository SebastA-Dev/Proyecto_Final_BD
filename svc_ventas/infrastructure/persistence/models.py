"""
Modelos ORM de Django para el Esquema ventas.
Mapeo exacto con DDLTablas.sql.
"""
from datetime import date
import uuid
from django.db import models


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
        db_table = "ventas.pedidos_venta"
        verbose_name = "Pedido de Venta"
        verbose_name_plural = "Pedidos de Venta"
        indexes = [
            models.Index(fields=['id_relacion']),
            models.Index(fields=['id_sede', 'fecha_pedido']),
        ]

    def __str__(self):
        return f"Pedido {self.id_pedido} (Sede {self.id_sede}) - {self.estado}"


class DetallePedidoModel(models.Model):
    pedido = models.ForeignKey(PedidoVentaModel, on_delete=models.CASCADE, related_name='detalles')
    id_sede = models.IntegerField()
    id_producto = models.IntegerField()
    cantidad = models.IntegerField()
    precio_unitario = models.DecimalField(max_digits=12, decimal_places=2)

    class Meta:
        db_table = "ventas.detalle_pedido"
        unique_together = (('pedido', 'id_sede', 'id_producto'),)

    def __str__(self):
        return f"Detalle {self.pedido_id} - Prod {self.id_producto} x {self.cantidad}"


class PagoModel(models.Model):
    id_pago = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pedido = models.ForeignKey(PedidoVentaModel, on_delete=models.RESTRICT, related_name='pagos')
    id_sede = models.IntegerField()
    fecha_pago = models.DateField(default=date.today)
    valor = models.DecimalField(max_digits=14, decimal_places=2)
    medio_pago = models.CharField(max_length=30)
    estado = models.CharField(max_length=20, default='PENDIENTE')
    rechazo = models.BooleanField(default=False)

    class Meta:
        db_table = "ventas.pagos"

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
        db_table = "ventas.motivos_devolucion"

    def __str__(self):
        return f"{self.codigo_motivo} - {self.descripcion}"


class DevolucionModel(models.Model):
    id_devolucion = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    id_relacion = models.UUIDField()
    pedido = models.ForeignKey(PedidoVentaModel, on_delete=models.RESTRICT, related_name='devoluciones')
    id_sede = models.IntegerField()
    motivo = models.ForeignKey(MotivoDevolucionModel, on_delete=models.RESTRICT)
    fecha_solicitud = models.DateField(default=date.today)
    estado = models.CharField(max_length=20, default='SOLICITADA')
    rechazo = models.BooleanField(default=False)

    class Meta:
        db_table = "ventas.devoluciones"

    def __str__(self):
        return f"Devolucion {self.id_devolucion} - Pedido {self.pedido_id}"


class DetalleDevolucionModel(models.Model):
    devolucion = models.ForeignKey(DevolucionModel, on_delete=models.CASCADE, related_name='detalles')
    id_producto = models.IntegerField()
    cantidad = models.IntegerField()
    condicion_producto = models.CharField(max_length=30)

    class Meta:
        db_table = "ventas.detalle_devolucion"
        unique_together = (('devolucion', 'id_producto'),)

    def __str__(self):
        return f"DetalleDev {self.devolucion_id} - Prod {self.id_producto} x {self.cantidad}"
