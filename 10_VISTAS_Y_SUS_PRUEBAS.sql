
-- SCRIPT DE VISTAS OPERATIVAS (LOCALES) Y CONSOLIDADAS (CORPORATIVAS)


-- 1. VISTA : vista_inventario_por_sede

CREATE OR REPLACE VIEW reportes.vista_inventario_por_sede AS
SELECT
    s.id_sede,
    s.nombre AS nombre_sede,
    s.ciudad,
    a.id_almacen,
    a.nombre AS nombre_almacen,
    u.codigo_pasillo_estante AS ubicacion,
    u.tipo_zona,
    p.id_producto,
    p.sku,
    p.nombre AS nombre_producto,
    c.nombre AS categoria,
    p.unidad_medida,
    inv.existencia_fisica,
    inv.existencia_reservada,
    (inv.existencia_fisica - inv.existencia_reservada) AS existencia_disponible,
    inv.stock_minimo,
    inv.fecha_actualizacion,
    'inventarios (sede_1..5), infraestructura, catalogo'::text AS fuentes_origen
FROM inventarios.inventarios inv
JOIN infraestructura.sedes s ON s.id_sede = inv.id_sede
JOIN infraestructura.almacenes a ON a.id_almacen = inv.id_almacen
JOIN infraestructura.ubicaciones_almacen u ON u.id_ubicacion = inv.id_ubicacion
JOIN catalogo.productos p ON p.id_producto = inv.id_producto
JOIN catalogo.categorias c ON c.id_categoria = p.id_categoria;


-- 2. VISTA LOCAL: vista_alertas_reabastecimiento

CREATE OR REPLACE VIEW reportes.vista_alertas_reabastecimiento AS
SELECT
    inv.id_sede,
    s.nombre AS nombre_sede,
    s.ciudad,
    a.id_almacen,
    a.nombre AS nombre_almacen,
    p.id_producto,
    p.sku,
    p.nombre AS nombre_producto,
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
    prov.razon_social AS proveedor_sugerido,
    pp.plazo_entrega_dias,
    pp.costo_referencia,
    inv.fecha_actualizacion,
    'inventarios (sede_1..5), infraestructura, catalogo, terceros'::text AS fuentes_origen
FROM inventarios.inventarios inv
JOIN infraestructura.sedes s ON s.id_sede = inv.id_sede
JOIN infraestructura.almacenes a ON a.id_almacen = inv.id_almacen
JOIN catalogo.productos p ON p.id_producto = inv.id_producto
LEFT JOIN LATERAL (
    SELECT tpp.id_proveedor, tpp.plazo_entrega_dias, tpp.costo_referencia
    FROM terceros.producto_proveedor tpp
    WHERE tpp.id_producto = inv.id_producto
      AND tpp.estado = 'ACTIVO'
    ORDER BY tpp.plazo_entrega_dias ASC, tpp.costo_referencia ASC
    LIMIT 1
) pp ON TRUE
LEFT JOIN terceros.proveedores prov ON prov.id_proveedor = pp.id_proveedor
WHERE (inv.existencia_fisica - inv.existencia_reservada) <= inv.stock_minimo;


-- 3.vista_productos_sin_inventario

CREATE OR REPLACE VIEW reportes.vista_productos_sin_inventario AS
SELECT
    s.id_sede,
    s.nombre AS nombre_sede,
    s.ciudad,
    p.id_producto,
    p.sku,
    p.nombre AS nombre_producto,
    c.nombre AS categoria,
    p.origen_comercial,
    p.estado AS estado_producto,
    COALESCE(inv.existencia_fisica, 0) AS existencia_fisica,
    CASE
        WHEN inv.id_producto IS NULL THEN 'SIN_REGISTRO_EN_SEDE'
        ELSE 'EXISTENCIA_FISICA_CERO'
    END AS motivo_ausencia,
    'catalogo, infraestructura, inventarios (sede_1..5)'::text AS fuentes_origen
FROM infraestructura.sedes s
CROSS JOIN catalogo.productos p
JOIN catalogo.categorias c ON c.id_categoria = p.id_categoria
LEFT JOIN inventarios.inventarios inv
       ON inv.id_sede = s.id_sede
      AND inv.id_producto = p.id_producto
WHERE inv.id_producto IS NULL
   OR inv.existencia_fisica = 0;


-- 4. VISTA CONSOLIDADA: vista_ventas_mensuales_por_sede

CREATE OR REPLACE VIEW reportes.vista_ventas_mensuales_por_sede AS
SELECT
    pv.id_sede,
    s.nombre AS nombre_sede,
    s.ciudad,
    DATE_TRUNC('month', pv.fecha_pedido)::date AS periodo_mensual,
    EXTRACT(YEAR FROM pv.fecha_pedido)::int AS anio,
    EXTRACT(MONTH FROM pv.fecha_pedido)::int AS mes,
    COUNT(pv.id_pedido) AS cantidad_pedidos,
    COUNT(DISTINCT pv.id_cliente) AS clientes_unicos,
    SUM(pv.total_registrado) AS total_ventas,
    ROUND(AVG(pv.total_registrado), 2) AS ticket_promedio,
    'ventas (pedidos_venta_sede_1..5), infraestructura'::text AS fuentes_origen
FROM ventas.pedidos_venta pv
JOIN infraestructura.sedes s ON s.id_sede = pv.id_sede
WHERE pv.rechazo = FALSE
  AND pv.estado <> 'CANCELADO'
GROUP BY
    pv.id_sede,
    s.nombre,
    s.ciudad,
    DATE_TRUNC('month', pv.fecha_pedido),
    EXTRACT(YEAR FROM pv.fecha_pedido),
    EXTRACT(MONTH FROM pv.fecha_pedido);


-- 5. VISTA LOCAL: vista_pedidos_pendientes

CREATE OR REPLACE VIEW reportes.vista_pedidos_pendientes AS
SELECT
    pv.id_pedido,
    pv.id_relacion,
    pv.id_sede,
    s.nombre AS nombre_sede,
    a.nombre AS nombre_almacen,
    pv.fecha_pedido,
    (CURRENT_DATE - pv.fecha_pedido) AS dias_antiguedad,
    pv.estado AS estado_pedido,
    cli.id_cliente,
    cli.nombre_completo AS cliente,
    seg.nombre_segmento AS segmento_cliente,
    emp.nombre_completo AS vendedor,
    pv.total_registrado,
    'ventas (pedidos_venta_sede_1..5), terceros, infraestructura, identidad'::text AS fuentes_origen
FROM ventas.pedidos_venta pv
JOIN infraestructura.sedes s ON s.id_sede = pv.id_sede
JOIN infraestructura.almacenes a ON a.id_almacen = pv.id_almacen
JOIN terceros.clientes cli ON cli.id_cliente = pv.id_cliente
JOIN terceros.segmentos_cliente seg ON seg.id_segmento = cli.id_segmento
JOIN identidad.empleados emp ON emp.id_empleado = pv.id_empleado
WHERE pv.rechazo = FALSE
  AND pv.estado = 'PENDIENTE';


-- 6. VISTA CONSOLIDADA: vista_saldos_pendientes

CREATE OR REPLACE VIEW reportes.vista_saldos_pendientes AS
WITH pagos_confirmados AS (
    SELECT
        pg.id_pedido,
        pg.id_sede,
        COALESCE(SUM(pg.valor), 0)::numeric(14,2) AS monto_pagado_confirmado
    FROM ventas.pagos pg
    WHERE pg.rechazo = FALSE
      AND pg.estado = 'CONFIRMADO'
    GROUP BY pg.id_pedido, pg.id_sede
)
SELECT
    pv.id_pedido,
    pv.id_sede,
    s.nombre AS nombre_sede,
    pv.fecha_pedido,
    cli.id_cliente,
    cli.nombre_completo AS cliente,
    seg.nombre_segmento AS segmento_cliente,
    seg.dias_plazo_maximo,
    cli.cupo_credito,
    pv.estado AS estado_pedido,
    pv.total_registrado,
    COALESCE(pc.monto_pagado_confirmado, 0)::numeric(14,2) AS total_pagado_confirmado,
    (pv.total_registrado - COALESCE(pc.monto_pagado_confirmado, 0))::numeric(14,2) AS saldo_pendiente,
    'ventas (pedidos_venta_sede_1..5, pagos_sede_1..5), terceros, infraestructura'::text AS fuentes_origen
FROM ventas.pedidos_venta pv
JOIN infraestructura.sedes s ON s.id_sede = pv.id_sede
JOIN terceros.clientes cli ON cli.id_cliente = pv.id_cliente
JOIN terceros.segmentos_cliente seg ON seg.id_segmento = cli.id_segmento
LEFT JOIN pagos_confirmados pc
       ON pc.id_pedido = pv.id_pedido
      AND pc.id_sede = pv.id_sede
WHERE pv.rechazo = FALSE
  AND pv.estado <> 'CANCELADO'
  AND (pv.total_registrado - COALESCE(pc.monto_pagado_confirmado, 0)) > 0;


-- 7. VISTA CONSOLIDADA: vista_compras_pendientes

CREATE OR REPLACE VIEW reportes.vista_compras_pendientes AS
WITH cantidades_recibidas AS (
    SELECT
        rc.id_orden_compra,
        dr.id_producto,
        SUM(dr.cantidad_recibida)::int AS total_recibido
    FROM compras.recepciones_compra rc
    JOIN compras.detalle_recepcion dr ON dr.id_recepcion = rc.id_recepcion
    WHERE rc.rechazo = FALSE
      AND rc.estado <> 'RECHAZADA'
    GROUP BY rc.id_orden_compra, dr.id_producto
)
SELECT
    oc.id_orden_compra,
    oc.id_relacion,
    oc.id_almacen_destino,
    a.id_sede AS id_sede_destino,
    s.nombre AS nombre_sede_destino,
    a.nombre AS nombre_almacen_destino,
    prov.id_proveedor,
    prov.razon_social AS proveedor,
    p.id_producto,
    p.sku,
    p.nombre AS nombre_producto,
    oc.fecha_orden,
    oc.fecha_estimada,
    oc.estado AS estado_orden,
    doc.cantidad_solicitada,
    COALESCE(cr.total_recibido, 0) AS cantidad_recibida,
    GREATEST(doc.cantidad_solicitada - COALESCE(cr.total_recibido, 0), 0) AS cantidad_pendiente,
    (GREATEST(doc.cantidad_solicitada - COALESCE(cr.total_recibido, 0), 0) * doc.costo_unitario)::numeric(14,2) AS monto_pendiente_estimado,
    'compras, terceros, infraestructura, catalogo'::text AS fuentes_origen
FROM compras.ordenes_compra oc
JOIN compras.detalle_orden_compra doc ON doc.id_orden_compra = oc.id_orden_compra
JOIN terceros.proveedores prov ON prov.id_proveedor = oc.id_proveedor
JOIN infraestructura.almacenes a ON a.id_almacen = oc.id_almacen_destino
JOIN infraestructura.sedes s ON s.id_sede = a.id_sede
JOIN catalogo.productos p ON p.id_producto = doc.id_producto
LEFT JOIN cantidades_recibidas cr
       ON cr.id_orden_compra = oc.id_orden_compra
      AND cr.id_producto = doc.id_producto
WHERE oc.rechazo = FALSE
  AND oc.estado IN ('EMITIDA', 'RECIBIDA_PARCIAL')
  AND GREATEST(doc.cantidad_solicitada - COALESCE(cr.total_recibido, 0), 0) > 0;


-- 8. VISTA CONSOLIDADA: vista_transferencias_en_transito

CREATE OR REPLACE VIEW reportes.vista_transferencias_en_transito AS
SELECT
    t.id_transferencia,
    t.id_relacion,
    ao.id_sede AS id_sede_origen,
    so.nombre AS sede_origen,
    ao.nombre AS almacen_origen,
    ad.id_sede AS id_sede_destino,
    sd.nombre AS sede_destino,
    ad.nombre AS almacen_destino,
    t.fecha_solicitud,
    t.fecha_despacho,
    t.estado AS estado_transferencia,
    dt.numero_guia,
    dt.estado_envio,
    v.placa AS placa_vehiculo,
    cond.nombre_completo AS conductor,
    p.id_producto,
    p.sku,
    p.nombre AS nombre_producto,
    det.cantidad_enviada,
    'inventarios, infraestructura, transporte, catalogo'::text AS fuentes_origen
FROM inventarios.transferencias t
JOIN inventarios.detalle_transferencia det ON det.id_transferencia = t.id_transferencia
JOIN infraestructura.almacenes ao ON ao.id_almacen = t.id_almacen_origen
JOIN infraestructura.sedes so ON so.id_sede = ao.id_sede
JOIN infraestructura.almacenes ad ON ad.id_almacen = t.id_almacen_destino
JOIN infraestructura.sedes sd ON sd.id_sede = ad.id_sede
JOIN catalogo.productos p ON p.id_producto = det.id_producto
LEFT JOIN transporte.despachos_transporte dt ON dt.id_despacho = t.id_despacho
LEFT JOIN transporte.vehiculos v ON v.id_vehiculo = dt.id_vehiculo
LEFT JOIN transporte.conductores cond ON cond.id_conductor = dt.id_conductor
WHERE t.rechazo = FALSE
  AND t.estado = 'EN_TRANSITO';


-- 9. VISTA CONSOLIDADA: vista_devoluciones_por_producto
-- Uso: Consolidado de devoluciones por producto, motivo tipificado y condición física de reingreso.
-- Microservicios origen: ventas, catalogo, infraestructura.
-- Fragmentos/tablas origen: ventas.devoluciones, ventas.detalle_devolucion, ventas.motivos_devolucion, ventas.pedidos_venta_sede_1..5.
CREATE OR REPLACE VIEW reportes.vista_devoluciones_por_producto AS
SELECT
    p.id_producto,
    p.sku,
    p.nombre AS nombre_producto,
    c.nombre AS categoria,
    d.id_sede,
    s.nombre AS nombre_sede,
    md.codigo_motivo,
    md.tipo_motivo,
    md.afecta_inventario_disponible,
    dd.condicion_producto,
    d.estado AS estado_devolucion,
    COUNT(DISTINCT d.id_devolucion) AS cantidad_solicitudes,
    SUM(dd.cantidad)::int AS total_unidades_devueltas,
    (SUM(dd.cantidad) * COALESCE(dp.precio_unitario, p.precio_lista))::numeric(14,2) AS valor_estimado_devuelto,
    'ventas (devoluciones, pedidos_venta_sede_1..5), catalogo, infraestructura'::text AS fuentes_origen
FROM ventas.devoluciones d
JOIN ventas.detalle_devolucion dd ON dd.id_devolucion = d.id_devolucion
JOIN ventas.motivos_devolucion md ON md.id_motivo = d.id_motivo
JOIN catalogo.productos p ON p.id_producto = dd.id_producto
JOIN catalogo.categorias c ON c.id_categoria = p.id_categoria
JOIN infraestructura.sedes s ON s.id_sede = d.id_sede
LEFT JOIN ventas.detalle_pedido dp
       ON dp.id_pedido = d.id_pedido
      AND dp.id_sede = d.id_sede
      AND dp.id_producto = dd.id_producto
WHERE d.rechazo = FALSE
GROUP BY
    p.id_producto,
    p.sku,
    p.nombre,
    c.nombre,
    d.id_sede,
    s.nombre,
    md.codigo_motivo,
    md.tipo_motivo,
    md.afecta_inventario_disponible,
    dd.condicion_producto,
    d.estado,
    dp.precio_unitario,
    p.precio_lista;


-- 10. VISTA CORPORATIVA: vista_reporte_corporativo
-- Uso: Tablero ejecutivo consolidado por sede integrando ventas, cartera, inventario y logística.
-- Microservicios origen: infraestructura, ventas, inventarios, compras, transporte.
-- Fragmentos origen: pedidos_venta_sede_1..5, pagos_sede_1..5, inventarios_sede_1..5, ajustes_inventario_sede_1..5.
CREATE OR REPLACE VIEW reportes.vista_reporte_corporativo AS
WITH vta AS (
    SELECT
        pv.id_sede,
        COUNT(*) FILTER (WHERE pv.estado <> 'CANCELADO') AS pedidos_validos,
        COUNT(*) FILTER (WHERE pv.estado IN ('PENDIENTE', 'CONFIRMADO')) AS pedidos_pendientes,
        COALESCE(SUM(pv.total_registrado) FILTER (WHERE pv.estado <> 'CANCELADO'), 0)::numeric(14,2) AS venta_bruta_valida
    FROM ventas.pedidos_venta pv
    WHERE pv.rechazo = FALSE
    GROUP BY pv.id_sede
),
pag AS (
    SELECT
        pg.id_sede,
        COALESCE(SUM(pg.valor) FILTER (WHERE pg.estado = 'CONFIRMADO'), 0)::numeric(14,2) AS recaudo_confirmado
    FROM ventas.pagos pg
    WHERE pg.rechazo = FALSE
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
    FROM inventarios.inventarios i
    GROUP BY i.id_sede
),
dev AS (
    SELECT
        d.id_sede,
        COALESCE(SUM(dd.cantidad), 0)::bigint AS unidades_devueltas
    FROM ventas.devoluciones d
    JOIN ventas.detalle_devolucion dd ON dd.id_devolucion = d.id_devolucion
    WHERE d.rechazo = FALSE
    GROUP BY d.id_sede
),
cmp_pend AS (
    SELECT
        a.id_sede,
        COALESCE(SUM(GREATEST(doc.cantidad_solicitada - COALESCE(rec.recibido, 0), 0) * doc.costo_unitario), 0)::numeric(14,2) AS valor_compras_pendientes
    FROM compras.ordenes_compra oc
    JOIN compras.detalle_orden_compra doc ON doc.id_orden_compra = oc.id_orden_compra
    JOIN infraestructura.almacenes a ON a.id_almacen = oc.id_almacen_destino
    LEFT JOIN (
        SELECT r.id_orden_compra, dr.id_producto, SUM(dr.cantidad_recibida) AS recibido
        FROM compras.recepciones_compra r
        JOIN compras.detalle_recepcion dr ON dr.id_recepcion = r.id_recepcion
        WHERE r.rechazo = FALSE AND r.estado <> 'RECHAZADA'
        GROUP BY r.id_orden_compra, dr.id_producto
    ) rec ON rec.id_orden_compra = oc.id_orden_compra AND rec.id_producto = doc.id_producto
    WHERE oc.rechazo = FALSE AND oc.estado IN ('EMITIDA', 'RECIBIDA_PARCIAL')
    GROUP BY a.id_sede
)
SELECT
    s.id_sede,
    s.nombre AS nombre_sede,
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
    'infraestructura, ventas (pedidos_venta_sede_1..5, pagos_sede_1..5, devoluciones), inventarios (inventarios_sede_1..5), compras'::text AS fragmentos_y_microservicios_origen
FROM infraestructura.sedes s
LEFT JOIN vta ON vta.id_sede = s.id_sede
LEFT JOIN pag ON pag.id_sede = s.id_sede
LEFT JOIN inv ON inv.id_sede = s.id_sede
LEFT JOIN dev ON dev.id_sede = s.id_sede
LEFT JOIN cmp_pend ON cmp_pend.id_sede = s.id_sede
ORDER BY s.id_sede;

-- scrips para pruebas de vistas
-------------------------
--1. vista_inventario_por_sede
SELECT id_sede, nombre_sede, id_almacen, sku, nombre_producto,
       existencia_fisica, existencia_reservada, existencia_disponible, stock_minimo
FROM reportes.vista_inventario_por_sede
WHERE id_sede = 1 
ORDER BY id_producto
LIMIT 100;



---------------------------
-- 2. vista_alertas_reabastecimiento (Prueba local filtrando Sede 1 y Sede 2)
SELECT id_sede, nombre_sede, id_producto, sku, nombre_producto,
       existencia_fisica, existencia_reservada, existencia_disponible,
       stock_minimo, unidades_faltantes_minimo, nivel_alerta, proveedor_sugerido
FROM reportes.vista_alertas_reabastecimiento
WHERE id_sede IN (1, 2)
ORDER BY id_sede, id_producto;


-- 3. vista_productos_sin_inventario (Prueba local en Sede 1 y resumen de motivos)
SELECT id_sede, nombre_sede, id_producto, sku, nombre_producto,
       existencia_fisica, motivo_ausencia
FROM reportes.vista_productos_sin_inventario
WHERE id_sede = 1
ORDER BY id_producto;
-- ejecutar con esta parte si se desea ver total productos sin inventario en todas las sedes 
SELECT id_sede, motivo_ausencia, COUNT(*) AS total_productos
FROM reportes.vista_productos_sin_inventario
GROUP BY id_sede, motivo_ausencia
ORDER BY id_sede, motivo_ausencia;


-- 4. vista_ventas_mensuales_por_sede (Consolidado mensual por sede)
SELECT id_sede, nombre_sede, periodo_mensual, cantidad_pedidos,
       clientes_unicos, total_ventas, ticket_promedio
FROM reportes.vista_ventas_mensuales_por_sede
ORDER BY periodo_mensual, id_sede;


-- 5. vista_pedidos_pendientes (Prueba local filtrando Sede 1)
SELECT id_pedido, id_sede, nombre_sede, fecha_pedido, estado_pedido,
       cliente, segmento_cliente, vendedor, total_registrado
FROM reportes.vista_pedidos_pendientes
WHERE id_sede = 1
ORDER BY fecha_pedido, id_pedido;

-- Conteo general de pedidos pendientes/confirmados por sede
SELECT id_sede, nombre_sede, estado_pedido, COUNT(*) AS total
FROM reportes.vista_pedidos_pendientes
GROUP BY id_sede, nombre_sede, estado_pedido
ORDER BY id_sede, estado_pedido;


-- 6. vista_saldos_pendientes (Consolidado de cartera con saldo > 0)
SELECT id_pedido, id_sede, nombre_sede, cliente, estado_pedido,
       total_registrado, total_pagado_confirmado, saldo_pendiente
FROM reportes.vista_saldos_pendientes
ORDER BY id_sede, fecha_pedido
LIMIT 100;

-- EJECUTE ESTA PARTE PARA SABER SALDO TOTAL PENDIENTE
SELECT COUNT(*) AS pedidos_con_saldo_pendiente,
       SUM(saldo_pendiente) AS cartera_total_pendiente
FROM reportes.vista_saldos_pendientes;


-- 7. vista_compras_pendientes (Consolidado de compras EMITIDA / RECIBIDA_PARCIAL)
SELECT id_orden_compra, id_sede_destino, nombre_sede_destino, proveedor,
       sku, nombre_producto, estado_orden, cantidad_solicitada,
       cantidad_recibida, cantidad_pendiente, monto_pendiente_estimado
FROM reportes.vista_compras_pendientes
ORDER BY estado_orden, fecha_estimada;


-- 8. vista_transferencias_en_transito (Consolidado de traslados EN_TRANSITO)
SELECT id_transferencia, sede_origen, sede_destino, fecha_solicitud,
       fecha_despacho, estado_transferencia, numero_guia, estado_envio,
       placa_vehiculo, conductor, sku, cantidad_enviada
FROM reportes.vista_transferencias_en_transito
ORDER BY fecha_despacho;


-- 9. vista_devoluciones_por_producto (Consolidado de devoluciones por producto/motivo)
SELECT id_producto, sku, nombre_producto, id_sede, nombre_sede,
       codigo_motivo, tipo_motivo, afecta_inventario_disponible,
       condicion_producto, estado_devolucion, total_unidades_devueltas,
       valor_estimado_devuelto
FROM reportes.vista_devoluciones_por_producto
ORDER BY id_sede, id_producto;


-- 10. vista_reporte_corporativo (consolidado de las 5 sedes)
SELECT id_sede, nombre_sede, ciudad, pedidos_validos, pedidos_pendientes,
       venta_bruta_valida, recaudo_confirmado, cartera_pendiente_estimada,
       skus_con_registro, unidades_fisicas_totales, unidades_reservadas_totales,
       unidades_disponibles_totales, items_en_alerta_stock,
       unidades_devueltas, valor_compras_pendientes
FROM reportes.vista_reporte_corporativo
ORDER BY id_sede;
