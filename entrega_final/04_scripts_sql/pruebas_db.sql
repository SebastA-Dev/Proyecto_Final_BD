-- =========================================================
-- 1. Crear un producto válido y consultar su registro
-- =========================================================
INSERT INTO catalogo.productos (
    sku, nombre, id_categoria, unidad_medida, precio_lista, origen_comercial, estado
)
VALUES (
    'SKU-TEST-9001',
    'Mouse Inalámbrico Ergonómico Test',
    1,
    'UNIDAD',
    85000.00,
    'NACIONAL',
    'ACTIVO'
)
RETURNING *;

SELECT *
FROM catalogo.productos
WHERE sku = 'SKU-TEST-9001';

-- =========================================================
-- 2. Intentar duplicar un SKU -> debe fallar por UNIQUE (23505)
-- =========================================================
INSERT INTO catalogo.productos (
    sku, nombre, id_categoria, unidad_medida, precio_lista, origen_comercial, estado
)
VALUES (
    'SKU-TEST-9001',
    'Producto Duplicado Test',
    1,
    'UNIDAD',
    90000.00,
    'NACIONAL',
    'ACTIVO'
);

-- =========================================================
-- 3. Intentar registrar cantidad negativa 
-- =========================================================
INSERT INTO inventarios.inventarios (
    id_sede,
    id_almacen,
    id_producto,
    id_ubicacion,
    existencia_fisica,
    existencia_reservada,
    stock_minimo
)
SELECT
    inv.id_sede,
    inv.id_almacen,
    (SELECT id_producto FROM catalogo.productos ORDER BY id_producto LIMIT 1),
    inv.id_ubicacion,
    -5,
    0,
    10
FROM inventarios.inventarios inv
ORDER BY inv.id_sede, inv.id_almacen
LIMIT 1;

-- =========================================================
-- 4. Referenciar clave inexistente en FK local -> debe fallar 
-- =========================================================
INSERT INTO catalogo.productos (
    sku,
    nombre,
    id_categoria,
    unidad_medida,
    precio_lista,
    origen_comercial,
    estado
)
VALUES (
    'SKU-FK-FAIL-01',
    'Producto FK Inexistente',
    99999999,
    'UNIDAD',
    50000.00,
    'NACIONAL',
    'ACTIVO'
);
-- =========================================================
-- 5. Consultar por separado los fragmentos de dos sedes (ej. Sede 1 y Sede 2)
-- =========================================================
SELECT *
FROM inventarios.inventarios
WHERE id_sede = 1
ORDER BY 1, 2
LIMIT 10;

SELECT *
FROM inventarios.inventarios
WHERE id_sede = 2
ORDER BY 1, 2
LIMIT 10;

-- =========================================================
-- 6. Vista consolidada de inventarios (reuniendo sedes)
-- =========================================================
--ver la el numero de productos en inventario por sede
SELECT id_sede, count(*), sum(existencia_fisica) FROM reportes.vw_inventarios_consolidado GROUP BY id_sede ORDER BY 1;  

--ver toda la inf el inventario por sede
SELECT * FROM reportes.vw_inventarios_consolidado ORDER BY 1, 2 LIMIT 310;

-- =========================================================
-- 7. Consulta avanzada basada en CTE (4+ CTEs) y Función de ventana (usamos la consulta 4 que aplica para lo que se pide)
-- =========================================================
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


-- =========================================================
-- 8. Comparar dos sedes mediante EXCEPT e INTERSECT
-- =========================================================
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
    SELECT id_producto FROM dblink(reportes.fn_conn_str('inventarios'), $$SELECT id_producto FROM inventarios.inventarios WHERE id_sede = 1$$) AS i1(id_producto int)
    INTERSECT
    SELECT id_producto FROM dblink(reportes.fn_conn_str('inventarios'), $$SELECT id_producto FROM inventarios.inventarios WHERE id_sede = 2$$) AS i2(id_producto int)
) comun
JOIN dblink(reportes.fn_conn_str('catalogo'), $$SELECT id_producto, sku, nombre FROM catalogo.productos$$) AS cat(id_producto int, sku text, nombre_producto text)
  ON cat.id_producto = comun.id_producto
ORDER BY comparacion, id_producto;
-- =========================================================
-- 9. Comprobar accesos permitidos y denegados de dos roles
-- =========================================================

-- Rol 1: prueba de lectura permitida
SELECT rolname, rolsuper, rolcanlogin
FROM pg_roles
WHERE rolname NOT LIKE 'pg_%'
ORDER BY rolname;
-- Acceso permitido: auditor consultando catalogo.productos
BEGIN;
SET LOCAL ROLE auditor;
SELECT COUNT(*) AS total_productos FROM catalogo.productos;
COMMIT;
-- B. Acceso denegado: seller intentando borrar en catalogo.productos
BEGIN;
SET LOCAL ROLE seller;
DELETE FROM catalogo.productos WHERE id_producto = -1;
ROLLBACK;
-- =========================================================
-- 10. Reporte corporativo sin duplicar ventas ni cantidades
-- =========================================================
SELECT * FROM reportes.vista_reporte_corporativo ORDER BY id_sede;  
SELECT id_sede, sum(total_registrado) FROM ventas.pedidos_venta WHERE rechazo=FALSE AND estado<>'CANCELADO' GROUP BY 1; 
SELECT id_sede, sum(existencia_fisica) FROM inventarios.inventarios GROUP BY 1;