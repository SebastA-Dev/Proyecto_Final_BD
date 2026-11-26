"""
Casos de uso para Inventarios y Transferencias.
"""
from datetime import date, datetime, timezone
import uuid
from typing import List, Optional
from shared_kernel.infrastructure.http_client import ServiceHttpClient
from ..dtos.inventarios_dtos import (
    InicializarStockDTO, ReservarStockDTO, LiberarStockDTO,
    CrearTransferenciaDTO, RegistrarAjusteDTO
)
from ...domain.models.entities import (
    ItemInventario, Transferencia, DetalleTransferencia, AjusteInventario,
    EstadoTransferencia, TipoAjuste, EstadoAjuste
)
from ...domain.exceptions.exceptions import (
    StockInsuficienteException, ItemInventarioNoEncontradoException,
    TransferenciaNoEncontradaException, ViolacionUnicidadException
)
from ...domain.repositories.interfaces import (
    InventarioRepositoryInterface, TransferenciaRepositoryInterface, AjusteRepositoryInterface
)

class InventariosApplicationService:
    def __init__(
        self,
        inventario_repo: InventarioRepositoryInterface,
        transferencia_repo: TransferenciaRepositoryInterface,
        ajuste_repo: AjusteRepositoryInterface,
        http_client: Optional[ServiceHttpClient] = None,
    ):
        self.inventario_repo = inventario_repo
        self.transferencia_repo = transferencia_repo
        self.ajuste_repo = ajuste_repo
        self.http_client = http_client or ServiceHttpClient()

    def inicializar_stock(self, dto: InicializarStockDTO) -> ItemInventario:
        existente = self.inventario_repo.buscar(dto.id_sede, dto.id_almacen, dto.id_producto)
        if existente:
            existente.existencia_fisica += dto.existencia_fisica
            existente.id_ubicacion = dto.id_ubicacion
            existente.stock_minimo = dto.stock_minimo
            return self.inventario_repo.guardar(existente)

        nuevo = ItemInventario(
            id_sede=dto.id_sede,
            id_almacen=dto.id_almacen,
            id_producto=dto.id_producto,
            id_ubicacion=dto.id_ubicacion,
            existencia_fisica=dto.existencia_fisica,
            existencia_reservada=0,
            stock_minimo=dto.stock_minimo
        )
        return self.inventario_repo.guardar(nuevo)

    def reservar_stock(self, dto: ReservarStockDTO) -> ItemInventario:
        """Paso de Saga: Reserva stock preventivo en existencia_reservada."""
        item = self.inventario_repo.buscar(dto.id_sede, dto.id_almacen, dto.id_producto)
        if not item:
            raise ItemInventarioNoEncontradoException(
                f"No existe inventario para producto {dto.id_producto} en almacén {dto.id_almacen} (Sede {dto.id_sede})"
            )

        try:
            item.reservar(dto.cantidad)
        except ValueError as e:
            raise StockInsuficienteException(str(e))

        return self.inventario_repo.guardar(item)

    def liberar_reserva(self, dto: LiberarStockDTO) -> ItemInventario:
        """Paso de compensación Saga: Libera stock reservado por cancelación o rechazo."""
        item = self.inventario_repo.buscar(dto.id_sede, dto.id_almacen, dto.id_producto)
        if not item:
            raise ItemInventarioNoEncontradoException(f"Item no encontrado para liberar reserva.")

        item.liberar_reserva(dto.cantidad)
        return self.inventario_repo.guardar(item)

    def crear_transferencia(self, dto: CrearTransferenciaDTO) -> Transferencia:
        if self.http_client.is_configured("TRANSPORTE_SERVICE_URL"):
            status_code, _ = self.http_client.get(
                "TRANSPORTE_SERVICE_URL", f"/api/v1/despachos/{dto.id_despacho}/"
            )
            if status_code != 200:
                raise ValueError(f"Despacho {dto.id_despacho} no válido en svc_transporte (HTTP {status_code}).")

        t_id = str(uuid.uuid4())
        items_entity = [
            DetalleTransferencia(
                id_transferencia=t_id,
                id_producto=i.id_producto,
                cantidad_enviada=i.cantidad_enviada,
                cantidad_recibida=0
            )
            for i in dto.items
        ]

        transferencia = Transferencia(
            id_transferencia=t_id,
            id_relacion=dto.id_relacion,
            id_almacen_origen=dto.id_almacen_origen,
            id_almacen_destino=dto.id_almacen_destino,
            id_despacho=dto.id_despacho,
            estado=EstadoTransferencia.SOLICITADA,
            items=items_entity
        )
        return self.transferencia_repo.guardar(transferencia)

    def aplicar_ajuste(self, dto: RegistrarAjusteDTO) -> AjusteInventario:
        item = self.inventario_repo.buscar(dto.id_sede, dto.id_almacen, dto.id_producto)
        if not item:
            raise ItemInventarioNoEncontradoException(
                f"No existe inventario previo para aplicar ajuste al producto {dto.id_producto}"
            )

        tipo = TipoAjuste(dto.tipo_ajuste)
        # Aplicar efecto físico sobre el stock
        if tipo in [TipoAjuste.MERMA_AVERIA, TipoAjuste.BAJA_VENCIMIENTO, TipoAjuste.PERDIDA_ROBO, TipoAjuste.FALTANTE_CONTEO]:
            if dto.cantidad_ajustada > item.existencia_disponible:
                raise StockInsuficienteException("No se puede dar de baja más unidades de las disponibles físicamente.")
            item.existencia_fisica -= dto.cantidad_ajustada
        elif tipo == TipoAjuste.SOBRANTE_CONTEO:
            item.existencia_fisica += dto.cantidad_ajustada

        self.inventario_repo.guardar(item)

        ajuste = AjusteInventario(
            id_ajuste=str(uuid.uuid4()),
            id_sede=dto.id_sede,
            id_almacen=dto.id_almacen,
            id_producto=dto.id_producto,
            id_empleado_autoriza=dto.id_empleado_autoriza,
            tipo_ajuste=tipo,
            cantidad_ajustada=dto.cantidad_ajustada,
            justificacion=dto.justificacion,
            estado=EstadoAjuste.APLICADO,
            rechazo=False
        )
        return self.ajuste_repo.registrar(ajuste)
