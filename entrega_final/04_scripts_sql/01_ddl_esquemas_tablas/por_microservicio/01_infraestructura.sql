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
-- 1. MICROSERVICIO DE INFRAESTRUCTURA Y SEDES (infraestructura)
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS infraestructura;

CREATE TYPE infraestructura.tipo_sede_enum AS ENUM (
    'PUNTO_VENTA', 
    'CENTRO_DISTRIBUCION', 
    'MIXTA'
);

CREATE TYPE infraestructura.estado_sede_enum AS ENUM (
    'ACTIVA', 
    'INACTIVA'
);

CREATE TYPE infraestructura.estado_general_enum AS ENUM (
    'ACTIVO', 
    'INACTIVO'
);

CREATE TYPE infraestructura.tipo_almacen_enum AS ENUM (
    'PRINCIPAL', 
    'DESPACHO', 
    'CUARENTENA', 
    'TRANSITO'
);

CREATE TYPE infraestructura.tipo_zona_enum AS ENUM (
    'SECO', 
    'REFRIGERADO', 
    'PESADO', 
    'CUARENTENA'
);


CREATE TABLE infraestructura.sedes (
    -- Columnas
    id_sede SERIAL,
    nombre VARCHAR(100) NOT NULL,
    ciudad VARCHAR(80) NOT NULL,
    direccion VARCHAR(150) NOT NULL,
    tipo_sede infraestructura.tipo_sede_enum NOT NULL,
    telefono_contacto VARCHAR(25) NOT NULL,
    estado infraestructura.estado_sede_enum NOT NULL DEFAULT 'ACTIVA',

    -- Constraints
    CONSTRAINT pk_sedes PRIMARY KEY (id_sede),
    CONSTRAINT uq_sedes_nombre UNIQUE (nombre)
);


CREATE TABLE infraestructura.horarios_operacion_sede (
    -- Columnas
    id_horario SERIAL,
    id_sede INT NOT NULL,
    dia_semana SMALLINT NOT NULL,
    hora_apertura TIME NOT NULL,
    hora_cierre TIME NOT NULL,
    permite_recepcion_carga BOOLEAN NOT NULL DEFAULT TRUE,
    estado infraestructura.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    CONSTRAINT fk_horarios_sede FOREIGN KEY (id_sede) 
        REFERENCES infraestructura.sedes(id_sede) ON DELETE CASCADE,

    -- Constraints
    CONSTRAINT pk_horarios_operacion_sede PRIMARY KEY (id_horario),
    CONSTRAINT uq_horario_sede_dia UNIQUE (id_sede, dia_semana),
    CONSTRAINT chk_dia_semana_valido CHECK (dia_semana BETWEEN 1 AND 7),
    CONSTRAINT chk_horario_valido CHECK (hora_cierre > hora_apertura)
);


CREATE TABLE infraestructura.almacenes (
    -- Columnas
    id_almacen SERIAL,
    id_sede INT NOT NULL,
    nombre VARCHAR(100) NOT NULL,
    tipo_almacen infraestructura.tipo_almacen_enum NOT NULL,
    area_metros_cuadrados NUMERIC(10,2) NOT NULL,
    estado infraestructura.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    CONSTRAINT fk_almacenes_sede FOREIGN KEY (id_sede) 
        REFERENCES infraestructura.sedes(id_sede) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_almacenes PRIMARY KEY (id_almacen),
    CONSTRAINT uq_almacen_sede_nombre UNIQUE (id_sede, nombre),
    CONSTRAINT chk_area_almacen_positiva CHECK (area_metros_cuadrados > 0)
);


CREATE TABLE infraestructura.ubicaciones_almacen (
    -- Columnas
    id_ubicacion SERIAL,
    id_almacen INT NOT NULL,
    codigo_pasillo_estante VARCHAR(30) NOT NULL,
    tipo_zona infraestructura.tipo_zona_enum NOT NULL,
    capacidad_maxima_volumen NUMERIC(10,2) NOT NULL,
    estado infraestructura.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    CONSTRAINT fk_ubicaciones_almacen FOREIGN KEY (id_almacen) 
        REFERENCES infraestructura.almacenes(id_almacen) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_ubicaciones_almacen PRIMARY KEY (id_ubicacion),
    CONSTRAINT uq_ubicacion_almacen_codigo UNIQUE (id_almacen, codigo_pasillo_estante),
    CONSTRAINT chk_capacidad_volumen_positiva CHECK (capacidad_maxima_volumen > 0)
);



-- ============================================================================
-- BLOQUE 1: INFRAESTRUCTURA Y SEDES (5 Sedes, Horarios, Almacenes y Ubicaciones)
-- Ejecutar en BD: infraestructura (db.bmczssqghdhbdgljqrmi.supabase.co)
-- ============================================================================
BEGIN;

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

COMMIT;
