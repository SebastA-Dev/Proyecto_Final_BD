"""
Pruebas Unitarias de Dominio para svc_infraestructura.
"""
from datetime import time
import pytest
from svc_infraestructura.domain.models.entities import (
    Sede, HorarioOperacion, Almacen, UbicacionAlmacen,
    TipoSede, EstadoSede, TipoAlmacen, TipoZona
)

def test_sede_creacion_valida():
    sede = Sede(
        id_sede=1,
        nombre="Sede Centro Bogotá",
        ciudad="Bogotá",
        direccion="Calle 26 # 13-45",
        tipo_sede=TipoSede.CENTRO_DISTRIBUCION,
        telefono_contacto="+57 601 2345678"
    )
    assert sede.esta_activa() is True
    assert sede.nombre == "Sede Centro Bogotá"

def test_sede_nombre_invalido():
    with pytest.raises(ValueError, match="El nombre de la sede es obligatorio"):
        Sede(1, "", "Bogotá", "Dir", TipoSede.PUNTO_VENTA, "123")

def test_horario_cierre_anterior_apertura():
    with pytest.raises(ValueError, match="posterior a la de apertura"):
        HorarioOperacion(
            id_horario=1,
            id_sede=1,
            dia_semana=1,
            hora_apertura=time(18, 0),
            hora_cierre=time(8, 0)
        )

def test_horario_dia_semana_fuera_de_rango():
    with pytest.raises(ValueError, match="Día de la semana inválido"):
        HorarioOperacion(
            id_horario=1,
            id_sede=1,
            dia_semana=8,
            hora_apertura=time(8, 0),
            hora_cierre=time(17, 0)
        )

def test_almacen_area_no_positiva():
    with pytest.raises(ValueError, match="área del almacén debe ser positiva"):
        Almacen(
            id_almacen=1,
            id_sede=1,
            nombre="Bodega Principal",
            tipo_almacen=TipoAlmacen.PRINCIPAL,
            area_metros_cuadrados=-50.0
        )

def test_ubicacion_capacidad_no_positiva():
    with pytest.raises(ValueError, match="capacidad volumétrica debe ser mayor a cero"):
        UbicacionAlmacen(
            id_ubicacion=1,
            id_almacen=1,
            codigo_pasillo_estante="A-01-01",
            tipo_zona=TipoZona.SECO,
            capacidad_maxima_volumen=0.0
        )
