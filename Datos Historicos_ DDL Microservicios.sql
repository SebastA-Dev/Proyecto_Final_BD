-- ============================================================================
-- SCRIPT DE REPARACIÓN Y SINCRONIZACIÓN COMPLETA MEDIANTE DBLINK
-- Proyecto Final: Base de Datos Distribuida (9 Proyectos Supabase)
-- ============================================================================
-- PROPÓSITO:
--   Ejecuta este archivo UNA SOLA VEZ desde el SQL Editor de CUALQUIERA de tus
--   proyectos Supabase (por ejemplo, 'reportes' o 'infraestructura').
--   Se conecta por dblink/dblink_exec a las 8 instancias operacionales en orden
--   de dependencia para:
--     1. Completar registros maestros/transaccionales faltantes (ej. los 342
--        despachos en 'transporte' necesarios para 'inventarios', 'compras' y 'ventas').
--     2. Garantizar las particiones Sede 5 (CEDI Funza) en 'inventarios' y 'ventas'.
--     3. Insertar las cabeceras y detalles faltantes que lanzaban error FK 23503:
--          - inventarios.transferencias (25) + detalle_transferencia (25)
--          - compras.recepciones_compra (52) + detalle_recepcion (52)
--          - ventas.pedidos_venta (id_despacho) + detalle_pedido + pagos + devoluciones
--     4. Mostrar un reporte final de conteo consolidado vía dblink.
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS dblink;
SET search_path TO public, extensions;

CREATE OR REPLACE FUNCTION public.dblink_conn_infraestructura()
RETURNS text AS $$
    SELECT $$host=db.<PROJECT_REF_INFRAESTRUCTURA>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_catalogo()
RETURNS text AS $$
    SELECT $$host=db.<PROJECT_REF_CATALOGO>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_terceros()
RETURNS text AS $$
    SELECT $$host=db.<PROJECT_REF_TERCEROS>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_transporte()
RETURNS text AS $$
    SELECT $$host=db.<PROJECT_REF_TRANSPORTE>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_compras()
RETURNS text AS $$
    SELECT $$host=db.<PROJECT_REF_COMPRAS>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_inventarios()
RETURNS text AS $$
    SELECT $$host=db.<PROJECT_REF_INVENTARIOS>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_ventas()
RETURNS text AS $$
    SELECT $$host=db.<PROJECT_REF_VENTAS>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_identidad()
RETURNS text AS $$
    SELECT $$host=db.<PROJECT_REF_IDENTIDAD>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;


-- ============================================================================
-- PASO A: ASEGURAR DATOS MAESTROS EN INFRAESTRUCTURA, CATÁLOGO, IDENTIDAD Y TERCEROS
-- ============================================================================

-- A.1 Infraestructura
SELECT dblink_exec(
    public.dblink_conn_infraestructura(),
    $remote_inf$
    INSERT INTO infraestructura.sedes (id_sede, nombre, ciudad, direccion, tipo_sede, telefono_contacto, estado) VALUES
    (1, 'Sede Centro Bogotá', 'Bogotá', 'Cra 7 # 72-41', 'PUNTO_VENTA', '6017420001', 'ACTIVA'),
    (2, 'Sede Occidente Cali', 'Cali', 'Av 6N # 28N-15', 'PUNTO_VENTA', '6028890002', 'ACTIVA'),
    (3, 'Sede Norte Barranquilla', 'Barranquilla', 'Calle 77B # 57-141', 'PUNTO_VENTA', '6053600003', 'ACTIVA'),
    (4, 'Sede Antioquia Medellín', 'Medellín', 'Cra 43A # 18S-135', 'PUNTO_VENTA', '6044440004', 'ACTIVA'),
    (5, 'Centro de Distribución Nacional CEDI Funza', 'Funza', 'Km 3.5 Vía Funza-Siberia', 'CENTRO_DISTRIBUCION', '6018250005', 'ACTIVA')
    ON CONFLICT (id_sede) DO NOTHING;
    SELECT setval('infraestructura.sedes_id_sede_seq', GREATEST(COALESCE((SELECT MAX(id_sede) FROM infraestructura.sedes), 1), 5), true);

    INSERT INTO infraestructura.horarios_operacion_sede (id_sede, dia_semana, hora_apertura, hora_cierre, permite_recepcion_carga, estado) VALUES
    (1, 1, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (1, 2, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (1, 3, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (1, 4, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (1, 5, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (1, 6, '09:00:00', '14:00:00', FALSE, 'ACTIVO'),
    (2, 1, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (2, 2, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (2, 3, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (2, 4, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (2, 5, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (2, 6, '09:00:00', '14:00:00', FALSE, 'ACTIVO'),
    (3, 1, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (3, 2, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (3, 3, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (3, 4, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (3, 5, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (3, 6, '09:00:00', '14:00:00', FALSE, 'ACTIVO'),
    (4, 1, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (4, 2, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (4, 3, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (4, 4, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (4, 5, '08:00:00', '18:00:00', TRUE, 'ACTIVO'), (4, 6, '09:00:00', '14:00:00', FALSE, 'ACTIVO'),
    (5, 1, '06:00:00', '22:00:00', TRUE, 'ACTIVO'), (5, 2, '06:00:00', '22:00:00', TRUE, 'ACTIVO'), (5, 3, '06:00:00', '22:00:00', TRUE, 'ACTIVO'), (5, 4, '06:00:00', '22:00:00', TRUE, 'ACTIVO'), (5, 5, '06:00:00', '22:00:00', TRUE, 'ACTIVO'), (5, 6, '06:00:00', '18:00:00', TRUE, 'ACTIVO')
    ON CONFLICT (id_sede, dia_semana) DO NOTHING;

    INSERT INTO infraestructura.almacenes (id_almacen, id_sede, nombre, tipo_almacen, area_metros_cuadrados, estado) VALUES
    (1, 1, 'Almacén Principal Bogotá', 'PRINCIPAL', 1200.00, 'ACTIVO'),
    (2, 2, 'Almacén Principal Cali', 'PRINCIPAL', 950.00, 'ACTIVO'),
    (3, 3, 'Almacén Principal Barranquilla', 'PRINCIPAL', 850.00, 'ACTIVO'),
    (4, 4, 'Almacén Principal Medellín', 'PRINCIPAL', 1100.00, 'ACTIVO'),
    (5, 5, 'Bodega Central CEDI Almacenamiento', 'PRINCIPAL', 8500.00, 'ACTIVO'),
    (6, 5, 'Bodega CEDI Despachos Nacionales', 'DESPACHO', 3200.00, 'ACTIVO'),
    (7, 5, 'Bodega CEDI Cuarentena e Inspección', 'CUARENTENA', 1500.00, 'ACTIVO'),
    (8, 1, 'Almacén Tránsito y Cross-docking Bogotá', 'TRANSITO', 600.00, 'ACTIVO')
    ON CONFLICT (id_almacen) DO NOTHING;
    SELECT setval('infraestructura.almacenes_id_almacen_seq', GREATEST(COALESCE((SELECT MAX(id_almacen) FROM infraestructura.almacenes), 1), 8), true);

    INSERT INTO infraestructura.ubicaciones_almacen (id_ubicacion, id_almacen, codigo_pasillo_estante, tipo_zona, capacidad_maxima_volumen, estado) VALUES
    (1, 1, 'BOG-SEC-01', 'SECO', 500.00, 'ACTIVO'),
    (2, 1, 'BOG-REF-01', 'REFRIGERADO', 150.00, 'ACTIVO'),
    (3, 1, 'BOG-PES-01', 'PESADO', 400.00, 'ACTIVO'),
    (4, 2, 'CAL-SEC-01', 'SECO', 450.00, 'ACTIVO'),
    (5, 2, 'CAL-REF-01', 'REFRIGERADO', 120.00, 'ACTIVO'),
    (6, 2, 'CAL-PES-01', 'PESADO', 350.00, 'ACTIVO'),
    (7, 3, 'BAQ-SEC-01', 'SECO', 400.00, 'ACTIVO'),
    (8, 3, 'BAQ-REF-01', 'REFRIGERADO', 100.00, 'ACTIVO'),
    (9, 3, 'BAQ-PES-01', 'PESADO', 300.00, 'ACTIVO'),
    (10, 4, 'MED-SEC-01', 'SECO', 500.00, 'ACTIVO'),
    (11, 4, 'MED-REF-01', 'REFRIGERADO', 130.00, 'ACTIVO'),
    (12, 4, 'MED-PES-01', 'PESADO', 400.00, 'ACTIVO'),
    (13, 5, 'CED-SEC-A1', 'SECO', 3000.00, 'ACTIVO'),
    (14, 5, 'CED-SEC-A2', 'SECO', 3000.00, 'ACTIVO'),
    (15, 5, 'CED-REF-R1', 'REFRIGERADO', 1200.00, 'ACTIVO'),
    (16, 5, 'CED-PES-P1', 'PESADO', 2500.00, 'ACTIVO'),
    (17, 6, 'CED-DSP-01', 'SECO', 1800.00, 'ACTIVO'),
    (18, 7, 'CED-CUA-01', 'CUARENTENA', 1000.00, 'ACTIVO')
    ON CONFLICT (id_ubicacion) DO NOTHING;
    SELECT setval('infraestructura.ubicaciones_almacen_id_ubicacion_seq', GREATEST(COALESCE((SELECT MAX(id_ubicacion) FROM infraestructura.ubicaciones_almacen), 1), 18), true);
    $remote_inf$
);

-- A.2 Catálogo
SELECT dblink_exec(
    public.dblink_conn_catalogo(),
    $remote_cat$
    INSERT INTO catalogo.paises (id_pais, codigo_iso, nombre, moneda_oficial, estado) VALUES
    (1, 'COL', 'Colombia', 'COP', 'ACTIVO'),
    (2, 'USA', 'Estados Unidos', 'USD', 'ACTIVO'),
    (3, 'CHN', 'China', 'CNY', 'ACTIVO'),
    (4, 'DEU', 'Alemania', 'EUR', 'ACTIVO'),
    (5, 'MEX', 'México', 'MXN', 'ACTIVO'),
    (6, 'BRA', 'Brasil', 'BRL', 'ACTIVO'),
    (7, 'ESP', 'España', 'EUR', 'ACTIVO'),
    (8, 'JPN', 'Japón', 'JPY', 'ACTIVO'),
    (9, 'ITA', 'Italia', 'EUR', 'ACTIVO'),
    (10, 'CHL', 'Chile', 'CLP', 'ACTIVO')
    ON CONFLICT (id_pais) DO NOTHING;
    SELECT setval('catalogo.paises_id_pais_seq', GREATEST(COALESCE((SELECT MAX(id_pais) FROM catalogo.paises), 1), 10), true);

    INSERT INTO catalogo.categorias (id_categoria, nombre, descripcion, estado) VALUES
    (1, 'Tecnología y Cómputo', 'Equipos informáticos, periféricos y accesorios digitales', 'ACTIVO'),
    (2, 'Electrodomésticos y Hogar', 'Aparatos electrónicos y soluciones para el hogar y cocina', 'ACTIVO'),
    (3, 'Ferretería y Construcción', 'Herramientas manuales, eléctricas e insumos de ferretería', 'ACTIVO'),
    (4, 'Alimentos y Bebidas', 'Abarrotes no perecederos, bebidas y suministros de despensa', 'ACTIVO'),
    (5, 'Cuidado Personal y Belleza', 'Productos cosméticos, higiene y cuidado de la salud', 'ACTIVO')
    ON CONFLICT (id_categoria) DO NOTHING;
    SELECT setval('catalogo.categorias_id_categoria_seq', GREATEST(COALESCE((SELECT MAX(id_categoria) FROM catalogo.categorias), 1), 5), true);

    INSERT INTO catalogo.productos (id_producto, sku, nombre, id_categoria, unidad_medida, precio_lista, origen_comercial, estado) VALUES
    (1, 'SKU-01-001', 'Portátil Pro 15.6 Core i7 16GB', 1, 'UNIDAD', 3800000.00, 'IMPORTADO', 'ACTIVO'),
    (2, 'SKU-01-002', 'Monitor Gamer IPS 27 165Hz', 1, 'UNIDAD', 1250000.00, 'IMPORTADO', 'ACTIVO'),
    (3, 'SKU-01-003', 'Teclado Mecánico RGB Switch Blue', 1, 'UNIDAD', 280000.00, 'IMPORTADO', 'ACTIVO'),
    (4, 'SKU-01-004', 'Mouse Inalámbrico Ergonómico 4000DPI', 1, 'UNIDAD', 150000.00, 'IMPORTADO', 'ACTIVO'),
    (5, 'SKU-01-005', 'Disco Sólido SSD 1TB NVMe Gen4', 1, 'UNIDAD', 420000.00, 'IMPORTADO', 'ACTIVO'),
    (6, 'SKU-01-006', 'Memoria RAM DDR4 16GB 3200MHz', 1, 'UNIDAD', 220000.00, 'IMPORTADO', 'ACTIVO'),
    (7, 'SKU-01-007', 'Router WiFi 6 AX3000 Dual Band', 1, 'UNIDAD', 390000.00, 'IMPORTADO', 'ACTIVO'),
    (8, 'SKU-01-008', 'Impresora Multifuncional Tanque Tinta', 1, 'UNIDAD', 980000.00, 'IMPORTADO', 'ACTIVO'),
    (9, 'SKU-01-009', 'Tablet 10 Pulgadas Octa-Core 64GB', 1, 'UNIDAD', 750000.00, 'IMPORTADO', 'ACTIVO'),
    (10, 'SKU-01-010', 'Auriculares Bluetooth Cancelación Ruido', 1, 'UNIDAD', 340000.00, 'IMPORTADO', 'ACTIVO'),
    (11, 'SKU-01-011', 'Cámara Web 4K Ultra HD con Micrófono', 1, 'UNIDAD', 290000.00, 'NACIONAL', 'ACTIVO'),
    (12, 'SKU-01-012', 'Hub USB-C 8 en 1 Aluminio', 1, 'UNIDAD', 180000.00, 'NACIONAL', 'ACTIVO'),
    (13, 'SKU-01-013', 'Cargador Rápido GaN 65W Triple Puerto', 1, 'UNIDAD', 160000.00, 'NACIONAL', 'ACTIVO'),
    (14, 'SKU-01-014', 'Cable HDMI 2.1 Ultra Alta Velocidad 8K 3m', 1, 'UNIDAD', 65000.00, 'NACIONAL', 'ACTIVO'),
    (15, 'SKU-01-015', 'Soporte Plegable Aluminio para Laptop', 1, 'UNIDAD', 85000.00, 'NACIONAL', 'ACTIVO'),
    (16, 'SKU-01-016', 'Batería Portátil Powerbank 20000mAh', 1, 'UNIDAD', 190000.00, 'NACIONAL', 'ACTIVO'),
    (17, 'SKU-02-001', 'Nevera No Frost 380 Litros Inverter', 2, 'UNIDAD', 2600000.00, 'IMPORTADO', 'ACTIVO'),
    (18, 'SKU-02-002', 'Lavadora Automática Carga Superior 18Kg', 2, 'UNIDAD', 1950000.00, 'IMPORTADO', 'ACTIVO'),
    (19, 'SKU-02-003', 'Horno Microondas Digital 25L Grill', 2, 'UNIDAD', 490000.00, 'IMPORTADO', 'ACTIVO'),
    (20, 'SKU-02-004', 'Licuadora Industrial Vaso Vidrio 1200W', 2, 'UNIDAD', 320000.00, 'IMPORTADO', 'ACTIVO'),
    (21, 'SKU-02-005', 'Cafetera Espresso Automática Barista 15Bar', 2, 'UNIDAD', 890000.00, 'IMPORTADO', 'ACTIVO'),
    (22, 'SKU-02-006', 'Aspiradora Robot Navegación Láser WiFi', 2, 'UNIDAD', 1150000.00, 'IMPORTADO', 'ACTIVO'),
    (23, 'SKU-02-007', 'Ventilador de Torre Digital Silencioso', 2, 'UNIDAD', 260000.00, 'IMPORTADO', 'ACTIVO'),
    (24, 'SKU-02-008', 'Freidora de Aire Digital sin Aceite 5.5L', 2, 'UNIDAD', 380000.00, 'IMPORTADO', 'ACTIVO'),
    (25, 'SKU-02-009', 'Plancha a Vapor Suela Cerámica Antiadherente', 2, 'UNIDAD', 140000.00, 'NACIONAL', 'ACTIVO'),
    (26, 'SKU-02-010', 'Olla Arrocera Multifunción con Vaporera 10T', 2, 'UNIDAD', 160000.00, 'NACIONAL', 'ACTIVO'),
    (27, 'SKU-02-011', 'Batidora de Pedestal 6 Velocidades Bowl Acero', 2, 'UNIDAD', 450000.00, 'NACIONAL', 'ACTIVO'),
    (28, 'SKU-02-012', 'Sanduchera Doble Grill Placas Teflón', 2, 'UNIDAD', 110000.00, 'NACIONAL', 'ACTIVO'),
    (29, 'SKU-02-013', 'Horno Tostador Eléctrico Convección 32L', 2, 'UNIDAD', 360000.00, 'NACIONAL', 'ACTIVO'),
    (30, 'SKU-02-014', 'Calentador Eléctrico de Paso Instantáneo 12kW', 2, 'UNIDAD', 620000.00, 'NACIONAL', 'ACTIVO'),
    (31, 'SKU-02-015', 'Purificador de Aire Filtro HEPA Silencioso', 2, 'UNIDAD', 540000.00, 'NACIONAL', 'ACTIVO'),
    (32, 'SKU-02-016', 'Dispensador de Agua Eléctrico Frío y Caliente', 2, 'UNIDAD', 410000.00, 'NACIONAL', 'ACTIVO'),
    (33, 'SKU-03-001', 'Taladro Percutor Industrial 1/2 850W', 3, 'UNIDAD', 310000.00, 'IMPORTADO', 'ACTIVO'),
    (34, 'SKU-03-002', 'Pulidora Angular 4-1/2 Pulgadas 900W', 3, 'UNIDAD', 270000.00, 'IMPORTADO', 'ACTIVO'),
    (35, 'SKU-03-003', 'Sierra Circular de Mano 7-1/4 1800W', 3, 'UNIDAD', 420000.00, 'IMPORTADO', 'ACTIVO'),
    (36, 'SKU-03-004', 'Juego de Herramientas Mecánicas 120 Piezas', 3, 'UNIDAD', 380000.00, 'IMPORTADO', 'ACTIVO'),
    (37, 'SKU-03-005', 'Compresor de Aire Portátil 50 Litros 2HP', 3, 'UNIDAD', 790000.00, 'IMPORTADO', 'ACTIVO'),
    (38, 'SKU-03-006', 'Soldador Inverter Electrónico MMA 200A', 3, 'UNIDAD', 580000.00, 'IMPORTADO', 'ACTIVO'),
    (39, 'SKU-03-007', 'Nivel Láser Cruz Autonivelante 30 Metros', 3, 'UNIDAD', 260000.00, 'NACIONAL', 'ACTIVO'),
    (40, 'SKU-03-008', 'Caja Organizadora de Herramientas Metálica', 3, 'UNIDAD', 150000.00, 'NACIONAL', 'ACTIVO'),
    (41, 'SKU-03-009', 'Escalera de Aluminio Tipo Tijera 6 Pasos', 3, 'UNIDAD', 320000.00, 'NACIONAL', 'ACTIVO'),
    (42, 'SKU-03-010', 'Hidrolavadora Alta Presión 1800 PSI Auto-Stop', 3, 'UNIDAD', 490000.00, 'NACIONAL', 'ACTIVO'),
    (43, 'SKU-03-011', 'Juego de Llaves Combinadas Cromo Vanadio 14P', 3, 'UNIDAD', 180000.00, 'NACIONAL', 'ACTIVO'),
    (44, 'SKU-03-012', 'Pistola de Calor Eléctrica 2000W Boquillas', 3, 'UNIDAD', 140000.00, 'NACIONAL', 'ACTIVO'),
    (45, 'SKU-03-013', 'Cepillo Eléctrico para Madera 600W Cuchillas', 3, 'UNIDAD', 310000.00, 'NACIONAL', 'ACTIVO'),
    (46, 'SKU-03-014', 'Lijadora Orbital Eléctrica 1/4 Pliego 240W', 3, 'UNIDAD', 160000.00, 'NACIONAL', 'ACTIVO'),
    (47, 'SKU-03-015', 'Juego de Brocas Multimaterial Titanio 25 Pzas', 3, 'UNIDAD', 95000.00, 'NACIONAL', 'ACTIVO'),
    (48, 'SKU-03-016', 'Linterna LED Recargable Alta Potencia Taller', 3, 'UNIDAD', 75000.00, 'NACIONAL', 'ACTIVO'),
    (49, 'SKU-04-001', 'Café Especial Gourmet de Origen 500g', 4, 'CAJA', 240000.00, 'NACIONAL', 'ACTIVO'),
    (50, 'SKU-04-002', 'Aceite de Oliva Extra Virgen Importado 1L', 4, 'CAJA', 380000.00, 'IMPORTADO', 'ACTIVO'),
    (51, 'SKU-04-003', 'Arroz Premium Selección Especial Saco 50Kg', 4, 'CAJA', 195000.00, 'NACIONAL', 'ACTIVO'),
    (52, 'SKU-04-004', 'Atún Lomitos en Aceite de Girasol Caja x24', 4, 'CAJA', 168000.00, 'NACIONAL', 'ACTIVO'),
    (53, 'SKU-04-005', 'Pasta Italiana Spaghetti Tradicional Caja x20', 4, 'CAJA', 110000.00, 'IMPORTADO', 'ACTIVO'),
    (54, 'SKU-04-006', 'Avena en Hojuelas Integral Granel Bulto 25Kg', 4, 'CAJA', 135000.00, 'NACIONAL', 'ACTIVO'),
    (55, 'SKU-04-007', 'Miel Pura de Abejas Campesina Caja x12', 4, 'CAJA', 220000.00, 'NACIONAL', 'ACTIVO'),
    (56, 'SKU-04-008', 'Chocolate Amargo Repostería 70% Caja x10', 4, 'CAJA', 180000.00, 'NACIONAL', 'ACTIVO'),
    (57, 'SKU-04-009', 'Vino Tinto Gran Reserva Valle Central Caja x6', 4, 'CAJA', 360000.00, 'IMPORTADO', 'ACTIVO'),
    (58, 'SKU-04-010', 'Galletas Integrales de Avena y Miel Caja x24', 4, 'CAJA', 96000.00, 'NACIONAL', 'ACTIVO'),
    (59, 'SKU-04-011', 'Quinua Real Orgánica Selección Saco 25Kg', 4, 'CAJA', 210000.00, 'NACIONAL', 'ACTIVO'),
    (60, 'SKU-04-012', 'Leche de Almendras Orgánica Sin Azúcar x12L', 4, 'CAJA', 144000.00, 'NACIONAL', 'ACTIVO'),
    (61, 'SKU-04-013', 'Té Verde Orgánico Matcha Imperial Caja x10', 4, 'CAJA', 260000.00, 'IMPORTADO', 'ACTIVO'),
    (62, 'SKU-04-014', 'Salsa de Soya Fermentada Tradicional x12', 4, 'CAJA', 130000.00, 'NACIONAL', 'ACTIVO'),
    (63, 'SKU-04-015', 'Mezcla Frutos Secos y Semillas Bulto 10Kg', 4, 'CAJA', 280000.00, 'NACIONAL', 'ACTIVO'),
    (64, 'SKU-04-016', 'Panela Orgánica Pulverizada Granel 20Kg', 4, 'CAJA', 95000.00, 'NACIONAL', 'ACTIVO'),
    (65, 'SKU-05-001', 'Shampoo Reparación Capilar Queratina 750ml', 5, 'UNIDAD', 42000.00, 'NACIONAL', 'ACTIVO'),
    (66, 'SKU-05-002', 'Crema Facial Antiedad Ácido Hialurónico 50g', 5, 'UNIDAD', 89000.00, 'IMPORTADO', 'ACTIVO'),
    (67, 'SKU-05-003', 'Protector Solar Toque Seco FPS 50+ 150ml', 5, 'UNIDAD', 78000.00, 'NACIONAL', 'ACTIVO'),
    (68, 'SKU-05-004', 'Jabón Líquido Antibacterial Hidratante Galón', 5, 'UNIDAD', 38000.00, 'NACIONAL', 'ACTIVO'),
    (69, 'SKU-05-005', 'Cepillo Dental Eléctrico Recargable Sonic', 5, 'UNIDAD', 185000.00, 'IMPORTADO', 'ACTIVO'),
    (70, 'SKU-05-006', 'Serum Facial Vitamina C Iluminador 30ml', 5, 'UNIDAD', 68000.00, 'NACIONAL', 'ACTIVO'),
    (71, 'SKU-05-007', 'Acondicionador Restauración Total Argán 750ml', 5, 'UNIDAD', 39000.00, 'NACIONAL', 'ACTIVO'),
    (72, 'SKU-05-008', 'Gel Antibacterial con Glicerina Galón 4L', 5, 'UNIDAD', 45000.00, 'NACIONAL', 'ACTIVO'),
    (73, 'SKU-05-009', 'Pasta Dental Blanqueadora Libre Flúor 100g', 5, 'UNIDAD', 18000.00, 'NACIONAL', 'ACTIVO'),
    (74, 'SKU-05-010', 'Enjuague Bucal Cero Alcohol Menta 1000ml', 5, 'UNIDAD', 26000.00, 'NACIONAL', 'ACTIVO'),
    (75, 'SKU-05-011', 'Exfoliante Corporal Café y Nuez 300g', 5, 'UNIDAD', 35000.00, 'NACIONAL', 'ACTIVO'),
    (76, 'SKU-05-012', 'Mascarilla Facial Purificante Arcilla Negra', 5, 'UNIDAD', 29000.00, 'NACIONAL', 'ACTIVO'),
    (77, 'SKU-05-013', 'Desodorante Antitranspirante Clínico 48h', 5, 'UNIDAD', 32000.00, 'NACIONAL', 'ACTIVO'),
    (78, 'SKU-05-014', 'Crema Humectante Corporal Almendras 1000ml', 5, 'UNIDAD', 46000.00, 'NACIONAL', 'DESCONTINUADO'),
    (79, 'SKU-05-015', 'Loción Hidratante Corporal Manzanilla 500ml', 5, 'UNIDAD', 27000.00, 'NACIONAL', 'DESCONTINUADO'),
    (80, 'SKU-05-016', 'Aceite Esencial Puro Lavanda Relajante 15ml', 5, 'UNIDAD', 52000.00, 'NACIONAL', 'ACTIVO')
    ON CONFLICT (id_producto) DO NOTHING;
    SELECT setval('catalogo.productos_id_producto_seq', GREATEST(COALESCE((SELECT MAX(id_producto) FROM catalogo.productos), 1), 80), true);

    INSERT INTO catalogo.productos_importacion (id_producto, id_pais_origen, partida_arancelaria, porcentaje_arancel) VALUES
    (1, 2, '8471.30.00', 5.00), (2, 3, '8528.52.00', 10.00), (3, 3, '8471.60.20', 10.00), (4, 3, '8471.60.90', 5.00),
    (5, 2, '8471.70.00', 5.00), (6, 8, '8473.30.00', 5.00), (7, 3, '8517.62.00', 10.00), (8, 8, '8443.31.00', 10.00),
    (9, 3, '8471.30.10', 10.00), (10, 2, '8518.30.00', 15.00), (17, 4, '8418.10.00', 15.00), (18, 2, '8450.11.00', 15.00),
    (19, 3, '8516.50.00', 15.00), (20, 2, '8509.40.10', 15.00), (21, 9, '8516.71.00', 15.00), (22, 3, '8508.11.00', 15.00),
    (23, 3, '8414.51.00', 10.00), (24, 3, '8516.79.00', 15.00), (33, 4, '8467.21.00', 10.00), (34, 4, '8467.29.00', 10.00),
    (35, 2, '8467.22.00', 10.00), (36, 3, '8206.00.00', 10.00), (37, 9, '8414.80.22', 10.00), (38, 4, '8515.39.00', 10.00),
    (50, 7, '1509.10.00', 15.00), (53, 9, '1902.19.00', 15.00), (57, 10, '2204.21.00', 20.00), (61, 8, '0902.10.00', 10.00),
    (66, 7, '3304.99.00', 15.00), (69, 4, '8509.80.00', 10.00)
    ON CONFLICT (id_producto) DO NOTHING;
    $remote_cat$
);

-- A.3 Identidad (conectándose por dblink a infraestructura)
SELECT dblink_exec(
    public.dblink_conn_identidad(),
    $remote_id$
    CREATE EXTENSION IF NOT EXISTS dblink;
    SET search_path TO public, extensions;

    WITH sedes_remotas AS (
        SELECT id_sede
        FROM dblink(
            $conn_inf$host=db.<PROJECT_REF_INFRAESTRUCTURA>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$conn_inf$,
            'SELECT id_sede FROM infraestructura.sedes'
        ) AS s(id_sede INT)
    ),
    datos_empleados(id_empleado, id_sede, num_documento, nombre_completo, cargo, correo, estado) AS (
        VALUES
        (1, 1, '80123401', 'Carlos Mario Gómez Ortiz', 'Gerente Regional Bogotá', 'cgomez@empresa.com.co', 'ACTIVO'),
        (2, 1, '52194802', 'Andrea Carolina Restrepo Mesa', 'Jefe Almacén Bogotá', 'arestrepo@empresa.com.co', 'ACTIVO'),
        (3, 1, '10182903', 'Felipe Andrés Torres Peña', 'Ejecutivo de Ventas Bogotá', 'ftorres@empresa.com.co', 'ACTIVO'),
        (4, 1, '10204904', 'Laura Daniela Rojas Silva', 'Ejecutiva de Ventas Bogotá', 'lrojas@empresa.com.co', 'ACTIVO'),
        (5, 1, '79482005', 'Juan Pablo Vargas Niño', 'Comprador Especialista Bogotá', 'jvargas@empresa.com.co', 'ACTIVO'),
        (6, 2, '16789006', 'Ricardo Silva Ortiz', 'Gerente Regional Cali', 'rsilva@empresa.com.co', 'ACTIVO'),
        (7, 2, '31456707', 'Marcela Patricia Duque Castro', 'Jefe Almacén Cali', 'mduque@empresa.com.co', 'ACTIVO'),
        (8, 2, '11442908', 'Camilo Ernesto Peña Vidal', 'Ejecutivo de Ventas Cali', 'cpena@empresa.com.co', 'ACTIVO'),
        (9, 3, '72345609', 'Gustavo Adolfo Blanco Meza', 'Gerente Regional Barranquilla', 'gblanco@empresa.com.co', 'ACTIVO'),
        (10, 3, '32890110', 'Tatiana Paola Morales Soto', 'Jefe Almacén Barranquilla', 'tmorales@empresa.com.co', 'ACTIVO'),
        (11, 3, '10452911', 'Sandra Milena Castro Ruiz', 'Ejecutiva de Ventas Barranquilla', 'scastro@empresa.com.co', 'ACTIVO'),
        (12, 4, '71234512', 'Alejandro Zuluaga Mesa', 'Gerente Regional Medellín', 'azuluaga@empresa.com.co', 'ACTIVO'),
        (13, 4, '43567813', 'Paula Andrea Echeverri Hoyos', 'Jefe Almacén Medellín', 'pecheverri@empresa.com.co', 'ACTIVO'),
        (14, 4, '10372914', 'Mateo David Londoño Vélez', 'Ejecutivo de Ventas Medellín', 'mlondono@empresa.com.co', 'ACTIVO'),
        (15, 4, '10364915', 'Valentina Ríos Henao', 'Ejecutiva de Ventas Medellín', 'vrios@empresa.com.co', 'ACTIVO'),
        (16, 5, '19876516', 'Roberto Carlos Mendoza Pardo', 'Director General Operaciones CEDI', 'rmendoza@empresa.com.co', 'ACTIVO'),
        (17, 5, '79345617', 'Oscar Javier Benítez Leal', 'Director Nacional Compras CEDI', 'obenitez@empresa.com.co', 'ACTIVO'),
        (18, 5, '52890118', 'Diana Marcela Cárdenas Gil', 'Auditora Líder Corporativa', 'dcardenas@empresa.com.co', 'ACTIVO'),
        (19, 5, '80456719', 'Jorge Eliecer Ospina Cruz', 'Auditor Senior de Procesos', 'jospina@empresa.com.co', 'ACTIVO'),
        (20, 5, '10152920', 'Diego Fernando Marín Lozano', 'Jefe Logística y Distribución CEDI', 'dmarin@empresa.com.co', 'ACTIVO')
    )
    INSERT INTO identidad.empleados (id_empleado, id_sede, num_documento, nombre_completo, cargo, correo, estado)
    SELECT d.id_empleado, s.id_sede, d.num_documento, d.nombre_completo, d.cargo, d.correo, d.estado::identidad.estado_empleado_enum
    FROM datos_empleados d
    JOIN sedes_remotas s ON s.id_sede = d.id_sede
    ON CONFLICT (id_empleado) DO NOTHING;
    SELECT setval('identidad.empleados_id_empleado_seq', GREATEST(COALESCE((SELECT MAX(id_empleado) FROM identidad.empleados), 1), 20), true);

    INSERT INTO identidad.usuarios (id_usuario, id_empleado, nombre_usuario, password_hash, rol, estado) VALUES
    (1, 1, 'admin_carlos', 'scrypt:32768:8:1$saltedhash$pass1', 'ADMINISTRADOR', 'ACTIVO'),
    (2, 2, 'inv_andrea', 'scrypt:32768:8:1$saltedhash$pass2', 'RESPONSABLE_INVENTARIO', 'ACTIVO'),
    (3, 3, 'vend_felipe', 'scrypt:32768:8:1$saltedhash$pass3', 'VENDEDOR', 'ACTIVO'),
    (4, 4, 'vend_laura', 'scrypt:32768:8:1$saltedhash$pass4', 'VENDEDOR', 'ACTIVO'),
    (5, 5, 'comp_juan', 'scrypt:32768:8:1$saltedhash$pass5', 'RESPONSABLE_COMPRAS', 'ACTIVO'),
    (6, 6, 'ger_ricardo', 'scrypt:32768:8:1$saltedhash$pass6', 'GERENCIA', 'ACTIVO'),
    (7, 7, 'inv_marcela', 'scrypt:32768:8:1$saltedhash$pass7', 'RESPONSABLE_INVENTARIO', 'ACTIVO'),
    (8, 8, 'vend_camilo', 'scrypt:32768:8:1$saltedhash$pass8', 'VENDEDOR', 'ACTIVO'),
    (9, 9, 'ger_gustavo', 'scrypt:32768:8:1$saltedhash$pass9', 'GERENCIA', 'ACTIVO'),
    (10, 10, 'inv_tatiana', 'scrypt:32768:8:1$saltedhash$pass10', 'RESPONSABLE_INVENTARIO', 'ACTIVO'),
    (11, 11, 'vend_sandra', 'scrypt:32768:8:1$saltedhash$pass11', 'VENDEDOR', 'ACTIVO'),
    (12, 12, 'ger_alejandro', 'scrypt:32768:8:1$saltedhash$pass12', 'GERENCIA', 'ACTIVO'),
    (13, 13, 'inv_paula', 'scrypt:32768:8:1$saltedhash$pass13', 'RESPONSABLE_INVENTARIO', 'ACTIVO'),
    (14, 14, 'vend_mateo', 'scrypt:32768:8:1$saltedhash$pass14', 'VENDEDOR', 'ACTIVO'),
    (15, 15, 'vend_valentina', 'scrypt:32768:8:1$saltedhash$pass15', 'VENDEDOR', 'ACTIVO'),
    (16, 16, 'admin_roberto', 'scrypt:32768:8:1$saltedhash$pass16', 'ADMINISTRADOR', 'ACTIVO'),
    (17, 17, 'comp_oscar', 'scrypt:32768:8:1$saltedhash$pass17', 'RESPONSABLE_COMPRAS', 'ACTIVO'),
    (18, 18, 'audit_diana', 'scrypt:32768:8:1$saltedhash$pass18', 'AUDITOR', 'ACTIVO'),
    (19, 19, 'audit_jorge', 'scrypt:32768:8:1$saltedhash$pass19', 'AUDITOR', 'ACTIVO'),
    (20, 20, 'inv_diego', 'scrypt:32768:8:1$saltedhash$pass20', 'RESPONSABLE_INVENTARIO', 'ACTIVO')
    ON CONFLICT (id_usuario) DO NOTHING;
    SELECT setval('identidad.usuarios_id_usuario_seq', GREATEST(COALESCE((SELECT MAX(id_usuario) FROM identidad.usuarios), 1), 20), true);
    $remote_id$
);

-- A.4 Terceros (conectándose por dblink a catalogo)
SELECT dblink_exec(
    public.dblink_conn_terceros(),
    $remote_ter$
    CREATE EXTENSION IF NOT EXISTS dblink;
    SET search_path TO public, extensions;

    INSERT INTO terceros.segmentos_cliente (id_segmento, nombre_segmento, porcentaje_descuento_base, dias_plazo_maximo, estado) VALUES
    (1, 'MINORISTA', 0.00, 0, 'ACTIVO'),
    (2, 'MAYORISTA', 10.00, 30, 'ACTIVO'),
    (3, 'CORPORATIVO', 15.00, 45, 'ACTIVO'),
    (4, 'DISTRIBUIDOR', 20.00, 60, 'ACTIVO')
    ON CONFLICT (id_segmento) DO NOTHING;
    SELECT setval('terceros.segmentos_cliente_id_segmento_seq', GREATEST(COALESCE((SELECT MAX(id_segmento) FROM terceros.segmentos_cliente), 1), 4), true);

    WITH paises_remotos AS (
        SELECT id_pais
        FROM dblink(
            $conn_cat1$host=db.<PROJECT_REF_CATALOGO>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$conn_cat1$,
            'SELECT id_pais FROM catalogo.paises'
        ) AS p(id_pais INT)
    ),
    datos_proveedores(id_proveedor, identificacion, razon_social, id_pais, ciudad, correo, telefono, estado) AS (
        VALUES
        (1, '900123456-1', 'Distribuciones Tecnológicas Andinas S.A.S.', 1, 'Bogotá', 'contacto@tecnolandina.com', '6013201100', 'ACTIVO'),
        (2, '900234567-2', 'Importadora Global Electrónica S.A.', 1, 'Medellín', 'ventas@globalelectronica.co', '6042102200', 'ACTIVO'),
        (3, '900345678-3', 'Ferretería y Herramientas de Colombia S.A.S.', 1, 'Cali', 'comercial@ferrecolombia.com', '6025553300', 'ACTIVO'),
        (4, '900456789-4', 'Agroindustrias y Alimentos del Valle S.A.', 1, 'Palmira', 'pedidos@agrovalle.com.co', '6022704400', 'ACTIVO'),
        (5, '900567890-5', 'Cosméticos y Salud Natural Laboratorios S.A.S.', 1, 'Barranquilla', 'info@saludnatural.com', '6053805500', 'ACTIVO'),
        (6, 'US-88392019', 'Apex Tech Solutions LLC', 2, 'Miami', 'supply@apextech.com', '+13055551234', 'ACTIVO'),
        (7, 'CN-99482011', 'Shenzhen Hardware & Digital Ltd.', 3, 'Shenzhen', 'export@szhardware.cn', '+86755888801', 'ACTIVO'),
        (8, 'DE-44920192', 'Werkzeuge Werkstatt GmbH', 4, 'Stuttgart', 'sales@werkstatt.de', '+4971155502', 'ACTIVO'),
        (9, 'MX-77382910', 'Alimentos Selectos Mexicanos S.A. de C.V.', 5, 'Guadalajara', 'ventas@alimentosmex.mx', '+5233366603', 'ACTIVO'),
        (10, 'BR-55928172', 'Beleza e Cuidados Naturais do Brasil Ltda', 6, 'São Paulo', 'atendimento@belezanatural.br', '+5511300004', 'ACTIVO')
    )
    INSERT INTO terceros.proveedores (id_proveedor, identificacion, razon_social, id_pais, ciudad, correo, telefono, estado)
    SELECT d.id_proveedor, d.identificacion, d.razon_social, p.id_pais, d.ciudad, d.correo, d.telefono, d.estado::terceros.estado_general_enum
    FROM datos_proveedores d
    JOIN paises_remotos p ON p.id_pais = d.id_pais
    ON CONFLICT (id_proveedor) DO NOTHING;
    SELECT setval('terceros.proveedores_id_proveedor_seq', GREATEST(COALESCE((SELECT MAX(id_proveedor) FROM terceros.proveedores), 1), 10), true);

    INSERT INTO terceros.producto_proveedor (id_producto, id_proveedor, costo_referencia, plazo_entrega_dias, estado)
    SELECT p.id_producto,
           CASE p.id_categoria WHEN 1 THEN 1 WHEN 2 THEN 2 WHEN 3 THEN 3 WHEN 4 THEN 4 ELSE 5 END,
           ROUND(p.precio_lista * 0.65, 2), 5, 'ACTIVO'
    FROM dblink(
        $conn_cat2$host=db.<PROJECT_REF_CATALOGO>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$conn_cat2$,
        'SELECT id_producto, id_categoria, precio_lista, origen_comercial::text FROM catalogo.productos'
    ) AS p(id_producto INT, id_categoria INT, precio_lista NUMERIC(12,2), origen_comercial TEXT)
    ON CONFLICT (id_producto, id_proveedor) DO NOTHING;

    INSERT INTO terceros.producto_proveedor (id_producto, id_proveedor, costo_referencia, plazo_entrega_dias, estado)
    SELECT p.id_producto,
           CASE p.id_categoria WHEN 1 THEN 6 WHEN 2 THEN 7 WHEN 3 THEN 8 WHEN 4 THEN 9 ELSE 10 END,
           ROUND(p.precio_lista * 0.52, 2), 30, 'ACTIVO'
    FROM dblink(
        $conn_cat3$host=db.<PROJECT_REF_CATALOGO>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$conn_cat3$,
        'SELECT id_producto, id_categoria, precio_lista, origen_comercial::text FROM catalogo.productos'
    ) AS p(id_producto INT, id_categoria INT, precio_lista NUMERIC(12,2), origen_comercial TEXT)
    WHERE p.origen_comercial = 'IMPORTADO'
    ON CONFLICT (id_producto, id_proveedor) DO NOTHING;

    INSERT INTO terceros.clientes (id_cliente, id_segmento, tipo_documento, num_documento, nombre_completo, correo, telefono, ambito_cliente, cupo_credito, estado)
    SELECT i,
           ((i % 4) + 1),
           CASE WHEN i <= 85 THEN (CASE WHEN i % 2 = 0 THEN 'NIT'::terceros.tipo_documento_enum ELSE 'CC'::terceros.tipo_documento_enum END) ELSE 'TAX_ID'::terceros.tipo_documento_enum END,
           CASE WHEN i <= 85 THEN '900' || LPAD(i::text, 6, '0') || '-1' ELSE 'INT-TAX-' || (1000 + i)::text END,
           CASE WHEN i <= 85 THEN 'Comercializadora y Distribuciones Cliente ' || i ELSE 'Global Trading Corporation Partner ' || i || ' Inc.' END,
           'contacto_cliente_' || i || '@empresa' || i || '.com',
           CASE WHEN i <= 85 THEN '310' || LPAD(i::text, 7, '4') ELSE '+1800' || LPAD(i::text, 6, '9') END,
           CASE WHEN i <= 85 THEN 'NACIONAL'::terceros.ambito_cliente_enum ELSE 'INTERNACIONAL'::terceros.ambito_cliente_enum END,
           CASE WHEN (i % 4) = 0 THEN 0.00 ELSE (i * 1000000.00) END,
           'ACTIVO'
    FROM generate_series(1, 100) AS i
    ON CONFLICT (id_cliente) DO NOTHING;
    SELECT setval('terceros.clientes_id_cliente_seq', GREATEST(COALESCE((SELECT MAX(id_cliente) FROM terceros.clientes), 1), 100), true);

    WITH paises_remotos AS (
        SELECT id_pais
        FROM dblink(
            $conn_cat4$host=db.<PROJECT_REF_CATALOGO>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$conn_cat4$,
            'SELECT id_pais FROM catalogo.paises'
        ) AS p(id_pais INT)
    )
    INSERT INTO terceros.clientes_internacionales (id_cliente, id_pais_residencia, codigo_tax_id, incoterm_habitual, exento_impuestos)
    SELECT i,
           p.id_pais,
           'INT-TAX-' || (1000 + i)::text,
           CASE WHEN i % 3 = 0 THEN 'FOB'::terceros.incoterm_enum WHEN i % 3 = 1 THEN 'CIF'::terceros.incoterm_enum ELSE 'DAP'::terceros.incoterm_enum END,
           TRUE
    FROM generate_series(86, 100) AS i
    JOIN paises_remotos p ON p.id_pais = ((i % 8) + 2)
    ON CONFLICT (id_cliente) DO NOTHING;

    INSERT INTO terceros.direcciones_cliente (id_direccion, id_cliente, ciudad, direccion_entrega, nombre_sucursal, es_principal, estado)
    SELECT ('018f0000-0001-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid,
           i,
           CASE WHEN i % 4 = 1 THEN 'Bogotá' WHEN i % 4 = 2 THEN 'Cali' WHEN i % 4 = 3 THEN 'Barranquilla' ELSE 'Medellín' END,
           'Zona Industrial Mz ' || (i % 20 + 1) || ' Bodega ' || (i % 50 + 1),
           'Sede Principal Operaciones',
           TRUE,
           'ACTIVO'
    FROM generate_series(1, 100) AS i
    ON CONFLICT (id_direccion) DO NOTHING;

    INSERT INTO terceros.direcciones_cliente (id_direccion, id_cliente, ciudad, direccion_entrega, nombre_sucursal, es_principal, estado)
    SELECT ('018f0000-0001-7000-8000-' || LPAD(TO_HEX(100 + i), 12, '0'))::uuid,
           i,
           CASE WHEN i % 2 = 0 THEN 'Cali' ELSE 'Medellín' END,
           'Parque Logístico del Sur Lote ' || i,
           'Sucursal Regional Despachos',
           FALSE,
           'ACTIVO'
    FROM generate_series(1, 20) AS i
    ON CONFLICT (id_direccion) DO NOTHING;
    $remote_ter$
);


-- ============================================================================
-- PASO B: COMPLETAR LOS 342 DESPACHOS FALTANTES EN 'transporte'
-- (Origen exacto de los errores FK 23503 en inventarios y compras)
-- ============================================================================
SELECT dblink_exec(
    public.dblink_conn_transporte(),
    $remote_trp$
    INSERT INTO transporte.empresas_transporte (id_transportadora, identificacion, razon_social, telefono, correo, es_flota_propia, estado) VALUES
    (1, '900555111-1', 'Flota Logística Interna CEDI S.A.S.', '6018251100', 'logistica@cedifunza.co', TRUE, 'ACTIVO'),
    (2, '860012345-2', 'Servientrega Logística y Envíos S.A.', '6017700200', 'corporativo@servientrega.com', FALSE, 'ACTIVO'),
    (3, '890900123-3', 'Coordinadora Mercantil Transportes S.A.', '6044480300', 'carga@coordinadora.com', FALSE, 'ACTIVO'),
    (4, '860032901-4', 'Envía Colvanes Servicios Nacionales S.A.S.', '6014230400', 'operaciones@enviacolvanes.com', FALSE, 'ACTIVO')
    ON CONFLICT (id_transportadora) DO NOTHING;
    SELECT setval('transporte.empresas_transporte_id_transportadora_seq', GREATEST(COALESCE((SELECT MAX(id_transportadora) FROM transporte.empresas_transporte), 1), 4), true);

    INSERT INTO transporte.vehiculos (id_vehiculo, id_transportadora, placa, tipo_vehiculo, capacidad_kg, estado) VALUES
    (1, 1, 'WLO-451', 'TRACTOCAMION', 28000.00, 'ACTIVO'),
    (2, 1, 'KTR-923', 'CAMION_SENCILLO', 8500.00, 'ACTIVO'),
    (3, 1, 'SYM-112', 'FURGON', 4500.00, 'ACTIVO'),
    (4, 1, 'UFR-832', 'REFRIGERADO', 6000.00, 'ACTIVO'),
    (5, 2, 'STQ-552', 'CAMION_SENCILLO', 9000.00, 'ACTIVO'),
    (6, 2, 'VBC-184', 'VAN', 1800.00, 'ACTIVO'),
    (7, 3, 'EQZ-721', 'TRACTOCAMION', 32000.00, 'ACTIVO'),
    (8, 4, 'TNZ-409', 'FURGON', 5000.00, 'ACTIVO')
    ON CONFLICT (id_vehiculo) DO NOTHING;
    SELECT setval('transporte.vehiculos_id_vehiculo_seq', GREATEST(COALESCE((SELECT MAX(id_vehiculo) FROM transporte.vehiculos), 1), 8), true);

    INSERT INTO transporte.conductores (id_conductor, id_transportadora, num_documento, nombre_completo, categoria_licencia, telefono, estado) VALUES
    (1, 1, '79841201', 'Pedro Antonio Gómez Morales', 'C3', '3114500001', 'ACTIVO'),
    (2, 1, '19482012', 'Jairo Hernán Ramírez Díaz', 'C2', '3124500002', 'ACTIVO'),
    (3, 1, '80231945', 'Manuel Salvador Ortiz Cano', 'C2', '3134500003', 'ACTIVO'),
    (4, 1, '10142910', 'Carlos Andrés Bejarano Ruiz', 'C2', '3144500004', 'ACTIVO'),
    (5, 2, '94382019', 'Wilson de Jesús Arango Pérez', 'C2', '3154500005', 'ACTIVO'),
    (6, 2, '72194820', 'Luis Fernando Mercado Solano', 'C1', '3164500006', 'ACTIVO'),
    (7, 3, '71294810', 'Guillermo León Restrepo Soto', 'C3', '3174500007', 'ACTIVO'),
    (8, 4, '10329481', 'Álvaro Javier Quiñones Mina', 'C2', '3184500008', 'ACTIVO')
    ON CONFLICT (id_conductor) DO NOTHING;
    SELECT setval('transporte.conductores_id_conductor_seq', GREATEST(COALESCE((SELECT MAX(id_conductor) FROM transporte.conductores), 1), 8), true);

    -- 52 despachos de compra (GUIA-CMP-*)
    INSERT INTO transporte.despachos_transporte (id_despacho, id_relacion, id_vehiculo, id_conductor, numero_guia, tipo_operacion, modalidad_envio, fecha_salida, fecha_entrega_real, costo_flete, estado_envio, rechazo)
    SELECT ('018f0000-0002-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid,
           ('018f0000-000a-7000-8000-' || LPAD(TO_HEX(100 + i), 12, '0'))::uuid,
           ((i - 1) % 8) + 1,
           ((i - 1) % 8) + 1,
           'GUIA-CMP-' || LPAD(i::text, 4, '0'),
           'RECEPCION_COMPRA',
           'TERRESTRE_NACIONAL',
           ('2026-05-15'::date + (i * 2) + 5)::timestamp + time '08:00:00',
           ('2026-05-15'::date + (i * 2) + 8 + CASE WHEN i % 4 = 0 THEN 7 ELSE 0 END)::timestamp + time '16:00:00',
           450000.00,
           'ENTREGADO',
           FALSE
    FROM generate_series(1, 52) AS i
    ON CONFLICT (id_despacho) DO NOTHING;

    -- 25 despachos de transferencia (GUIA-TRF-*)
    INSERT INTO transporte.despachos_transporte (id_despacho, id_relacion, id_vehiculo, id_conductor, numero_guia, tipo_operacion, modalidad_envio, fecha_salida, fecha_entrega_real, costo_flete, estado_envio, rechazo)
    SELECT ('018f0000-0002-7000-8000-' || LPAD(TO_HEX(100 + i), 12, '0'))::uuid,
           ('018f0000-000a-7000-8000-' || LPAD(TO_HEX(300 + i), 12, '0'))::uuid,
           ((i - 1) % 8) + 1,
           ((i - 1) % 8) + 1,
           'GUIA-TRF-' || LPAD(i::text, 4, '0'),
           'TRANSFERENCIA_SEDE',
           'TERRESTRE_NACIONAL',
           ('2026-06-01'::date + (i * 4) + 1)::timestamp + time '06:00:00',
           CASE WHEN i BETWEEN 22 AND 25 THEN NULL ELSE ('2026-06-01'::date + (i * 4) + 3)::timestamp + time '14:00:00' END,
           480000.00,
           CASE WHEN i BETWEEN 22 AND 25 THEN 'EN_TRANSITO'::transporte.estado_envio_enum WHEN i = 21 THEN 'CANCELADO'::transporte.estado_envio_enum ELSE 'ENTREGADO'::transporte.estado_envio_enum END,
           CASE WHEN i = 21 THEN TRUE ELSE FALSE END
    FROM generate_series(1, 25) AS i
    ON CONFLICT (id_despacho) DO NOTHING;

    -- 265 despachos de venta (GUIA-VTA-*)
    INSERT INTO transporte.despachos_transporte (id_despacho, id_relacion, id_vehiculo, id_conductor, numero_guia, tipo_operacion, modalidad_envio, fecha_salida, fecha_entrega_real, costo_flete, estado_envio, rechazo)
    SELECT ('018f0000-0002-7000-8000-' || LPAD(TO_HEX(200 + i), 12, '0'))::uuid,
           ('018f0000-000a-7000-8000-' || LPAD(TO_HEX(1000 + i), 12, '0'))::uuid,
           ((i - 1) % 8) + 1,
           ((i - 1) % 8) + 1,
           'GUIA-VTA-' || LPAD(i::text, 4, '0'),
           'DESPACHO_VENTA',
           'TERRESTRE_URBANO',
           ('2026-06-01'::date + (i * 120 / 300) + 1)::timestamp + time '09:00:00',
           ('2026-06-01'::date + (i * 120 / 300) + 3)::timestamp + time '17:00:00',
           85000.00,
           'ENTREGADO',
           FALSE
    FROM generate_series(1, 265) AS i
    ON CONFLICT (id_despacho) DO NOTHING;
    $remote_trp$
);


-- ============================================================================
-- PASO C: REPARAR E INTEGRAR 'inventarios' (Transferencias + Detalle + Ajustes)
-- ============================================================================
SELECT dblink_exec(
    public.dblink_conn_inventarios(),
    $remote_inv$
    CREATE EXTENSION IF NOT EXISTS dblink;
    SET search_path TO public, extensions;

    CREATE TABLE IF NOT EXISTS inventarios.inventarios_sede_5
        PARTITION OF inventarios.inventarios FOR VALUES IN (5);
    CREATE TABLE IF NOT EXISTS inventarios.ajustes_inventario_sede_5
        PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (5);

    -- Stock inicial sedes 1..5 validando almacenes vía dblink a infraestructura
    WITH almacenes_remotos AS (
        SELECT id_sede, id_almacen
        FROM dblink(
            $conn_inf_inv$host=db.<PROJECT_REF_INFRAESTRUCTURA>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$conn_inf_inv$,
            'SELECT id_sede, id_almacen FROM infraestructura.almacenes'
        ) AS a(id_sede INT, id_almacen INT)
    )
    INSERT INTO inventarios.inventarios (id_sede, id_almacen, id_producto, id_ubicacion, existencia_fisica, existencia_reservada, stock_minimo, fecha_actualizacion)
    SELECT a.id_sede, a.id_almacen, p, 1,
           CASE WHEN p IN (12, 18, 30) THEN 0 WHEN p IN (51, 52, 53) THEN 40 ELSE (20 + (p * 2) % 60) END,
           0, CASE WHEN p IN (12, 18, 30) THEN 15 ELSE 10 END, '2026-06-01 08:00:00'
    FROM generate_series(1, 65) AS p
    JOIN almacenes_remotos a ON a.id_sede = 1 AND a.id_almacen = 1
    UNION ALL
    SELECT a.id_sede, a.id_almacen, p, 4,
           CASE WHEN p = 15 THEN 3 WHEN p = 22 THEN 2 ELSE (15 + (p * 3) % 50) END,
           0, CASE WHEN p IN (15, 22) THEN 20 ELSE 10 END, '2026-06-01 08:00:00'
    FROM generate_series(10, 60) AS p
    JOIN almacenes_remotos a ON a.id_sede = 2 AND a.id_almacen = 2
    UNION ALL
    SELECT a.id_sede, a.id_almacen, p, 7, (25 + (p * 2) % 40), 0, 10, '2026-06-01 08:00:00'
    FROM generate_series(15, 65) AS p
    JOIN almacenes_remotos a ON a.id_sede = 3 AND a.id_almacen = 3
    UNION ALL
    SELECT a.id_sede, a.id_almacen, p, 10,
           CASE WHEN p IN (51, 52, 53) THEN 35 ELSE (20 + (p * 3) % 50) END, 0, 10, '2026-06-01 08:00:00'
    FROM generate_series(1, 55) AS p
    JOIN almacenes_remotos a ON a.id_sede = 4 AND a.id_almacen = 4
    UNION ALL
    SELECT a.id_sede, a.id_almacen, p, 10, 30, 0, 10, '2026-06-01 08:00:00'
    FROM generate_series(65, 70) AS p
    JOIN almacenes_remotos a ON a.id_sede = 4 AND a.id_almacen = 4
    UNION ALL
    SELECT a.id_sede, a.id_almacen, p, 13, (150 + (p * 5) % 300), (p % 15), 50, '2026-06-01 08:00:00'
    FROM generate_series(1, 77) AS p
    JOIN almacenes_remotos a ON a.id_sede = 5 AND a.id_almacen = 5
    ON CONFLICT (id_sede, id_almacen, id_producto) DO NOTHING;

    -- 25 Transferencias obteniendo id_despacho real desde transporte vía dblink
    INSERT INTO inventarios.transferencias (id_transferencia, id_relacion, id_almacen_origen, id_almacen_destino, id_despacho, fecha_solicitud, fecha_despacho, fecha_recepcion, estado, rechazo)
    SELECT ('018f0000-0005-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid,
           dsp.id_relacion,
           5,
           ((i % 4) + 1),
           dsp.id_despacho,
           '2026-06-01'::date + (i * 4),
           CASE WHEN i = 21 THEN NULL ELSE '2026-06-01'::date + (i * 4) + 1 END,
           CASE WHEN i BETWEEN 22 AND 25 OR i = 21 THEN NULL ELSE '2026-06-01'::date + (i * 4) + 3 END,
           CASE WHEN i BETWEEN 22 AND 25 THEN 'EN_TRANSITO'::inventarios.estado_transferencia_enum
                WHEN i BETWEEN 17 AND 20 THEN 'RECIBIDA_CON_DIFERENCIA'::inventarios.estado_transferencia_enum
                WHEN i = 21 THEN 'CANCELADA'::inventarios.estado_transferencia_enum
                ELSE 'RECIBIDA'::inventarios.estado_transferencia_enum END,
           CASE WHEN i = 21 THEN TRUE ELSE FALSE END
    FROM generate_series(1, 25) AS i
    JOIN dblink(
        $conn_trp_inv$host=db.<PROJECT_REF_TRANSPORTE>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$conn_trp_inv$,
        $q_trf$SELECT id_relacion, id_despacho FROM transporte.despachos_transporte WHERE tipo_operacion = 'TRANSFERENCIA_SEDE'$q_trf$
    ) AS dsp(id_relacion UUID, id_despacho UUID)
      ON dsp.id_relacion = ('018f0000-000a-7000-8000-' || LPAD(TO_HEX(300 + i), 12, '0'))::uuid
    ON CONFLICT (id_transferencia) DO NOTHING;

    -- 25 Detalles de transferencia vinculados a la cabecera existente
    INSERT INTO inventarios.detalle_transferencia (id_transferencia, id_producto, cantidad_enviada, cantidad_recibida)
    SELECT t.id_transferencia,
           ((i * 2) % 65) + 1,
           50,
           CASE WHEN i BETWEEN 22 AND 25 OR i = 21 THEN 0
                WHEN i BETWEEN 17 AND 20 THEN 45
                ELSE 50 END
    FROM generate_series(1, 25) AS i
    JOIN inventarios.transferencias t
      ON t.id_transferencia = ('018f0000-0005-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid
    ON CONFLICT (id_transferencia, id_producto) DO NOTHING;

    -- 15 Ajustes de inventario
    INSERT INTO inventarios.ajustes_inventario (id_ajuste, id_sede, id_almacen, id_producto, id_empleado_autoriza, tipo_ajuste, cantidad_ajustada, fecha_ajuste, justificacion, estado, rechazo)
    SELECT ('018f0000-0009-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid,
           ((i - 1) % 5) + 1,
           CASE WHEN ((i - 1) % 5) + 1 = 5 THEN 5 ELSE ((i - 1) % 5) + 1 END,
           (15 + (i * 2)),
           CASE WHEN ((i - 1) % 5) + 1 = 1 THEN 2 WHEN ((i - 1) % 5) + 1 = 2 THEN 7 WHEN ((i - 1) % 5) + 1 = 3 THEN 10 WHEN ((i - 1) % 5) + 1 = 4 THEN 13 ELSE 20 END,
           CASE WHEN i % 4 = 1 THEN 'MERMA_AVERIA'::inventarios.tipo_ajuste_enum
                WHEN i % 4 = 2 THEN 'SOBRANTE_CONTEO'::inventarios.tipo_ajuste_enum
                WHEN i % 4 = 3 THEN 'FALTANTE_CONTEO'::inventarios.tipo_ajuste_enum
                ELSE 'BAJA_VENCIMIENTO'::inventarios.tipo_ajuste_enum END,
           (i % 3) + 1,
           ('2026-07-01'::date + (i * 5))::timestamp + time '11:00:00',
           'Ajuste ordinario por conciliación física de estantería en almacén',
           'APLICADO',
           FALSE
    FROM generate_series(1, 15) AS i
    ON CONFLICT (id_ajuste, id_sede) DO NOTHING;
    $remote_inv$
);


-- ============================================================================
-- PASO D: REPARAR E INTEGRAR 'compras' (Órdenes + Recepciones + Detalle)
-- ============================================================================
SELECT dblink_exec(
    public.dblink_conn_compras(),
    $remote_cmp$
    CREATE EXTENSION IF NOT EXISTS dblink;
    SET search_path TO public, extensions;

    INSERT INTO compras.ordenes_compra (id_orden_compra, id_relacion, id_proveedor, id_almacen_destino, id_empleado, fecha_orden, fecha_estimada, estado, rechazo)
    SELECT ('018f0000-0003-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid,
           ('018f0000-000a-7000-8000-' || LPAD(TO_HEX(100 + i), 12, '0'))::uuid,
           ((i - 1) % 10) + 1,
           CASE WHEN i % 3 = 0 THEN 5 ELSE ((i % 4) + 1) END,
           CASE WHEN i % 2 = 0 THEN 17 ELSE 5 END,
           '2026-05-15'::date + (i * 2),
           '2026-05-15'::date + (i * 2) + CASE WHEN ((i - 1) % 10) + 1 <= 5 THEN 10 ELSE 30 END,
           CASE WHEN i IN (58, 59, 60) THEN 'CANCELADA'::compras.estado_orden_enum
                WHEN i IN (53, 54, 55, 56, 57) THEN 'EMITIDA'::compras.estado_orden_enum
                WHEN i BETWEEN 43 AND 52 THEN 'RECIBIDA_PARCIAL'::compras.estado_orden_enum
                ELSE 'COMPLETADA'::compras.estado_orden_enum END,
           CASE WHEN i IN (58, 59, 60) THEN TRUE ELSE FALSE END
    FROM generate_series(1, 60) AS i
    ON CONFLICT (id_orden_compra) DO NOTHING;

    INSERT INTO compras.detalle_orden_compra (id_orden_compra, id_producto, cantidad_solicitada, costo_unitario)
    SELECT o.id_orden_compra,
           p.id_producto,
           100,
           ROUND(p.precio_lista * 0.65, 2)
    FROM generate_series(1, 60) AS i
    JOIN compras.ordenes_compra o
      ON o.id_orden_compra = ('018f0000-0003-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid
    JOIN dblink(
        $conn_cat_cmp$host=db.<PROJECT_REF_CATALOGO>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$conn_cat_cmp$,
        'SELECT id_producto, precio_lista FROM catalogo.productos'
    ) AS p(id_producto INT, precio_lista NUMERIC(12,2))
      ON p.id_producto = (((i * 3) % 75) + 1)
    ON CONFLICT (id_orden_compra, id_producto) DO NOTHING;

    -- 52 Recepciones vinculando id_despacho real desde transporte vía dblink
    INSERT INTO compras.recepciones_compra (id_recepcion, id_relacion, id_orden_compra, id_despacho, fecha_recepcion, estado, rechazo)
    SELECT ('018f0000-0004-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid,
           dsp.id_relacion,
           o.id_orden_compra,
           dsp.id_despacho,
           '2026-05-15'::date + (i * 2) + 8 + CASE WHEN i % 4 = 0 THEN 7 ELSE 0 END,
           CASE WHEN i BETWEEN 43 AND 52 THEN 'ACEPTADA_PARCIAL'::compras.estado_recepcion_enum ELSE 'ACEPTADA_TOTAL'::compras.estado_recepcion_enum END,
           FALSE
    FROM generate_series(1, 52) AS i
    JOIN compras.ordenes_compra o
      ON o.id_orden_compra = ('018f0000-0003-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid
    JOIN dblink(
        $conn_trp_cmp$host=db.<PROJECT_REF_TRANSPORTE>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$conn_trp_cmp$,
        $q_cmp$SELECT id_relacion, id_despacho FROM transporte.despachos_transporte WHERE tipo_operacion = 'RECEPCION_COMPRA'$q_cmp$
    ) AS dsp(id_relacion UUID, id_despacho UUID)
      ON dsp.id_relacion = ('018f0000-000a-7000-8000-' || LPAD(TO_HEX(100 + i), 12, '0'))::uuid
    ON CONFLICT (id_recepcion) DO NOTHING;

    -- 52 Detalles de Recepción vinculados a la cabecera existente
    INSERT INTO compras.detalle_recepcion (id_recepcion, id_producto, cantidad_recibida)
    SELECT r.id_recepcion,
           ((i * 3) % 75) + 1,
           CASE WHEN i BETWEEN 43 AND 52 THEN 50 ELSE 100 END
    FROM generate_series(1, 52) AS i
    JOIN compras.recepciones_compra r
      ON r.id_recepcion = ('018f0000-0004-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid
    ON CONFLICT (id_recepcion, id_producto) DO NOTHING;
    $remote_cmp$
);


-- ============================================================================
-- PASO E: REPARAR E INTEGRAR 'ventas' (Pedidos vinculados a Despacho + Detalles)
-- ============================================================================
SELECT dblink_exec(
    public.dblink_conn_ventas(),
    $remote_vta$
    CREATE EXTENSION IF NOT EXISTS dblink;
    SET search_path TO public, extensions;

    CREATE TABLE IF NOT EXISTS ventas.pedidos_venta_sede_5
        PARTITION OF ventas.pedidos_venta FOR VALUES IN (5);
    CREATE TABLE IF NOT EXISTS ventas.detalle_pedido_sede_5
        PARTITION OF ventas.detalle_pedido FOR VALUES IN (5);
    CREATE TABLE IF NOT EXISTS ventas.pagos_sede_5
        PARTITION OF ventas.pagos FOR VALUES IN (5);

    INSERT INTO ventas.motivos_devolucion (id_motivo, codigo_motivo, tipo_motivo, descripcion, afecta_inventario_disponible, estado) VALUES
    (1, 'DEV-01', 'DEFECTO_FABRICA', 'Producto presenta fallas internas o defecto de ensamble', FALSE, 'ACTIVO'),
    (2, 'DEV-02', 'AVERIA_ENTREGA', 'Producto averiado o con empaque roto en transporte', FALSE, 'ACTIVO'),
    (3, 'DEV-03', 'ERROR_DESPACHO', 'Se entregó una referencia o tamaño distinto al pedido', TRUE, 'ACTIVO'),
    (4, 'DEV-04', 'PRODUCTO_VENCIDO', 'Producto con fecha de caducidad expirada o próxima', FALSE, 'ACTIVO'),
    (5, 'DEV-05', 'DESISTIMIENTO_CLIENTE', 'Cliente desiste de la compra dentro del término legal', TRUE, 'ACTIVO'),
    (6, 'DEV-06', 'INCUMPLIMIENTO_ENTREGA', 'Despacho excedió ampliamente el tiempo pactado', TRUE, 'ACTIVO')
    ON CONFLICT (id_motivo) DO NOTHING;
    SELECT setval('ventas.motivos_devolucion_id_motivo_seq', GREATEST(COALESCE((SELECT MAX(id_motivo) FROM ventas.motivos_devolucion), 1), 6), true);

    WITH dirs_principales AS (
        SELECT id_cliente, id_direccion
        FROM dblink(
            $conn_ter_vta$host=db.<PROJECT_REF_TERCEROS>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$conn_ter_vta$,
            'SELECT id_cliente, id_direccion FROM terceros.direcciones_cliente WHERE es_principal = TRUE'
        ) AS dir(id_cliente INT, id_direccion UUID)
    ),
    despachos_ventas AS (
        SELECT id_relacion, id_despacho
        FROM dblink(
            $conn_trp_vta$host=db.<PROJECT_REF_TRANSPORTE>.supabase.co port=5432 dbname=postgres user=postgres password='<DB_PASSWORD>' sslmode=require$conn_trp_vta$,
            $q_vta$SELECT id_relacion, id_despacho FROM transporte.despachos_transporte WHERE tipo_operacion = 'DESPACHO_VENTA'$q_vta$
        ) AS dsp(id_relacion UUID, id_despacho UUID)
    )
    INSERT INTO ventas.pedidos_venta (id_pedido, id_sede, id_relacion, id_almacen, id_cliente, id_direccion_entrega, id_empleado, id_despacho, fecha_pedido, estado, total_registrado, rechazo)
    SELECT ('018f0000-0006-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid,
           CASE WHEN i <= 90 THEN 1 WHEN i <= 160 THEN 2 WHEN i <= 220 THEN 3 ELSE 4 END,
           ('018f0000-000a-7000-8000-' || LPAD(TO_HEX(1000 + i), 12, '0'))::uuid,
           CASE WHEN i <= 90 THEN 1 WHEN i <= 160 THEN 2 WHEN i <= 220 THEN 3 ELSE 4 END,
           dir.id_cliente,
           dir.id_direccion,
           CASE WHEN i <= 90 THEN (CASE WHEN i % 2 = 0 THEN 3 ELSE 4 END)
                WHEN i <= 160 THEN 8
                WHEN i <= 220 THEN 11
                ELSE (CASE WHEN i % 2 = 0 THEN 14 ELSE 15 END) END,
           dsp.id_despacho,
           '2026-06-01'::date + (i * 120 / 300),
           CASE WHEN i IN (15, 45, 110, 180, 240) THEN 'CANCELADO'::ventas.estado_pedido_enum
                WHEN i IN (10, 25, 70, 120, 150, 210, 270, 290) THEN 'PENDIENTE'::ventas.estado_pedido_enum
                WHEN i > 280 THEN 'CONFIRMADO'::ventas.estado_pedido_enum
                WHEN i > 265 THEN 'DESPACHADO'::ventas.estado_pedido_enum
                ELSE 'ENTREGADO'::ventas.estado_pedido_enum END,
           CASE WHEN i = 70 THEN 1275000.00 WHEN i % 5 = 0 THEN 2450000.00 ELSE 650000.00 END,
           CASE WHEN i IN (15, 45, 110, 180, 240) THEN TRUE ELSE FALSE END
    FROM generate_series(1, 300) AS i
    JOIN dirs_principales dir
      ON dir.id_cliente = (CASE WHEN i % 3 = 0 THEN ((i % 15) + 1) ELSE ((i * 7) % 100 + 1) END)
    LEFT JOIN despachos_ventas dsp
      ON dsp.id_relacion = ('018f0000-000a-7000-8000-' || LPAD(TO_HEX(1000 + i), 12, '0'))::uuid
    ON CONFLICT (id_pedido, id_sede) DO UPDATE
        SET id_despacho = COALESCE(ventas.pedidos_venta.id_despacho, EXCLUDED.id_despacho);

    INSERT INTO ventas.detalle_pedido (id_pedido, id_sede, id_producto, cantidad, precio_unitario)
    SELECT p.id_pedido, p.id_sede,
           CASE WHEN i = 70 THEN 15 ELSE (((i * 2) % 40) + 1) END,
           CASE WHEN i = 70 THEN 15 ELSE 2 END,
           CASE WHEN i = 70 THEN 85000.00 ELSE 325000.00 END
    FROM generate_series(1, 300) AS i
    JOIN ventas.pedidos_venta p
      ON p.id_pedido = ('018f0000-0006-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid
     AND p.id_sede = (CASE WHEN i <= 90 THEN 1 WHEN i <= 160 THEN 2 WHEN i <= 220 THEN 3 ELSE 4 END)
    ON CONFLICT (id_pedido, id_sede, id_producto) DO NOTHING;

    INSERT INTO ventas.detalle_pedido (id_pedido, id_sede, id_producto, cantidad, precio_unitario)
    SELECT p.id_pedido, p.id_sede, (((i * 2) % 40) + 2), 2, 450000.00
    FROM generate_series(5, 300, 5) AS i
    JOIN ventas.pedidos_venta p
      ON p.id_pedido = ('018f0000-0006-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid
     AND p.id_sede = (CASE WHEN i <= 90 THEN 1 WHEN i <= 160 THEN 2 WHEN i <= 220 THEN 3 ELSE 4 END)
    ON CONFLICT (id_pedido, id_sede, id_producto) DO NOTHING;

    INSERT INTO ventas.detalle_pedido (id_pedido, id_sede, id_producto, cantidad, precio_unitario)
    SELECT p.id_pedido, p.id_sede, (((i * 2) % 40) + 3), 2, 450000.00
    FROM generate_series(5, 300, 5) AS i
    JOIN ventas.pedidos_venta p
      ON p.id_pedido = ('018f0000-0006-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid
     AND p.id_sede = (CASE WHEN i <= 90 THEN 1 WHEN i <= 160 THEN 2 WHEN i <= 220 THEN 3 ELSE 4 END)
    ON CONFLICT (id_pedido, id_sede, id_producto) DO NOTHING;

    INSERT INTO ventas.pagos (id_pago, id_pedido, id_sede, fecha_pago, valor, medio_pago, estado, rechazo)
    SELECT ('018f0000-0007-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid,
           p.id_pedido,
           p.id_sede,
           '2026-06-01'::date + (i * 120 / 300),
           CASE WHEN i % 6 = 0 THEN 350000.00
                WHEN i % 5 = 0 THEN 2450000.00
                ELSE 650000.00 END,
           CASE WHEN i % 3 = 0 THEN 'TRANSFERENCIA'::ventas.medio_pago_enum WHEN i % 3 = 1 THEN 'TARJETA_CREDITO'::ventas.medio_pago_enum ELSE 'EFECTIVO'::ventas.medio_pago_enum END,
           'CONFIRMADO',
           FALSE
    FROM generate_series(1, 263) AS i
    JOIN ventas.pedidos_venta p
      ON p.id_pedido = ('018f0000-0006-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid
     AND p.id_sede = (CASE WHEN i <= 90 THEN 1 WHEN i <= 160 THEN 2 WHEN i <= 220 THEN 3 ELSE 4 END)
    WHERE i NOT IN (15, 45, 110, 180, 240)
    ON CONFLICT (id_pago, id_sede) DO NOTHING;

    INSERT INTO ventas.devoluciones (id_devolucion, id_relacion, id_pedido, id_sede, id_motivo, fecha_solicitud, estado, rechazo)
    SELECT ('018f0000-0008-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid,
           ('018f0000-000a-7000-8000-' || LPAD(TO_HEX(2000 + i), 12, '0'))::uuid,
           p.id_pedido,
           p.id_sede,
           ((i - 1) % 6) + 1,
           '2026-06-01'::date + ((i * 10) * 120 / 300) + 5,
           CASE WHEN i <= 14 THEN 'PROCESADA'::ventas.estado_devolucion_enum WHEN i <= 18 THEN 'APROBADA'::ventas.estado_devolucion_enum ELSE 'SOLICITADA'::ventas.estado_devolucion_enum END,
           FALSE
    FROM generate_series(1, 20) AS i
    JOIN ventas.pedidos_venta p
      ON p.id_pedido = ('018f0000-0006-7000-8000-' || LPAD(TO_HEX(i * 10), 12, '0'))::uuid
     AND p.id_sede = (CASE WHEN (i * 10) <= 90 THEN 1 WHEN (i * 10) <= 160 THEN 2 WHEN (i * 10) <= 220 THEN 3 ELSE 4 END)
    ON CONFLICT (id_devolucion) DO NOTHING;

    INSERT INTO ventas.detalle_devolucion (id_devolucion, id_producto, cantidad, condicion_producto)
    SELECT d.id_devolucion,
           (((i * 10 * 2) % 40) + 1),
           1,
           CASE WHEN ((i - 1) % 6) + 1 = 1 THEN 'DEFECTUOSO'::ventas.condicion_producto_enum
                WHEN ((i - 1) % 6) + 1 = 2 THEN 'AVERIADO'::ventas.condicion_producto_enum
                WHEN ((i - 1) % 6) + 1 = 4 THEN 'VENCIDO'::ventas.condicion_producto_enum
                ELSE 'APTO_REVENTA'::ventas.condicion_producto_enum END
    FROM generate_series(1, 20) AS i
    JOIN ventas.devoluciones d
      ON d.id_devolucion = ('018f0000-0008-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid
    ON CONFLICT (id_devolucion, id_producto) DO NOTHING;
    $remote_vta$
);


-- ============================================================================
-- PASO F: VERIFICACIÓN CRUZADA VÍA DBLINK (CONTEOS EXACTOS EN LAS BASES REMOTAS)
-- ============================================================================
SELECT * FROM dblink(
    public.dblink_conn_transporte(),
    $chk_trp$
    SELECT 'transporte'::text, 'despachos_transporte'::text, COUNT(*)::bigint FROM transporte.despachos_transporte
    $chk_trp$
) AS r(microservicio text, tabla text, total_registros bigint)
UNION ALL
SELECT * FROM dblink(
    public.dblink_conn_inventarios(),
    $chk_inv$
    SELECT 'inventarios'::text, 'inventarios'::text, COUNT(*)::bigint FROM inventarios.inventarios
    UNION ALL
    SELECT 'inventarios'::text, 'transferencias'::text, COUNT(*)::bigint FROM inventarios.transferencias
    UNION ALL
    SELECT 'inventarios'::text, 'detalle_transferencia'::text, COUNT(*)::bigint FROM inventarios.detalle_transferencia
    UNION ALL
    SELECT 'inventarios'::text, 'ajustes_inventario'::text, COUNT(*)::bigint FROM inventarios.ajustes_inventario
    $chk_inv$
) AS r(microservicio text, tabla text, total_registros bigint)
UNION ALL
SELECT * FROM dblink(
    public.dblink_conn_compras(),
    $chk_cmp$
    SELECT 'compras'::text, 'ordenes_compra'::text, COUNT(*)::bigint FROM compras.ordenes_compra
    UNION ALL
    SELECT 'compras'::text, 'detalle_orden_compra'::text, COUNT(*)::bigint FROM compras.detalle_orden_compra
    UNION ALL
    SELECT 'compras'::text, 'recepciones_compra'::text, COUNT(*)::bigint FROM compras.recepciones_compra
    UNION ALL
    SELECT 'compras'::text, 'detalle_recepcion'::text, COUNT(*)::bigint FROM compras.detalle_recepcion
    $chk_cmp$
) AS r(microservicio text, tabla text, total_registros bigint)
UNION ALL
SELECT * FROM dblink(
    public.dblink_conn_ventas(),
    $chk_vta$
    SELECT 'ventas'::text, 'pedidos_venta'::text, COUNT(*)::bigint FROM ventas.pedidos_venta
    UNION ALL
    SELECT 'ventas'::text, 'detalle_pedido'::text, COUNT(*)::bigint FROM ventas.detalle_pedido
    UNION ALL
    SELECT 'ventas'::text, 'pagos'::text, COUNT(*)::bigint FROM ventas.pagos
    UNION ALL
    SELECT 'ventas'::text, 'devoluciones'::text, COUNT(*)::bigint FROM ventas.devoluciones
    UNION ALL
    SELECT 'ventas'::text, 'detalle_devolucion'::text, COUNT(*)::bigint FROM ventas.detalle_devolucion
    $chk_vta$
) AS r(microservicio text, tabla text, total_registros bigint)
ORDER BY microservicio, tabla;
