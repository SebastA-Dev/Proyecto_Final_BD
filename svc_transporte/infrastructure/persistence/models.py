"""
Modelos Django ORM para el esquema 'transporte'.
Reflejan las tablas: empresas_transporte, vehiculos, conductores y despachos_transporte.
"""
import os
import sys
import uuid
from django.db import models

IS_TESTING = 'pytest' in sys.modules or os.environ.get('DJANGO_TEST') == 'True'


class EmpresaTransporteModel(models.Model):
    id_transportadora = models.AutoField(primary_key=True)
    identificacion = models.CharField(max_length=30, unique=True, null=False)
    razon_social = models.CharField(max_length=150, null=False)
    telefono = models.CharField(max_length=25, null=False)
    correo = models.EmailField(max_length=120, unique=True, null=False)
    es_flota_propia = models.BooleanField(default=False, null=False)
    estado = models.CharField(
        max_length=20,
        choices=[('ACTIVO', 'Activo'), ('INACTIVO', 'Inactivo')],
        default='ACTIVO',
        null=False
    )

    class Meta:
        managed = IS_TESTING
        db_table = 'empresas_transporte'
        verbose_name = 'Empresa de Transporte'
        verbose_name_plural = 'Empresas de Transporte'


class VehiculoModel(models.Model):
    id_vehiculo = models.AutoField(primary_key=True)
    id_transportadora = models.ForeignKey(
        EmpresaTransporteModel,
        on_delete=models.RESTRICT,
        db_column='id_transportadora',
        related_name='vehiculos'
    )
    placa = models.CharField(max_length=15, unique=True, null=False)
    tipo_vehiculo = models.CharField(
        max_length=30,
        choices=[
            ('FURGON', 'Furgón'),
            ('CAMION_SENCILLO', 'Camión Sencillo'),
            ('TRACTOCAMION', 'Tractocamión'),
            ('REFRIGERADO', 'Refrigerado'),
            ('VAN', 'Van'),
        ],
        null=False
    )
    capacidad_kg = models.DecimalField(max_digits=10, decimal_places=2, null=False)
    estado = models.CharField(
        max_length=20,
        choices=[
            ('ACTIVO', 'Activo'),
            ('EN_MANTENIMIENTO', 'En Mantenimiento'),
            ('INACTIVO', 'Inactivo'),
        ],
        default='ACTIVO',
        null=False
    )

    class Meta:
        managed = IS_TESTING
        db_table = 'vehiculos'
        verbose_name = 'Vehículo'
        verbose_name_plural = 'Vehículos'


class ConductorModel(models.Model):
    id_conductor = models.AutoField(primary_key=True)
    id_transportadora = models.ForeignKey(
        EmpresaTransporteModel,
        on_delete=models.RESTRICT,
        db_column='id_transportadora',
        related_name='conductores'
    )
    num_documento = models.CharField(max_length=30, unique=True, null=False)
    nombre_completo = models.CharField(max_length=150, null=False)
    categoria_licencia = models.CharField(
        max_length=5,
        choices=[('C1', 'C1'), ('C2', 'C2'), ('C3', 'C3')],
        null=False
    )
    telefono = models.CharField(max_length=25, null=False)
    estado = models.CharField(
        max_length=20,
        choices=[('ACTIVO', 'Activo'), ('INACTIVO', 'Inactivo')],
        default='ACTIVO',
        null=False
    )

    class Meta:
        managed = IS_TESTING
        db_table = 'conductores'
        verbose_name = 'Conductor'
        verbose_name_plural = 'Conductores'


class DespachoTransporteModel(models.Model):
    id_despacho = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    id_relacion = models.UUIDField(null=False)  # Saga Correlation
    id_vehiculo = models.ForeignKey(
        VehiculoModel,
        on_delete=models.RESTRICT,
        db_column='id_vehiculo',
        related_name='despachos'
    )
    id_conductor = models.ForeignKey(
        ConductorModel,
        on_delete=models.RESTRICT,
        db_column='id_conductor',
        related_name='despachos'
    )
    numero_guia = models.CharField(max_length=40, unique=True, null=False)
    tipo_operacion = models.CharField(
        max_length=30,
        choices=[
            ('RECEPCION_COMPRA', 'Recepción de Compra'),
            ('TRANSFERENCIA_SEDE', 'Transferencia entre Sedes'),
            ('DESPACHO_VENTA', 'Despacho de Venta'),
        ],
        null=False
    )
    modalidad_envio = models.CharField(
        max_length=30,
        choices=[
            ('TERRESTRE_URBANO', 'Terrestre Urbano'),
            ('TERRESTRE_NACIONAL', 'Terrestre Nacional'),
            ('AEREO', 'Aéreo'),
            ('MARITIMO', 'Marítimo'),
        ],
        null=False
    )
    fecha_salida = models.DateTimeField(null=False)
    fecha_entrega_real = models.DateTimeField(null=True, blank=True)
    costo_flete = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, null=False)
    estado_envio = models.CharField(
        max_length=20,
        choices=[
            ('PROGRAMADO', 'Programado'),
            ('EN_TRANSITO', 'En Tránsito'),
            ('ENTREGADO', 'Entregado'),
            ('INCIDENCIA', 'Incidencia'),
            ('CANCELADO', 'Cancelado'),
        ],
        default='PROGRAMADO',
        null=False
    )
    rechazo = models.BooleanField(default=False, null=False)

    class Meta:
        managed = IS_TESTING
        db_table = 'despachos_transporte'
        verbose_name = 'Despacho de Transporte'
        verbose_name_plural = 'Despachos de Transporte'
        ordering = ['-fecha_salida']
