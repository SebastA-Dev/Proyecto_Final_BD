"""
Serializadores DRF para Infraestructura y Sedes.
"""
from rest_framework import serializers

class SedeSerializer(serializers.Serializer):
    id_sede = serializers.IntegerField(read_only=True)
    nombre = serializers.CharField(required=True, max_length=100)
    ciudad = serializers.CharField(required=True, max_length=80)
    direccion = serializers.CharField(required=True, max_length=150)
    tipo_sede = serializers.ChoiceField(
        choices=['PUNTO_VENTA', 'CENTRO_DISTRIBUCION', 'MIXTA'],
        required=True
    )
    telefono_contacto = serializers.CharField(required=True, max_length=25)
    estado = serializers.CharField(read_only=True)


class HorarioOperacionSerializer(serializers.Serializer):
    id_horario = serializers.IntegerField(read_only=True)
    id_sede = serializers.IntegerField(required=True)
    dia_semana = serializers.IntegerField(required=True, min_value=1, max_value=7)
    hora_apertura = serializers.TimeField(required=True)
    hora_cierre = serializers.TimeField(required=True)
    permite_recepcion_carga = serializers.BooleanField(default=True)
    estado = serializers.CharField(read_only=True)


class AlmacenSerializer(serializers.Serializer):
    id_almacen = serializers.IntegerField(read_only=True)
    id_sede = serializers.IntegerField(required=True)
    nombre = serializers.CharField(required=True, max_length=100)
    tipo_almacen = serializers.ChoiceField(
        choices=['PRINCIPAL', 'DESPACHO', 'CUARENTENA', 'TRANSITO'],
        required=True
    )
    area_metros_cuadrados = serializers.DecimalField(max_digits=10, decimal_places=2, required=True)
    estado = serializers.CharField(read_only=True)


class UbicacionAlmacenSerializer(serializers.Serializer):
    id_ubicacion = serializers.IntegerField(read_only=True)
    id_almacen = serializers.IntegerField(required=True)
    codigo_pasillo_estante = serializers.CharField(required=True, max_length=30)
    tipo_zona = serializers.ChoiceField(
        choices=['SECO', 'REFRIGERADO', 'PESADO', 'CUARENTENA'],
        required=True
    )
    capacidad_maxima_volumen = serializers.DecimalField(max_digits=10, decimal_places=2, required=True)
    estado = serializers.CharField(read_only=True)
