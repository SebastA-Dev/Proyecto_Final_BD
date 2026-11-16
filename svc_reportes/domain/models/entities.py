"""
Entidades y Value Objects de Dominio para Reportes Consolidados y KPIs Corporativos.
Esquema de BD: reportes.
"""
from dataclasses import dataclass, field
from datetime import date
from typing import List, Dict, Optional


@dataclass
class ConsolidadoInventario:
    id_sede: int
    id_almacen: int
    id_producto: int
    id_ubicacion: int
    existencia_fisica: int
    existencia_reservada: int
    existencia_disponible: int
    stock_minimo: int
    fecha_actualizacion: date = field(default_factory=date.today)

    def esta_bajo_stock_minimo(self) -> bool:
        return self.existencia_disponible < self.stock_minimo


@dataclass
class ConsolidadoPedidoVenta:
    id_pedido: str
    id_sede: int
    id_relacion: str
    id_almacen: int
    id_cliente: int
    id_direccion_entrega: str
    id_empleado: int
    fecha_pedido: date
    estado: str
    total_registrado: float
    rechazo: bool
    id_despacho: Optional[str] = None


@dataclass
class KpisVentas:
    total_ventas_valor: float
    total_pedidos: int
    pedidos_confirmados: int
    pedidos_cancelados: int
    tasa_rechazo_saga_pct: float
    ventas_por_sede: Dict[int, float] = field(default_factory=dict)

    @classmethod
    def calcular(cls, pedidos: List[ConsolidadoPedidoVenta]) -> "KpisVentas":
        total_pedidos = len(pedidos)
        if total_pedidos == 0:
            return cls(
                total_ventas_valor=0.0,
                total_pedidos=0,
                pedidos_confirmados=0,
                pedidos_cancelados=0,
                tasa_rechazo_saga_pct=0.0,
                ventas_por_sede={}
            )

        total_valor = 0.0
        confirmados = 0
        cancelados = 0
        rechazos_saga = 0
        por_sede: Dict[int, float] = {}

        for p in pedidos:
            if p.rechazo:
                rechazos_saga += 1

            if p.estado in ("CONFIRMADO", "DESPACHADO", "ENTREGADO"):
                confirmados += 1
                total_valor += p.total_registrado
                por_sede[p.id_sede] = por_sede.get(p.id_sede, 0.0) + p.total_registrado
            elif p.estado == "CANCELADO":
                cancelados += 1

        tasa_rechazo = round((rechazos_saga / total_pedidos) * 100.0, 2)
        return cls(
            total_ventas_valor=round(total_valor, 2),
            total_pedidos=total_pedidos,
            pedidos_confirmados=confirmados,
            pedidos_cancelados=cancelados,
            tasa_rechazo_saga_pct=tasa_rechazo,
            ventas_por_sede={k: round(v, 2) for k, v in por_sede.items()}
        )


@dataclass
class KpisInventarios:
    total_existencia_fisica: int
    total_existencia_reservada: int
    total_existencia_disponible: int
    total_items_registrados: int
    items_bajo_stock_minimo: int

    @classmethod
    def calcular(cls, items: List[ConsolidadoInventario]) -> "KpisInventarios":
        total_fisica = sum(i.existencia_fisica for i in items)
        total_reservada = sum(i.existencia_reservada for i in items)
        total_disponible = sum(i.existencia_disponible for i in items)
        bajo_minimo = sum(1 for i in items if i.esta_bajo_stock_minimo())

        return cls(
            total_existencia_fisica=total_fisica,
            total_existencia_reservada=total_reservada,
            total_existencia_disponible=total_disponible,
            total_items_registrados=len(items),
            items_bajo_stock_minimo=bajo_minimo
        )
