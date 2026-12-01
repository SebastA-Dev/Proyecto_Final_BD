export interface VentasKpis {
  total_ventas_valor: number;
  total_pedidos: number;
  pedidos_confirmados: number;
  pedidos_cancelados: number;
  tasa_rechazo_saga_pct: number;
  ventas_por_sede: Record<string, number>;
}

export interface InventariosKpis {
  total_existencia_fisica: number;
  total_existencia_reservada: number;
  total_existencia_disponible: number;
  total_items_registrados: number;
  items_bajo_stock_minimo: number;
}

export interface EventoRefresco {
  id_evento: string;
  esquema_origen: string;
  tabla_origen: string;
  operacion: string;
  recurso?: string;
  fecha_disparo: string;
  estado: string;
  origen: string;
}

export interface PubSubStatus {
  canal: string;
  suscriptor: string;
  eventos_recientes: number;
  ultimo_refresco: EventoRefresco | null;
}

export interface ResumenAdministrativo {
  ventas: VentasKpis;
  inventarios: InventariosKpis;
  pubsub_status: PubSubStatus;
}

export interface PedidoConsolidado {
  id_pedido: string;
  id_sede: number;
  id_relacion: string;
  id_cliente: number;
  fecha_pedido: string;
  estado: string;
  total_registrado: number;
  rechazo: boolean;
}

export interface InventarioConsolidado {
  id_sede: number;
  id_almacen: number;
  id_producto: number;
  id_ubicacion: number;
  existencia_fisica: number;
  existencia_reservada: number;
  existencia_disponible: number;
  stock_minimo: number;
  bajo_stock_minimo: boolean;
}

export interface AlertaInventario {
  id_sede: number;
  id_almacen: number;
  id_producto: number;
  existencia_disponible: number;
  stock_minimo: number;
  deficit: number;
}

export interface ConsultaAvanzadaMeta {
  numero: number;
  titulo: string;
  categoria: string;
  descripcion: string;
  parametros: string[];
  sql_resumen: string;
}

export interface ConsultaAvanzadaResultado {
  numero: number;
  titulo: string;
  categoria: string;
  descripcion: string;
  sql_resumen: string;
  parametros: {
    id_sede: number;
    id_sede_comparar: number;
    dias: number;
  };
  columnas: string[];
  filas: Array<Record<string, unknown>>;
  total_filas: number;
}
