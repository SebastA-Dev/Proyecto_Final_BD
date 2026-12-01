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
    expires_in_seconds = serializers.IntegerField(required=False)
    refresh_token = serializers.CharField(required=False, allow_blank=True)
    user_id = serializers.IntegerField()
    username = serializers.CharField()
    rol = serializers.CharField()
    sede_id = serializers.IntegerField()
    tenant_id = serializers.CharField()
    politicas = serializers.DictField(required=False)


class RefreshTokenRequestSerializer(serializers.Serializer):
    refresh_token = serializers.CharField(required=False, allow_blank=True)


class LogoutRequestSerializer(serializers.Serializer):
    refresh_token = serializers.CharField(required=False, allow_blank=True)


class ActualizarPerfilSerializer(serializers.Serializer):
    nombre_completo = serializers.CharField(required=False, max_length=150)
    correo = serializers.EmailField(required=False, max_length=120)


class CambiarPasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(required=True, write_only=True, min_length=8)


class SolicitarResetPasswordSerializer(serializers.Serializer):
    correo = serializers.EmailField(required=True, max_length=120)


class ConfirmarResetPasswordSerializer(serializers.Serializer):
    token = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, write_only=True, min_length=8)


class EmpleadoSerializer(serializers.Serializer):
    id_empleado = serializers.IntegerField(read_only=True)
    id_sede = serializers.IntegerField(required=True)
    num_documento = serializers.CharField(required=True, max_length=30)
    nombre_completo = serializers.CharField(required=True, max_length=150)
    cargo = serializers.CharField(required=True, max_length=80)
    correo = serializers.EmailField(required=True, max_length=120)
    estado = serializers.CharField(read_only=True)


class ActualizarEmpleadoSerializer(serializers.Serializer):
    id_sede = serializers.IntegerField(required=False, min_value=1)
    nombre_completo = serializers.CharField(required=False, max_length=150)
    cargo = serializers.CharField(required=False, max_length=80)
    correo = serializers.EmailField(required=False, max_length=120)
    estado = serializers.ChoiceField(
        choices=['ACTIVO', 'SUSPENDIDO', 'RETIRADO'],
        required=False,
    )


class UsuarioSerializer(serializers.Serializer):
    id_usuario = serializers.IntegerField(read_only=True)
    id_empleado = serializers.IntegerField(required=True)
    nombre_usuario = serializers.CharField(required=True, max_length=50)
    password = serializers.CharField(required=True, write_only=True)
    rol = serializers.ChoiceField(
        choices=[
            'ADMINISTRADOR', 'GERENCIA', 'RESPONSABLE_INVENTARIO',
            'RESPONSABLE_COMPRAS', 'VENDEDOR', 'AUDITOR', 'COORDINADOR_TRANSPORTE'
        ],
        required=True
    )
    estado = serializers.CharField(read_only=True)
    fecha_creacion = serializers.DateTimeField(read_only=True)


class ActualizarUsuarioSerializer(serializers.Serializer):
    rol = serializers.ChoiceField(
        choices=[
            'ADMINISTRADOR', 'GERENCIA', 'RESPONSABLE_INVENTARIO',
            'RESPONSABLE_COMPRAS', 'VENDEDOR', 'AUDITOR', 'COORDINADOR_TRANSPORTE'
        ],
        required=False,
    )
    estado = serializers.ChoiceField(
        choices=['ACTIVO', 'BLOQUEADO', 'INACTIVO'],
        required=False,
    )
    password = serializers.CharField(required=False, write_only=True, min_length=8)


class RolSerializer(serializers.Serializer):
    codigo = serializers.CharField(required=True, max_length=40)
    nombre = serializers.CharField(required=True, max_length=100)
    descripcion = serializers.CharField(required=False, allow_blank=True, default="", max_length=255)


class ActualizarRolSerializer(serializers.Serializer):
    nombre = serializers.CharField(required=False, max_length=100)
    descripcion = serializers.CharField(required=False, allow_blank=True, max_length=255)
    estado = serializers.ChoiceField(choices=['ACTIVO', 'INACTIVO'], required=False)


class RolTablaReglaSerializer(serializers.Serializer):
    esquema = serializers.CharField(required=True, max_length=40)
    tabla = serializers.CharField(required=True, max_length=60)
    puede_select = serializers.BooleanField(default=False)
    puede_insert = serializers.BooleanField(default=False)
    puede_update = serializers.BooleanField(default=False)
    puede_delete = serializers.BooleanField(default=False)


class AsignarPoliticasRolSerializer(serializers.Serializer):
    esquemas = serializers.DictField(
        child=serializers.ChoiceField(choices=['NINGUNO', 'LECTURA', 'LECTURA_ESCRITURA', 'TOTAL']),
        required=True,
    )
    tablas = RolTablaReglaSerializer(many=True, required=False, default=list)


class AuditoriaAccesoSerializer(serializers.Serializer):
    id_auditoria = serializers.UUIDField(read_only=True)
    id_usuario = serializers.IntegerField(read_only=True)
    accion = serializers.CharField(read_only=True)
    objeto_consultado = serializers.CharField(read_only=True)
    fecha_hora = serializers.DateTimeField(read_only=True)
