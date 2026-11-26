"""
Casos de uso para Compras y Abastecimiento (Coordinador Saga Compras).
"""
from datetime import date
import uuid
from typing import List, Optional

from shared_kernel.infrastructure.http_client import ServiceHttpClient
from ..dtos.compras_dtos import (
    EmitirOrdenCompraDTO, RegistrarRecepcionDTO,
    DetalleOrdenInputDTO, DetalleRecepcionInputDTO
)
from ...domain.models.entities import (
    OrdenCompra, DetalleOrdenCompra, RecepcionCompra, DetalleRecepcion,
    EstadoOrdenCompra, EstadoRecepcion
)
from ...domain.exceptions.exceptions import (
    OrdenCompraNoEncontradaException, RecepcionNoEncontradaException,
    FechaInvalidaException, ViolacionUnicidadException
)
from ...domain.repositories.interfaces import (
    OrdenCompraRepositoryInterface, RecepcionCompraRepositoryInterface
)


class ComprasApplicationService:
    def __init__(
        self,
        orden_repo: OrdenCompraRepositoryInterface,
        recepcion_repo: RecepcionCompraRepositoryInterface,
        http_client: Optional[ServiceHttpClient] = None,
    ):
        self.orden_repo = orden_repo
        self.recepcion_repo = recepcion_repo
        self.http_client = http_client or ServiceHttpClient()

    def emitir_orden(self, dto: EmitirOrdenCompraDTO) -> OrdenCompra:
        if self.http_client.is_configured("TERCEROS_SERVICE_URL"):
            status_code, body = self.http_client.get("TERCEROS_SERVICE_URL", "/api/v1/proveedores/")
            if status_code >= 400:
                raise ValueError(f"Error consultando proveedores en svc_terceros (HTTP {status_code}).")
            if isinstance(body, list) and body and not any(
                p.get("id_proveedor") == dto.id_proveedor for p in body
            ):
                raise ValueError(f"Proveedor {dto.id_proveedor} no encontrado en svc_terceros.")

        fecha_est = date.fromisoformat(dto.fecha_estimada)
        oc_id = str(uuid.uuid4())

        detalles_entity = [
            DetalleOrdenCompra(
                id_orden_compra=oc_id,
                id_producto=i.id_producto,
                cantidad_solicitada=i.cantidad_solicitada,
                costo_unitario=i.costo_unitario
            )
            for i in dto.items
        ]

        orden = OrdenCompra(
            id_orden_compra=oc_id,
            id_relacion=dto.id_relacion,
            id_proveedor=dto.id_proveedor,
            id_almacen_destino=dto.id_almacen_destino,
            id_empleado=dto.id_empleado,
            fecha_estimada=fecha_est,
            estado=EstadoOrdenCompra.EMITIDA,
            rechazo=False,
            detalles=detalles_entity
        )
        return self.orden_repo.guardar(orden)

    def registrar_recepcion(self, dto: RegistrarRecepcionDTO) -> RecepcionCompra:
        orden = self.orden_repo.buscar_por_id(dto.id_orden_compra)
        if not orden:
            raise OrdenCompraNoEncontradaException(f"No existe orden de compra con ID {dto.id_orden_compra}")

        if self.http_client.is_configured("TRANSPORTE_SERVICE_URL"):
            status_code, _ = self.http_client.get(
                "TRANSPORTE_SERVICE_URL", f"/api/v1/despachos/{dto.id_despacho}/"
            )
            if status_code != 200:
                raise ValueError(f"Despacho {dto.id_despacho} no válido en svc_transporte (HTTP {status_code}).")

        rec_id = str(uuid.uuid4())
        estado_rec = EstadoRecepcion(dto.estado)

        detalles_entity = [
            DetalleRecepcion(
                id_recepcion=rec_id,
                id_producto=i.id_producto,
                cantidad_recibida=i.cantidad_recibida
            )
            for i in dto.items
        ]

        rechazo = (estado_rec == EstadoRecepcion.RECHAZADA)
        recepcion = RecepcionCompra(
            id_recepcion=rec_id,
            id_relacion=dto.id_relacion,
            id_orden_compra=dto.id_orden_compra,
            id_despacho=dto.id_despacho,
            estado=estado_rec,
            rechazo=rechazo,
            detalles=detalles_entity
        )
        guardada = self.recepcion_repo.guardar(recepcion)

        # Actualizar estado de la orden
        if estado_rec == EstadoRecepcion.ACEPTADA_TOTAL:
            orden.estado = EstadoOrdenCompra.COMPLETADA
        elif estado_rec == EstadoRecepcion.ACEPTADA_PARCIAL:
            orden.estado = EstadoOrdenCompra.RECIBIDA_PARCIAL
        self.orden_repo.guardar(orden)

        return guardada

    def ejecutar_rollback_compensacion(self, id_relacion: str) -> Optional[OrdenCompra]:
        orden = self.orden_repo.buscar_por_relacion(id_relacion)
        if not orden:
            return None
        orden.cancelar_con_rollback()
        return self.orden_repo.guardar(orden)
