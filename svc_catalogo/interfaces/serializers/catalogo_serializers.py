"""
Serializadores DRF para Catálogo de Productos.
"""
from rest_framework import serializers

class PaisSerializer(serializers.Serializer):
    id_pais = serializers.IntegerField(read_only=True)
    codigo_iso = serializers.CharField(required=True, max_length=3, min_length=3)
    nombre = serializers.CharField(required=True, max_length=80)
    moneda_oficial = serializers.CharField(required=True, max_length=3, min_length=3)
    estado = serializers.CharField(read_only=True)


class CategoriaSerializer(serializers.Serializer):
    id_categoria = serializers.IntegerField(read_only=True)
    nombre = serializers.CharField(required=True, max_length=80)
    descripcion = serializers.CharField(required=True, max_length=250)
    estado = serializers.CharField(read_only=True)


class ImportacionSerializer(serializers.Serializer):
    id_pais_origen = serializers.IntegerField(required=True)
    partida_arancelaria = serializers.CharField(required=True, max_length=20)
    porcentaje_arancel = serializers.DecimalField(max_digits=5, decimal_places=2, required=True)


class ProductoSerializer(serializers.Serializer):
    id_producto = serializers.IntegerField(read_only=True)
    sku = serializers.CharField(required=True, max_length=40)
    nombre = serializers.CharField(required=True, max_length=150)
    id_categoria = serializers.IntegerField(required=True)
    unidad_medida = serializers.ChoiceField(
        choices=['UNIDAD', 'CAJA', 'KG', 'LITRO', 'PALLET'],
        required=True
    )
    precio_lista = serializers.DecimalField(max_digits=12, decimal_places=2, required=True)
    origen_comercial = serializers.ChoiceField(
        choices=['NACIONAL', 'IMPORTADO'],
        required=True
    )
    estado = serializers.CharField(read_only=True)
    importacion = ImportacionSerializer(required=False, allow_null=True)
    precio_final_arancelado = serializers.FloatField(read_only=True)
