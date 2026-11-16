"""
Serializadores DRF para Identidad y Accesos.
"""
from rest_framework import serializers

class LoginRequestSerializer(serializers.Serializer):
    nombre_usuario = serializers.CharField(required=True, max_length=50)
    password = serializers.CharField(required=True, write_only=True)
    tenant_id = serializers.CharField(required=False, default="default-tenant")

class TokenResponseSerializer(serializers.Serializer):
    access_token = serializers.CharField()
    token_type = serializers.CharField()
    expires_in_hours = serializers.IntegerField()
    user_id = serializers.IntegerField()
    username = serializers.CharField()
    rol = serializers.CharField()
    sede_id = serializers.IntegerField()
    tenant_id = serializers.CharField()

class EmpleadoSerializer(serializers.Serializer):
    id_empleado = serializers.IntegerField(read_only=True)
    id_sede = serializers.IntegerField(required=True)
    num_documento = serializers.CharField(required=True, max_length=30)
    nombre_completo = serializers.CharField(required=True, max_length=150)
    cargo = serializers.CharField(required=True, max_length=80)
    correo = serializers.EmailField(required=True, max_length=120)
    estado = serializers.CharField(read_only=True)

class UsuarioSerializer(serializers.Serializer):
    id_usuario = serializers.IntegerField(read_only=True)
    id_empleado = serializers.IntegerField(required=True)
    nombre_usuario = serializers.CharField(required=True, max_length=50)
    password = serializers.CharField(required=True, write_only=True)
    rol = serializers.ChoiceField(
        choices=[
            'ADMINISTRADOR', 'GERENCIA', 'RESPONSABLE_INVENTARIO',
            'RESPONSABLE_COMPRAS', 'VENDEDOR', 'AUDITOR'
        ],
        required=True
    )
    estado = serializers.CharField(read_only=True)
    fecha_creacion = serializers.DateTimeField(read_only=True)

class AuditoriaAccesoSerializer(serializers.Serializer):
    id_auditoria = serializers.UUIDField(read_only=True)
    id_usuario = serializers.IntegerField(read_only=True)
    accion = serializers.CharField(read_only=True)
    objeto_consultado = serializers.CharField(read_only=True)
    fecha_hora = serializers.DateTimeField(read_only=True)
