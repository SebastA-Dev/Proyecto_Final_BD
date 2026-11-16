"""
Serializadores DRF para Logística y Transporte.
"""
from rest_framework import serializers

class EmpresaTransporteSerializer(serializers.Serializer):
    id_transportadora = serializers.IntegerField(read_only=True)
    identificacion = serializers.CharField(required=True, max_length=30)
    razon_social = serializers.CharField(required=True, max_length=150)
    telefono = serializers.CharField(required=True, max_length=25)
    correo = serializers.EmailField(required=True, max_length=120)
    es_flota_propia = serializers.BooleanField(default=False)
    estado = serializers.CharField(read_only=True)


class VehiculoSerializer(serializers.Serializer):
    id_vehiculo = serializers.IntegerField(read_only=True)
    id_transportadora = serializers.IntegerField(required=True)
    placa = serializers.CharField(required=True, max_length=15)
    tipo_vehiculo = serializers.ChoiceField(
        choices=['FURGON', 'CAMION_SENCILLO', 'TRACTOCAMION', 'REFRIGERADO', 'VAN'],
        required=True
    )
    capacidad_kg = serializers.DecimalField(max_digits=10, decimal_places=2, required=True)
    estado = serializers.CharField(read_only=True)


class ConductorSerializer(serializers.Serializer):
    id_conductor = serializers.IntegerField(read_only=True)
    id_transportadora = serializers.IntegerField(required=True)
    num_documento = serializers.CharField(required=True, max_length=30)
    nombre_completo = serializers.CharField(required=True, max_length=150)
    categoria_licencia = serializers.ChoiceField(choices=['C1', 'C2', 'C3'], required=True)
    telefono = serializers.CharField(required=True, max_length=25)
    estado = serializers.CharField(read_only=True)


class DespachoTransporteSerializer(serializers.Serializer):
    id_despacho = serializers.UUIDField(read_only=True)
    id_relacion = serializers.UUIDField(required=True)
    id_vehiculo = serializers.IntegerField(required=True)
    id_conductor = serializers.IntegerField(required=True)
    numero_guia = serializers.CharField(required=True, max_length=50)
    tipo_operacion = serializers.ChoiceField(
        choices=['RECEPCION_COMPRA', 'TRANSFERENCIA_SEDE', 'DESPACHO_VENTA'],
        required=True
    )
    modalidad_envio = serializers.ChoiceField(
        choices=['TERRESTRE_URBANO', 'TERRESTRE_NACIONAL', 'AEREO', 'MARITIMO'],
        required=True
    )
    fecha_salida = serializers.DateTimeField(required=True)
    fecha_entrega_real = serializers.DateTimeField(read_only=True, allow_null=True)
    costo_flete = serializers.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    estado_envio = serializers.CharField(read_only=True)
    rechazo = serializers.BooleanField(read_only=True)
