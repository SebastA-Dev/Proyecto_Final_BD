"""
Serializadores DRF para Ventas, Pagos y Devoluciones.
"""
from rest_framework import serializers


class DetallePedidoInputSerializer(serializers.Serializer):
    id_producto = serializers.IntegerField(min_value=1)
    cantidad = serializers.IntegerField(min_value=1)
    precio_unitario = serializers.FloatField(min_value=0.01)


class CrearPedidoSerializer(serializers.Serializer):
    id_sede = serializers.IntegerField(min_value=1, max_value=5)
    id_relacion = serializers.UUIDField()
    id_almacen = serializers.IntegerField(min_value=1)
    id_cliente = serializers.IntegerField(min_value=1)
    id_direccion_entrega = serializers.UUIDField()
    id_empleado = serializers.IntegerField(min_value=1)
    items = DetallePedidoInputSerializer(many=True)

    def validate_items(self, value):
        if not value:
            raise serializers.ValidationError("Debe incluir al menos un producto en el pedido.")
        return value


class RegistrarPagoSerializer(serializers.Serializer):
    id_pedido = serializers.UUIDField()
    id_sede = serializers.IntegerField(min_value=1, max_value=5)
    valor = serializers.FloatField(min_value=0.01)
    medio_pago = serializers.ChoiceField(choices=[
        'TRANSFERENCIA', 'TARJETA_CREDITO', 'TARJETA_DEBITO',
        'EFECTIVO', 'CHEQUE', 'CREDITO_DIRECTO'
    ])


class DetalleDevolucionInputSerializer(serializers.Serializer):
    id_producto = serializers.IntegerField(min_value=1)
    cantidad = serializers.IntegerField(min_value=1)
    condicion_producto = serializers.ChoiceField(choices=[
        'APTO_REVENTA', 'AVERIADO', 'DEFECTUOSO', 'VENCIDO'
    ])


class RegistrarDevolucionSerializer(serializers.Serializer):
    id_relacion = serializers.UUIDField()
    id_pedido = serializers.UUIDField()
    id_sede = serializers.IntegerField(min_value=1, max_value=5)
    id_motivo = serializers.IntegerField(min_value=1)
    items = DetalleDevolucionInputSerializer(many=True)
