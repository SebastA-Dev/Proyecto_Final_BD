"""
Pruebas de Integración con Django ORM para svc_infraestructura.
"""
from datetime import time
import pytest
from svc_infraestructura.domain.models.entities import Sede, HorarioOperacion, Almacen, UbicacionAlmacen, TipoSede, TipoAlmacen, TipoZona
from svc_infraestructura.infrastructure.persistence.repositories import (
    DjangoSedeRepository, DjangoHorarioRepository, DjangoAlmacenRepository, DjangoUbicacionRepository
)

@pytest.mark.django_db
def test_sede_persistencia_y_consulta():
    repo = DjangoSedeRepository()
    sede = Sede(None, "Sede Occidente Cali", "Cali", "Av 6 # 20-10", TipoSede.PUNTO_VENTA, "3101112233")
    guardada = repo.guardar(sede)
    assert guardada.id_sede is not None

    por_nombre = repo.buscar_por_nombre("Sede Occidente Cali")
    assert por_nombre is not None
    assert por_nombre.id_sede == guardada.id_sede

@pytest.mark.django_db
def test_horario_persistencia():
    sede_repo = DjangoSedeRepository()
    sede = sede_repo.guardar(Sede(None, "Sede Norte", "Barranquilla", "Calle 72", TipoSede.PUNTO_VENTA, "300111"))

    horario_repo = DjangoHorarioRepository()
    horario = HorarioOperacion(
        id_horario=None,
        id_sede=sede.id_sede,
        dia_semana=1,
        hora_apertura=time(8, 0),
        hora_cierre=time(18, 0),
        permite_recepcion_carga=True
    )
    guardado = horario_repo.guardar(horario)
    assert guardado.id_horario is not None

    recuperado = horario_repo.buscar_por_sede_y_dia(sede.id_sede, 1)
    assert recuperado is not None
    assert recuperado.hora_apertura == time(8, 0)

@pytest.mark.django_db
def test_almacen_y_ubicacion_persistencia():
    sede_repo = DjangoSedeRepository()
    sede = sede_repo.guardar(Sede(None, "CEDI Funza", "Funza", "Km 3 Vía Siberia", TipoSede.CENTRO_DISTRIBUCION, "320111"))

    almacen_repo = DjangoAlmacenRepository()
    almacen = Almacen(None, sede.id_sede, "Almacén CEDI Principal", TipoAlmacen.PRINCIPAL, 5000.0)
    almacen_guardado = almacen_repo.guardar(almacen)
    assert almacen_guardado.id_almacen is not None

    ubicacion_repo = DjangoUbicacionRepository()
    ubicacion = UbicacionAlmacen(None, almacen_guardado.id_almacen, "PASILLO-01-ESTANTE-A", TipoZona.PESADO, 120.50)
    ubicacion_guardada = ubicacion_repo.guardar(ubicacion)
    assert ubicacion_guardada.id_ubicacion is not None

    ubicaciones = ubicacion_repo.listar_por_almacen(almacen_guardado.id_almacen)
    assert len(ubicaciones) == 1
    assert ubicaciones[0].codigo_pasillo_estante == "PASILLO-01-ESTANTE-A"
