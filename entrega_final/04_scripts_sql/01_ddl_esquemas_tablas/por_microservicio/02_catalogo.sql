-- ============================================================================
-- PRERREQUISITO SUPABASE: UUIDv7 + Extensión dblink + Conectores Inter-BD
-- Ejecutar ANTES de DDLTablas.sql / DatosHistoricos.sql en cada proyecto Supabase.
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS dblink;

-- Asegura que funciones en public resuelvan pgcrypto/dblink en schema extensions (Supabase)
SET search_path TO public, extensions;

CREATE OR REPLACE FUNCTION public.gen_uuidv7()
RETURNS uuid
AS $$
DECLARE
    unix_ts_ms bytea;
    uuid_bytes bytea;
BEGIN
    unix_ts_ms := substring(int8send((extract(epoch FROM clock_timestamp()) * 1000)::bigint) FROM 3 FOR 6);
    uuid_bytes := unix_ts_ms || gen_random_bytes(10);

    -- Versión 7 (0111xxxx en byte 6)
    uuid_bytes := set_byte(uuid_bytes, 6, (get_byte(uuid_bytes, 6) & 15) | 112);
    -- Variante RFC 4122/9562 (10xxxxxx en byte 8)
    uuid_bytes := set_byte(uuid_bytes, 8, (get_byte(uuid_bytes, 8) & 63) | 128);

    RETURN encode(uuid_bytes, 'hex')::uuid;
END;
$$ LANGUAGE plpgsql VOLATILE SET search_path = public, extensions;

-- ============================================================================
-- FUNCIONES CONECTORAS DBLINK PARA LAS 9 INSTANCIAS SUPABASE
-- NOTA: Si un nodo origen restringe salida IPv6 en Supabase, sustituye el host
-- directo db.<ref>.supabase.co por el Session Pooler IPv4:
--   host=aws-0-<REGION>.pooler.supabase.com port=5432 user=postgres.<ref>
-- ============================================================================

CREATE OR REPLACE FUNCTION public.dblink_conn_infraestructura()
RETURNS text AS $$
    SELECT $$host=db.bmczssqghdhbdgljqrmi.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_catalogo()
RETURNS text AS $$
    SELECT $$host=db.vpevdalmgboggmedflfa.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_terceros()
RETURNS text AS $$
    SELECT $$host=db.yjhcazrggoggxbfxeyur.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_transporte()
RETURNS text AS $$
    SELECT $$host=db.iyfbwiglguhhalxqruoi.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_compras()
RETURNS text AS $$
    SELECT $$host=db.meeteiojviaikxituqcj.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_inventarios()
RETURNS text AS $$
    SELECT $$host=db.fohderjgkhwytgqkossg.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_ventas()
RETURNS text AS $$
    SELECT $$host=db.ijxqrhcvitukgepnoabd.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_identidad()
RETURNS text AS $$
    SELECT $$host=db.lyqrfovkwehdruzarohg.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;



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
-- BLOQUE 2: CATÁLOGO DE PRODUCTOS (Países, Categorías, 80 Productos, 30 Import.)
-- Ejecutar en BD: catalogo (db.vpevdalmgboggmedflfa.supabase.co)
-- ============================================================================
BEGIN;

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

COMMIT;
