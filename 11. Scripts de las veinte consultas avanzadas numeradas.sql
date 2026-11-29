--scrips de la 20 consultar reuqridas: recordar ejecutar una por una
--------------------------------------------------------------------------------------

-- consulta 1:nventario por producto y sede
------------------------------------------------------------------------------------------------------------------------------------------------
SELECT
    cat.nombre_producto AS producto,
    cat.categoria,
    inf.nombre_sede AS sede,
    inf.nombre_almacen AS almacen,
    inv.existencia_fisica AS existencia,
    inv.stock_minimo,
    (inv.existencia_fisica * cat.precio_lista)::numeric(14,2) AS valorizacion_estimada
FROM dblink(
    reportes.fn_conn_str('inventarios'),
    $$SELECT id_sede, id_almacen, id_producto, existencia_fisica, stock_minimo FROM inventarios.inventarios$$
) AS inv(id_sede int, id_almacen int, id_producto int, existencia_fisica int, stock_minimo int)
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT s.id_sede, s.nombre, a.id_almacen, a.nombre FROM infraestructura.sedes s JOIN infraestructura.almacenes a ON a.id_sede = s.id_sede$$
) AS inf(id_sede int, nombre_sede text, id_almacen int, nombre_almacen text)
  ON inf.id_sede = inv.id_sede AND inf.id_almacen = inv.id_almacen
JOIN dblink(
    reportes.fn_conn_str('catalogo'),
    $$SELECT p.id_producto, p.nombre, c.nombre, p.precio_lista FROM catalogo.productos p JOIN catalogo.categorias c ON c.id_categoria = p.id_categoria$$
) AS cat(id_producto int, nombre_producto text, categoria text, precio_lista numeric(12,2))
  ON cat.id_producto = inv.id_producto
ORDER BY inf.nombre_sede, cat.nombre_producto;

-- consulta 2: Alertas de reabastecimiento
------------------------------------------------------------------------------------------------------------------------------------------------
SELECT
    inf.nombre_sede AS sede,
    inf.nombre_almacen AS almacen,
    cat.nombre_producto AS producto,
    inv.existencia_fisica,
    inv.stock_minimo,
    (inv.stock_minimo - inv.existencia_fisica) AS nivel_faltante
FROM dblink(
    reportes.fn_conn_str('inventarios'),
    $$SELECT id_sede, id_almacen, id_producto, existencia_fisica, stock_minimo FROM inventarios.inventarios WHERE existencia_fisica <= stock_minimo$$
) AS inv(id_sede int, id_almacen int, id_producto int, existencia_fisica int, stock_minimo int)
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT s.id_sede, s.nombre, a.id_almacen, a.nombre FROM infraestructura.sedes s JOIN infraestructura.almacenes a ON a.id_sede = s.id_sede$$
) AS inf(id_sede int, nombre_sede text, id_almacen int, nombre_almacen text)
  ON inf.id_sede = inv.id_sede AND inf.id_almacen = inv.id_almacen
JOIN dblink(
    reportes.fn_conn_str('catalogo'),
    $$SELECT id_producto, nombre FROM catalogo.productos$$
) AS cat(id_producto int, nombre_producto text)
  ON cat.id_producto = inv.id_producto
ORDER BY nivel_faltante DESC, inf.nombre_sede;


-- 3. Productos ausentes por sede.
-------------------------------------------------------------------------------------------------------------------------------------------------
SELECT
    s.id_sede,
    s.nombre_sede AS sede,
    p.id_producto,
    p.sku,
    p.nombre_producto AS producto,
    p.estado_producto,
    'SIN_REGISTRO_EN_SEDE'::text AS estado_registro
FROM dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT id_sede, nombre FROM infraestructura.sedes$$
) AS s(id_sede int, nombre_sede text)
CROSS JOIN dblink(
    reportes.fn_conn_str('catalogo'),
    $$SELECT id_producto, sku, nombre, estado::text FROM catalogo.productos WHERE estado::text = 'ACTIVO'$$
) AS p(id_producto int, sku text, nombre_producto text, estado_producto text)
LEFT JOIN dblink(
    reportes.fn_conn_str('inventarios'),
    $$SELECT DISTINCT id_sede, id_producto FROM inventarios.inventarios$$
) AS inv(id_sede int, id_producto int)
  ON inv.id_sede = s.id_sede AND inv.id_producto = p.id_producto
WHERE inv.id_producto IS NULL
ORDER BY s.id_sede, p.id_producto;


--4. Ranking de productos por sede
-------------------------------------------------------------------------------------------------------------
WITH ventas_prod_sede_mes AS (
    SELECT
        dp.id_sede,
        DATE_TRUNC('month', dp.fecha_pedido)::date AS periodo_mensual,
        dp.id_producto,
        SUM(dp.cantidad)::bigint AS unidades_vendidas,
        SUM(dp.cantidad * dp.precio_unitario)::numeric(14,2) AS monto_vendido
    FROM dblink(
        reportes.fn_conn_str('ventas'),
        $$
        SELECT dp.id_sede, pv.fecha_pedido, dp.id_producto, dp.cantidad, dp.precio_unitario
        FROM ventas.detalle_pedido dp
        JOIN ventas.pedidos_venta pv ON pv.id_pedido = dp.id_pedido AND pv.id_sede = dp.id_sede
        WHERE pv.rechazo = FALSE AND pv.estado::text <> 'CANCELADO'
        $$
    ) AS dp(id_sede int, fecha_pedido date, id_producto int, cantidad int, precio_unitario numeric(12,2))
    GROUP BY dp.id_sede, DATE_TRUNC('month', dp.fecha_pedido), dp.id_producto
),
ranking AS (
    SELECT
        vpsm.id_sede,
        vpsm.periodo_mensual,
        vpsm.id_producto,
        vpsm.unidades_vendidas,
        vpsm.monto_vendido,
        ROW_NUMBER() OVER (
            PARTITION BY vpsm.id_sede, vpsm.periodo_mensual
            ORDER BY vpsm.unidades_vendidas DESC, vpsm.monto_vendido DESC
        ) AS puesto_top
    FROM ventas_prod_sede_mes vpsm
)
SELECT
    s.nombre_sede AS sede,
    r.periodo_mensual,
    r.puesto_top AS puesto,
    cat.sku,
    cat.nombre_producto AS producto,
    r.unidades_vendidas,
    r.monto_vendido
FROM ranking r
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT id_sede, nombre FROM infraestructura.sedes$$
) AS s(id_sede int, nombre_sede text) ON s.id_sede = r.id_sede
JOIN dblink(
    reportes.fn_conn_str('catalogo'),
    $$SELECT id_producto, sku, nombre FROM catalogo.productos$$
) AS cat(id_producto int, sku text, nombre_producto text) ON cat.id_producto = r.id_producto
WHERE r.puesto_top <= 5
ORDER BY r.id_sede, r.periodo_mensual, r.puesto_top;


--5. Ventas mensuales y variación.
------------------------------------------------------------------------------------------------------------------------------------------------
WITH ventas_mes AS (
    SELECT
        pv.id_sede,
        DATE_TRUNC('month', pv.fecha_pedido)::date AS mes,
        SUM(pv.total_registrado)::numeric(14,2) AS total_vendido
    FROM dblink(
        reportes.fn_conn_str('ventas'),
        $$SELECT id_sede, fecha_pedido, total_registrado FROM ventas.pedidos_venta WHERE rechazo = FALSE AND estado::text <> 'CANCELADO'$$
    ) AS pv(id_sede int, fecha_pedido date, total_registrado numeric(14,2))
    GROUP BY pv.id_sede, DATE_TRUNC('month', pv.fecha_pedido)
)
SELECT
    s.nombre_sede AS sede,
    vm.mes,
    vm.total_vendido,
    LAG(vm.total_vendido) OVER (PARTITION BY vm.id_sede ORDER BY vm.mes) AS venta_mes_anterior,
    (vm.total_vendido - LAG(vm.total_vendido) OVER (PARTITION BY vm.id_sede ORDER BY vm.mes))::numeric(14,2) AS variacion_absoluta,
    ROUND(
        ((vm.total_vendido - LAG(vm.total_vendido) OVER (PARTITION BY vm.id_sede ORDER BY vm.mes))
        / NULLIF(LAG(vm.total_vendido) OVER (PARTITION BY vm.id_sede ORDER BY vm.mes), 0)) * 100,
        2
    ) AS variacion_porcentual
FROM ventas_mes vm
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT id_sede, nombre FROM infraestructura.sedes$$
) AS s(id_sede int, nombre_sede text) ON s.id_sede = vm.id_sede
ORDER BY vm.id_sede, vm.mes;


--6. Clientes con compras multisede
------------------------------------------------------------------------------------------------------------------------------------------------
WITH compras_cliente_sede AS (
    SELECT
        pv.id_cliente,
        pv.id_sede,
        SUM(pv.total_registrado)::numeric(14,2) AS total_en_sede
    FROM dblink(
        reportes.fn_conn_str('ventas'),
        $$SELECT id_cliente, id_sede, total_registrado FROM ventas.pedidos_venta WHERE rechazo = FALSE AND estado::text <> 'CANCELADO'$$
    ) AS pv(id_cliente int, id_sede int, total_registrado numeric(14,2))
    GROUP BY pv.id_cliente, pv.id_sede
)
SELECT
    cli.id_cliente,
    cli.nombre_completo AS cliente,
    COUNT(DISTINCT ccs.id_sede) AS sedes_visitadas,
    STRING_AGG(DISTINCT s.nombre_sede, ', ' ORDER BY s.nombre_sede) AS detalle_sedes,
    SUM(ccs.total_en_sede)::numeric(14,2) AS total_comprado
FROM compras_cliente_sede ccs
JOIN dblink(
    reportes.fn_conn_str('terceros'),
    $$SELECT id_cliente, nombre_completo FROM terceros.clientes$$
) AS cli(id_cliente int, nombre_completo text) ON cli.id_cliente = ccs.id_cliente
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT id_sede, nombre FROM infraestructura.sedes$$
) AS s(id_sede int, nombre_sede text) ON s.id_sede = ccs.id_sede
GROUP BY cli.id_cliente, cli.nombre_completo
HAVING COUNT(DISTINCT ccs.id_sede) >= 2
ORDER BY total_comprado DESC, sedes_visitadas DESC;


--7. Pedidos con pagos pendientes. 
--------------------------------------------------------------------------------------------------------------------------------------------------
WITH pagos_ok AS (
    SELECT
        pg.id_pedido,
        pg.id_sede,
        SUM(pg.valor)::numeric(14,2) AS pagos_confirmados
    FROM dblink(
        reportes.fn_conn_str('ventas'),
        $$SELECT id_pedido, id_sede, valor FROM ventas.pagos WHERE rechazo = FALSE AND estado::text = 'CONFIRMADO'$$
    ) AS pg(id_pedido uuid, id_sede int, valor numeric(14,2))
    GROUP BY pg.id_pedido, pg.id_sede
)
SELECT
    pv.id_pedido,
    s.nombre_sede AS sede,
    cli.nombre_completo AS cliente,
    pv.total_registrado AS valor_total,
    COALESCE(pok.pagos_confirmados, 0.00)::numeric(14,2) AS pagos_confirmados_acumulados,
    (pv.total_registrado - COALESCE(pok.pagos_confirmados, 0.00))::numeric(14,2) AS saldo_por_pagar
FROM dblink(
    reportes.fn_conn_str('ventas'),
    $$SELECT id_pedido, id_sede, id_cliente, total_registrado FROM ventas.pedidos_venta WHERE rechazo = FALSE AND estado::text <> 'CANCELADO'$$
) AS pv(id_pedido uuid, id_sede int, id_cliente int, total_registrado numeric(14,2))
JOIN dblink(
    reportes.fn_conn_str('terceros'),
    $$SELECT id_cliente, nombre_completo FROM terceros.clientes$$
) AS cli(id_cliente int, nombre_completo text) ON cli.id_cliente = pv.id_cliente
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT id_sede, nombre FROM infraestructura.sedes$$
) AS s(id_sede int, nombre_sede text) ON s.id_sede = pv.id_sede
LEFT JOIN pagos_ok pok ON pok.id_pedido = pv.id_pedido AND pok.id_sede = pv.id_sede
WHERE (pv.total_registrado - COALESCE(pok.pagos_confirmados, 0.00)) > 0
ORDER BY saldo_por_pagar DESC;


--8. Pedidos con diversidad de productos.
----------------------------------------------------------------------------------------------------------------------------------------------------
SELECT
    dp.id_pedido,
    s.nombre_sede AS sede,
    COUNT(DISTINCT dp.id_producto) AS productos_distintos,
    SUM(dp.cantidad)::bigint AS total_unidades,
    SUM(dp.cantidad * dp.precio_unitario)::numeric(14,2) AS importe_detalle,
    dp.total_registrado
FROM dblink(
    reportes.fn_conn_str('ventas'),
    $$
    SELECT dp.id_pedido, dp.id_sede, dp.id_producto, dp.cantidad, dp.precio_unitario, pv.total_registrado
    FROM ventas.detalle_pedido dp
    JOIN ventas.pedidos_venta pv ON pv.id_pedido = dp.id_pedido AND pv.id_sede = dp.id_sede
    WHERE pv.rechazo = FALSE AND pv.estado::text <> 'CANCELADO'
    $$
) AS dp(id_pedido uuid, id_sede int, id_producto int, cantidad int, precio_unitario numeric(12,2), total_registrado numeric(14,2))
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT id_sede, nombre FROM infraestructura.sedes$$
) AS s(id_sede int, nombre_sede text) ON s.id_sede = dp.id_sede
GROUP BY dp.id_pedido, s.nombre_sede, dp.id_sede, dp.total_registrado
HAVING COUNT(DISTINCT dp.id_producto) >= 3
ORDER BY productos_distintos DESC, total_unidades DESC;


--9. Pedidos antiguos sin completar. 
---------------------------------------------------------------------------------------------------------
SELECT
    pv.id_pedido,
    s.nombre_sede AS sede,
    cli.nombre_completo AS cliente,
    pv.fecha_pedido,
    pv.estado_pedido,
    (CURRENT_DATE - pv.fecha_pedido) AS dias_antiguedad,
    pv.total_registrado
FROM dblink(
    reportes.fn_conn_str('ventas'),
    $$
    SELECT id_pedido, id_sede, id_cliente, fecha_pedido, estado::text, total_registrado
    FROM ventas.pedidos_venta
    WHERE rechazo = FALSE
      AND estado::text IN ('PENDIENTE', 'CONFIRMADO', 'DESPACHADO')
      AND (CURRENT_DATE - fecha_pedido) > 30
    $$
) AS pv(id_pedido uuid, id_sede int, id_cliente int, fecha_pedido date, estado_pedido text, total_registrado numeric(14,2))
JOIN dblink(
    reportes.fn_conn_str('terceros'),
    $$SELECT id_cliente, nombre_completo FROM terceros.clientes$$
) AS cli(id_cliente int, nombre_completo text) ON cli.id_cliente = pv.id_cliente
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT id_sede, nombre FROM infraestructura.sedes$$
) AS s(id_sede int, nombre_sede text) ON s.id_sede = pv.id_sede
ORDER BY dias_antiguedad DESC;


--10. Demanda frente al inventario
-------------------------------------------------------------------------------------------------
WITH demanda_pendiente AS (
    SELECT
        dp.id_sede,
        dp.id_almacen,
        dp.id_producto,
        SUM(dp.cantidad)::bigint AS cantidad_demandada
    FROM dblink(
        reportes.fn_conn_str('ventas'),
        $$
        SELECT dp.id_sede, pv.id_almacen, dp.id_producto, dp.cantidad
        FROM ventas.detalle_pedido dp
        JOIN ventas.pedidos_venta pv ON pv.id_pedido = dp.id_pedido AND pv.id_sede = dp.id_sede
        WHERE pv.rechazo = FALSE AND pv.estado::text IN ('PENDIENTE', 'CONFIRMADO')
        $$
    ) AS dp(id_sede int, id_almacen int, id_producto int, cantidad int)
    GROUP BY dp.id_sede, dp.id_almacen, dp.id_producto
)
SELECT
    s.nombre_sede AS sede,
    s.nombre_almacen AS almacen,
    cat.sku,
    cat.nombre_producto AS producto,
    ddp.cantidad_demandada,
    COALESCE(inv.existencia_fisica, 0) AS existencia_registrada,
    (ddp.cantidad_demandada - COALESCE(inv.existencia_fisica, 0))::bigint AS deficit_unidades
FROM demanda_pendiente ddp
LEFT JOIN dblink(
    reportes.fn_conn_str('inventarios'),
    $$SELECT id_sede, id_almacen, id_producto, existencia_fisica FROM inventarios.inventarios$$
) AS inv(id_sede int, id_almacen int, id_producto int, existencia_fisica int)
  ON inv.id_sede = ddp.id_sede AND inv.id_almacen = ddp.id_almacen AND inv.id_producto = ddp.id_producto
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT s.id_sede, s.nombre, a.id_almacen, a.nombre FROM infraestructura.sedes s JOIN infraestructura.almacenes a ON a.id_sede = s.id_sede$$
) AS s(id_sede int, nombre_sede text, id_almacen int, nombre_almacen text)
  ON s.id_sede = ddp.id_sede AND s.id_almacen = ddp.id_almacen
JOIN dblink(
    reportes.fn_conn_str('catalogo'),
    $$SELECT id_producto, sku, nombre FROM catalogo.productos$$
) AS cat(id_producto int, sku text, nombre_producto text)
  ON cat.id_producto = ddp.id_producto
WHERE ddp.cantidad_demandada > COALESCE(inv.existencia_fisica, 0)
ORDER BY deficit_unidades DESC;


--11. Cumplimiento de proveedores
-------------------------------------------------------------------------------------------
WITH entregas_oc AS (
    SELECT
        oc.id_proveedor,
        oc.id_orden_compra,
        oc.fecha_estimada,
        MAX(oc.fecha_recepcion) AS fecha_ultima_recepcion
    FROM dblink(
        reportes.fn_conn_str('compras'),
        $$
        SELECT oc.id_proveedor, oc.id_orden_compra, oc.fecha_estimada, rc.fecha_recepcion
        FROM compras.ordenes_compra oc
        LEFT JOIN compras.recepciones_compra rc
               ON rc.id_orden_compra = oc.id_orden_compra AND rc.rechazo = FALSE AND rc.estado::text <> 'RECHAZADA'
        WHERE oc.rechazo = FALSE
        $$
    ) AS oc(id_proveedor int, id_orden_compra uuid, fecha_estimada date, fecha_recepcion date)
    GROUP BY oc.id_proveedor, oc.id_orden_compra, oc.fecha_estimada
)
SELECT
    pr.id_proveedor,
    pr.razon_social AS proveedor,
    COUNT(eo.id_orden_compra) AS total_ordenes,
    COUNT(eo.id_orden_compra) FILTER (
        WHERE eo.fecha_ultima_recepcion IS NOT NULL AND eo.fecha_ultima_recepcion <= eo.fecha_estimada
    ) AS recibidas_en_plazo,
    ROUND(
        AVG(GREATEST((eo.fecha_ultima_recepcion - eo.fecha_estimada), 0)) FILTER (WHERE eo.fecha_ultima_recepcion IS NOT NULL),
        2
    ) AS promedio_retraso
FROM entregas_oc eo
JOIN dblink(
    reportes.fn_conn_str('terceros'),
    $$SELECT id_proveedor, razon_social FROM terceros.proveedores$$
) AS pr(id_proveedor int, razon_social text) ON pr.id_proveedor = eo.id_proveedor
GROUP BY pr.id_proveedor, pr.razon_social
ORDER BY promedio_retraso DESC NULLS LAST, pr.id_proveedor;


--12. Compras pendientes de recibir. 
-----------------------------------------------------------------------------------------------------
SELECT
    oc.id_orden_compra,
    prov.razon_social AS proveedor,
    inf.nombre_sede AS sede_destino,
    cat.sku,
    cat.nombre_producto AS producto,
    oc.estado_orden,
    oc.cantidad_solicitada,
    oc.cantidad_recibida,
    (oc.cantidad_solicitada - oc.cantidad_recibida) AS cantidad_pendiente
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
    SELECT oc.id_orden_compra, oc.id_proveedor, oc.id_almacen_destino, oc.estado::text,
           doc.id_producto, doc.cantidad_solicitada, COALESCE(rec.recibido, 0)::int
    FROM compras.ordenes_compra oc
    JOIN compras.detalle_orden_compra doc ON doc.id_orden_compra = oc.id_orden_compra
    LEFT JOIN rec ON rec.id_orden_compra = oc.id_orden_compra AND rec.id_producto = doc.id_producto
    WHERE oc.rechazo = FALSE
      AND (doc.cantidad_solicitada - COALESCE(rec.recibido, 0)) > 0
    $$
) AS oc(
    id_orden_compra uuid, id_proveedor int, id_almacen_destino int, estado_orden text,
    id_producto int, cantidad_solicitada int, cantidad_recibida int
)
JOIN dblink(
    reportes.fn_conn_str('terceros'),
    $$SELECT id_proveedor, razon_social FROM terceros.proveedores$$
) AS prov(id_proveedor int, razon_social text) ON prov.id_proveedor = oc.id_proveedor
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT a.id_almacen, s.nombre FROM infraestructura.almacenes a JOIN infraestructura.sedes s ON s.id_sede = a.id_sede$$
) AS inf(id_almacen int, nombre_sede text) ON inf.id_almacen = oc.id_almacen_destino
JOIN dblink(
    reportes.fn_conn_str('catalogo'),
    $$SELECT id_producto, sku, nombre FROM catalogo.productos$$
) AS cat(id_producto int, sku text, nombre_producto text) ON cat.id_producto = oc.id_producto
ORDER BY oc.estado_orden, cantidad_pendiente DESC;


--13. Transferencias en tránsito
----------------------------------------------------------------------------------------------------------------------------------------------------
SELECT
    t.id_transferencia,
    ao.nombre_sede AS sede_origen,
    ad.nombre_sede AS sede_destino,
    cat.sku,
    cat.nombre_producto AS producto,
    t.cantidad_enviada,
    t.fecha_despacho,
    (CURRENT_DATE - t.fecha_despacho) AS dias_transcurridos
FROM dblink(
    reportes.fn_conn_str('inventarios'),
    $$
    SELECT t.id_transferencia, t.id_almacen_origen, t.id_almacen_destino, t.fecha_despacho,
           det.id_producto, det.cantidad_enviada
    FROM inventarios.transferencias t
    JOIN inventarios.detalle_transferencia det ON det.id_transferencia = t.id_transferencia
    WHERE t.rechazo = FALSE AND t.estado::text = 'EN_TRANSITO'
    $$
) AS t(id_transferencia uuid, id_almacen_origen int, id_almacen_destino int, fecha_despacho date, id_producto int, cantidad_enviada int)
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT a.id_almacen, s.nombre FROM infraestructura.almacenes a JOIN infraestructura.sedes s ON s.id_sede = a.id_sede$$
) AS ao(id_almacen int, nombre_sede text) ON ao.id_almacen = t.id_almacen_origen
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT a.id_almacen, s.nombre FROM infraestructura.almacenes a JOIN infraestructura.sedes s ON s.id_sede = a.id_sede$$
) AS ad(id_almacen int, nombre_sede text) ON ad.id_almacen = t.id_almacen_destino
JOIN dblink(
    reportes.fn_conn_str('catalogo'),
    $$SELECT id_producto, sku, nombre FROM catalogo.productos$$
) AS cat(id_producto int, sku text, nombre_producto text) ON cat.id_producto = t.id_producto
ORDER BY dias_transcurridos DESC;


--14. Diferencias entre enviado y recibido
------------------------------------------------------------------------------------------------------------------------------------------------
SELECT
    t.id_transferencia,
    ao.nombre_sede AS sede_origen,
    ad.nombre_sede AS sede_destino,
    cat.sku,
    cat.nombre_producto AS producto,
    t.cantidad_enviada,
    t.cantidad_recibida,
    (t.cantidad_enviada - t.cantidad_recibida) AS diferencia_unidades
FROM dblink(
    reportes.fn_conn_str('inventarios'),
    $$
    SELECT t.id_transferencia, t.id_almacen_origen, t.id_almacen_destino,
           det.id_producto, det.cantidad_enviada, det.cantidad_recibida
    FROM inventarios.transferencias t
    JOIN inventarios.detalle_transferencia det ON det.id_transferencia = t.id_transferencia
    WHERE t.rechazo = FALSE
      AND det.cantidad_enviada <> det.cantidad_recibida
    $$
) AS t(id_transferencia uuid, id_almacen_origen int, id_almacen_destino int, id_producto int, cantidad_enviada int, cantidad_recibida int)
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT a.id_almacen, s.nombre FROM infraestructura.almacenes a JOIN infraestructura.sedes s ON s.id_sede = a.id_sede$$
) AS ao(id_almacen int, nombre_sede text) ON ao.id_almacen = t.id_almacen_origen
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT a.id_almacen, s.nombre FROM infraestructura.almacenes a JOIN infraestructura.sedes s ON s.id_sede = a.id_sede$$
) AS ad(id_almacen int, nombre_sede text) ON ad.id_almacen = t.id_almacen_destino
JOIN dblink(
    reportes.fn_conn_str('catalogo'),
    $$SELECT id_producto, sku, nombre FROM catalogo.productos$$
) AS cat(id_producto int, sku text, nombre_producto text) ON cat.id_producto = t.id_producto
ORDER BY diferencia_unidades DESC;


--15. Redistribución de productos. 
------------------------------------------------------------------------------------------------------------------------------------------------
WITH stock_sede AS (
    SELECT
        inv.id_sede,
        inv.id_producto,
        SUM(inv.existencia_fisica - inv.existencia_reservada)::int AS disponible,
        SUM(inv.stock_minimo)::int AS minimo
    FROM dblink(
        reportes.fn_conn_str('inventarios'),
        $$SELECT id_sede, id_producto, existencia_fisica, existencia_reservada, stock_minimo FROM inventarios.inventarios$$
    ) AS inv(id_sede int, id_producto int, existencia_fisica int, existencia_reservada int, stock_minimo int)
    GROUP BY inv.id_sede, inv.id_producto
)
SELECT
    cat.sku,
    cat.nombre_producto AS producto,
    so.nombre_sede AS sede_con_excedente,
    (orig.disponible - orig.minimo) AS excedente_sobre_minimo,
    sd.nombre_sede AS sede_con_faltante,
    (dest.minimo - dest.disponible) AS faltante_bajo_minimo
FROM stock_sede orig
JOIN stock_sede dest
  ON dest.id_producto = orig.id_producto
 AND dest.id_sede <> orig.id_sede
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT id_sede, nombre FROM infraestructura.sedes$$
) AS so(id_sede int, nombre_sede text) ON so.id_sede = orig.id_sede
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT id_sede, nombre FROM infraestructura.sedes$$
) AS sd(id_sede int, nombre_sede text) ON sd.id_sede = dest.id_sede
JOIN dblink(
    reportes.fn_conn_str('catalogo'),
    $$SELECT id_producto, sku, nombre FROM catalogo.productos$$
) AS cat(id_producto int, sku text, nombre_producto text) ON cat.id_producto = orig.id_producto
WHERE (orig.disponible - orig.minimo) > 10
  AND dest.disponible < dest.minimo
ORDER BY excedente_sobre_minimo DESC, faltante_bajo_minimo DESC;


--16. Productos de baja rotación. 
------------------------------------------------------------------------------------------------------------------------------------------------
WITH ventas_recientes AS (
    SELECT DISTINCT
        vr.id_sede,
        vr.id_producto
    FROM dblink(
        reportes.fn_conn_str('ventas'),
        $$
        SELECT DISTINCT pv.id_sede, dp.id_producto
        FROM ventas.pedidos_venta pv
        JOIN ventas.detalle_pedido dp ON dp.id_pedido = pv.id_pedido AND dp.id_sede = pv.id_sede
        WHERE pv.rechazo = FALSE
          AND pv.estado::text <> 'CANCELADO'
          AND pv.fecha_pedido >= (CURRENT_DATE - INTERVAL '90 days')::date
        $$
    ) AS vr(id_sede int, id_producto int)
)
SELECT
    s.nombre_sede AS sede,
    cat.sku,
    cat.nombre_producto AS producto,
    inv.existencia_fisica
FROM dblink(
    reportes.fn_conn_str('inventarios'),
    $$SELECT id_sede, id_producto, existencia_fisica FROM inventarios.inventarios WHERE existencia_fisica > 0$$
) AS inv(id_sede int, id_producto int, existencia_fisica int)
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT id_sede, nombre FROM infraestructura.sedes$$
) AS s(id_sede int, nombre_sede text) ON s.id_sede = inv.id_sede
JOIN dblink(
    reportes.fn_conn_str('catalogo'),
    $$SELECT id_producto, sku, nombre FROM catalogo.productos$$
) AS cat(id_producto int, sku text, nombre_producto text) ON cat.id_producto = inv.id_producto
WHERE NOT EXISTS (
    SELECT 1
    FROM ventas_recientes vr
    WHERE vr.id_sede = inv.id_sede
      AND vr.id_producto = inv.id_producto
)
ORDER BY s.nombre_sede, inv.existencia_fisica DESC;


-------------------------------------------------------------------------------------------------------------------------------------------------
--17. Devoluciones por producto y categoría. 
WITH vendido AS (
    SELECT
        dp.id_sede,
        DATE_TRUNC('month', dp.fecha_pedido)::date AS periodo_mensual,
        dp.id_producto,
        SUM(dp.cantidad)::bigint AS unidades_vendidas
    FROM dblink(
        reportes.fn_conn_str('ventas'),
        $$
        SELECT dp.id_sede, pv.fecha_pedido, dp.id_producto, dp.cantidad
        FROM ventas.detalle_pedido dp
        JOIN ventas.pedidos_venta pv ON pv.id_pedido = dp.id_pedido AND pv.id_sede = dp.id_sede
        WHERE pv.rechazo = FALSE AND pv.estado::text <> 'CANCELADO'
        $$
    ) AS dp(id_sede int, fecha_pedido date, id_producto int, cantidad int)
    GROUP BY dp.id_sede, DATE_TRUNC('month', dp.fecha_pedido), dp.id_producto
),
devuelto AS (
    SELECT
        d.id_sede,
        DATE_TRUNC('month', d.fecha_ref)::date AS periodo_mensual,
        d.id_producto,
        SUM(d.cantidad)::bigint AS unidades_devueltas
    FROM dblink(
        reportes.fn_conn_str('ventas'),
        $$
        SELECT d.id_sede, COALESCE(pv.fecha_pedido, CURRENT_DATE)::date AS fecha_ref, dd.id_producto, dd.cantidad
        FROM ventas.devoluciones d
        JOIN ventas.detalle_devolucion dd ON dd.id_devolucion = d.id_devolucion
        LEFT JOIN ventas.pedidos_venta pv ON pv.id_pedido = d.id_pedido AND pv.id_sede = d.id_sede
        WHERE d.rechazo = FALSE AND d.estado::text <> 'RECHAZADA'
        $$
    ) AS d(id_sede int, fecha_ref date, id_producto int, cantidad int)
    GROUP BY d.id_sede, DATE_TRUNC('month', d.fecha_ref), d.id_producto
)
SELECT
    cat.categoria,
    cat.sku,
    cat.nombre_producto AS producto,
    s.nombre_sede AS sede,
    dev.periodo_mensual,
    COALESCE(v.unidades_vendidas, 0) AS cantidad_vendida,
    dev.unidades_devueltas AS cantidad_devuelta,
    ROUND((dev.unidades_devueltas::numeric / NULLIF(v.unidades_vendidas, 0)) * 100, 2) AS porcentaje_devolucion
FROM devuelto dev
LEFT JOIN vendido v
  ON v.id_sede = dev.id_sede
 AND v.periodo_mensual = dev.periodo_mensual
 AND v.id_producto = dev.id_producto
JOIN dblink(
    reportes.fn_conn_str('catalogo'),
    $$SELECT p.id_producto, p.sku, p.nombre, c.nombre FROM catalogo.productos p JOIN catalogo.categorias c ON c.id_categoria = p.id_categoria$$
) AS cat(id_producto int, sku text, nombre_producto text, categoria text) ON cat.id_producto = dev.id_producto
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT id_sede, nombre FROM infraestructura.sedes$$
) AS s(id_sede int, nombre_sede text) ON s.id_sede = dev.id_sede
ORDER BY porcentaje_devolucion DESC NULLS LAST, cantidad_devuelta DESC;


--18. Comparación de surtido entre sedes.  
----------------------------------------------------------------------------------------------------------------------------------------------------
-- Productos presentes en Sede 1 (Bogotá) pero NO en Sede 2 (Cali) (cambiar id sede por las sedes deseadas)
SELECT cat.id_producto, cat.sku, cat.nombre_producto AS producto, 'EXCLUSIVO_SEDE_1_VS_2'::text AS comparacion
FROM (
    SELECT id_producto FROM dblink(reportes.fn_conn_str('inventarios'), $$SELECT id_producto FROM inventarios.inventarios WHERE id_sede = 1$$) AS i1(id_producto int)
    EXCEPT
    SELECT id_producto FROM dblink(reportes.fn_conn_str('inventarios'), $$SELECT id_producto FROM inventarios.inventarios WHERE id_sede = 2$$) AS i2(id_producto int)
) diff
JOIN dblink(reportes.fn_conn_str('catalogo'), $$SELECT id_producto, sku, nombre FROM catalogo.productos$$) AS cat(id_producto int, sku text, nombre_producto text)
  ON cat.id_producto = diff.id_producto

UNION ALL

-- Productos comunes entre Sedes (cmbiar id sede por las sedes deseadas)
SELECT cat.id_producto, cat.sku, cat.nombre_producto AS producto, 'COMUN_SEDE_1_Y_2'::text AS comparacion
FROM (
    SELECT id_producto FROM dblink(reportes.fn_conn_str('inventarios'), $$SELECT id_producto FROM inventarios.inventarios WHERE id_sede = 3$$) AS i1(id_producto int)
    INTERSECT
    SELECT id_producto FROM dblink(reportes.fn_conn_str('inventarios'), $$SELECT id_producto FROM inventarios.inventarios WHERE id_sede = 4$$) AS i2(id_producto int)
) comun
JOIN dblink(reportes.fn_conn_str('catalogo'), $$SELECT id_producto, sku, nombre FROM catalogo.productos$$) AS cat(id_producto int, sku text, nombre_producto text)
  ON cat.id_producto = comun.id_producto
ORDER BY comparacion, id_producto;


--19. Clasificación de vendedores
------------------------------------------------------------------------------------------------------------------------------------------
WITH ventas_vendedor AS (
    SELECT
        pv.id_sede,
        pv.id_empleado,
        SUM(pv.total_registrado)::numeric(14,2) AS total_vendido_empleado
    FROM dblink(
        reportes.fn_conn_str('ventas'),
        $$
        SELECT id_sede, id_empleado, total_registrado 
        FROM ventas.pedidos_venta 
        WHERE rechazo = FALSE AND estado::text <> 'CANCELADO'
        $$
    ) AS pv(id_sede int, id_empleado int, total_registrado numeric(14,2))
    GROUP BY pv.id_sede, pv.id_empleado
)
SELECT
    s.nombre_sede AS sede,
    emp.nombre_completo AS empleado,
    vv.total_vendido_empleado,
    SUM(vv.total_vendido_empleado) OVER (PARTITION BY vv.id_sede)::numeric(14,2) AS total_vendido_sede,
    ROUND((vv.total_vendido_empleado / SUM(vv.total_vendido_empleado) OVER (PARTITION BY vv.id_sede)) * 100, 2) AS porcentaje_participacion_sede,
    RANK() OVER (
        PARTITION BY vv.id_sede 
        ORDER BY vv.total_vendido_empleado DESC
    ) AS puesto_rank_por_sede
FROM ventas_vendedor vv
JOIN dblink(
    reportes.fn_conn_str('identidad'),
    $$SELECT id_empleado, nombre_completo FROM identidad.empleados$$
) AS emp(id_empleado int, nombre_completo text) ON emp.id_empleado = vv.id_empleado
JOIN dblink(
    reportes.fn_conn_str('infraestructura'),
    $$SELECT id_sede, nombre FROM infraestructura.sedes$$
) AS s(id_sede int, nombre_sede text) ON s.id_sede = vv.id_sede
ORDER BY vv.id_sede, puesto_rank_por_sede;


--20. Consolidado corporativo. 
------------------------------------------------------------------------------------------------
WITH prod_activos AS (
    SELECT COUNT(*)::bigint AS total_productos_activos
    FROM dblink(reportes.fn_conn_str('catalogo'), $$SELECT 1 FROM catalogo.productos WHERE estado::text = 'ACTIVO'$$) AS p(x int)
),
inv_sede AS (
    SELECT
        id_sede,
        COUNT(DISTINCT id_producto)::bigint AS skus_en_sede,
        COALESCE(SUM(existencia_fisica), 0)::bigint AS unidades_en_inventario
    FROM dblink(reportes.fn_conn_str('inventarios'), $$SELECT id_sede, id_producto, existencia_fisica FROM inventarios.inventarios$$)
      AS i(id_sede int, id_producto int, existencia_fisica int)
    GROUP BY id_sede
),
vta_sede AS (
    SELECT
        id_sede,
        COALESCE(SUM(total_registrado) FILTER (WHERE estado_pedido <> 'CANCELADO'), 0)::numeric(14,2) AS ventas_totales,
        COUNT(*) FILTER (WHERE estado_pedido IN ('PENDIENTE', 'CONFIRMADO'))::bigint AS pedidos_pendientes
    FROM dblink(reportes.fn_conn_str('ventas'), $$SELECT id_sede, estado::text, total_registrado FROM ventas.pedidos_venta WHERE rechazo = FALSE$$)
      AS pv(id_sede int, estado_pedido text, total_registrado numeric(14,2))
    GROUP BY id_sede
),
cmp_sede AS (
    SELECT
        inf.id_sede,
        COALESCE(SUM(c.pendiente), 0)::bigint AS unidades_compras_pendientes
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
        SELECT oc.id_almacen_destino, GREATEST(doc.cantidad_solicitada - COALESCE(rec.recibido, 0), 0)::int AS pendiente
        FROM compras.ordenes_compra oc
        JOIN compras.detalle_orden_compra doc ON doc.id_orden_compra = oc.id_orden_compra
        LEFT JOIN rec ON rec.id_orden_compra = oc.id_orden_compra AND rec.id_producto = doc.id_producto
        WHERE oc.rechazo = FALSE AND oc.estado::text IN ('EMITIDA', 'RECIBIDA_PARCIAL')
        $$
    ) AS c(id_almacen_destino int, pendiente int)
    JOIN dblink(reportes.fn_conn_str('infraestructura'), $$SELECT id_almacen, id_sede FROM infraestructura.almacenes$$)
      AS inf(id_almacen int, id_sede int) ON inf.id_almacen = c.id_almacen_destino
    GROUP BY inf.id_sede
),
trf_sede AS (
    SELECT
        inf.id_sede,
        COALESCE(SUM(t.cantidad_enviada), 0)::bigint AS unidades_transferencias_transito
    FROM dblink(
        reportes.fn_conn_str('inventarios'),
        $$
        SELECT t.id_almacen_destino, det.cantidad_enviada
        FROM inventarios.transferencias t
        JOIN inventarios.detalle_transferencia det ON det.id_transferencia = t.id_transferencia
        WHERE t.rechazo = FALSE AND t.estado::text = 'EN_TRANSITO'
        $$
    ) AS t(id_almacen_destino int, cantidad_enviada int)
    JOIN dblink(reportes.fn_conn_str('infraestructura'), $$SELECT id_almacen, id_sede FROM infraestructura.almacenes$$)
      AS inf(id_almacen int, id_sede int) ON inf.id_almacen = t.id_almacen_destino
    GROUP BY inf.id_sede
)
SELECT
    s.id_sede,
    s.nombre_sede AS sede,
    pa.total_productos_activos AS productos_activos_catalogo,
    COALESCE(inv.unidades_en_inventario, 0) AS unidades_en_inventario,
    COALESCE(vta.ventas_totales, 0.00)::numeric(14,2) AS ventas_totales,
    COALESCE(vta.pedidos_pendientes, 0) AS pedidos_pendientes,
    COALESCE(cmp.unidades_compras_pendientes, 0) AS unidades_compras_pendientes,
    COALESCE(trf.unidades_transferencias_transito, 0) AS unidades_transferencias_transito
FROM dblink(reportes.fn_conn_str('infraestructura'), $$SELECT id_sede, nombre FROM infraestructura.sedes$$)
  AS s(id_sede int, nombre_sede text)
CROSS JOIN prod_activos pa
LEFT JOIN inv_sede inv ON inv.id_sede = s.id_sede
LEFT JOIN vta_sede vta ON vta.id_sede = s.id_sede
LEFT JOIN cmp_sede cmp ON cmp.id_sede = s.id_sede
LEFT JOIN trf_sede trf ON trf.id_sede = s.id_sede
ORDER BY s.id_sede;