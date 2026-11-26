"""
Modelos Django ORM para el esquema 'infraestructura'.
Reflejan con exactitud las tablas: sedes, horarios_operacion_sede, almacenes y ubicaciones_almacen.
"""
import os
import sys
from django.db import models

IS_TESTING = 'pytest' in sys.modules or os.environ.get('DJANGO_TEST') == 'True'


class SedeModel(models.Model):
    id_sede = models.AutoField(primary_key=True)
    nombre = models.CharField(max_length=100, unique=True, null=False)
    ciudad = models.CharField(max_length=80, null=False)
    direccion = models.CharField(max_length=150, null=False)
    tipo_sede = models.CharField(
        max_length=30,
        choices=[
            ('PUNTO_VENTA', 'Punto de Venta'),
            ('CENTRO_DISTRIBUCION', 'Centro de Distribución'),
            ('MIXTA', 'Mixta'),
        ],
        null=False
    )
    telefono_contacto = models.CharField(max_length=25, null=False)
    estado = models.CharField(
        max_length=20,
        choices=[
            ('ACTIVA', 'Activa'),
            ('INACTIVA', 'Inactiva'),
        ],
        default='ACTIVA',
        null=False
    )

    class Meta:
        managed = IS_TESTING
        db_table = 'sedes'
        verbose_name = 'Sede'
        verbose_name_plural = 'Sedes'


class HorarioOperacionModel(models.Model):
    id_horario = models.AutoField(primary_key=True)
    id_sede = models.ForeignKey(
        SedeModel,
        on_delete=models.CASCADE,
        db_column='id_sede',
        related_name='horarios'
    )
    dia_semana = models.SmallIntegerField(null=False)  # 1 a 7
    hora_apertura = models.TimeField(null=False)
    hora_cierre = models.TimeField(null=False)
    permite_recepcion_carga = models.BooleanField(default=True, null=False)
    estado = models.CharField(
        max_length=20,
        choices=[
            ('ACTIVO', 'Activo'),
            ('INACTIVO', 'Inactivo'),
        ],
        default='ACTIVO',
        null=False
    )

    class Meta:
        managed = IS_TESTING
        db_table = 'horarios_operacion_sede'
        unique_together = ('id_sede', 'dia_semana')
        verbose_name = 'Horario de Operación'
        verbose_name_plural = 'Horarios de Operación'


class AlmacenModel(models.Model):
    id_almacen = models.AutoField(primary_key=True)
    id_sede = models.ForeignKey(
        SedeModel,
        on_delete=models.RESTRICT,
        db_column='id_sede',
        related_name='almacenes'
    )
    nombre = models.CharField(max_length=100, null=False)
    tipo_almacen = models.CharField(
        max_length=30,
        choices=[
            ('PRINCIPAL', 'Principal'),
            ('DESPACHO', 'Despacho'),
            ('CUARENTENA', 'Cuarentena'),
            ('TRANSITO', 'Tránsito'),
        ],
        null=False
    )
    area_metros_cuadrados = models.DecimalField(max_digits=10, decimal_places=2, null=False)
    estado = models.CharField(
        max_length=20,
        choices=[
            ('ACTIVO', 'Activo'),
            ('INACTIVO', 'Inactivo'),
        ],
        default='ACTIVO',
        null=False
    )

    class Meta:
        managed = IS_TESTING
        db_table = 'almacenes'
        unique_together = ('id_sede', 'nombre')
        verbose_name = 'Almacén'
        verbose_name_plural = 'Almacenes'


class UbicacionAlmacenModel(models.Model):
    id_ubicacion = models.AutoField(primary_key=True)
    id_almacen = models.ForeignKey(
        AlmacenModel,
        on_delete=models.RESTRICT,
        db_column='id_almacen',
        related_name='ubicaciones'
    )
    codigo_pasillo_estante = models.CharField(max_length=30, null=False)
    tipo_zona = models.CharField(
        max_length=30,
        choices=[
            ('SECO', 'Seco'),
            ('REFRIGERADO', 'Refrigerado'),
            ('PESADO', 'Pesado'),
            ('CUARENTENA', 'Cuarentena'),
        ],
        null=False
    )
    capacidad_maxima_volumen = models.DecimalField(max_digits=10, decimal_places=2, null=False)
    estado = models.CharField(
        max_length=20,
        choices=[
            ('ACTIVO', 'Activo'),
            ('INACTIVO', 'Inactivo'),
        ],
        default='ACTIVO',
        null=False
    )

    class Meta:
        managed = IS_TESTING
        db_table = 'ubicaciones_almacen'
        unique_together = ('id_almacen', 'codigo_pasillo_estante')
        verbose_name = 'Ubicación de Almacén'
        verbose_name_plural = 'Ubicaciones de Almacén'
