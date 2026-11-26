"""
Modelos Django ORM para el esquema 'identidad'.
Reflejan con exactitud las tablas: empleados, usuarios y auditoria_accesos.
"""
import os
import sys
import uuid
from django.db import models

IS_TESTING = 'pytest' in sys.modules or os.environ.get('DJANGO_TEST') == 'True'


class EmpleadoModel(models.Model):
    id_empleado = models.AutoField(primary_key=True)
    id_sede = models.IntegerField(null=False)  # REF inter-esquema infraestructura.sedes
    num_documento = models.CharField(max_length=30, unique=True, null=False)
    nombre_completo = models.CharField(max_length=150, null=False)
    cargo = models.CharField(max_length=80, null=False)
    correo = models.EmailField(max_length=120, unique=True, null=False)
    estado = models.CharField(
        max_length=20,
        choices=[
            ('ACTIVO', 'Activo'),
            ('SUSPENDIDO', 'Suspendido'),
            ('RETIRADO', 'Retirado'),
        ],
        default='ACTIVO',
        null=False
    )

    class Meta:
        managed = IS_TESTING
        db_table = 'empleados'
        verbose_name = 'Empleado'
        verbose_name_plural = 'Empleados'


class UsuarioModel(models.Model):
    id_usuario = models.AutoField(primary_key=True)
    id_empleado = models.OneToOneField(
        EmpleadoModel,
        on_delete=models.RESTRICT,
        db_column='id_empleado',
        related_name='usuario'
    )
    nombre_usuario = models.CharField(max_length=50, unique=True, null=False)
    password_hash = models.CharField(max_length=255, null=False)
    rol = models.CharField(
        max_length=30,
        choices=[
            ('ADMINISTRADOR', 'Administrador'),
            ('GERENCIA', 'Gerencia'),
            ('RESPONSABLE_INVENTARIO', 'Responsable de Inventario'),
            ('RESPONSABLE_COMPRAS', 'Responsable de Compras'),
            ('VENDEDOR', 'Vendedor'),
            ('AUDITOR', 'Auditor'),
        ],
        null=False
    )
    estado = models.CharField(
        max_length=20,
        choices=[
            ('ACTIVO', 'Activo'),
            ('BLOQUEADO', 'Bloqueado'),
            ('INACTIVO', 'Inactivo'),
        ],
        default='ACTIVO',
        null=False
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = IS_TESTING
        db_table = 'usuarios'
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'


class AuditoriaAccesoModel(models.Model):
    id_auditoria = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    id_usuario = models.ForeignKey(
        UsuarioModel,
        on_delete=models.CASCADE,
        db_column='id_usuario',
        related_name='auditorias'
    )
    fecha_hora = models.DateTimeField(auto_now_add=True)
    accion = models.CharField(
        max_length=30,
        choices=[
            ('SELECT', 'Select'),
            ('INSERT', 'Insert'),
            ('UPDATE', 'Update'),
            ('DELETE', 'Delete'),
            ('LOGIN', 'Login'),
            ('ACCESO_DENEGADO', 'Acceso Denegado'),
        ],
        null=False
    )
    objeto_consultado = models.CharField(max_length=120, null=False)

    class Meta:
        managed = IS_TESTING
        db_table = 'auditoria_accesos'
        verbose_name = 'Auditoría de Acceso'
        verbose_name_plural = 'Auditorías de Acceso'
        ordering = ['-fecha_hora']
