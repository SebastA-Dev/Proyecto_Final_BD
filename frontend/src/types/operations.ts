export interface SedeRecord {
  id_sede: number;
  nombre: string;
  ciudad: string;
  direccion: string;
  tipo_sede: "PUNTO_VENTA" | "CENTRO_DISTRIBUCION" | "MIXTA";
  telefono_contacto: string;
  estado: string;
}

export interface AlmacenRecord {
  id_almacen: number;
  id_sede: number;
  nombre: string;
  tipo_almacen: "PRINCIPAL" | "DESPACHO" | "CUARENTENA" | "TRANSITO";
  area_metros_cuadrados: string | number;
  estado: string;
}

export interface PaisRecord {
  id_pais: number;
  codigo_iso: string;
  nombre: string;
  moneda_oficial: string;
  estado: string;
}

export interface CategoriaRecord {
  id_categoria: number;
  nombre: string;
  descripcion: string;
  estado: string;
}

export interface ProductoRecord {
  id_producto: number;
  sku: string;
  nombre: string;
  id_categoria: number;
  unidad_medida: "UNIDAD" | "CAJA" | "KG" | "LITRO" | "PALLET";
  precio_lista: string | number;
  origen_comercial: "NACIONAL" | "IMPORTADO";
  estado: string;
  precio_final_arancelado?: number;
}

export interface ProveedorRecord {
  id_proveedor: number;
  identificacion: string;
  razon_social: string;
  id_pais: number;
  ciudad: string;
  correo: string;
  telefono: string;
  estado: string;
}

export interface ClienteRecord {
  id_cliente: number;
  id_segmento: number;
  tipo_documento: string;
  num_documento: string;
  nombre_completo: string;
  correo: string;
  telefono: string;
  ambito_cliente: "NACIONAL" | "INTERNACIONAL";
  cupo_credito: string | number;
  estado: string;
}

export interface SegmentoRecord {
  id_segmento: number;
  nombre_segmento: string;
  porcentaje_descuento_base: string | number;
  dias_plazo_maximo: number;
  estado: string;
}

export interface DireccionClienteRecord {
  id_direccion: string;
  id_cliente: number;
  ciudad: string;
  direccion_entrega: string;
  nombre_sucursal: string;
  es_principal: boolean;
  estado: string;
}

export interface InventarioRecord {
  id_sede: number;
  id_almacen: number;
  id_producto: number;
  id_ubicacion: number;
  existencia_fisica: number;
  existencia_reservada: number;
  existencia_disponible: number;
  stock_minimo: number;
  fecha_actualizacion?: string;
}

export interface TransferenciaRecord {
  id_transferencia: string;
  id_relacion: string;
  id_almacen_origen: number;
  id_almacen_destino: number;
  id_despacho: string;
  fecha_solicitud: string;
  estado: string;
  rechazo: boolean;
}

export interface AjusteRecord {
  id_ajuste: string;
  id_sede: number;
  id_almacen: number;
  id_producto: number;
  id_empleado_autoriza: number;
  tipo_ajuste: string;
  cantidad_ajustada: number;
  justificacion: string;
  fecha_ajuste: string;
  estado: string;
}

export interface OrdenCompraRecord {
  id_orden_compra: string;
  id_relacion: string;
  id_proveedor: number;
  id_almacen_destino: number;
  id_empleado: number;
  fecha_estimada: string;
  fecha_orden: string;
  estado: string;
  total_orden: number;
  rechazo: boolean;
}

export interface PedidoVentaRecord {
  id_pedido: string;
  id_sede: number;
  id_relacion: string;
  id_almacen: number;
  id_cliente: number;
  id_direccion_entrega: string;
  id_empleado: number;
  fecha_pedido: string;
  estado: string;
  total_pedido: number;
  rechazo?: boolean;
}

export interface PagoRecord {
  id_pago: string;
  id_pedido: string;
  id_sede: number;
  valor: number;
  medio_pago: string;
  fecha_pago: string;
  estado: string;
}

export interface DevolucionRecord {
  id_devolucion: string;
  id_relacion: string;
  id_pedido: string;
  id_sede: number;
  id_motivo: number;
  fecha_devolucion: string;
  estado: string;
}

export interface EmpresaTransporteRecord {
  id_transportadora: number;
  identificacion: string;
  razon_social: string;
  telefono: string;
  correo: string;
  es_flota_propia: boolean;
  estado: string;
}

export interface VehiculoRecord {
  id_vehiculo: number;
  id_transportadora: number;
  placa: string;
  tipo_vehiculo: string;
  capacidad_kg: string | number;
  estado: string;
}

export interface ConductorRecord {
  id_conductor: number;
  id_transportadora: number;
  num_documento: string;
  nombre_completo: string;
  categoria_licencia: string;
  telefono: string;
  estado: string;
}

export interface DespachoRecord {
  id_despacho: string;
  id_relacion: string;
  id_vehiculo: number;
  id_conductor: number;
  numero_guia: string;
  tipo_operacion: string;
  modalidad_envio: string;
  fecha_salida: string;
  costo_flete: string | number;
  estado_envio: string;
  rechazo: boolean;
}
