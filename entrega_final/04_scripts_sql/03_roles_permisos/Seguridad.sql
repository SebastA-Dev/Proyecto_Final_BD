CREATE ROLE Administrator WITH SUPERUSER CREATEDB CREATEROLE;
CREATE ROLE Management WITH NOLOGIN;
CREATE ROLE InventoryManager WITH NOLOGIN;
CREATE ROLE BuyerManager WITH NOLOGIN;
CREATE ROLE Seller WITH NOLOGIN;
CREATE ROLE Auditor WITH NOLOGIN;
CREATE ROLE LogisticsCoordinator WITH NOLOGIN;

-- 2. PRIVILEGIOS DE ESQUEMA
GRANT ALL PRIVILEGES ON DATABASE ProyectoBD TO Administrator;
GRANT ALL PRIVILEGES ON SCHEMA 
    infraestructura, catalogo, terceros, transporte, compras, 
    inventarios, ventas, identidad, reportes 
TO Administrator;

GRANT USAGE ON SCHEMA reportes, catalogo, infraestructura TO Management;

GRANT USAGE ON SCHEMA 
    infraestructura, catalogo, terceros, transporte, compras, 
    inventarios, ventas, identidad 
TO Auditor;

GRANT USAGE ON SCHEMA inventarios, infraestructura, catalogo, transporte TO InventoryManager;
GRANT USAGE ON SCHEMA compras, catalogo, terceros, infraestructura, transporte, reportes TO BuyerManager;
GRANT USAGE ON SCHEMA ventas, terceros, catalogo, inventarios, transporte TO Seller;
GRANT USAGE ON SCHEMA transporte, infraestructura, ventas, compras, inventarios TO LogisticsCoordinator;

-- 3. PRIVILEGIOS SOBRE ESQUEMAS

GRANT SELECT ON ALL TABLES IN SCHEMA 
    infraestructura, catalogo, terceros, transporte, compras, 
    inventarios, ventas, identidad, reportes 
TO Administrator;
GRANT INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA 
    infraestructura, catalogo, terceros, transporte, compras, 
    inventarios, ventas, identidad, reportes 
TO Administrator;


GRANT SELECT ON ALL TABLES IN SCHEMA reportes, catalogo, infraestructura, inventarios, ventas TO Management;

GRANT SELECT ON ALL TABLES IN SCHEMA 
    infraestructura, catalogo, terceros, transporte, compras, 
    inventarios, ventas, identidad 
TO Auditor;

GRANT SELECT ON ALL TABLES IN SCHEMA inventarios, catalogo, infraestructura, transporte TO InventoryManager;
GRANT INSERT, UPDATE ON TABLE 
    inventarios.inventarios,
    inventarios.inventarios_sede_1,
    inventarios.inventarios_sede_2,
    inventarios.inventarios_sede_3,
    inventarios.inventarios_sede_4,
    inventarios.inventarios_sede_5,
    inventarios.transferencias,
    inventarios.detalle_transferencia,
    inventarios.ajustes_inventario,
    inventarios.ajustes_inventario_sede_1,
    inventarios.ajustes_inventario_sede_2,
    inventarios.ajustes_inventario_sede_3,
    inventarios.ajustes_inventario_sede_4,
    inventarios.ajustes_inventario_sede_5
TO InventoryManager;
GRANT INSERT, UPDATE ON TABLE infraestructura.ubicaciones_almacen TO InventoryManager;


GRANT SELECT ON ALL TABLES IN SCHEMA compras, catalogo, infraestructura, transporte, reportes TO BuyerManager;
GRANT SELECT ON TABLE terceros.proveedores, terceros.producto_proveedor, catalogo.paises TO BuyerManager;
GRANT INSERT, UPDATE ON ALL TABLES IN SCHEMA compras TO BuyerManager;
GRANT INSERT, UPDATE ON TABLE 
    catalogo.productos,
    catalogo.categorias,
    catalogo.productos_importacion,
    terceros.proveedores,
    terceros.producto_proveedor
TO BuyerManager;


GRANT SELECT ON ALL TABLES IN SCHEMA ventas, catalogo, inventarios, transporte TO Seller;
GRANT SELECT ON TABLE terceros.segmentos_cliente, terceros.clientes, terceros.clientes_internacionales, terceros.direcciones_cliente TO Seller;
GRANT INSERT, UPDATE ON TABLE 
    ventas.pedidos_venta,
    ventas.pedidos_venta_sede_1,
    ventas.pedidos_venta_sede_2,
    ventas.pedidos_venta_sede_3,
    ventas.pedidos_venta_sede_4,
    ventas.pedidos_venta_sede_5,
    ventas.detalle_pedido,
    ventas.detalle_pedido_sede_1,
    ventas.detalle_pedido_sede_2,
    ventas.detalle_pedido_sede_3,
    ventas.detalle_pedido_sede_4,
    ventas.detalle_pedido_sede_5,
    ventas.pagos,
    ventas.pagos_sede_1,
    ventas.pagos_sede_2,
    ventas.pagos_sede_3,
    ventas.pagos_sede_4,
    ventas.pagos_sede_5,
    ventas.devoluciones,
    ventas.detalle_devolucion
TO Seller;
GRANT INSERT, UPDATE ON TABLE 
    terceros.clientes,
    terceros.clientes_internacionales,
    terceros.direcciones_cliente
TO Seller;


GRANT SELECT ON ALL TABLES IN SCHEMA transporte, infraestructura TO LogisticsCoordinator;
GRANT SELECT ON TABLE ventas.pedidos_venta, ventas.pedidos_venta_sede_1, ventas.pedidos_venta_sede_2, ventas.pedidos_venta_sede_3, ventas.pedidos_venta_sede_4, ventas.pedidos_venta_sede_5 TO LogisticsCoordinator;
GRANT SELECT ON TABLE compras.recepciones_compra, compras.ordenes_compra TO LogisticsCoordinator;
GRANT SELECT ON TABLE inventarios.transferencias TO LogisticsCoordinator;
GRANT INSERT, UPDATE ON ALL TABLES IN SCHEMA transporte TO LogisticsCoordinator;

-- 4. PERMISOS SOBRE LLAVES PRIMARIAS

GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA 
    infraestructura, catalogo, terceros, transporte, compras, 
    inventarios, ventas, identidad 
TO Administrator;

GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA inventarios, infraestructura TO InventoryManager;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA compras, catalogo, terceros TO BuyerManager;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA ventas, terceros TO Seller;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA transporte TO LogisticsCoordinator;

-- 5. REVOCACIÓN EXPLÍCITA DE PRIVILEGIOS (REVOKE)
REVOKE ALL ON SCHEMA
    infraestructura, catalogo, terceros, transporte, compras,
    inventarios, ventas, identidad, reportes
FROM PUBLIC;

REVOKE INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA
    infraestructura, catalogo, terceros, transporte, compras,
    inventarios, ventas, identidad, reportes
FROM Management, Auditor;

REVOKE DELETE ON ALL TABLES IN SCHEMA
    infraestructura, catalogo, terceros, transporte, compras,
    inventarios, ventas
FROM InventoryManager, BuyerManager, Seller, LogisticsCoordinator;

REVOKE ALL PRIVILEGES ON ALL TABLES IN SCHEMA identidad
FROM Management, InventoryManager, BuyerManager, Seller, LogisticsCoordinator;

-- 6. DEMOSTRACIÓN DE ACCESOS PERMITIDOS Y DENEGADOS (SECCIÓN 8 / 11.9)
-- Ejecutar manualmente bloque por bloque en psql / pgAdmin para validar:

-- [PERMITIDO 1] Management consulta reportes consolidados:
-- SET ROLE Management;
-- SELECT * FROM reportes.vista_reporte_corporativo;
-- RESET ROLE;

-- [PERMITIDO 2] Seller consulta pedidos de venta en su dominio:
-- SET ROLE Seller;
-- SELECT id_pedido, id_sede, estado, total_registrado FROM ventas.pedidos_venta LIMIT 5;
-- RESET ROLE;

-- [DENEGADO 1] Seller intenta modificar inventario manualmente (debe fallar con 42501 permission denied):
-- SET ROLE Seller;
-- UPDATE inventarios.inventarios SET existencia_fisica = 999 WHERE id_sede = 1 AND id_producto = 1;
-- RESET ROLE;

-- [DENEGADO 2] BuyerManager intenta leer pedidos de venta (debe fallar con 42501 permission denied):
-- SET ROLE BuyerManager;
-- SELECT * FROM ventas.pedidos_venta LIMIT 5;
-- RESET ROLE;


