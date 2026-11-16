"""
Modelos ORM de Django para Vistas Analíticas de reportes.
Mapeo a vw_inventarios_consolidado y vw_pedidos_venta_consolidado.
"""
from datetime import date
import os
import sys
import uuid
from django.db import models

IS_TESTING = ('pytest' in sys.modules or os.environ.get('DJANGO_TEST') == 'True')


class VwInventariosConsolidadoModel(models.Model):
    id_registro = models.BigAutoField(primary_key=True)
    id_sede = models.IntegerField()
    id_almacen = models.IntegerField()
    id_producto = models.IntegerField()
    id_ubicacion = models.IntegerField()
    existencia_fisica = models.IntegerField()
    existencia_reservada = models.IntegerField()
    existencia_disponible = models.IntegerField()
    stock_minimo = models.IntegerField()
    fecha_actualizacion = models.DateField(default=date.today)

    class Meta:
        managed = IS_TESTING
        db_table = "reportes.vw_inventarios_consolidado" if not IS_TESTING else "vw_inventarios_consolidado"
        verbose_name = "Vista Inventarios Consolidado"
        verbose_name_plural = "Vistas Inventarios Consolidados"

    def __str__(self):
        return f"Sede {self.id_sede} - Prod {self.id_producto} (Disp: {self.existencia_disponible})"


class VwPedidosVentaConsolidadoModel(models.Model):
    id_pedido = models.UUIDField(primary_key=True, default=uuid.uuid4)
    id_sede = models.IntegerField()
    id_relacion = models.UUIDField()
    id_almacen = models.IntegerField()
    id_cliente = models.IntegerField()
    id_direccion_entrega = models.UUIDField()
    id_empleado = models.IntegerField()
    id_despacho = models.UUIDField(null=True, blank=True)
    fecha_pedido = models.DateField(default=date.today)
    estado = models.CharField(max_length=20)
    total_registrado = models.DecimalField(max_digits=14, decimal_places=2)
    rechazo = models.BooleanField(default=False)

    class Meta:
        managed = IS_TESTING
        db_table = "reportes.vw_pedidos_venta_consolidado" if not IS_TESTING else "vw_pedidos_venta_consolidado"
        verbose_name = "Vista Pedidos Venta Consolidado"
        verbose_name_plural = "Vistas Pedidos Venta Consolidados"

    def __str__(self):
        return f"Pedido {self.id_pedido} - Sede {self.id_sede} ({self.estado})"
