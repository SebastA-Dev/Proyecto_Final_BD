-- ============================================================================
-- SCRIPT 02: FRAGMENTACIÓN HORIZONTAL Y VISTAS UNIFICADAS
-- PROYECTO FINAL: BASE DE DATOS DISTRIBUIDA Y ARQUITECTURA DE MICROSERVICIOS
-- ============================================================================
-- Entorno: PostgreSQL 14+
-- Descripción: Creación de particiones físicas locales por sede (Sedes 1 a 5)
--              para los dos conjuntos operacionales distribuidos (inventarios
--              y ventas), asegurando restricciones Check locales y las vistas
--              consolidadas con UNION ALL en el esquema reportes.
-- ============================================================================

-- ============================================================================
-- 1. CONJUNTO OPERACIONAL 1: INVENTARIOS Y TRANSFERENCIAS (inventarios)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1.1 Fragmentación Horizontal Primaria (FHP): inventarios.inventarios
-- Criterio: id_sede (List Partitioning)
-- Nodos: 1 (Bogotá), 2 (Cali), 3 (Barranquilla), 4 (Medellín), 5 (CEDI Funza)
-- ----------------------------------------------------------------------------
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

-- Restricciones Check de blindaje por fragmento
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

-- ----------------------------------------------------------------------------
-- 1.2 Fragmentación Horizontal Primaria (FHP): inventarios.ajustes_inventario
-- Criterio: id_sede (List Partitioning)
-- ----------------------------------------------------------------------------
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

-- Restricciones Check de blindaje por fragmento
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
-- 2. CONJUNTO OPERACIONAL 2: VENTAS Y PAGOS (ventas)
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 2.1 Fragmentación Horizontal Primaria (FHP): ventas.pedidos_venta
-- Criterio: id_sede (List Partitioning)
-- ----------------------------------------------------------------------------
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

-- Restricciones Check de blindaje por fragmento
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

-- ----------------------------------------------------------------------------
-- 2.2 Fragmentación Horizontal Derivada (FHD): ventas.detalle_pedido
-- Co-ubicación con la cabecera del pedido mediante id_sede
-- ----------------------------------------------------------------------------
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

-- Restricciones Check de blindaje por fragmento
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

-- ----------------------------------------------------------------------------
-- 2.3 Fragmentación Horizontal Derivada (FHD): ventas.pagos
-- Co-ubicación con la cabecera del pedido mediante id_sede
-- ----------------------------------------------------------------------------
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

-- Restricciones Check de blindaje por fragmento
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
-- 3. VISTAS UNIFICADAS DE INTEGRACIÓN CORPORATIVA (UNION ALL)
-- Microservicio: reportes
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 3.1 Vista Unificada: Consolidado de Inventarios
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW reportes.vw_inventarios_consolidado AS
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
FROM inventarios.inventarios_sede_5;

-- ----------------------------------------------------------------------------
-- 3.2 Vista Unificada: Consolidado de Ajustes de Inventario
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW reportes.vw_ajustes_inventario_consolidado AS
SELECT id_ajuste, id_sede, id_almacen, id_producto, id_empleado_autoriza, tipo_ajuste, 
       cantidad_ajustada, fecha_ajuste, justificacion, estado, rechazo 
FROM inventarios.ajustes_inventario_sede_1
UNION ALL
SELECT id_ajuste, id_sede, id_almacen, id_producto, id_empleado_autoriza, tipo_ajuste, 
       cantidad_ajustada, fecha_ajuste, justificacion, estado, rechazo 
FROM inventarios.ajustes_inventario_sede_2
UNION ALL
SELECT id_ajuste, id_sede, id_almacen, id_producto, id_empleado_autoriza, tipo_ajuste, 
       cantidad_ajustada, fecha_ajuste, justificacion, estado, rechazo 
FROM inventarios.ajustes_inventario_sede_3
UNION ALL
SELECT id_ajuste, id_sede, id_almacen, id_producto, id_empleado_autoriza, tipo_ajuste, 
       cantidad_ajustada, fecha_ajuste, justificacion, estado, rechazo 
FROM inventarios.ajustes_inventario_sede_4
UNION ALL
SELECT id_ajuste, id_sede, id_almacen, id_producto, id_empleado_autoriza, tipo_ajuste, 
       cantidad_ajustada, fecha_ajuste, justificacion, estado, rechazo 
FROM inventarios.ajustes_inventario_sede_5;

-- ----------------------------------------------------------------------------
-- 3.3 Vista Unificada: Consolidado de Pedidos de Venta
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW reportes.vw_pedidos_venta_consolidado AS
SELECT id_pedido, id_sede, id_relacion, id_almacen, id_cliente, id_direccion_entrega, 
       id_empleado, id_despacho, fecha_pedido, estado, total_registrado, rechazo 
FROM ventas.pedidos_venta_sede_1
UNION ALL
SELECT id_pedido, id_sede, id_relacion, id_almacen, id_cliente, id_direccion_entrega, 
       id_empleado, id_despacho, fecha_pedido, estado, total_registrado, rechazo 
FROM ventas.pedidos_venta_sede_2
UNION ALL
SELECT id_pedido, id_sede, id_relacion, id_almacen, id_cliente, id_direccion_entrega, 
       id_empleado, id_despacho, fecha_pedido, estado, total_registrado, rechazo 
FROM ventas.pedidos_venta_sede_3
UNION ALL
SELECT id_pedido, id_sede, id_relacion, id_almacen, id_cliente, id_direccion_entrega, 
       id_empleado, id_despacho, fecha_pedido, estado, total_registrado, rechazo 
FROM ventas.pedidos_venta_sede_4
UNION ALL
SELECT id_pedido, id_sede, id_relacion, id_almacen, id_cliente, id_direccion_entrega, 
       id_empleado, id_despacho, fecha_pedido, estado, total_registrado, rechazo 
FROM ventas.pedidos_venta_sede_5;

-- ----------------------------------------------------------------------------
-- 3.4 Vista Unificada: Consolidado de Detalle de Pedidos
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW reportes.vw_detalle_pedido_consolidado AS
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
FROM ventas.detalle_pedido_sede_5;

-- ----------------------------------------------------------------------------
-- 3.5 Vista Unificada: Consolidado de Pagos
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW reportes.vw_pagos_consolidado AS
SELECT id_pago, id_pedido, id_sede, fecha_pago, valor, medio_pago, estado, rechazo 
FROM ventas.pagos_sede_1
UNION ALL
SELECT id_pago, id_pedido, id_sede, fecha_pago, valor, medio_pago, estado, rechazo 
FROM ventas.pagos_sede_2
UNION ALL
SELECT id_pago, id_pedido, id_sede, fecha_pago, valor, medio_pago, estado, rechazo 
FROM ventas.pagos_sede_3
UNION ALL
SELECT id_pago, id_pedido, id_sede, fecha_pago, valor, medio_pago, estado, rechazo 
FROM ventas.pagos_sede_4
UNION ALL
SELECT id_pago, id_pedido, id_sede, fecha_pago, valor, medio_pago, estado, rechazo 
FROM ventas.pagos_sede_5;