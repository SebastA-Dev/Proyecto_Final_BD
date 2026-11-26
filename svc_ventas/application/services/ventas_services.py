"""
Servicio de Aplicación para Ventas, Pagos y Devoluciones (Coordinador Saga de Ventas).
"""
from typing import List, Optional
import uuid

from shared_kernel.infrastructure.http_client import ServiceHttpClient
from ..dtos.ventas_dtos import (
    CrearPedidoDTO, DetallePedidoInputDTO,
    RegistrarPagoDTO, RegistrarDevolucionDTO, DetalleDevolucionInputDTO
)
from ...domain.models.entities import (
    PedidoVenta, DetallePedido, Pago, Devolucion, DetalleDevolucion,
    EstadoPedido, MedioPago, EstadoPago, EstadoDevolucion, CondicionProducto
)
from ...domain.exceptions.exceptions import (
    PedidoNoEncontradoException, PagoInvalidoException,
    EstadoInvalidoException, DevolucionNoEncontradaException
)
from ...domain.repositories.interfaces import (
    PedidoVentaRepositoryInterface, PagoRepositoryInterface, DevolucionRepositoryInterface
)


class VentasApplicationService:
    def __init__(
        self,
        pedido_repo: PedidoVentaRepositoryInterface,
        pago_repo: PagoRepositoryInterface,
        devolucion_repo: DevolucionRepositoryInterface,
        http_client: Optional[ServiceHttpClient] = None,
    ):
        self.pedido_repo = pedido_repo
        self.pago_repo = pago_repo
        self.devolucion_repo = devolucion_repo
        self.http_client = http_client or ServiceHttpClient()

    def _liberar_reservas_http(
        self, id_sede: int, id_almacen: int, id_relacion: str, items: List[DetallePedidoInputDTO]
    ) -> None:
        for item in items:
            self.http_client.post(
                "INVENTARIOS_SERVICE_URL",
                "/api/v1/inventarios/liberar/",
                {
                    "id_sede": id_sede,
                    "id_almacen": id_almacen,
                    "id_producto": item.id_producto,
                    "cantidad": item.cantidad,
                    "id_relacion": id_relacion,
                },
            )

    def crear_pedido(self, dto: CrearPedidoDTO) -> PedidoVenta:
        if not dto.items:
            raise ValueError("El pedido debe contener al menos un producto en el detalle.")

        if self.http_client.is_configured("TERCEROS_SERVICE_URL"):
            status_code, _ = self.http_client.get(
                "TERCEROS_SERVICE_URL", f"/api/v1/clientes/{dto.id_cliente}/"
            )
            if status_code >= 400:
                raise ValueError(f"Cliente {dto.id_cliente} no válido en svc_terceros (HTTP {status_code}).")

        pedido_id = str(uuid.uuid4())
        detalles_ent = [
            DetallePedido(
                id_pedido=pedido_id,
                id_sede=dto.id_sede,
                id_producto=i.id_producto,
                cantidad=i.cantidad,
                precio_unitario=i.precio_unitario
            )
            for i in dto.items
        ]

        total = round(sum(d.subtotal for d in detalles_ent), 2)

        pedido = PedidoVenta(
            id_pedido=pedido_id,
            id_sede=dto.id_sede,
            id_relacion=dto.id_relacion,
            id_almacen=dto.id_almacen,
            id_cliente=dto.id_cliente,
            id_direccion_entrega=dto.id_direccion_entrega,
            id_empleado=dto.id_empleado,
            total_registrado=total,
            estado=EstadoPedido.PENDIENTE,
            rechazo=False,
            detalles=detalles_ent
        )

        if self.http_client.is_configured("INVENTARIOS_SERVICE_URL"):
            reservados: List[DetallePedidoInputDTO] = []
            for item in dto.items:
                status_code, _ = self.http_client.post(
                    "INVENTARIOS_SERVICE_URL",
                    "/api/v1/inventarios/reservar/",
                    {
                        "id_sede": dto.id_sede,
                        "id_almacen": dto.id_almacen,
                        "id_producto": item.id_producto,
                        "cantidad": item.cantidad,
                        "id_relacion": dto.id_relacion,
                    },
                )
                if status_code != 200:
                    self._liberar_reservas_http(dto.id_sede, dto.id_almacen, dto.id_relacion, reservados)
                    pedido.cancelar_con_rollback()
                    return self.pedido_repo.guardar(pedido)
                reservados.append(item)

        return self.pedido_repo.guardar(pedido)

    def confirmar_pedido(self, id_pedido: str, id_sede: Optional[int] = None) -> PedidoVenta:
        pedido = self.pedido_repo.buscar_por_id(id_pedido, id_sede)
        if not pedido:
            raise PedidoNoEncontradoException(f"Pedido {id_pedido} no encontrado.")
        pedido.confirmar()
        return self.pedido_repo.guardar(pedido)

    def ejecutar_rollback_compensacion(self, id_relacion: str) -> Optional[PedidoVenta]:
        """Punto de entrada para compensación de Saga cuando falla la reserva o transporte."""
        pedido = self.pedido_repo.buscar_por_relacion(id_relacion)
        if not pedido:
            return None
        if self.http_client.is_configured("INVENTARIOS_SERVICE_URL"):
            items_a_liberar = [
                DetallePedidoInputDTO(
                    id_producto=d.id_producto,
                    cantidad=d.cantidad,
                    precio_unitario=d.precio_unitario,
                )
                for d in pedido.detalles
            ]
            self._liberar_reservas_http(pedido.id_sede, pedido.id_almacen, pedido.id_relacion, items_a_liberar)
        pedido.cancelar_con_rollback()
        return self.pedido_repo.guardar(pedido)

    def registrar_pago(self, dto: RegistrarPagoDTO) -> Pago:
        pedido = self.pedido_repo.buscar_por_id(dto.id_pedido, dto.id_sede)
        if not pedido:
            raise PedidoNoEncontradoException(f"Pedido {dto.id_pedido} no encontrado para asociar el pago.")

        if pedido.estado == EstadoPedido.CANCELADO or pedido.rechazo:
            raise PagoInvalidoException("No se puede registrar un pago para un pedido cancelado o rechazado.")

        pago = Pago(
            id_pago=str(uuid.uuid4()),
            id_pedido=dto.id_pedido,
            id_sede=dto.id_sede,
            valor=dto.valor,
            medio_pago=MedioPago(dto.medio_pago),
            estado=EstadoPago.CONFIRMADO,
            rechazo=False
        )
        guardado = self.pago_repo.guardar(pago)

        # Si el pago cubre el pedido, confirmar pedido automáticamente
        pagos_existentes = self.pago_repo.listar_por_pedido(dto.id_pedido)
        total_pagado = sum(p.valor for p in pagos_existentes if p.estado == EstadoPago.CONFIRMADO)
        if total_pagado >= pedido.total_registrado:
            pedido.confirmar()
            self.pedido_repo.guardar(pedido)

        return guardado

    def registrar_devolucion(self, dto: RegistrarDevolucionDTO) -> Devolucion:
        pedido = self.pedido_repo.buscar_por_id(dto.id_pedido, dto.id_sede)
        if not pedido:
            raise PedidoNoEncontradoException(f"Pedido {dto.id_pedido} no existe.")

        dev_id = str(uuid.uuid4())
        detalles_dev = [
            DetalleDevolucion(
                id_devolucion=dev_id,
                id_producto=i.id_producto,
                cantidad=i.cantidad,
                condicion_producto=CondicionProducto(i.condicion_producto)
            )
            for i in dto.items
        ]

        devolucion = Devolucion(
            id_devolucion=dev_id,
            id_relacion=dto.id_relacion,
            id_pedido=dto.id_pedido,
            id_sede=dto.id_sede,
            id_motivo=dto.id_motivo,
            estado=EstadoDevolucion.SOLICITADA,
            rechazo=False,
            detalles=detalles_dev
        )
        return self.devolucion_repo.guardar(devolucion)

    def asociar_despacho(self, id_pedido: str, id_sede: int, id_despacho: str) -> PedidoVenta:
        pedido = self.pedido_repo.buscar_por_id(id_pedido, id_sede)
        if not pedido:
            raise PedidoNoEncontradoException(f"Pedido {id_pedido} no encontrado.")
        pedido.despachar(id_despacho)
        return self.pedido_repo.guardar(pedido)
