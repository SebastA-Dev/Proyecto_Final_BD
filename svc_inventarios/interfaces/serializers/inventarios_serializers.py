"""
Serializadores DRF para Inventarios y Transferencias.
"""
from rest_framework import serializers

class ItemInventarioSerializer(serializers.Serializer):
    id_sede = serializers.IntegerField(required=True)
    id_almacen = serializers.IntegerField(required=True)
    id_producto = serializers.IntegerField(required=True)
    id_ubicacion = serializers.IntegerField(required=True)
    existencia_fisica = serializers.IntegerField(default=0)
    existencia_reservada = serializers.IntegerField(read_only=True)
    existencia_disponible = serializers.IntegerField(read_only=True)
    stock_minimo = serializers.IntegerField(default=0)
    fecha_actualizacion = serializers.DateTimeField(read_only=True)


class ReservarStockSerializer(serializers.Serializer):
    id_sede = serializers.IntegerField(required=True)
    id_almacen = serializers.IntegerField(required=True)
    id_producto = serializers.IntegerField(required=True)
    cantidad = serializers.IntegerField(required=True, min_value=1)
    id_relacion = serializers.UUIDField(required=True)


class LiberarStockSerializer(serializers.Serializer):
    id_sede = serializers.IntegerField(required=True)
    id_almacen = serializers.IntegerField(required=True)
    id_producto = serializers.IntegerField(required=True)
    cantidad = serializers.IntegerField(required=True, min_value=1)
    id_relacion = serializers.UUIDField(required=True)


class DetalleTransferenciaInputSerializer(serializers.Serializer):
    id_producto = serializers.IntegerField(required=True)
    cantidad_enviada = serializers.IntegerField(required=True, min_value=1)


class TransferenciaSerializer(serializers.Serializer):
    id_transferencia = serializers.UUIDField(read_only=True)
    id_relacion = serializers.UUIDField(required=True)
    id_almacen_origen = serializers.IntegerField(required=True)
    id_almacen_destino = serializers.IntegerField(required=True)
    id_despacho = serializers.UUIDField(required=True)
    items = DetalleTransferenciaInputSerializer(many=True, required=True)
    fecha_solicitud = serializers.DateField(read_only=True)
    estado = serializers.CharField(read_only=True)
    rechazo = serializers.BooleanField(read_only=True)


class AjusteInventarioSerializer(serializers.Serializer):
    id_ajuste = serializers.UUIDField(read_only=True)
    id_sede = serializers.IntegerField(required=True)
    id_almacen = serializers.IntegerField(required=True)
    id_producto = serializers.IntegerField(required=True)
    id_empleado_autoriza = serializers.IntegerField(required=True)
    tipo_ajuste = serializers.ChoiceField(
        choices=[
            'MERMA_AVERIA', 'BAJA_VENCIMIENTO', 'PERDIDA_ROBO',
            'SOBRANTE_CONTEO', 'FALTANTE_CONTEO'
        ],
        required=True
    )
    cantidad_ajustada = serializers.IntegerField(required=True, min_value=1)
    justificacion = serializers.CharField(required=True, max_length=250)
    fecha_ajuste = serializers.DateTimeField(read_only=True)
    estado = serializers.CharField(read_only=True)
