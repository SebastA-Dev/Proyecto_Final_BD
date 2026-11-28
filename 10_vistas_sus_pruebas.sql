
CREATE EXTENSION IF NOT EXISTS dblink;
--borrar vistas anteriores
DROP VIEW IF EXISTS reportes.vista_reporte_corporativo;
DROP VIEW IF EXISTS reportes.vista_devoluciones_por_producto;
DROP VIEW IF EXISTS reportes.vista_transferencias_en_transito;
DROP VIEW IF EXISTS reportes.vista_compras_pendientes;
DROP VIEW IF EXISTS reportes.vista_saldos_pendientes;
DROP VIEW IF EXISTS reportes.vista_pedidos_pendientes;
DROP VIEW IF EXISTS reportes.vista_ventas_mensuales_por_sede;
DROP VIEW IF EXISTS reportes.vista_productos_sin_inventario;
DROP VIEW IF EXISTS reportes.vista_alertas_reabastecimiento;
DROP VIEW IF EXISTS reportes.vista_inventario_por_sede;

-- 1. VISTA LOCAL: vista_inventario_por_sede
CREATE VIEW reportes.vista_inventario_por_sede AS
SELECT
    inv.id_sede,
    inf.nombre_sede,
    inf.ciudad,
    inv.id_almacen,
    inf.nombre_almacen,
    inf.codigo_pasillo_estante AS ubicacion,
    inf.tipo_zona,
    inv.id_producto,
    cat.sku,
    cat.nombre_producto,
    cat.categoria,
    cat.unidad_medida,
    inv.existencia_fisica,
    inv.existencia_reservada,
    (inv.existencia_fisica - inv.existencia_reservada) AS existencia_disponible,
    inv.stock_minimo,
    inv.fecha_actualizacion,
    'dblink -> inventarios, infraestructura, catalogo'::text AS fuentes_origen
FROM dblink(
    reportes.fn_conn_str('inventarios'),
    $$
    SELECT id_sede, id_almacen, id_producto, id_ubicacion,
           existencia_fisica, existencia_reservada, stock_minimo, fecha_actualizacion
    FROM inventarios.inventarios
    $$
) AS inv(
    id_sede int, id_almacen int, id_producto int, id_ubicacion int,
    existencia_fisica int, existencia_reservada int, stock_minimo int, fecha_actualizacion timestamp
)
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$
    SELECT s.id_sede, s.nombre, s.ciudad,
           a.id_almacen, a.nombre,
           u.id_ubicacion, u.codigo_pasillo_estante, u.tipo_zona::text
    FROM infraestructura.sedes s
    JOIN infraestructura.almacenes a ON a.id_sede = s.id_sede
    JOIN infraestructura.ubicaciones_almacen u ON u.id_almacen = a.id_almacen
    $$
) AS inf(
    id_sede int, nombre_sede text, ciudad text,
    id_almacen int, nombre_almacen text,
    id_ubicacion int, codigo_pasillo_estante text, tipo_zona text
) ON inf.id_sede = inv.id_sede AND inf.id_almacen = inv.id_almacen AND inf.id_ubicacion = inv.id_ubicacion
JOIN dblink(
    reportes.fn_conn_str('catalogo'),
    $$
    SELECT p.id_producto, p.sku, p.nombre, c.nombre, p.unidad_medida::text
    FROM catalogo.productos p
    JOIN catalogo.categorias c ON c.id_categoria = p.id_categoria
    $$
) AS cat(
    id_producto int, sku text, nombre_producto text, categoria text, unidad_medida text
) ON cat.id_producto = inv.id_producto;


-- 2. VISTA LOCAL: vista_alertas_reabastecimiento
CREATE VIEW reportes.vista_alertas_reabastecimiento AS
WITH prov_sugerido AS (
    SELECT
        pp.id_producto,
        pp.id_proveedor,
        pp.plazo_entrega_dias,
        pp.costo_referencia,
        pp.razon_social,
        ROW_NUMBER() OVER (
            PARTITION BY pp.id_producto
            ORDER BY pp.plazo_entrega_dias ASC, pp.costo_referencia ASC
        ) AS rn
    FROM dblink(
        reportes.fn_conn_str('terceros'),
        $$
        SELECT pp.id_producto, pp.id_proveedor, pp.plazo_entrega_dias, pp.costo_referencia, pr.razon_social
        FROM terceros.producto_proveedor pp
        JOIN terceros.proveedores pr ON pr.id_proveedor = pp.id_proveedor
        WHERE pp.estado::text = 'ACTIVO' AND pr.estado::text = 'ACTIVO'
        $$
    ) AS pp(id_producto int, id_proveedor int, plazo_entrega_dias int, costo_referencia numeric(12,2), razon_social text)
)
SELECT
    inv.id_sede,
    inf.nombre_sede,
    inf.ciudad,
    inv.id_almacen,
    inf.nombre_almacen,
    inv.id_producto,
    cat.sku,
    cat.nombre_producto,
    inv.existencia_fisica,
    inv.existencia_reservada,
    (inv.existencia_fisica - inv.existencia_reservada) AS existencia_disponible,
    inv.stock_minimo,
    GREATEST(inv.stock_minimo - (inv.existencia_fisica - inv.existencia_reservada), 0) AS unidades_faltantes_minimo,
    CASE
        WHEN (inv.existencia_fisica - inv.existencia_reservada) = 0 THEN 'SIN_DISPONIBLE'
        WHEN (inv.existencia_fisica - inv.existencia_reservada) < inv.stock_minimo THEN 'CRITICO_BAJO_MINIMO'
        ELSE 'EN_UMBRAL_MINIMO'
    END AS nivel_alerta,
    ps.razon_social AS proveedor_sugerido,
    ps.plazo_entrega_dias,
    ps.costo_referencia,
    inv.fecha_actualizacion,
    'dblink -> inventarios, infraestructura, catalogo, terceros'::text AS fuentes_origen
FROM dblink(
    reportes.fn_conn_str('inventarios'),
    $$
    SELECT id_sede, id_almacen, id_producto, existencia_fisica, existencia_reservada, stock_minimo, fecha_actualizacion
    FROM inventarios.inventarios
    WHERE (existencia_fisica - existencia_reservada) <= stock_minimo
    $$
) AS inv(
    id_sede int, id_almacen int, id_producto int,
    existencia_fisica int, existencia_reservada int, stock_minimo int, fecha_actualizacion timestamp
)
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$
    SELECT s.id_sede, s.nombre, s.ciudad, a.id_almacen, a.nombre
    FROM infraestructura.sedes s
    JOIN infraestructura.almacenes a ON a.id_sede = s.id_sede
    $$
) AS inf(id_sede int, nombre_sede text, ciudad text, id_almacen int, nombre_almacen text)
  ON inf.id_sede = inv.id_sede AND inf.id_almacen = inv.id_almacen
JOIN dblink(
    reportes.fn_conn_str('catalogo'),
    $$
    SELECT id_producto, sku, nombre FROM catalogo.productos
    $$
) AS cat(id_producto int, sku text, nombre_producto text)
  ON cat.id_producto = inv.id_producto
LEFT JOIN prov_sugerido ps
  ON ps.id_producto = inv.id_producto AND ps.rn = 1;


-- 3. VISTA LOCAL : vista_productos_sin_inventario
CREATE VIEW reportes.vista_productos_sin_inventario AS
SELECT
    s.id_sede,
    s.nombre_sede,
    s.ciudad,
    p.id_producto,
    p.sku,
    p.nombre_producto,
    p.categoria,
    p.origen_comercial,
    p.estado_producto,
    COALESCE(inv.existencia_fisica, 0) AS existencia_fisica,
    CASE
        WHEN inv.id_producto IS NULL THEN 'SIN_REGISTRO_EN_SEDE'
        ELSE 'EXISTENCIA_FISICA_CERO'
    END AS motivo_ausencia,
    'dblink -> infraestructura, catalogo, inventarios'::text AS fuentes_origen
FROM dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT id_sede, nombre, ciudad FROM infraestructura.sedes$$
) AS s(id_sede int, nombre_sede text, ciudad text)
CROSS JOIN dblink(
    reportes.fn_conn_str('catalogo'),
    $$
    SELECT p.id_producto, p.sku, p.nombre, c.nombre, p.origen_comercial::text, p.estado::text
    FROM catalogo.productos p
    JOIN catalogo.categorias c ON c.id_categoria = p.id_categoria
    $$
) AS p(id_producto int, sku text, nombre_producto text, categoria text, origen_comercial text, estado_producto text)
LEFT JOIN dblink(
    reportes.fn_conn_str('inventarios'),
    $$
    SELECT id_sede, id_producto, SUM(existencia_fisica)::int AS existencia_fisica
    FROM inventarios.inventarios
    GROUP BY id_sede, id_producto
    $$
) AS inv(id_sede int, id_producto int, existencia_fisica int)
  ON inv.id_sede = s.id_sede AND inv.id_producto = p.id_producto
WHERE inv.id_producto IS NULL
   OR inv.existencia_fisica = 0;


-- 4. VISTA CONSOLIDADA: vista_ventas_mensuales_por_sede
CREATE VIEW reportes.vista_ventas_mensuales_por_sede AS
SELECT
    pv.id_sede,
    s.nombre_sede,
    s.ciudad,
    DATE_TRUNC('month', pv.fecha_pedido)::date AS periodo_mensual,
    EXTRACT(YEAR FROM pv.fecha_pedido)::int AS anio,
    EXTRACT(MONTH FROM pv.fecha_pedido)::int AS mes,
    COUNT(pv.id_pedido) AS cantidad_pedidos,
    COUNT(DISTINCT pv.id_cliente) AS clientes_unicos,
    SUM(pv.total_registrado)::numeric(14,2) AS total_ventas,
    ROUND(AVG(pv.total_registrado), 2) AS ticket_promedio,
    'dblink -> ventas, infraestructura'::text AS fuentes_origen
FROM dblink(
    reportes.fn_conn_str('ventas'),
    $$
    SELECT id_pedido, id_sede, id_cliente, fecha_pedido, total_registrado
    FROM ventas.pedidos_venta
    WHERE rechazo = FALSE AND estado::text <> 'CANCELADO'
    $$
) AS pv(id_pedido uuid, id_sede int, id_cliente int, fecha_pedido date, total_registrado numeric(14,2))
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT id_sede, nombre, ciudad FROM infraestructura.sedes$$
) AS s(id_sede int, nombre_sede text, ciudad text)
  ON s.id_sede = pv.id_sede
GROUP BY
    pv.id_sede,
    s.nombre_sede,
    s.ciudad,
    DATE_TRUNC('month', pv.fecha_pedido),
    EXTRACT(YEAR FROM pv.fecha_pedido),
    EXTRACT(MONTH FROM pv.fecha_pedido);


-- 5. VISTA LOCAL: vista_pedidos_pendientes
CREATE VIEW reportes.vista_pedidos_pendientes AS
SELECT
    pv.id_pedido,
    pv.id_relacion,
    pv.id_sede,
    inf.nombre_sede,
    inf.nombre_almacen,
    pv.fecha_pedido,
    (CURRENT_DATE - pv.fecha_pedido) AS dias_antiguedad,
    pv.estado_pedido,
    pv.id_cliente,
    cli.nombre_cliente AS cliente,
    cli.segmento_cliente,
    emp.nombre_empleado AS vendedor,
    pv.total_registrado,
    'dblink -> ventas, terceros, infraestructura, identidad'::text AS fuentes_origen
FROM dblink(
    reportes.fn_conn_str('ventas'),
    $$
    SELECT id_pedido, id_relacion, id_sede, id_almacen, id_cliente, id_empleado,
           fecha_pedido, estado::text, total_registrado
    FROM ventas.pedidos_venta
    WHERE rechazo = FALSE AND estado::text IN ('PENDIENTE', 'CONFIRMADO')
    $$
) AS pv(
    id_pedido uuid, id_relacion uuid, id_sede int, id_almacen int, id_cliente int, id_empleado int,
    fecha_pedido date, estado_pedido text, total_registrado numeric(14,2)
)
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$
    SELECT s.id_sede, s.nombre, a.id_almacen, a.nombre
    FROM infraestructura.sedes s
    JOIN infraestructura.almacenes a ON a.id_sede = s.id_sede
    $$
) AS inf(id_sede int, nombre_sede text, id_almacen int, nombre_almacen text)
  ON inf.id_sede = pv.id_sede AND inf.id_almacen = pv.id_almacen
JOIN dblink(
    reportes.fn_conn_str('terceros'),
    $$
    SELECT c.id_cliente, c.nombre_completo, seg.nombre_segmento::text
    FROM terceros.clientes c
    JOIN terceros.segmentos_cliente seg ON seg.id_segmento = c.id_segmento
    $$
) AS cli(id_cliente int, nombre_cliente text, segmento_cliente text)
  ON cli.id_cliente = pv.id_cliente
JOIN dblink(
    reportes.fn_conn_str('identidad'),
    $$SELECT id_empleado, nombre_completo FROM identidad.empleados$$
) AS emp(id_empleado int, nombre_empleado text)
  ON emp.id_empleado = pv.id_empleado;


-- 6. VISTA CONSOLIDADA: vista_saldos_pendientes
CREATE VIEW reportes.vista_saldos_pendientes AS
WITH pagos_confirmados AS (
    SELECT
        pg.id_pedido,
        pg.id_sede,
        COALESCE(SUM(pg.valor), 0)::numeric(14,2) AS monto_pagado_confirmado
    FROM dblink(
        reportes.fn_conn_str('ventas'),
        $$
        SELECT id_pedido, id_sede, valor
        FROM ventas.pagos
        WHERE rechazo = FALSE AND estado::text = 'CONFIRMADO'
        $$
    ) AS pg(id_pedido uuid, id_sede int, valor numeric(14,2))
    GROUP BY pg.id_pedido, pg.id_sede
)
SELECT
    pv.id_pedido,
    pv.id_sede,
    s.nombre_sede,
    pv.fecha_pedido,
    pv.id_cliente,
    cli.nombre_cliente AS cliente,
    cli.segmento_cliente,
    cli.dias_plazo_maximo,
    cli.cupo_credito,
    pv.estado_pedido,
    pv.total_registrado,
    COALESCE(pc.monto_pagado_confirmado, 0)::numeric(14,2) AS total_pagado_confirmado,
    (pv.total_registrado - COALESCE(pc.monto_pagado_confirmado, 0))::numeric(14,2) AS saldo_pendiente,
    'dblink -> ventas, terceros, infraestructura'::text AS fuentes_origen
FROM dblink(
    reportes.fn_conn_str('ventas'),
    $$
    SELECT id_pedido, id_sede, id_cliente, fecha_pedido, estado::text, total_registrado
    FROM ventas.pedidos_venta
    WHERE rechazo = FALSE AND estado::text <> 'CANCELADO'
    $$
) AS pv(id_pedido uuid, id_sede int, id_cliente int, fecha_pedido date, estado_pedido text, total_registrado numeric(14,2))
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT id_sede, nombre FROM infraestructura.sedes$$
) AS s(id_sede int, nombre_sede text)
  ON s.id_sede = pv.id_sede
JOIN dblink(
    reportes.fn_conn_str('terceros'),
    $$
    SELECT c.id_cliente, c.nombre_completo, seg.nombre_segmento::text, seg.dias_plazo_maximo, c.cupo_credito
    FROM terceros.clientes c
    JOIN terceros.segmentos_cliente seg ON seg.id_segmento = c.id_segmento
    $$
) AS cli(id_cliente int, nombre_cliente text, segmento_cliente text, dias_plazo_maximo int, cupo_credito numeric(14,2))
  ON cli.id_cliente = pv.id_cliente
LEFT JOIN pagos_confirmados pc
  ON pc.id_pedido = pv.id_pedido AND pc.id_sede = pv.id_sede
WHERE (pv.total_registrado - COALESCE(pc.monto_pagado_confirmado, 0)) > 0;


-- 7. VISTA CONSOLIDADA: vista_compras_pendientes
CREATE VIEW reportes.vista_compras_pendientes AS
SELECT
    oc.id_orden_compra,
    oc.id_relacion,
    oc.id_almacen_destino,
    inf.id_sede AS id_sede_destino,
    inf.nombre_sede AS nombre_sede_destino,
    inf.nombre_almacen AS nombre_almacen_destino,
    oc.id_proveedor,
    prov.razon_social AS proveedor,
    oc.id_producto,
    cat.sku,
    cat.nombre_producto,
    oc.fecha_orden,
    oc.fecha_estimada,
    oc.estado_orden,
    oc.cantidad_solicitada,
    oc.cantidad_recibida,
    GREATEST(oc.cantidad_solicitada - oc.cantidad_recibida, 0) AS cantidad_pendiente,
    (GREATEST(oc.cantidad_solicitada - oc.cantidad_recibida, 0) * oc.costo_unitario)::numeric(14,2) AS monto_pendiente_estimado,
    'dblink -> compras, terceros, infraestructura, catalogo'::text AS fuentes_origen
FROM dblink(
    reportes.fn_conn_str('compras'),
    $$
    WITH rec AS (
        SELECT r.id_orden_compra, dr.id_producto, SUM(dr.cantidad_recibida)::int AS recibido
        FROM compras.recepciones_compra r
        JOIN compras.detalle_recepcion dr ON dr.id_recepcion = r.id_recepcion
        WHERE r.rechazo = FALSE AND r.estado::text <> 'RECHAZADA'
        GROUP BY r.id_orden_compra, dr.id_producto
    )
    SELECT oc.id_orden_compra, oc.id_relacion, oc.id_proveedor, oc.id_almacen_destino,
           oc.fecha_orden, oc.fecha_estimada, oc.estado::text,
           doc.id_producto, doc.cantidad_solicitada, COALESCE(rec.recibido, 0)::int, doc.costo_unitario
    FROM compras.ordenes_compra oc
    JOIN compras.detalle_orden_compra doc ON doc.id_orden_compra = oc.id_orden_compra
    LEFT JOIN rec ON rec.id_orden_compra = oc.id_orden_compra AND rec.id_producto = doc.id_producto
    WHERE oc.rechazo = FALSE
      AND oc.estado::text IN ('EMITIDA', 'RECIBIDA_PARCIAL')
      AND GREATEST(doc.cantidad_solicitada - COALESCE(rec.recibido, 0), 0) > 0
    $$
) AS oc(
    id_orden_compra uuid, id_relacion uuid, id_proveedor int, id_almacen_destino int,
    fecha_orden date, fecha_estimada date, estado_orden text,
    id_producto int, cantidad_solicitada int, cantidad_recibida int, costo_unitario numeric(12,2)
)
JOIN dblink(
    reportes.fn_conn_str('terceros'),
    $$SELECT id_proveedor, razon_social FROM terceros.proveedores$$
) AS prov(id_proveedor int, razon_social text)
  ON prov.id_proveedor = oc.id_proveedor
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$
    SELECT a.id_almacen, a.id_sede, s.nombre, a.nombre
    FROM infraestructura.almacenes a
    JOIN infraestructura.sedes s ON s.id_sede = a.id_sede
    $$
) AS inf(id_almacen int, id_sede int, nombre_sede text, nombre_almacen text)
  ON inf.id_almacen = oc.id_almacen_destino
JOIN dblink(
    reportes.fn_conn_str('catalogo'),
    $$SELECT id_producto, sku, nombre FROM catalogo.productos$$
) AS cat(id_producto int, sku text, nombre_producto text)
  ON cat.id_producto = oc.id_producto;


-- 8. VISTA CONSOLIDADA: vista_transferencias_en_transito
CREATE VIEW reportes.vista_transferencias_en_transito AS
SELECT
    t.id_transferencia,
    t.id_relacion,
    ao.id_sede AS id_sede_origen,
    ao.nombre_sede AS sede_origen,
    ao.nombre_almacen AS almacen_origen,
    ad.id_sede AS id_sede_destino,
    ad.nombre_sede AS sede_destino,
    ad.nombre_almacen AS almacen_destino,
    t.fecha_solicitud,
    t.fecha_despacho,
    t.estado_transferencia,
    dt.numero_guia,
    dt.estado_envio,
    dt.placa_vehiculo,
    dt.conductor,
    t.id_producto,
    cat.sku,
    cat.nombre_producto,
    t.cantidad_enviada,
    'dblink -> inventarios, infraestructura, transporte, catalogo'::text AS fuentes_origen
FROM dblink(
    reportes.fn_conn_str('inventarios'),
    $$
    SELECT t.id_transferencia, t.id_relacion, t.id_almacen_origen, t.id_almacen_destino,
           t.id_despacho, t.fecha_solicitud, t.fecha_despacho, t.estado::text,
           det.id_producto, det.cantidad_enviada
    FROM inventarios.transferencias t
    JOIN inventarios.detalle_transferencia det ON det.id_transferencia = t.id_transferencia
    WHERE t.rechazo = FALSE AND t.estado::text = 'EN_TRANSITO'
    $$
) AS t(
    id_transferencia uuid, id_relacion uuid, id_almacen_origen int, id_almacen_destino int,
    id_despacho uuid, fecha_solicitud date, fecha_despacho date, estado_transferencia text,
    id_producto int, cantidad_enviada int
)
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$
    SELECT a.id_almacen, a.id_sede, s.nombre, a.nombre
    FROM infraestructura.almacenes a
    JOIN infraestructura.sedes s ON s.id_sede = a.id_sede
    $$
) AS ao(id_almacen int, id_sede int, nombre_sede text, nombre_almacen text)
  ON ao.id_almacen = t.id_almacen_origen
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$
    SELECT a.id_almacen, a.id_sede, s.nombre, a.nombre
    FROM infraestructura.almacenes a
    JOIN infraestructura.sedes s ON s.id_sede = a.id_sede
    $$
) AS ad(id_almacen int, id_sede int, nombre_sede text, nombre_almacen text)
  ON ad.id_almacen = t.id_almacen_destino
JOIN dblink(
    reportes.fn_conn_str('catalogo'),
    $$SELECT id_producto, sku, nombre FROM catalogo.productos$$
) AS cat(id_producto int, sku text, nombre_producto text)
  ON cat.id_producto = t.id_producto
LEFT JOIN dblink(
    reportes.fn_conn_str('transporte'),
    $$
    SELECT d.id_despacho, d.numero_guia, d.estado_envio::text, v.placa, c.nombre_completo
    FROM transporte.despachos_transporte d
    JOIN transporte.vehiculos v ON v.id_vehiculo = d.id_vehiculo
    JOIN transporte.conductores c ON c.id_conductor = d.id_conductor
    $$
) AS dt(id_despacho uuid, numero_guia text, estado_envio text, placa_vehiculo text, conductor text)
  ON dt.id_despacho = t.id_despacho;


-- 9. VISTA CONSOLIDADA: vista_devoluciones_por_producto
CREATE VIEW reportes.vista_devoluciones_por_producto AS
SELECT
    d.id_producto,
    cat.sku,
    cat.nombre_producto,
    cat.categoria,
    d.id_sede,
    s.nombre_sede,
    d.codigo_motivo,
    d.tipo_motivo,
    d.afecta_inventario_disponible,
    d.condicion_producto,
    d.estado_devolucion,
    d.cantidad_solicitudes,
    d.total_unidades_devueltas,
    (d.total_unidades_devueltas * COALESCE(d.precio_unitario, cat.precio_lista))::numeric(14,2) AS valor_estimado_devuelto,
    'dblink -> ventas, catalogo, infraestructura'::text AS fuentes_origen
FROM dblink(
    reportes.fn_conn_str('ventas'),
    $$
    SELECT
        dd.id_producto,
        d.id_sede,
        md.codigo_motivo,
        md.tipo_motivo::text,
        md.afecta_inventario_disponible,
        dd.condicion_producto::text,
        d.estado::text,
        COUNT(DISTINCT d.id_devolucion)::bigint AS cantidad_solicitudes,
        SUM(dd.cantidad)::int AS total_unidades_devueltas,
        MAX(dp.precio_unitario) AS precio_unitario
    FROM ventas.devoluciones d
    JOIN ventas.detalle_devolucion dd ON dd.id_devolucion = d.id_devolucion
    JOIN ventas.motivos_devolucion md ON md.id_motivo = d.id_motivo
    LEFT JOIN ventas.detalle_pedido dp
           ON dp.id_pedido = d.id_pedido
          AND dp.id_sede = d.id_sede
          AND dp.id_producto = dd.id_producto
    WHERE d.rechazo = FALSE
    GROUP BY
        dd.id_producto, d.id_sede, md.codigo_motivo, md.tipo_motivo,
        md.afecta_inventario_disponible, dd.condicion_producto, d.estado
    $$
) AS d(
    id_producto int, id_sede int, codigo_motivo text, tipo_motivo text,
    afecta_inventario_disponible boolean, condicion_producto text, estado_devolucion text,
    cantidad_solicitudes bigint, total_unidades_devueltas int, precio_unitario numeric(12,2)
)
JOIN dblink(
    reportes.fn_conn_str('catalogo'),
    $$
    SELECT p.id_producto, p.sku, p.nombre, c.nombre, p.precio_lista
    FROM catalogo.productos p
    JOIN catalogo.categorias c ON c.id_categoria = p.id_categoria
    $$
) AS cat(id_producto int, sku text, nombre_producto text, categoria text, precio_lista numeric(12,2))
  ON cat.id_producto = d.id_producto
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT id_sede, nombre FROM infraestructura.sedes$$
) AS s(id_sede int, nombre_sede text)
  ON s.id_sede = d.id_sede;


-- 10. VISTA CORPORATIVA: vista_reporte_corporativo
CREATE VIEW reportes.vista_reporte_corporativo AS
WITH vta AS (
    SELECT
        pv.id_sede,
        COUNT(*) FILTER (WHERE pv.estado_pedido <> 'CANCELADO') AS pedidos_validos,
        COUNT(*) FILTER (WHERE pv.estado_pedido IN ('PENDIENTE', 'CONFIRMADO')) AS pedidos_pendientes,
        COALESCE(SUM(pv.total_registrado) FILTER (WHERE pv.estado_pedido <> 'CANCELADO'), 0)::numeric(14,2) AS venta_bruta_valida
    FROM dblink(
        reportes.fn_conn_str('ventas'),
        $$SELECT id_sede, estado::text, total_registrado FROM ventas.pedidos_venta WHERE rechazo = FALSE$$
    ) AS pv(id_sede int, estado_pedido text, total_registrado numeric(14,2))
    GROUP BY pv.id_sede
),
pag AS (
    SELECT
        pg.id_sede,
        COALESCE(SUM(pg.valor), 0)::numeric(14,2) AS recaudo_confirmado
    FROM dblink(
        reportes.fn_conn_str('ventas'),
        $$SELECT id_sede, valor FROM ventas.pagos WHERE rechazo = FALSE AND estado::text = 'CONFIRMADO'$$
    ) AS pg(id_sede int, valor numeric(14,2))
    GROUP BY pg.id_sede
),
inv AS (
    SELECT
        i.id_sede,
        COUNT(DISTINCT i.id_producto) AS skus_con_registro,
        COALESCE(SUM(i.existencia_fisica), 0)::bigint AS unidades_fisicas_totales,
        COALESCE(SUM(i.existencia_reservada), 0)::bigint AS unidades_reservadas_totales,
        COALESCE(SUM(i.existencia_fisica - i.existencia_reservada), 0)::bigint AS unidades_disponibles_totales,
        COUNT(*) FILTER (WHERE (i.existencia_fisica - i.existencia_reservada) <= i.stock_minimo) AS items_en_alerta_stock
    FROM dblink(
        reportes.fn_conn_str('inventarios'),
        $$SELECT id_sede, id_producto, existencia_fisica, existencia_reservada, stock_minimo FROM inventarios.inventarios$$
    ) AS i(id_sede int, id_producto int, existencia_fisica int, existencia_reservada int, stock_minimo int)
    GROUP BY i.id_sede
),
dev AS (
    SELECT
        d.id_sede,
        COALESCE(SUM(d.cantidad), 0)::bigint AS unidades_devueltas
    FROM dblink(
        reportes.fn_conn_str('ventas'),
        $$
        SELECT d.id_sede, dd.cantidad
        FROM ventas.devoluciones d
        JOIN ventas.detalle_devolucion dd ON dd.id_devolucion = d.id_devolucion
        WHERE d.rechazo = FALSE
        $$
    ) AS d(id_sede int, cantidad int)
    GROUP BY d.id_sede
),
cmp_pend AS (
    SELECT
        inf.id_sede,
        COALESCE(SUM(c.monto_pendiente), 0)::numeric(14,2) AS valor_compras_pendientes
    FROM dblink(
        reportes.fn_conn_str('compras'),
        $$
        WITH rec AS (
            SELECT r.id_orden_compra, dr.id_producto, SUM(dr.cantidad_recibida)::int AS recibido
            FROM compras.recepciones_compra r
            JOIN compras.detalle_recepcion dr ON dr.id_recepcion = r.id_recepcion
            WHERE r.rechazo = FALSE AND r.estado::text <> 'RECHAZADA'
            GROUP BY r.id_orden_compra, dr.id_producto
        )
        SELECT oc.id_almacen_destino,
               (GREATEST(doc.cantidad_solicitada - COALESCE(rec.recibido, 0), 0) * doc.costo_unitario)::numeric(14,2) AS monto_pendiente
        FROM compras.ordenes_compra oc
        JOIN compras.detalle_orden_compra doc ON doc.id_orden_compra = oc.id_orden_compra
        LEFT JOIN rec ON rec.id_orden_compra = oc.id_orden_compra AND rec.id_producto = doc.id_producto
        WHERE oc.rechazo = FALSE
          AND oc.estado::text IN ('EMITIDA', 'RECIBIDA_PARCIAL')
          AND GREATEST(doc.cantidad_solicitada - COALESCE(rec.recibido, 0), 0) > 0
        $$
    ) AS c(id_almacen_destino int, monto_pendiente numeric(14,2))
    JOIN dblink(
        reportes.fn_conn_str('infraestructura'),
        $$SELECT id_almacen, id_sede FROM infraestructura.almacenes$$
    ) AS inf(id_almacen int, id_sede int)
      ON inf.id_almacen = c.id_almacen_destino
    GROUP BY inf.id_sede
)
SELECT
    s.id_sede,
    s.nombre_sede,
    s.ciudad,
    s.tipo_sede,
    COALESCE(vta.pedidos_validos, 0) AS pedidos_validos,
    COALESCE(vta.pedidos_pendientes, 0) AS pedidos_pendientes,
    COALESCE(vta.venta_bruta_valida, 0.00)::numeric(14,2) AS venta_bruta_valida,
    COALESCE(pag.recaudo_confirmado, 0.00)::numeric(14,2) AS recaudo_confirmado,
    GREATEST(COALESCE(vta.venta_bruta_valida, 0.00) - COALESCE(pag.recaudo_confirmado, 0.00), 0.00)::numeric(14,2) AS cartera_pendiente_estimada,
    COALESCE(inv.skus_con_registro, 0) AS skus_con_registro,
    COALESCE(inv.unidades_fisicas_totales, 0) AS unidades_fisicas_totales,
    COALESCE(inv.unidades_reservadas_totales, 0) AS unidades_reservadas_totales,
    COALESCE(inv.unidades_disponibles_totales, 0) AS unidades_disponibles_totales,
    COALESCE(inv.items_en_alerta_stock, 0) AS items_en_alerta_stock,
    COALESCE(dev.unidades_devueltas, 0) AS unidades_devueltas,
    COALESCE(cmp_pend.valor_compras_pendientes, 0.00)::numeric(14,2) AS valor_compras_pendientes,
    'dblink -> infraestructura, ventas, inventarios, compras'::text AS fragmentos_y_microservicios_origen
FROM dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT id_sede, nombre, ciudad, tipo_sede::text FROM infraestructura.sedes$$
) AS s(id_sede int, nombre_sede text, ciudad text, tipo_sede text)
LEFT JOIN vta ON vta.id_sede = s.id_sede
LEFT JOIN pag ON pag.id_sede = s.id_sede
LEFT JOIN inv ON inv.id_sede = s.id_sede
LEFT JOIN dev ON dev.id_sede = s.id_sede
LEFT JOIN cmp_pend ON cmp_pend.id_sede = s.id_sede
ORDER BY s.id_sede;

-- C. Prueba de las 10 vistas creadas en reportes
SELECT * FROM reportes.vista_inventario_por_sede WHERE id_sede = 2 LIMIT 100;
SELECT * FROM reportes.vista_alertas_reabastecimiento WHERE id_sede IN (1, 2);
SELECT * FROM reportes.vista_productos_sin_inventario WHERE id_sede = 1 LIMIT 100;
SELECT * FROM reportes.vista_ventas_mensuales_por_sede ORDER BY periodo_mensual, id_sede;
SELECT * FROM reportes.vista_pedidos_pendientes WHERE id_sede = 1;
SELECT * FROM reportes.vista_saldos_pendientes LIMIT 100;
SELECT * FROM reportes.vista_compras_pendientes LIMIT 100;
SELECT * FROM reportes.vista_transferencias_en_transito;
SELECT * FROM reportes.vista_devoluciones_por_producto LIMIT 100;
SELECT * FROM reportes.vista_reporte_corporativo ORDER BY id_sede;