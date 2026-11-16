"""
Pruebas de Integración con Django ORM para svc_transporte.
"""
from datetime import datetime, timezone
import pytest
from svc_transporte.domain.models.entities import (
    EmpresaTransporte, Vehiculo, Conductor, DespachoTransporte,
    TipoVehiculo, CategoriaLicencia, TipoOperacion, ModalidadEnvio
)
from svc_transporte.infrastructure.persistence.repositories import (
    DjangoEmpresaTransporteRepository, DjangoVehiculoRepository,
    DjangoConductorRepository, DjangoDespachoRepository
)

@pytest.mark.django_db
def test_transporte_flota_y_despacho_persistencia():
    emp_repo = DjangoEmpresaTransporteRepository()
    emp = emp_repo.guardar(EmpresaTransporte(None, "NIT-777", "Flota Central", "601111", "flota@central.com", True))

    veh_repo = DjangoVehiculoRepository()
    veh = veh_repo.guardar(Vehiculo(None, emp.id_transportadora, "FLT-900", TipoVehiculo.REFRIGERADO, 15000.0))

    cond_repo = DjangoConductorRepository()
    cond = cond_repo.guardar(Conductor(None, emp.id_transportadora, "10304050", "Jorge Barón", CategoriaLicencia.C3, "311999"))

    desp_repo = DjangoDespachoRepository()
    desp = DespachoTransporte(
        id_despacho="",
        id_relacion="123e4567-e89b-12d3-a456-426614174000",
        id_vehiculo=veh.id_vehiculo,
        id_conductor=cond.id_conductor,
        numero_guia="GUIA-SAGA-999",
        tipo_operacion=TipoOperacion.DESPACHO_VENTA,
        modalidad_envio=ModalidadEnvio.TERRESTRE_NACIONAL,
        fecha_salida=datetime.now(timezone.utc),
        costo_flete=250000.0
    )
    guardado = desp_repo.guardar(desp)
    assert len(guardado.id_despacho) == 36  # UUID válido
    assert guardado.numero_guia == "GUIA-SAGA-999"

    recuperado = desp_repo.buscar_por_guia("GUIA-SAGA-999")
    assert recuperado is not None
    assert recuperado.id_relacion == "123e4567-e89b-12d3-a456-426614174000"
