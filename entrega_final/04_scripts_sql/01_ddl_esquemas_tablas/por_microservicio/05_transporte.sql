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
-- 4. MICROSERVICIO DE LOGÍSTICA Y TRANSPORTE (transporte)
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS transporte;

CREATE TYPE transporte.estado_general_enum AS ENUM (
    'ACTIVO', 
    'INACTIVO'
);

CREATE TYPE transporte.tipo_vehiculo_enum AS ENUM (
    'FURGON', 
    'CAMION_SENCILLO', 
    'TRACTOCAMION', 
    'REFRIGERADO', 
    'VAN'
);

CREATE TYPE transporte.estado_vehiculo_enum AS ENUM (
    'ACTIVO', 
    'EN_MANTENIMIENTO', 
    'INACTIVO'
);

CREATE TYPE transporte.categoria_licencia_enum AS ENUM (
    'C1', 
    'C2', 
    'C3'
);

CREATE TYPE transporte.tipo_operacion_enum AS ENUM (
    'RECEPCION_COMPRA', 
    'TRANSFERENCIA_SEDE', 
    'DESPACHO_VENTA'
);

CREATE TYPE transporte.modalidad_envio_enum AS ENUM (
    'TERRESTRE_URBANO', 
    'TERRESTRE_NACIONAL', 
    'AEREO', 
    'MARITIMO'
);

CREATE TYPE transporte.estado_envio_enum AS ENUM (
    'PROGRAMADO', 
    'EN_TRANSITO', 
    'ENTREGADO', 
    'INCIDENCIA', 
    'CANCELADO'
);

CREATE TABLE transporte.empresas_transporte (
    -- Columnas
    id_transportadora SERIAL,
    identificacion VARCHAR(30) NOT NULL,
    razon_social VARCHAR(150) NOT NULL,
    telefono VARCHAR(25) NOT NULL,
    correo VARCHAR(120) NOT NULL,
    es_flota_propia BOOLEAN NOT NULL DEFAULT FALSE,
    estado transporte.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- Constraints
    CONSTRAINT pk_empresas_transporte PRIMARY KEY (id_transportadora),
    CONSTRAINT uq_emp_transp_identificacion UNIQUE (identificacion),
    CONSTRAINT uq_emp_transp_correo UNIQUE (correo)
);

-- TABLA 16: transporte.vehiculos
CREATE TABLE transporte.vehiculos (
    -- Columnas
    id_vehiculo SERIAL,
    id_transportadora INT NOT NULL,
    placa VARCHAR(15) NOT NULL,
    tipo_vehiculo transporte.tipo_vehiculo_enum NOT NULL,
    capacidad_kg NUMERIC(10,2) NOT NULL,
    estado transporte.estado_vehiculo_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    CONSTRAINT fk_vehiculos_transportadora FOREIGN KEY (id_transportadora) 
        REFERENCES transporte.empresas_transporte(id_transportadora) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_vehiculos PRIMARY KEY (id_vehiculo),
    CONSTRAINT uq_vehiculos_placa UNIQUE (placa),
    CONSTRAINT chk_capacidad_kg_positiva CHECK (capacidad_kg > 0)
);

-- TABLA 17: transporte.conductores
CREATE TABLE transporte.conductores (
    -- Columnas
    id_conductor SERIAL,
    id_transportadora INT NOT NULL,
    num_documento VARCHAR(30) NOT NULL,
    nombre_completo VARCHAR(150) NOT NULL,
    categoria_licencia transporte.categoria_licencia_enum NOT NULL,
    telefono VARCHAR(25) NOT NULL,
    estado transporte.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    CONSTRAINT fk_conductores_transportadora FOREIGN KEY (id_transportadora) 
        REFERENCES transporte.empresas_transporte(id_transportadora) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_conductores PRIMARY KEY (id_conductor),
    CONSTRAINT uq_conductores_documento UNIQUE (num_documento)
);

-- TABLA 18: transporte.despachos_transporte
CREATE TABLE transporte.despachos_transporte (
    -- Columnas
    id_despacho UUID NOT NULL,
    id_relacion UUID NOT NULL,
    id_vehiculo INT NOT NULL,
    id_conductor INT NOT NULL,
    numero_guia VARCHAR(40) NOT NULL,
    tipo_operacion transporte.tipo_operacion_enum NOT NULL,
    modalidad_envio transporte.modalidad_envio_enum NOT NULL,
    fecha_salida TIMESTAMP NOT NULL,
    fecha_entrega_real TIMESTAMP,
    costo_flete NUMERIC(12,2) NOT NULL DEFAULT 0,
    estado_envio transporte.estado_envio_enum NOT NULL,
    rechazo BOOLEAN NOT NULL DEFAULT FALSE,

    -- FKs
    CONSTRAINT fk_despachos_vehiculo FOREIGN KEY (id_vehiculo) 
        REFERENCES transporte.vehiculos(id_vehiculo) ON DELETE RESTRICT,
    CONSTRAINT fk_despachos_conductor FOREIGN KEY (id_conductor) 
        REFERENCES transporte.conductores(id_conductor) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_despachos_transporte PRIMARY KEY (id_despacho),
    CONSTRAINT uq_despachos_numero_guia UNIQUE (numero_guia),
    CONSTRAINT chk_costo_flete_no_negativo CHECK (costo_flete >= 0),
    CONSTRAINT chk_fechas_despacho CHECK (fecha_entrega_real IS NULL OR fecha_entrega_real >= fecha_salida)
);



-- ============================================================================
-- BLOQUE 5: LOGÍSTICA Y TRANSPORTE (Empresas, Vehículos, Conductores y Despachos)
-- Ejecutar en BD: transporte (db.iyfbwiglguhhalxqruoi.supabase.co)
-- ============================================================================
BEGIN;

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

COMMIT;
