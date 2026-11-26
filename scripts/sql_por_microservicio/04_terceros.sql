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
-- BLOQUE 4: GESTIÓN DE TERCEROS (Segmentos, Proveedores, Convenios y Clientes)
-- Ejecutar en BD: terceros (db.yjhcazrggoggxbfxeyur.supabase.co)
-- Requiere dblink hacia: catalogo (Bloque 2)
-- ============================================================================
CREATE EXTENSION IF NOT EXISTS dblink;
SET search_path TO public, extensions;

CREATE OR REPLACE FUNCTION public.dblink_conn_catalogo()
RETURNS text AS $$
    SELECT $$host=db.vpevdalmgboggmedflfa.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

BEGIN;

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
        public.dblink_conn_catalogo(),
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
       CASE p.id_categoria WHEN 1 THEN 1 WHEN 2 THEN 2 WHEN 3 THEN 3 WHEN 4 THEN 4 ELSE 5 END AS id_prov,
       ROUND(p.precio_lista * 0.65, 2), 5, 'ACTIVO'
FROM dblink(
    public.dblink_conn_catalogo(),
    'SELECT id_producto, id_categoria, precio_lista, origen_comercial::text FROM catalogo.productos'
) AS p(id_producto INT, id_categoria INT, precio_lista NUMERIC(12,2), origen_comercial TEXT)
ON CONFLICT (id_producto, id_proveedor) DO NOTHING;

INSERT INTO terceros.producto_proveedor (id_producto, id_proveedor, costo_referencia, plazo_entrega_dias, estado)
SELECT p.id_producto,
       CASE p.id_categoria WHEN 1 THEN 6 WHEN 2 THEN 7 WHEN 3 THEN 8 WHEN 4 THEN 9 ELSE 10 END AS id_prov,
       ROUND(p.precio_lista * 0.52, 2), 30, 'ACTIVO'
FROM dblink(
    public.dblink_conn_catalogo(),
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
        public.dblink_conn_catalogo(),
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

COMMIT;
