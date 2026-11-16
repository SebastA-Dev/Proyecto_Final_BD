"""
Serializadores DRF para Gestión de Terceros.
"""
from rest_framework import serializers

class ProveedorSerializer(serializers.Serializer):
    id_proveedor = serializers.IntegerField(read_only=True)
    identificacion = serializers.CharField(required=True, max_length=30)
    razon_social = serializers.CharField(required=True, max_length=150)
    id_pais = serializers.IntegerField(required=True)
    ciudad = serializers.CharField(required=True, max_length=80)
    correo = serializers.EmailField(required=True, max_length=120)
    telefono = serializers.CharField(required=True, max_length=25)
    estado = serializers.CharField(read_only=True)


class ProductoProveedorSerializer(serializers.Serializer):
    id_producto = serializers.IntegerField(required=True)
    id_proveedor = serializers.IntegerField(required=True)
    costo_referencia = serializers.DecimalField(max_digits=12, decimal_places=2, required=True)
    plazo_entrega_dias = serializers.IntegerField(required=True)
    estado = serializers.CharField(read_only=True)


class SegmentoClienteSerializer(serializers.Serializer):
    id_segmento = serializers.IntegerField(read_only=True)
    nombre_segmento = serializers.ChoiceField(
        choices=['MINORISTA', 'MAYORISTA', 'CORPORATIVO', 'DISTRIBUIDOR'],
        required=True
    )
    porcentaje_descuento_base = serializers.DecimalField(max_digits=5, decimal_places=2, required=True)
    dias_plazo_maximo = serializers.IntegerField(required=True)
    estado = serializers.CharField(read_only=True)


class DatosInternacionalesSerializer(serializers.Serializer):
    id_pais_residencia = serializers.IntegerField(required=True)
    codigo_tax_id = serializers.CharField(required=True, max_length=40)
    incoterm_habitual = serializers.ChoiceField(choices=['EXW', 'FOB', 'CIF', 'DAP', 'DDP'], required=True)
    exento_impuestos = serializers.BooleanField(default=True)


class ClienteSerializer(serializers.Serializer):
    id_cliente = serializers.IntegerField(read_only=True)
    id_segmento = serializers.IntegerField(required=True)
    tipo_documento = serializers.ChoiceField(choices=['CC', 'NIT', 'CE', 'PASAPORTE', 'TAX_ID'], required=True)
    num_documento = serializers.CharField(required=True, max_length=30)
    nombre_completo = serializers.CharField(required=True, max_length=150)
    correo = serializers.EmailField(required=True, max_length=120)
    telefono = serializers.CharField(required=True, max_length=25)
    ambito_cliente = serializers.ChoiceField(choices=['NACIONAL', 'INTERNACIONAL'], required=True)
    cupo_credito = serializers.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    estado = serializers.CharField(read_only=True)
    datos_internacionales = DatosInternacionalesSerializer(required=False, allow_null=True)


class DireccionClienteSerializer(serializers.Serializer):
    id_direccion = serializers.UUIDField(read_only=True)
    id_cliente = serializers.IntegerField(required=True)
    ciudad = serializers.CharField(required=True, max_length=80)
    direccion_entrega = serializers.CharField(required=True, max_length=150)
    nombre_sucursal = serializers.CharField(required=True, max_length=80)
    es_principal = serializers.BooleanField(default=False)
    fecha_registro = serializers.DateTimeField(read_only=True)
    estado = serializers.CharField(read_only=True)
