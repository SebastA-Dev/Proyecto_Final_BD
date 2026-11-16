"""
Serializadores DRF para Compras y Abastecimiento.
"""
from rest_framework import serializers

class DetalleOrdenInputSerializer(serializers.Serializer):
    id_producto = serializers.IntegerField(required=True)
    cantidad_solicitada = serializers.IntegerField(required=True, min_value=1)
    costo_unitario = serializers.DecimalField(max_digits=12, decimal_places=2, required=True)


class OrdenCompraSerializer(serializers.Serializer):
    id_orden_compra = serializers.UUIDField(read_only=True)
    id_relacion = serializers.UUIDField(required=True)
    id_proveedor = serializers.IntegerField(required=True)
    id_almacen_destino = serializers.IntegerField(required=True)
    id_empleado = serializers.IntegerField(required=True)
    fecha_estimada = serializers.DateField(required=True)
    fecha_orden = serializers.DateField(read_only=True)
    estado = serializers.CharField(read_only=True)
    total_orden = serializers.FloatField(read_only=True)
    rechazo = serializers.BooleanField(read_only=True)
    items = DetalleOrdenInputSerializer(many=True, required=True)


class DetalleRecepcionInputSerializer(serializers.Serializer):
    id_producto = serializers.IntegerField(required=True)
    cantidad_recibida = serializers.IntegerField(required=True, min_value=1)


class RecepcionCompraSerializer(serializers.Serializer):
    id_recepcion = serializers.UUIDField(read_only=True)
    id_relacion = serializers.UUIDField(required=True)
    id_orden_compra = serializers.UUIDField(required=True)
    id_despacho = serializers.UUIDField(required=True)
    fecha_recepcion = serializers.DateField(read_only=True)
    estado = serializers.ChoiceField(
        choices=['ACEPTADA_TOTAL', 'ACEPTADA_PARCIAL', 'RECHAZADA'],
        required=True
    )
    rechazo = serializers.BooleanField(read_only=True)
    items = DetalleRecepcionInputSerializer(many=True, required=True)
