-- ============================================================================
-- SCRIPT 02: FRAGMENTACIÓN HORIZONTAL Y VISTAS UNIFICADAS CON DBLINK
-- PROYECTO FINAL: BASE DE DATOS DISTRIBUIDA Y ARQUITECTURA DE MICROSERVICIOS
-- ============================================================================
-- Entorno: PostgreSQL 14+ / Supabase (9 instancias independientes)
-- Descripción:
--   Sección 1 -> Ejecutar en BD inventarios (db.fohderjgkhwytgqkossg.supabase.co)
--   Sección 2 -> Ejecutar en BD ventas      (db.ijxqrhcvitukgepnoabd.supabase.co)
--   Sección 3 -> Ejecutar en BD reportes    (db.onawecjabxmbiagdytqw.supabase.co)
-- ============================================================================

-- ============================================================================
-- SECCIÓN 1 (BD inventarios): PARTICIONES SEDES 1 A 5 Y BLINDAJE CHECK
-- ============================================================================

CREATE TABLE IF NOT EXISTS inventarios.inventarios_sede_1
    PARTITION OF inventarios.inventarios FOR VALUES IN (1);
CREATE TABLE IF NOT EXISTS inventarios.inventarios_sede_2
    PARTITION OF inventarios.inventarios FOR VALUES IN (2);
CREATE TABLE IF NOT EXISTS inventarios.inventarios_sede_3
    PARTITION OF inventarios.inventarios FOR VALUES IN (3);
CREATE TABLE IF NOT EXISTS inventarios.inventarios_sede_4
    PARTITION OF inventarios.inventarios FOR VALUES IN (4);
CREATE TABLE IF NOT EXISTS inventarios.inventarios_sede_5
    PARTITION OF inventarios.inventarios FOR VALUES IN (5);

ALTER TABLE inventarios.inventarios_sede_1
    DROP CONSTRAINT IF EXISTS chk_frag_inv_sede_1,
    ADD CONSTRAINT chk_frag_inv_sede_1 CHECK (id_sede = 1);
ALTER TABLE inventarios.inventarios_sede_2
    DROP CONSTRAINT IF EXISTS chk_frag_inv_sede_2,
    ADD CONSTRAINT chk_frag_inv_sede_2 CHECK (id_sede = 2);
ALTER TABLE inventarios.inventarios_sede_3
    DROP CONSTRAINT IF EXISTS chk_frag_inv_sede_3,
    ADD CONSTRAINT chk_frag_inv_sede_3 CHECK (id_sede = 3);
ALTER TABLE inventarios.inventarios_sede_4
    DROP CONSTRAINT IF EXISTS chk_frag_inv_sede_4,
    ADD CONSTRAINT chk_frag_inv_sede_4 CHECK (id_sede = 4);
ALTER TABLE inventarios.inventarios_sede_5
    DROP CONSTRAINT IF EXISTS chk_frag_inv_sede_5,
    ADD CONSTRAINT chk_frag_inv_sede_5 CHECK (id_sede = 5);

CREATE TABLE IF NOT EXISTS inventarios.ajustes_inventario_sede_1
    PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (1);
CREATE TABLE IF NOT EXISTS inventarios.ajustes_inventario_sede_2
    PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (2);
CREATE TABLE IF NOT EXISTS inventarios.ajustes_inventario_sede_3
    PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (3);
CREATE TABLE IF NOT EXISTS inventarios.ajustes_inventario_sede_4
    PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (4);
CREATE TABLE IF NOT EXISTS inventarios.ajustes_inventario_sede_5
    PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (5);

ALTER TABLE inventarios.ajustes_inventario_sede_1
    DROP CONSTRAINT IF EXISTS chk_frag_ajustes_sede_1,
    ADD CONSTRAINT chk_frag_ajustes_sede_1 CHECK (id_sede = 1);
ALTER TABLE inventarios.ajustes_inventario_sede_2
    DROP CONSTRAINT IF EXISTS chk_frag_ajustes_sede_2,
    ADD CONSTRAINT chk_frag_ajustes_sede_2 CHECK (id_sede = 2);
ALTER TABLE inventarios.ajustes_inventario_sede_3
    DROP CONSTRAINT IF EXISTS chk_frag_ajustes_sede_3,
    ADD CONSTRAINT chk_frag_ajustes_sede_3 CHECK (id_sede = 3);
ALTER TABLE inventarios.ajustes_inventario_sede_4
    DROP CONSTRAINT IF EXISTS chk_frag_ajustes_sede_4,
    ADD CONSTRAINT chk_frag_ajustes_sede_4 CHECK (id_sede = 4);
ALTER TABLE inventarios.ajustes_inventario_sede_5
    DROP CONSTRAINT IF EXISTS chk_frag_ajustes_sede_5,
    ADD CONSTRAINT chk_frag_ajustes_sede_5 CHECK (id_sede = 5);


-- ============================================================================
-- SECCIÓN 2 (BD ventas): PARTICIONES SEDES 1 A 5 Y BLINDAJE CHECK
-- ============================================================================

CREATE TABLE IF NOT EXISTS ventas.pedidos_venta_sede_1
    PARTITION OF ventas.pedidos_venta FOR VALUES IN (1);
CREATE TABLE IF NOT EXISTS ventas.pedidos_venta_sede_2
    PARTITION OF ventas.pedidos_venta FOR VALUES IN (2);
CREATE TABLE IF NOT EXISTS ventas.pedidos_venta_sede_3
    PARTITION OF ventas.pedidos_venta FOR VALUES IN (3);
CREATE TABLE IF NOT EXISTS ventas.pedidos_venta_sede_4
    PARTITION OF ventas.pedidos_venta FOR VALUES IN (4);
CREATE TABLE IF NOT EXISTS ventas.pedidos_venta_sede_5
    PARTITION OF ventas.pedidos_venta FOR VALUES IN (5);

ALTER TABLE ventas.pedidos_venta_sede_1
    DROP CONSTRAINT IF EXISTS chk_frag_pedidos_sede_1,
    ADD CONSTRAINT chk_frag_pedidos_sede_1 CHECK (id_sede = 1);
ALTER TABLE ventas.pedidos_venta_sede_2
    DROP CONSTRAINT IF EXISTS chk_frag_pedidos_sede_2,
    ADD CONSTRAINT chk_frag_pedidos_sede_2 CHECK (id_sede = 2);
ALTER TABLE ventas.pedidos_venta_sede_3
    DROP CONSTRAINT IF EXISTS chk_frag_pedidos_sede_3,
    ADD CONSTRAINT chk_frag_pedidos_sede_3 CHECK (id_sede = 3);
ALTER TABLE ventas.pedidos_venta_sede_4
    DROP CONSTRAINT IF EXISTS chk_frag_pedidos_sede_4,
    ADD CONSTRAINT chk_frag_pedidos_sede_4 CHECK (id_sede = 4);
ALTER TABLE ventas.pedidos_venta_sede_5
    DROP CONSTRAINT IF EXISTS chk_frag_pedidos_sede_5,
    ADD CONSTRAINT chk_frag_pedidos_sede_5 CHECK (id_sede = 5);

CREATE TABLE IF NOT EXISTS ventas.detalle_pedido_sede_1
    PARTITION OF ventas.detalle_pedido FOR VALUES IN (1);
CREATE TABLE IF NOT EXISTS ventas.detalle_pedido_sede_2
    PARTITION OF ventas.detalle_pedido FOR VALUES IN (2);
CREATE TABLE IF NOT EXISTS ventas.detalle_pedido_sede_3
    PARTITION OF ventas.detalle_pedido FOR VALUES IN (3);
CREATE TABLE IF NOT EXISTS ventas.detalle_pedido_sede_4
    PARTITION OF ventas.detalle_pedido FOR VALUES IN (4);
CREATE TABLE IF NOT EXISTS ventas.detalle_pedido_sede_5
    PARTITION OF ventas.detalle_pedido FOR VALUES IN (5);

ALTER TABLE ventas.detalle_pedido_sede_1
    DROP CONSTRAINT IF EXISTS chk_frag_det_ped_sede_1,
    ADD CONSTRAINT chk_frag_det_ped_sede_1 CHECK (id_sede = 1);
ALTER TABLE ventas.detalle_pedido_sede_2
    DROP CONSTRAINT IF EXISTS chk_frag_det_ped_sede_2,
    ADD CONSTRAINT chk_frag_det_ped_sede_2 CHECK (id_sede = 2);
ALTER TABLE ventas.detalle_pedido_sede_3
    DROP CONSTRAINT IF EXISTS chk_frag_det_ped_sede_3,
    ADD CONSTRAINT chk_frag_det_ped_sede_3 CHECK (id_sede = 3);
ALTER TABLE ventas.detalle_pedido_sede_4
    DROP CONSTRAINT IF EXISTS chk_frag_det_ped_sede_4,
    ADD CONSTRAINT chk_frag_det_ped_sede_4 CHECK (id_sede = 4);
ALTER TABLE ventas.detalle_pedido_sede_5
    DROP CONSTRAINT IF EXISTS chk_frag_det_ped_sede_5,
    ADD CONSTRAINT chk_frag_det_ped_sede_5 CHECK (id_sede = 5);

CREATE TABLE IF NOT EXISTS ventas.pagos_sede_1
    PARTITION OF ventas.pagos FOR VALUES IN (1);
CREATE TABLE IF NOT EXISTS ventas.pagos_sede_2
    PARTITION OF ventas.pagos FOR VALUES IN (2);
CREATE TABLE IF NOT EXISTS ventas.pagos_sede_3
    PARTITION OF ventas.pagos FOR VALUES IN (3);
CREATE TABLE IF NOT EXISTS ventas.pagos_sede_4
    PARTITION OF ventas.pagos FOR VALUES IN (4);
CREATE TABLE IF NOT EXISTS ventas.pagos_sede_5
    PARTITION OF ventas.pagos FOR VALUES IN (5);

ALTER TABLE ventas.pagos_sede_1
    DROP CONSTRAINT IF EXISTS chk_frag_pagos_sede_1,
    ADD CONSTRAINT chk_frag_pagos_sede_1 CHECK (id_sede = 1);
ALTER TABLE ventas.pagos_sede_2
    DROP CONSTRAINT IF EXISTS chk_frag_pagos_sede_2,
    ADD CONSTRAINT chk_frag_pagos_sede_2 CHECK (id_sede = 2);
ALTER TABLE ventas.pagos_sede_3
    DROP CONSTRAINT IF EXISTS chk_frag_pagos_sede_3,
    ADD CONSTRAINT chk_frag_pagos_sede_3 CHECK (id_sede = 3);
ALTER TABLE ventas.pagos_sede_4
    DROP CONSTRAINT IF EXISTS chk_frag_pagos_sede_4,
    ADD CONSTRAINT chk_frag_pagos_sede_4 CHECK (id_sede = 4);
ALTER TABLE ventas.pagos_sede_5
    DROP CONSTRAINT IF EXISTS chk_frag_pagos_sede_5,
    ADD CONSTRAINT chk_frag_pagos_sede_5 CHECK (id_sede = 5);


-- ============================================================================
-- SECCIÓN 3 (BD reportes): VISTAS FEDERADAS MULTI-INSTANCIA CON DBLINK
-- Host destino: db.onawecjabxmbiagdytqw.supabase.co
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

-- 3.1 Vista Unificada: Consolidado de Inventarios (UNION ALL vía dblink)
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

-- 3.2 Vista Unificada: Consolidado de Ajustes de Inventario (UNION ALL vía dblink)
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

-- 3.3 Vista Unificada: Consolidado de Pedidos de Venta (UNION ALL vía dblink)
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

-- 3.4 Vista Unificada: Consolidado de Detalle de Pedidos (UNION ALL vía dblink)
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

-- 3.5 Vista Unificada: Consolidado de Pagos (UNION ALL vía dblink)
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
