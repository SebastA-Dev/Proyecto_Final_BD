-- ============================================================================
-- PROYECTO FINAL: BASE DE DATOS DISTRIBUIDA Y ARQUITECTURA DE MICROSERVICIOS
-- Despliegue desacoplado por microservicio (9 proyectos Supabase + dblink)
-- ============================================================================


-- ============================================================================
-- 1. MICROSERVICIO DE INFRAESTRUCTURA Y SEDES (infraestructura)
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS infraestructura;

CREATE TYPE infraestructura.tipo_sede_enum AS ENUM (
    'PUNTO_VENTA', 
    'CENTRO_DISTRIBUCION', 
    'MIXTA'
);

CREATE TYPE infraestructura.estado_sede_enum AS ENUM (
    'ACTIVA', 
    'INACTIVA'
);

CREATE TYPE infraestructura.estado_general_enum AS ENUM (
    'ACTIVO', 
    'INACTIVO'
);

CREATE TYPE infraestructura.tipo_almacen_enum AS ENUM (
    'PRINCIPAL', 
    'DESPACHO', 
    'CUARENTENA', 
    'TRANSITO'
);

CREATE TYPE infraestructura.tipo_zona_enum AS ENUM (
    'SECO', 
    'REFRIGERADO', 
    'PESADO', 
    'CUARENTENA'
);


CREATE TABLE infraestructura.sedes (
    -- Columnas
    id_sede SERIAL,
    nombre VARCHAR(100) NOT NULL,
    ciudad VARCHAR(80) NOT NULL,
    direccion VARCHAR(150) NOT NULL,
    tipo_sede infraestructura.tipo_sede_enum NOT NULL,
    telefono_contacto VARCHAR(25) NOT NULL,
    estado infraestructura.estado_sede_enum NOT NULL DEFAULT 'ACTIVA',

    -- Constraints
    CONSTRAINT pk_sedes PRIMARY KEY (id_sede),
    CONSTRAINT uq_sedes_nombre UNIQUE (nombre)
);


CREATE TABLE infraestructura.horarios_operacion_sede (
    -- Columnas
    id_horario SERIAL,
    id_sede INT NOT NULL,
    dia_semana SMALLINT NOT NULL,
    hora_apertura TIME NOT NULL,
    hora_cierre TIME NOT NULL,
    permite_recepcion_carga BOOLEAN NOT NULL DEFAULT TRUE,
    estado infraestructura.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    CONSTRAINT fk_horarios_sede FOREIGN KEY (id_sede) 
        REFERENCES infraestructura.sedes(id_sede) ON DELETE CASCADE,

    -- Constraints
    CONSTRAINT pk_horarios_operacion_sede PRIMARY KEY (id_horario),
    CONSTRAINT uq_horario_sede_dia UNIQUE (id_sede, dia_semana),
    CONSTRAINT chk_dia_semana_valido CHECK (dia_semana BETWEEN 1 AND 7),
    CONSTRAINT chk_horario_valido CHECK (hora_cierre > hora_apertura)
);


CREATE TABLE infraestructura.almacenes (
    -- Columnas
    id_almacen SERIAL,
    id_sede INT NOT NULL,
    nombre VARCHAR(100) NOT NULL,
    tipo_almacen infraestructura.tipo_almacen_enum NOT NULL,
    area_metros_cuadrados NUMERIC(10,2) NOT NULL,
    estado infraestructura.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    CONSTRAINT fk_almacenes_sede FOREIGN KEY (id_sede) 
        REFERENCES infraestructura.sedes(id_sede) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_almacenes PRIMARY KEY (id_almacen),
    CONSTRAINT uq_almacen_sede_nombre UNIQUE (id_sede, nombre),
    CONSTRAINT chk_area_almacen_positiva CHECK (area_metros_cuadrados > 0)
);


CREATE TABLE infraestructura.ubicaciones_almacen (
    -- Columnas
    id_ubicacion SERIAL,
    id_almacen INT NOT NULL,
    codigo_pasillo_estante VARCHAR(30) NOT NULL,
    tipo_zona infraestructura.tipo_zona_enum NOT NULL,
    capacidad_maxima_volumen NUMERIC(10,2) NOT NULL,
    estado infraestructura.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    CONSTRAINT fk_ubicaciones_almacen FOREIGN KEY (id_almacen) 
        REFERENCES infraestructura.almacenes(id_almacen) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_ubicaciones_almacen PRIMARY KEY (id_ubicacion),
    CONSTRAINT uq_ubicacion_almacen_codigo UNIQUE (id_almacen, codigo_pasillo_estante),
    CONSTRAINT chk_capacidad_volumen_positiva CHECK (capacidad_maxima_volumen > 0)
);


-- ============================================================================
-- 2. MICROSERVICIO DE CATÁLOGO DE PRODUCTOS (catalogo)
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS catalogo;

CREATE TYPE catalogo.estado_general_enum AS ENUM (
    'ACTIVO', 
    'INACTIVO'
);

CREATE TYPE catalogo.unidad_medida_enum AS ENUM (
    'UNIDAD', 
    'CAJA', 
    'KG', 
    'LITRO', 
    'PALLET'
);

CREATE TYPE catalogo.origen_comercial_enum AS ENUM (
    'NACIONAL', 
    'IMPORTADO'
);

CREATE TYPE catalogo.estado_producto_enum AS ENUM (
    'ACTIVO', 
    'INACTIVO', 
    'DESCONTINUADO'
);

CREATE TABLE catalogo.paises (
    -- Columnas
    id_pais SERIAL,
    codigo_iso CHAR(3) NOT NULL,
    nombre VARCHAR(80) NOT NULL,
    moneda_oficial CHAR(3) NOT NULL,
    estado catalogo.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- Constraints
    CONSTRAINT pk_paises PRIMARY KEY (id_pais),
    CONSTRAINT uq_paises_codigo_iso UNIQUE (codigo_iso),
    CONSTRAINT uq_paises_nombre UNIQUE (nombre)
);

CREATE TABLE catalogo.categorias (
    -- Columnas
    id_categoria SERIAL,
    nombre VARCHAR(80) NOT NULL,
    descripcion VARCHAR(250) NOT NULL,
    estado catalogo.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- Constraints
    CONSTRAINT pk_categorias PRIMARY KEY (id_categoria),
    CONSTRAINT uq_categorias_nombre UNIQUE (nombre)
);


CREATE TABLE catalogo.productos (
    -- Columnas
    id_producto SERIAL,
    sku VARCHAR(40) NOT NULL,
    nombre VARCHAR(150) NOT NULL,
    id_categoria INT NOT NULL,
    unidad_medida catalogo.unidad_medida_enum NOT NULL,
    precio_lista NUMERIC(12,2) NOT NULL,
    origen_comercial catalogo.origen_comercial_enum NOT NULL,
    estado catalogo.estado_producto_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    CONSTRAINT fk_productos_categoria FOREIGN KEY (id_categoria) 
        REFERENCES catalogo.categorias(id_categoria) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_productos PRIMARY KEY (id_producto),
    CONSTRAINT uq_productos_sku UNIQUE (sku),
    CONSTRAINT chk_precio_lista_positivo CHECK (precio_lista > 0)
);

CREATE TABLE catalogo.productos_importacion (
    -- Columnas
    id_producto INT NOT NULL,
    id_pais_origen INT NOT NULL,
    partida_arancelaria VARCHAR(20) NOT NULL,
    porcentaje_arancel NUMERIC(5,2) NOT NULL,

    -- FKs
    CONSTRAINT fk_prod_importacion_producto FOREIGN KEY (id_producto) 
        REFERENCES catalogo.productos(id_producto) ON DELETE CASCADE,
    CONSTRAINT fk_prod_importacion_pais FOREIGN KEY (id_pais_origen) 
        REFERENCES catalogo.paises(id_pais) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_productos_importacion PRIMARY KEY (id_producto),
    CONSTRAINT chk_porcentaje_arancel_rango CHECK (porcentaje_arancel BETWEEN 0 AND 100)
);


-- ============================================================================
-- 3. MICROSERVICIO DE GESTIÓN DE TERCEROS (terceros)
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS terceros;

CREATE TYPE terceros.estado_general_enum AS ENUM (
    'ACTIVO', 
    'INACTIVO'
);

CREATE TYPE terceros.nombre_segmento_enum AS ENUM (
    'MINORISTA', 
    'MAYORISTA', 
    'CORPORATIVO', 
    'DISTRIBUIDOR'
);

CREATE TYPE terceros.tipo_documento_enum AS ENUM (
    'CC', 
    'NIT', 
    'CE', 
    'PASAPORTE', 
    'TAX_ID'
);

CREATE TYPE terceros.ambito_cliente_enum AS ENUM (
    'NACIONAL', 
    'INTERNACIONAL'
);

CREATE TYPE terceros.incoterm_enum AS ENUM (
    'EXW', 
    'FOB', 
    'CIF', 
    'DAP', 
    'DDP'
);


CREATE TABLE terceros.proveedores (
    -- Columnas
    id_proveedor SERIAL,
    identificacion VARCHAR(30) NOT NULL,
    razon_social VARCHAR(150) NOT NULL,
    id_pais INT NOT NULL,
    ciudad VARCHAR(80) NOT NULL,
    correo VARCHAR(120) NOT NULL,
    telefono VARCHAR(25) NOT NULL,
    estado terceros.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- Constraints
    CONSTRAINT pk_proveedores PRIMARY KEY (id_proveedor),
    CONSTRAINT uq_proveedores_identificacion UNIQUE (identificacion),
    CONSTRAINT uq_proveedores_correo UNIQUE (correo)
);

CREATE TABLE terceros.producto_proveedor (
    -- Columnas
    id_producto INT NOT NULL,
    id_proveedor INT NOT NULL,
    costo_referencia NUMERIC(12,2) NOT NULL,
    plazo_entrega_dias INT NOT NULL,
    estado terceros.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    CONSTRAINT fk_prod_prov_proveedor FOREIGN KEY (id_proveedor) 
        REFERENCES terceros.proveedores(id_proveedor) ON DELETE CASCADE,

    -- Constraints
    CONSTRAINT pk_producto_proveedor PRIMARY KEY (id_producto, id_proveedor),
    CONSTRAINT chk_costo_referencia_positivo CHECK (costo_referencia > 0),
    CONSTRAINT chk_plazo_entrega_positivo CHECK (plazo_entrega_dias > 0)
);

CREATE TABLE terceros.segmentos_cliente (
    -- Columnas
    id_segmento SERIAL,
    nombre_segmento terceros.nombre_segmento_enum NOT NULL,
    porcentaje_descuento_base NUMERIC(5,2) NOT NULL,
    dias_plazo_maximo INT NOT NULL,
    estado terceros.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- Constraints
    CONSTRAINT pk_segmentos_cliente PRIMARY KEY (id_segmento),
    CONSTRAINT uq_segmentos_nombre UNIQUE (nombre_segmento),
    CONSTRAINT chk_descuento_base_rango CHECK (porcentaje_descuento_base BETWEEN 0 AND 100),
    CONSTRAINT chk_dias_plazo_no_negativo CHECK (dias_plazo_maximo >= 0)
);


CREATE TABLE terceros.clientes (
    -- Columnas
    id_cliente SERIAL,
    id_segmento INT NOT NULL,
    tipo_documento terceros.tipo_documento_enum NOT NULL,
    num_documento VARCHAR(30) NOT NULL,
    nombre_completo VARCHAR(150) NOT NULL,
    correo VARCHAR(120) NOT NULL,
    telefono VARCHAR(25) NOT NULL,
    ambito_cliente terceros.ambito_cliente_enum NOT NULL,
    cupo_credito NUMERIC(14,2) NOT NULL DEFAULT 0,
    estado terceros.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    CONSTRAINT fk_clientes_segmento FOREIGN KEY (id_segmento) 
        REFERENCES terceros.segmentos_cliente(id_segmento) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_clientes PRIMARY KEY (id_cliente),
    CONSTRAINT uq_cliente_documento UNIQUE (tipo_documento, num_documento),
    CONSTRAINT uq_cliente_correo UNIQUE (correo),
    CONSTRAINT chk_cupo_credito_no_negativo CHECK (cupo_credito >= 0)
);

CREATE TABLE terceros.clientes_internacionales (
    -- Columnas
    id_cliente INT NOT NULL,
    id_pais_residencia INT NOT NULL,
    codigo_tax_id VARCHAR(40) NOT NULL,
    incoterm_habitual terceros.incoterm_enum NOT NULL,
    exento_impuestos BOOLEAN NOT NULL DEFAULT TRUE,

    -- FKs
    CONSTRAINT fk_cli_inter_cliente FOREIGN KEY (id_cliente) 
        REFERENCES terceros.clientes(id_cliente) ON DELETE CASCADE,

    -- Constraints
    CONSTRAINT pk_clientes_internacionales PRIMARY KEY (id_cliente),
    CONSTRAINT uq_cli_inter_tax_id UNIQUE (codigo_tax_id)
);


CREATE TABLE terceros.direcciones_cliente (
    -- Columnas
    id_direccion UUID NOT NULL,
    id_cliente INT NOT NULL,
    ciudad VARCHAR(80) NOT NULL,
    direccion_entrega VARCHAR(150) NOT NULL,
    nombre_sucursal VARCHAR(80) NOT NULL,
    es_principal BOOLEAN NOT NULL DEFAULT FALSE,
    fecha_registro TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    estado terceros.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    CONSTRAINT fk_direcciones_cliente FOREIGN KEY (id_cliente) 
        REFERENCES terceros.clientes(id_cliente) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_direcciones_cliente PRIMARY KEY (id_direccion)
);


-- ============================================================================
-- 4. MICROSERVICIO DE LOGÍSTICA Y TRANSPORTE (transporte)
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS transporte;

CREATE TYPE transporte.estado_general_enum AS ENUM (
    'ACTIVO', 
    'INACTIVO'
);

CREATE TYPE transporte.tipo_vehiculo_enum AS ENUM (
    'FURGON', 
    'CAMION_SENCILLO', 
    'TRACTOCAMION', 
    'REFRIGERADO', 
    'VAN'
);

CREATE TYPE transporte.estado_vehiculo_enum AS ENUM (
    'ACTIVO', 
    'EN_MANTENIMIENTO', 
    'INACTIVO'
);

CREATE TYPE transporte.categoria_licencia_enum AS ENUM (
    'C1', 
    'C2', 
    'C3'
);

CREATE TYPE transporte.tipo_operacion_enum AS ENUM (
    'RECEPCION_COMPRA', 
    'TRANSFERENCIA_SEDE', 
    'DESPACHO_VENTA'
);

CREATE TYPE transporte.modalidad_envio_enum AS ENUM (
    'TERRESTRE_URBANO', 
    'TERRESTRE_NACIONAL', 
    'AEREO', 
    'MARITIMO'
);

CREATE TYPE transporte.estado_envio_enum AS ENUM (
    'PROGRAMADO', 
    'EN_TRANSITO', 
    'ENTREGADO', 
    'INCIDENCIA', 
    'CANCELADO'
);

CREATE TABLE transporte.empresas_transporte (
    -- Columnas
    id_transportadora SERIAL,
    identificacion VARCHAR(30) NOT NULL,
    razon_social VARCHAR(150) NOT NULL,
    telefono VARCHAR(25) NOT NULL,
    correo VARCHAR(120) NOT NULL,
    es_flota_propia BOOLEAN NOT NULL DEFAULT FALSE,
    estado transporte.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- Constraints
    CONSTRAINT pk_empresas_transporte PRIMARY KEY (id_transportadora),
    CONSTRAINT uq_emp_transp_identificacion UNIQUE (identificacion),
    CONSTRAINT uq_emp_transp_correo UNIQUE (correo)
);

-- TABLA 16: transporte.vehiculos
CREATE TABLE transporte.vehiculos (
    -- Columnas
    id_vehiculo SERIAL,
    id_transportadora INT NOT NULL,
    placa VARCHAR(15) NOT NULL,
    tipo_vehiculo transporte.tipo_vehiculo_enum NOT NULL,
    capacidad_kg NUMERIC(10,2) NOT NULL,
    estado transporte.estado_vehiculo_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    CONSTRAINT fk_vehiculos_transportadora FOREIGN KEY (id_transportadora) 
        REFERENCES transporte.empresas_transporte(id_transportadora) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_vehiculos PRIMARY KEY (id_vehiculo),
    CONSTRAINT uq_vehiculos_placa UNIQUE (placa),
    CONSTRAINT chk_capacidad_kg_positiva CHECK (capacidad_kg > 0)
);

-- TABLA 17: transporte.conductores
CREATE TABLE transporte.conductores (
    -- Columnas
    id_conductor SERIAL,
    id_transportadora INT NOT NULL,
    num_documento VARCHAR(30) NOT NULL,
    nombre_completo VARCHAR(150) NOT NULL,
    categoria_licencia transporte.categoria_licencia_enum NOT NULL,
    telefono VARCHAR(25) NOT NULL,
    estado transporte.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    CONSTRAINT fk_conductores_transportadora FOREIGN KEY (id_transportadora) 
        REFERENCES transporte.empresas_transporte(id_transportadora) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_conductores PRIMARY KEY (id_conductor),
    CONSTRAINT uq_conductores_documento UNIQUE (num_documento)
);

-- TABLA 18: transporte.despachos_transporte
CREATE TABLE transporte.despachos_transporte (
    -- Columnas
    id_despacho UUID NOT NULL,
    id_relacion UUID NOT NULL,
    id_vehiculo INT NOT NULL,
    id_conductor INT NOT NULL,
    numero_guia VARCHAR(40) NOT NULL,
    tipo_operacion transporte.tipo_operacion_enum NOT NULL,
    modalidad_envio transporte.modalidad_envio_enum NOT NULL,
    fecha_salida TIMESTAMP NOT NULL,
    fecha_entrega_real TIMESTAMP,
    costo_flete NUMERIC(12,2) NOT NULL DEFAULT 0,
    estado_envio transporte.estado_envio_enum NOT NULL,
    rechazo BOOLEAN NOT NULL DEFAULT FALSE,

    -- FKs
    CONSTRAINT fk_despachos_vehiculo FOREIGN KEY (id_vehiculo) 
        REFERENCES transporte.vehiculos(id_vehiculo) ON DELETE RESTRICT,
    CONSTRAINT fk_despachos_conductor FOREIGN KEY (id_conductor) 
        REFERENCES transporte.conductores(id_conductor) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_despachos_transporte PRIMARY KEY (id_despacho),
    CONSTRAINT uq_despachos_numero_guia UNIQUE (numero_guia),
    CONSTRAINT chk_costo_flete_no_negativo CHECK (costo_flete >= 0),
    CONSTRAINT chk_fechas_despacho CHECK (fecha_entrega_real IS NULL OR fecha_entrega_real >= fecha_salida)
);


-- ============================================================================
-- 5. MICROSERVICIO DE COMPRAS Y ABASTECIMIENTO (compras)
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS compras;

CREATE TYPE compras.estado_orden_enum AS ENUM (
    'EMITIDA', 
    'RECIBIDA_PARCIAL', 
    'COMPLETADA', 
    'CANCELADA'
);

CREATE TYPE compras.estado_recepcion_enum AS ENUM (
    'ACEPTADA_TOTAL', 
    'ACEPTADA_PARCIAL', 
    'RECHAZADA'
);

-- TABLA 19: compras.ordenes_compra
CREATE TABLE compras.ordenes_compra (
    -- Columnas
    id_orden_compra UUID NOT NULL,
    id_relacion UUID NOT NULL,
    id_proveedor INT NOT NULL,                     -- REF terceros.proveedores
    id_almacen_destino INT NOT NULL,               -- REF infraestructura.almacenes
    id_empleado INT NOT NULL,                      -- REF identidad.empleados
    fecha_orden DATE NOT NULL DEFAULT CURRENT_DATE,
    fecha_estimada DATE NOT NULL,
    estado compras.estado_orden_enum NOT NULL,
    rechazo BOOLEAN NOT NULL DEFAULT FALSE,

    -- FKs
    -- (Relaciones inter-esquema documentadas como REF)

    -- Constraints
    CONSTRAINT pk_ordenes_compra PRIMARY KEY (id_orden_compra),
    CONSTRAINT chk_fecha_estimada_orden CHECK (fecha_estimada >= fecha_orden)
);

-- TABLA 20: compras.detalle_orden_compra
CREATE TABLE compras.detalle_orden_compra (
    -- Columnas
    id_orden_compra UUID NOT NULL,
    id_producto INT NOT NULL,                      -- REF catalogo.productos
    cantidad_solicitada INT NOT NULL,
    costo_unitario NUMERIC(12,2) NOT NULL,

    -- FKs
    CONSTRAINT fk_detalle_oc_orden FOREIGN KEY (id_orden_compra) 
        REFERENCES compras.ordenes_compra(id_orden_compra) ON DELETE CASCADE,

    -- Constraints
    CONSTRAINT pk_detalle_orden_compra PRIMARY KEY (id_orden_compra, id_producto),
    CONSTRAINT chk_cant_solicitada_positiva CHECK (cantidad_solicitada > 0),
    CONSTRAINT chk_costo_unitario_positivo CHECK (costo_unitario > 0)
);

-- TABLA 21: compras.recepciones_compra
CREATE TABLE compras.recepciones_compra (
    -- Columnas
    id_recepcion UUID NOT NULL DEFAULT public.gen_uuidv7(),
    id_relacion UUID NOT NULL,
    id_orden_compra UUID NOT NULL,
    id_despacho UUID NOT NULL,                     -- REF transporte.despachos_transporte
    fecha_recepcion DATE NOT NULL DEFAULT CURRENT_DATE,
    estado compras.estado_recepcion_enum NOT NULL,
    rechazo BOOLEAN NOT NULL DEFAULT FALSE,

    -- FKs
    CONSTRAINT fk_recepciones_orden_compra FOREIGN KEY (id_orden_compra) 
        REFERENCES compras.ordenes_compra(id_orden_compra) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_recepciones_compra PRIMARY KEY (id_recepcion)
);

-- TABLA 22: compras.detalle_recepcion
CREATE TABLE compras.detalle_recepcion (
    -- Columnas
    id_recepcion UUID NOT NULL,
    id_producto INT NOT NULL,                      -- REF catalogo.productos
    cantidad_recibida INT NOT NULL,

    -- FKs
    CONSTRAINT fk_detalle_rec_recepcion FOREIGN KEY (id_recepcion) 
        REFERENCES compras.recepciones_compra(id_recepcion) ON DELETE CASCADE,

    -- Constraints
    CONSTRAINT pk_detalle_recepcion PRIMARY KEY (id_recepcion, id_producto),
    CONSTRAINT chk_cant_recibida_positiva CHECK (cantidad_recibida > 0)
);


-- ============================================================================
-- 6. MICROSERVICIO DE INVENTARIOS Y TRANSFERENCIAS (inventarios)
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS inventarios;

CREATE TYPE inventarios.estado_transferencia_enum AS ENUM (
    'SOLICITADA', 
    'EN_TRANSITO', 
    'RECIBIDA', 
    'RECIBIDA_CON_DIFERENCIA', 
    'CANCELADA'
);

CREATE TYPE inventarios.tipo_ajuste_enum AS ENUM (
    'MERMA_AVERIA', 
    'BAJA_VENCIMIENTO', 
    'PERDIDA_ROBO', 
    'SOBRANTE_CONTEO', 
    'FALTANTE_CONTEO'
);

CREATE TYPE inventarios.estado_ajuste_enum AS ENUM (
    'APLICADO', 
    'ANULADO'
);

-- TABLA 23: inventarios.inventarios (Fragmentada horizontalmente por id_sede)
CREATE TABLE inventarios.inventarios (
    -- Columnas
    id_sede INT NOT NULL,                          -- REF infraestructura.sedes
    id_almacen INT NOT NULL,                       -- REF infraestructura.almacenes
    id_producto INT NOT NULL,                      -- REF catalogo.productos
    id_ubicacion INT NOT NULL,                     -- REF infraestructura.ubicaciones_almacen
    existencia_fisica INT NOT NULL DEFAULT 0,
    existencia_reservada INT NOT NULL DEFAULT 0,
    stock_minimo INT NOT NULL,
    fecha_actualizacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- FKs
    -- (Relaciones inter-esquema documentadas como REF)

    -- Constraints
    CONSTRAINT pk_inventarios PRIMARY KEY (id_sede, id_almacen, id_producto),
    CONSTRAINT chk_existencia_fisica_no_negativa CHECK (existencia_fisica >= 0),
    CONSTRAINT chk_existencia_reservada_valida CHECK (existencia_reservada >= 0 AND existencia_reservada <= existencia_fisica),
    CONSTRAINT chk_stock_minimo_no_negativo CHECK (stock_minimo >= 0)
) PARTITION BY LIST (id_sede);

-- Fragmentos Físicos Locales de Inventario por Sede (Nodos 1 a 5)
CREATE TABLE inventarios.inventarios_sede_1 PARTITION OF inventarios.inventarios FOR VALUES IN (1);
CREATE TABLE inventarios.inventarios_sede_2 PARTITION OF inventarios.inventarios FOR VALUES IN (2);
CREATE TABLE inventarios.inventarios_sede_3 PARTITION OF inventarios.inventarios FOR VALUES IN (3);
CREATE TABLE inventarios.inventarios_sede_4 PARTITION OF inventarios.inventarios FOR VALUES IN (4);
CREATE TABLE inventarios.inventarios_sede_5 PARTITION OF inventarios.inventarios FOR VALUES IN (5);

-- TABLA 24: inventarios.transferencias
CREATE TABLE inventarios.transferencias (
    -- Columnas
    id_transferencia UUID NOT NULL DEFAULT public.gen_uuidv7(),
    id_relacion UUID NOT NULL,
    id_almacen_origen INT NOT NULL,                -- REF infraestructura.almacenes
    id_almacen_destino INT NOT NULL,               -- REF infraestructura.almacenes
    id_despacho UUID NOT NULL,                     -- REF transporte.despachos_transporte
    fecha_solicitud DATE NOT NULL DEFAULT CURRENT_DATE,
    fecha_despacho DATE,
    fecha_recepcion DATE,
    estado inventarios.estado_transferencia_enum NOT NULL,
    rechazo BOOLEAN NOT NULL DEFAULT FALSE,

    -- FKs
    -- (Relaciones inter-esquema documentadas como REF)

    -- Constraints
    CONSTRAINT pk_transferencias PRIMARY KEY (id_transferencia),
    CONSTRAINT chk_almacenes_distintos CHECK (id_almacen_origen <> id_almacen_destino),
    CONSTRAINT chk_fechas_transferencia CHECK (
        (fecha_despacho IS NULL OR fecha_despacho >= fecha_solicitud) AND
        (fecha_recepcion IS NULL OR fecha_recepcion >= fecha_despacho)
    )
);

-- TABLA 25: inventarios.detalle_transferencia
CREATE TABLE inventarios.detalle_transferencia (
    -- Columnas
    id_transferencia UUID NOT NULL,
    id_producto INT NOT NULL,                      -- REF catalogo.productos
    cantidad_enviada INT NOT NULL,
    cantidad_recibida INT NOT NULL DEFAULT 0,

    -- FKs
    CONSTRAINT fk_detalle_transf_cabecera FOREIGN KEY (id_transferencia) 
        REFERENCES inventarios.transferencias(id_transferencia) ON DELETE CASCADE,

    -- Constraints
    CONSTRAINT pk_detalle_transferencia PRIMARY KEY (id_transferencia, id_producto),
    CONSTRAINT chk_cant_enviada_positiva CHECK (cantidad_enviada > 0),
    CONSTRAINT chk_cant_recibida_no_negativa CHECK (cantidad_recibida >= 0)
);

-- TABLA 26: inventarios.ajustes_inventario (Fragmentada horizontalmente por id_sede)
CREATE TABLE inventarios.ajustes_inventario (
    -- Columnas
    id_ajuste UUID NOT NULL DEFAULT public.gen_uuidv7(),
    id_sede INT NOT NULL,                          -- REF infraestructura.sedes
    id_almacen INT NOT NULL,                       -- REF infraestructura.almacenes
    id_producto INT NOT NULL,                      -- REF catalogo.productos
    id_empleado_autoriza INT NOT NULL,             -- REF identidad.empleados
    tipo_ajuste inventarios.tipo_ajuste_enum NOT NULL,
    cantidad_ajustada INT NOT NULL,
    fecha_ajuste TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    justificacion VARCHAR(250) NOT NULL,
    estado inventarios.estado_ajuste_enum NOT NULL,
    rechazo BOOLEAN NOT NULL DEFAULT FALSE,

    -- FKs
    CONSTRAINT fk_ajuste_inventario_item FOREIGN KEY (id_sede, id_almacen, id_producto) 
        REFERENCES inventarios.inventarios(id_sede, id_almacen, id_producto) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_ajustes_inventario PRIMARY KEY (id_ajuste, id_sede),
    CONSTRAINT chk_cantidad_ajustada_positiva CHECK (cantidad_ajustada > 0)
) PARTITION BY LIST (id_sede);

-- Fragmentos Físicos Locales de Ajustes por Sede (Nodos 1 a 5)
CREATE TABLE inventarios.ajustes_inventario_sede_1 PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (1);
CREATE TABLE inventarios.ajustes_inventario_sede_2 PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (2);
CREATE TABLE inventarios.ajustes_inventario_sede_3 PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (3);
CREATE TABLE inventarios.ajustes_inventario_sede_4 PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (4);
CREATE TABLE inventarios.ajustes_inventario_sede_5 PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (5);


-- ============================================================================
-- 7. MICROSERVICIO DE VENTAS Y PAGOS (ventas)
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS ventas;

CREATE TYPE ventas.estado_pedido_enum AS ENUM (
    'PENDIENTE', 
    'CONFIRMADO', 
    'DESPACHADO', 
    'ENTREGADO', 
    'CANCELADO'
);

CREATE TYPE ventas.medio_pago_enum AS ENUM (
    'TRANSFERENCIA', 
    'TARJETA_CREDITO', 
    'TARJETA_DEBITO', 
    'EFECTIVO', 
    'CHEQUE', 
    'CREDITO_DIRECTO'
);

CREATE TYPE ventas.estado_pago_enum AS ENUM (
    'PENDIENTE', 
    'CONFIRMADO', 
    'RECHAZADO', 
    'ANULADO'
);

CREATE TYPE ventas.tipo_motivo_enum AS ENUM (
    'DEFECTO_FABRICA', 
    'AVERIA_ENTREGA', 
    'ERROR_DESPACHO', 
    'PRODUCTO_VENCIDO', 
    'DESISTIMIENTO_CLIENTE', 
    'INCUMPLIMIENTO_ENTREGA'
);

CREATE TYPE ventas.estado_general_enum AS ENUM (
    'ACTIVO', 
    'INACTIVO'
);

CREATE TYPE ventas.estado_devolucion_enum AS ENUM (
    'SOLICITADA', 
    'APROBADA', 
    'RECHAZADA', 
    'PROCESADA'
);

CREATE TYPE ventas.condicion_producto_enum AS ENUM (
    'APTO_REVENTA', 
    'AVERIADO', 
    'DEFECTUOSO', 
    'VENCIDO'
);

-- TABLA 27: ventas.pedidos_venta (Fragmentada horizontalmente por id_sede)
CREATE TABLE ventas.pedidos_venta (
    -- Columnas
    id_pedido UUID NOT NULL DEFAULT public.gen_uuidv7(),
    id_sede INT NOT NULL,                          -- REF infraestructura.sedes
    id_relacion UUID NOT NULL,
    id_almacen INT NOT NULL,                       -- REF infraestructura.almacenes
    id_cliente INT NOT NULL,                       -- REF terceros.clientes
    id_direccion_entrega UUID NOT NULL,            -- REF terceros.direcciones_cliente (UUID inmutable)
    id_empleado INT NOT NULL,                      -- REF identidad.empleados
    id_despacho UUID,                              -- REF transporte.despachos_transporte
    fecha_pedido DATE NOT NULL DEFAULT CURRENT_DATE,
    estado ventas.estado_pedido_enum NOT NULL,
    total_registrado NUMERIC(14,2) NOT NULL,
    rechazo BOOLEAN NOT NULL DEFAULT FALSE,

    -- FKs
    -- (Relaciones inter-esquema documentadas como REF)

    -- Constraints
    CONSTRAINT pk_pedidos_venta PRIMARY KEY (id_pedido, id_sede),
    CONSTRAINT uq_pedidos_venta_id_sede UNIQUE (id_pedido, id_sede),
    CONSTRAINT chk_total_registrado_positivo CHECK (total_registrado > 0)
) PARTITION BY LIST (id_sede);

-- Fragmentos Físicos Locales de Pedidos de Venta por Sede (Nodos 1 a 5)
CREATE TABLE ventas.pedidos_venta_sede_1 PARTITION OF ventas.pedidos_venta FOR VALUES IN (1);
CREATE TABLE ventas.pedidos_venta_sede_2 PARTITION OF ventas.pedidos_venta FOR VALUES IN (2);
CREATE TABLE ventas.pedidos_venta_sede_3 PARTITION OF ventas.pedidos_venta FOR VALUES IN (3);
CREATE TABLE ventas.pedidos_venta_sede_4 PARTITION OF ventas.pedidos_venta FOR VALUES IN (4);
CREATE TABLE ventas.pedidos_venta_sede_5 PARTITION OF ventas.pedidos_venta FOR VALUES IN (5);

-- TABLA 28: ventas.detalle_pedido
CREATE TABLE ventas.detalle_pedido (
    -- Columnas
    id_pedido UUID NOT NULL,
    id_sede INT NOT NULL,
    id_producto INT NOT NULL,                      -- REF catalogo.productos
    cantidad INT NOT NULL,
    precio_unitario NUMERIC(12,2) NOT NULL,

    -- FKs
    CONSTRAINT fk_detalle_pedido_cabecera FOREIGN KEY (id_pedido, id_sede) 
        REFERENCES ventas.pedidos_venta(id_pedido, id_sede) ON DELETE CASCADE,

    -- Constraints
    CONSTRAINT pk_detalle_pedido PRIMARY KEY (id_pedido, id_sede, id_producto),
    CONSTRAINT chk_cantidad_pedido_positiva CHECK (cantidad > 0),
    CONSTRAINT chk_precio_unitario_positivo CHECK (precio_unitario > 0)
) PARTITION BY LIST (id_sede);

-- Fragmentos Físicos Derivados de Detalle de Pedido por Sede (Nodos 1 a 5)
CREATE TABLE ventas.detalle_pedido_sede_1 PARTITION OF ventas.detalle_pedido FOR VALUES IN (1);
CREATE TABLE ventas.detalle_pedido_sede_2 PARTITION OF ventas.detalle_pedido FOR VALUES IN (2);
CREATE TABLE ventas.detalle_pedido_sede_3 PARTITION OF ventas.detalle_pedido FOR VALUES IN (3);
CREATE TABLE ventas.detalle_pedido_sede_4 PARTITION OF ventas.detalle_pedido FOR VALUES IN (4);
CREATE TABLE ventas.detalle_pedido_sede_5 PARTITION OF ventas.detalle_pedido FOR VALUES IN (5);

-- TABLA 29: ventas.pagos
CREATE TABLE ventas.pagos (
    -- Columnas
    id_pago UUID NOT NULL DEFAULT public.gen_uuidv7(),
    id_pedido UUID NOT NULL,
    id_sede INT NOT NULL,
    fecha_pago DATE NOT NULL DEFAULT CURRENT_DATE,
    valor NUMERIC(14,2) NOT NULL,
    medio_pago ventas.medio_pago_enum NOT NULL,
    estado ventas.estado_pago_enum NOT NULL,
    rechazo BOOLEAN NOT NULL DEFAULT FALSE,

    -- FKs
    CONSTRAINT fk_pagos_pedido FOREIGN KEY (id_pedido, id_sede) 
        REFERENCES ventas.pedidos_venta(id_pedido, id_sede) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_pagos PRIMARY KEY (id_pago, id_sede),
    CONSTRAINT chk_valor_pago_positivo CHECK (valor > 0)
) PARTITION BY LIST (id_sede);

-- Fragmentos Físicos Derivados de Pagos por Sede (Nodos 1 a 5)
CREATE TABLE ventas.pagos_sede_1 PARTITION OF ventas.pagos FOR VALUES IN (1);
CREATE TABLE ventas.pagos_sede_2 PARTITION OF ventas.pagos FOR VALUES IN (2);
CREATE TABLE ventas.pagos_sede_3 PARTITION OF ventas.pagos FOR VALUES IN (3);
CREATE TABLE ventas.pagos_sede_4 PARTITION OF ventas.pagos FOR VALUES IN (4);
CREATE TABLE ventas.pagos_sede_5 PARTITION OF ventas.pagos FOR VALUES IN (5);

-- TABLA 30: ventas.motivos_devolucion
CREATE TABLE ventas.motivos_devolucion (
    -- Columnas
    id_motivo SERIAL,
    codigo_motivo VARCHAR(20) NOT NULL,
    tipo_motivo ventas.tipo_motivo_enum NOT NULL,
    descripcion VARCHAR(200) NOT NULL,
    afecta_inventario_disponible BOOLEAN NOT NULL,
    estado ventas.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    -- (Sin llaves foráneas)

    -- Constraints
    CONSTRAINT pk_motivos_devolucion PRIMARY KEY (id_motivo),
    CONSTRAINT uq_motivos_codigo UNIQUE (codigo_motivo),
    CONSTRAINT uq_motivos_tipo UNIQUE (tipo_motivo)
);

-- TABLA 31: ventas.devoluciones
CREATE TABLE ventas.devoluciones (
    -- Columnas
    id_devolucion UUID NOT NULL DEFAULT public.gen_uuidv7(),
    id_relacion UUID NOT NULL,
    id_pedido UUID NOT NULL,
    id_sede INT NOT NULL,
    id_motivo INT NOT NULL,
    fecha_solicitud DATE NOT NULL DEFAULT CURRENT_DATE,
    estado ventas.estado_devolucion_enum NOT NULL,
    rechazo BOOLEAN NOT NULL DEFAULT FALSE,

    -- FKs
    CONSTRAINT fk_devoluciones_pedido FOREIGN KEY (id_pedido, id_sede) 
        REFERENCES ventas.pedidos_venta(id_pedido, id_sede) ON DELETE RESTRICT,
    CONSTRAINT fk_devoluciones_motivo FOREIGN KEY (id_motivo) 
        REFERENCES ventas.motivos_devolucion(id_motivo) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_devoluciones PRIMARY KEY (id_devolucion)
);

-- TABLA 32: ventas.detalle_devolucion
CREATE TABLE ventas.detalle_devolucion (
    -- Columnas
    id_devolucion UUID NOT NULL,
    id_producto INT NOT NULL,                      -- REF catalogo.productos
    cantidad INT NOT NULL,
    condicion_producto ventas.condicion_producto_enum NOT NULL,

    -- FKs
    CONSTRAINT fk_detalle_dev_devolucion FOREIGN KEY (id_devolucion) 
        REFERENCES ventas.devoluciones(id_devolucion) ON DELETE CASCADE,

    -- Constraints
    CONSTRAINT pk_detalle_devolucion PRIMARY KEY (id_devolucion, id_producto),
    CONSTRAINT chk_cantidad_devuelta_positiva CHECK (cantidad > 0)
);


-- ============================================================================
-- 8. MICROSERVICIO DE IDENTIDAD Y ACCESOS (identidad)
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS identidad;

CREATE TYPE identidad.estado_empleado_enum AS ENUM (
    'ACTIVO', 
    'SUSPENDIDO', 
    'RETIRADO'
);

CREATE TYPE identidad.rol_usuario_enum AS ENUM (
    'ADMINISTRADOR', 
    'GERENCIA', 
    'RESPONSABLE_INVENTARIO', 
    'RESPONSABLE_COMPRAS', 
    'VENDEDOR', 
    'AUDITOR'
);

CREATE TYPE identidad.estado_usuario_enum AS ENUM (
    'ACTIVO', 
    'BLOQUEADO', 
    'INACTIVO'
);

CREATE TYPE identidad.accion_auditoria_enum AS ENUM (
    'SELECT', 
    'INSERT', 
    'UPDATE', 
    'DELETE', 
    'LOGIN', 
    'ACCESO_DENEGADO'
);

-- TABLA 33: identidad.empleados
CREATE TABLE identidad.empleados (
    -- Columnas
    id_empleado SERIAL,
    id_sede INT NOT NULL,                          -- REF infraestructura.sedes
    num_documento VARCHAR(30) NOT NULL,
    nombre_completo VARCHAR(150) NOT NULL,
    cargo VARCHAR(80) NOT NULL,
    correo VARCHAR(120) NOT NULL,
    estado identidad.estado_empleado_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    -- (id_sede es REF inter-esquema hacia infraestructura.sedes)

    -- Constraints
    CONSTRAINT pk_empleados PRIMARY KEY (id_empleado),
    CONSTRAINT uq_empleados_documento UNIQUE (num_documento),
    CONSTRAINT uq_empleados_correo UNIQUE (correo)
);

-- TABLA 34: identidad.usuarios
CREATE TABLE identidad.usuarios (
    -- Columnas
    id_usuario SERIAL,
    id_empleado INT NOT NULL,
    nombre_usuario VARCHAR(50) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    rol identidad.rol_usuario_enum NOT NULL,
    estado identidad.estado_usuario_enum NOT NULL DEFAULT 'ACTIVO',
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- FKs
    CONSTRAINT fk_usuarios_empleado FOREIGN KEY (id_empleado) 
        REFERENCES identidad.empleados(id_empleado) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_usuarios PRIMARY KEY (id_usuario),
    CONSTRAINT uq_usuarios_empleado UNIQUE (id_empleado),
    CONSTRAINT uq_usuarios_nombre_usuario UNIQUE (nombre_usuario)
);

-- TABLA 35: identidad.auditoria_accesos
CREATE TABLE identidad.auditoria_accesos (
    -- Columnas
    id_auditoria UUID NOT NULL DEFAULT public.gen_uuidv7(),
    id_usuario INT NOT NULL,
    fecha_hora TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    accion identidad.accion_auditoria_enum NOT NULL,
    objeto_consultado VARCHAR(120) NOT NULL,

    -- FKs
    CONSTRAINT fk_auditoria_usuario FOREIGN KEY (id_usuario) 
        REFERENCES identidad.usuarios(id_usuario) ON DELETE CASCADE,

    -- Constraints
    CONSTRAINT pk_auditoria_accesos PRIMARY KEY (id_auditoria)
);


-- ============================================================================
-- 9. MICROSERVICIO DE REPORTES CORPORATIVOS (reportes)
-- Vistas consolidadas de solo lectura con integración UNION ALL vía dblink
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS reportes;
CREATE EXTENSION IF NOT EXISTS dblink;
SET search_path TO reportes, public, extensions;

CREATE OR REPLACE FUNCTION public.dblink_conn_inventarios()
RETURNS text AS $$
    SELECT $$host=db.fohderjgkhwytgqkossg.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_ventas()
RETURNS text AS $$
    SELECT $$host=db.ijxqrhcvitukgepnoabd.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE VIEW reportes.vw_inventarios_consolidado AS
SELECT * FROM dblink(
    public.dblink_conn_inventarios(),
    $q$
    SELECT id_sede, id_almacen, id_producto, id_ubicacion, existencia_fisica, existencia_reservada,
           (existencia_fisica - existencia_reservada) AS existencia_disponible, stock_minimo, fecha_actualizacion
    FROM inventarios.inventarios_sede_1
    UNION ALL
    SELECT id_sede, id_almacen, id_producto, id_ubicacion, existencia_fisica, existencia_reservada,
           (existencia_fisica - existencia_reservada) AS existencia_disponible, stock_minimo, fecha_actualizacion
    FROM inventarios.inventarios_sede_2
    UNION ALL
    SELECT id_sede, id_almacen, id_producto, id_ubicacion, existencia_fisica, existencia_reservada,
           (existencia_fisica - existencia_reservada) AS existencia_disponible, stock_minimo, fecha_actualizacion
    FROM inventarios.inventarios_sede_3
    UNION ALL
    SELECT id_sede, id_almacen, id_producto, id_ubicacion, existencia_fisica, existencia_reservada,
           (existencia_fisica - existencia_reservada) AS existencia_disponible, stock_minimo, fecha_actualizacion
    FROM inventarios.inventarios_sede_4
    UNION ALL
    SELECT id_sede, id_almacen, id_producto, id_ubicacion, existencia_fisica, existencia_reservada,
           (existencia_fisica - existencia_reservada) AS existencia_disponible, stock_minimo, fecha_actualizacion
    FROM inventarios.inventarios_sede_5
    $q$
) AS t(
    id_sede INT,
    id_almacen INT,
    id_producto INT,
    id_ubicacion INT,
    existencia_fisica INT,
    existencia_reservada INT,
    existencia_disponible INT,
    stock_minimo INT,
    fecha_actualizacion TIMESTAMP
);

CREATE OR REPLACE VIEW reportes.vw_ajustes_inventario_consolidado AS
SELECT * FROM dblink(
    public.dblink_conn_inventarios(),
    $q$
    SELECT id_ajuste, id_sede, id_almacen, id_producto, id_empleado_autoriza, tipo_ajuste::varchar(30),
           cantidad_ajustada, fecha_ajuste, justificacion, estado::varchar(20), rechazo
    FROM inventarios.ajustes_inventario_sede_1
    UNION ALL
    SELECT id_ajuste, id_sede, id_almacen, id_producto, id_empleado_autoriza, tipo_ajuste::varchar(30),
           cantidad_ajustada, fecha_ajuste, justificacion, estado::varchar(20), rechazo
    FROM inventarios.ajustes_inventario_sede_2
    UNION ALL
    SELECT id_ajuste, id_sede, id_almacen, id_producto, id_empleado_autoriza, tipo_ajuste::varchar(30),
           cantidad_ajustada, fecha_ajuste, justificacion, estado::varchar(20), rechazo
    FROM inventarios.ajustes_inventario_sede_3
    UNION ALL
    SELECT id_ajuste, id_sede, id_almacen, id_producto, id_empleado_autoriza, tipo_ajuste::varchar(30),
           cantidad_ajustada, fecha_ajuste, justificacion, estado::varchar(20), rechazo
    FROM inventarios.ajustes_inventario_sede_4
    UNION ALL
    SELECT id_ajuste, id_sede, id_almacen, id_producto, id_empleado_autoriza, tipo_ajuste::varchar(30),
           cantidad_ajustada, fecha_ajuste, justificacion, estado::varchar(20), rechazo
    FROM inventarios.ajustes_inventario_sede_5
    $q$
) AS t(
    id_ajuste UUID,
    id_sede INT,
    id_almacen INT,
    id_producto INT,
    id_empleado_autoriza INT,
    tipo_ajuste VARCHAR(30),
    cantidad_ajustada INT,
    fecha_ajuste TIMESTAMP,
    justificacion VARCHAR(250),
    estado VARCHAR(20),
    rechazo BOOLEAN
);

CREATE OR REPLACE VIEW reportes.vw_pedidos_venta_consolidado AS
SELECT * FROM dblink(
    public.dblink_conn_ventas(),
    $q$
    SELECT id_pedido, id_sede, id_relacion, id_almacen, id_cliente, id_direccion_entrega,
           id_empleado, id_despacho, fecha_pedido, estado::varchar(20), total_registrado, rechazo
    FROM ventas.pedidos_venta_sede_1
    UNION ALL
    SELECT id_pedido, id_sede, id_relacion, id_almacen, id_cliente, id_direccion_entrega,
           id_empleado, id_despacho, fecha_pedido, estado::varchar(20), total_registrado, rechazo
    FROM ventas.pedidos_venta_sede_2
    UNION ALL
    SELECT id_pedido, id_sede, id_relacion, id_almacen, id_cliente, id_direccion_entrega,
           id_empleado, id_despacho, fecha_pedido, estado::varchar(20), total_registrado, rechazo
    FROM ventas.pedidos_venta_sede_3
    UNION ALL
    SELECT id_pedido, id_sede, id_relacion, id_almacen, id_cliente, id_direccion_entrega,
           id_empleado, id_despacho, fecha_pedido, estado::varchar(20), total_registrado, rechazo
    FROM ventas.pedidos_venta_sede_4
    UNION ALL
    SELECT id_pedido, id_sede, id_relacion, id_almacen, id_cliente, id_direccion_entrega,
           id_empleado, id_despacho, fecha_pedido, estado::varchar(20), total_registrado, rechazo
    FROM ventas.pedidos_venta_sede_5
    $q$
) AS t(
    id_pedido UUID,
    id_sede INT,
    id_relacion UUID,
    id_almacen INT,
    id_cliente INT,
    id_direccion_entrega UUID,
    id_empleado INT,
    id_despacho UUID,
    fecha_pedido DATE,
    estado VARCHAR(20),
    total_registrado NUMERIC(14,2),
    rechazo BOOLEAN
);

CREATE OR REPLACE VIEW reportes.vw_detalle_pedido_consolidado AS
SELECT * FROM dblink(
    public.dblink_conn_ventas(),
    $q$
    SELECT id_pedido, id_sede, id_producto, cantidad, precio_unitario
    FROM ventas.detalle_pedido_sede_1
    UNION ALL
    SELECT id_pedido, id_sede, id_producto, cantidad, precio_unitario
    FROM ventas.detalle_pedido_sede_2
    UNION ALL
    SELECT id_pedido, id_sede, id_producto, cantidad, precio_unitario
    FROM ventas.detalle_pedido_sede_3
    UNION ALL
    SELECT id_pedido, id_sede, id_producto, cantidad, precio_unitario
    FROM ventas.detalle_pedido_sede_4
    UNION ALL
    SELECT id_pedido, id_sede, id_producto, cantidad, precio_unitario
    FROM ventas.detalle_pedido_sede_5
    $q$
) AS t(
    id_pedido UUID,
    id_sede INT,
    id_producto INT,
    cantidad INT,
    precio_unitario NUMERIC(12,2)
);

CREATE OR REPLACE VIEW reportes.vw_pagos_consolidado AS
SELECT * FROM dblink(
    public.dblink_conn_ventas(),
    $q$
    SELECT id_pago, id_pedido, id_sede, fecha_pago, valor, medio_pago::varchar(30), estado::varchar(20), rechazo
    FROM ventas.pagos_sede_1
    UNION ALL
    SELECT id_pago, id_pedido, id_sede, fecha_pago, valor, medio_pago::varchar(30), estado::varchar(20), rechazo
    FROM ventas.pagos_sede_2
    UNION ALL
    SELECT id_pago, id_pedido, id_sede, fecha_pago, valor, medio_pago::varchar(30), estado::varchar(20), rechazo
    FROM ventas.pagos_sede_3
    UNION ALL
    SELECT id_pago, id_pedido, id_sede, fecha_pago, valor, medio_pago::varchar(30), estado::varchar(20), rechazo
    FROM ventas.pagos_sede_4
    UNION ALL
    SELECT id_pago, id_pedido, id_sede, fecha_pago, valor, medio_pago::varchar(30), estado::varchar(20), rechazo
    FROM ventas.pagos_sede_5
    $q$
) AS t(
    id_pago UUID,
    id_pedido UUID,
    id_sede INT,
    fecha_pago DATE,
    valor NUMERIC(14,2),
    medio_pago VARCHAR(30),
    estado VARCHAR(20),
    rechazo BOOLEAN
);