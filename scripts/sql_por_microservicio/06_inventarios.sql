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
-- 6. MICROSERVICIO DE INVENTARIOS Y TRANSFERENCIAS (inventarios)
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS inventarios;

CREATE TYPE inventarios.estado_transferencia_enum AS ENUM (
    'SOLICITADA', 
    'EN_TRANSITO', 
    'RECIBIDA', 
    'RECIBIDA_CON_DIFERENCIA', 
    'CANCELADA'
);

CREATE TYPE inventarios.tipo_ajuste_enum AS ENUM (
    'MERMA_AVERIA', 
    'BAJA_VENCIMIENTO', 
    'PERDIDA_ROBO', 
    'SOBRANTE_CONTEO', 
    'FALTANTE_CONTEO'
);

CREATE TYPE inventarios.estado_ajuste_enum AS ENUM (
    'APLICADO', 
    'ANULADO'
);

-- TABLA 23: inventarios.inventarios (Fragmentada horizontalmente por id_sede)
CREATE TABLE inventarios.inventarios (
    -- Columnas
    id_sede INT NOT NULL,                          -- REF infraestructura.sedes
    id_almacen INT NOT NULL,                       -- REF infraestructura.almacenes
    id_producto INT NOT NULL,                      -- REF catalogo.productos
    id_ubicacion INT NOT NULL,                     -- REF infraestructura.ubicaciones_almacen
    existencia_fisica INT NOT NULL DEFAULT 0,
    existencia_reservada INT NOT NULL DEFAULT 0,
    stock_minimo INT NOT NULL,
    fecha_actualizacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- FKs
    -- (Relaciones inter-esquema documentadas como REF)

    -- Constraints
    CONSTRAINT pk_inventarios PRIMARY KEY (id_sede, id_almacen, id_producto),
    CONSTRAINT chk_existencia_fisica_no_negativa CHECK (existencia_fisica >= 0),
    CONSTRAINT chk_existencia_reservada_valida CHECK (existencia_reservada >= 0 AND existencia_reservada <= existencia_fisica),
    CONSTRAINT chk_stock_minimo_no_negativo CHECK (stock_minimo >= 0)
) PARTITION BY LIST (id_sede);

-- Fragmentos Físicos Locales de Inventario por Sede (Nodos 1 a 5)
CREATE TABLE inventarios.inventarios_sede_1 PARTITION OF inventarios.inventarios FOR VALUES IN (1);
CREATE TABLE inventarios.inventarios_sede_2 PARTITION OF inventarios.inventarios FOR VALUES IN (2);
CREATE TABLE inventarios.inventarios_sede_3 PARTITION OF inventarios.inventarios FOR VALUES IN (3);
CREATE TABLE inventarios.inventarios_sede_4 PARTITION OF inventarios.inventarios FOR VALUES IN (4);
CREATE TABLE inventarios.inventarios_sede_5 PARTITION OF inventarios.inventarios FOR VALUES IN (5);

-- TABLA 24: inventarios.transferencias
CREATE TABLE inventarios.transferencias (
    -- Columnas
    id_transferencia UUID NOT NULL DEFAULT public.gen_uuidv7(),
    id_relacion UUID NOT NULL,
    id_almacen_origen INT NOT NULL,                -- REF infraestructura.almacenes
    id_almacen_destino INT NOT NULL,               -- REF infraestructura.almacenes
    id_despacho UUID NOT NULL,                     -- REF transporte.despachos_transporte
    fecha_solicitud DATE NOT NULL DEFAULT CURRENT_DATE,
    fecha_despacho DATE,
    fecha_recepcion DATE,
    estado inventarios.estado_transferencia_enum NOT NULL,
    rechazo BOOLEAN NOT NULL DEFAULT FALSE,

    -- FKs
    -- (Relaciones inter-esquema documentadas como REF)

    -- Constraints
    CONSTRAINT pk_transferencias PRIMARY KEY (id_transferencia),
    CONSTRAINT chk_almacenes_distintos CHECK (id_almacen_origen <> id_almacen_destino),
    CONSTRAINT chk_fechas_transferencia CHECK (
        (fecha_despacho IS NULL OR fecha_despacho >= fecha_solicitud) AND
        (fecha_recepcion IS NULL OR fecha_recepcion >= fecha_despacho)
    )
);

-- TABLA 25: inventarios.detalle_transferencia
CREATE TABLE inventarios.detalle_transferencia (
    -- Columnas
    id_transferencia UUID NOT NULL,
    id_producto INT NOT NULL,                      -- REF catalogo.productos
    cantidad_enviada INT NOT NULL,
    cantidad_recibida INT NOT NULL DEFAULT 0,

    -- FKs
    CONSTRAINT fk_detalle_transf_cabecera FOREIGN KEY (id_transferencia) 
        REFERENCES inventarios.transferencias(id_transferencia) ON DELETE CASCADE,

    -- Constraints
    CONSTRAINT pk_detalle_transferencia PRIMARY KEY (id_transferencia, id_producto),
    CONSTRAINT chk_cant_enviada_positiva CHECK (cantidad_enviada > 0),
    CONSTRAINT chk_cant_recibida_no_negativa CHECK (cantidad_recibida >= 0)
);

-- TABLA 26: inventarios.ajustes_inventario (Fragmentada horizontalmente por id_sede)
CREATE TABLE inventarios.ajustes_inventario (
    -- Columnas
    id_ajuste UUID NOT NULL DEFAULT public.gen_uuidv7(),
    id_sede INT NOT NULL,                          -- REF infraestructura.sedes
    id_almacen INT NOT NULL,                       -- REF infraestructura.almacenes
    id_producto INT NOT NULL,                      -- REF catalogo.productos
    id_empleado_autoriza INT NOT NULL,             -- REF identidad.empleados
    tipo_ajuste inventarios.tipo_ajuste_enum NOT NULL,
    cantidad_ajustada INT NOT NULL,
    fecha_ajuste TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    justificacion VARCHAR(250) NOT NULL,
    estado inventarios.estado_ajuste_enum NOT NULL,
    rechazo BOOLEAN NOT NULL DEFAULT FALSE,

    -- FKs
    CONSTRAINT fk_ajuste_inventario_item FOREIGN KEY (id_sede, id_almacen, id_producto) 
        REFERENCES inventarios.inventarios(id_sede, id_almacen, id_producto) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_ajustes_inventario PRIMARY KEY (id_ajuste, id_sede),
    CONSTRAINT chk_cantidad_ajustada_positiva CHECK (cantidad_ajustada > 0)
) PARTITION BY LIST (id_sede);

-- Fragmentos Físicos Locales de Ajustes por Sede (Nodos 1 a 5)
CREATE TABLE inventarios.ajustes_inventario_sede_1 PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (1);
CREATE TABLE inventarios.ajustes_inventario_sede_2 PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (2);
CREATE TABLE inventarios.ajustes_inventario_sede_3 PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (3);
CREATE TABLE inventarios.ajustes_inventario_sede_4 PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (4);
CREATE TABLE inventarios.ajustes_inventario_sede_5 PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (5);



-- ============================================================================
-- SECCIÓN 1 (BD inventarios): PARTICIONES SEDES 1 A 5 Y BLINDAJE CHECK
-- ============================================================================

CREATE TABLE IF NOT EXISTS inventarios.inventarios_sede_1
    PARTITION OF inventarios.inventarios FOR VALUES IN (1);
CREATE TABLE IF NOT EXISTS inventarios.inventarios_sede_2
    PARTITION OF inventarios.inventarios FOR VALUES IN (2);
CREATE TABLE IF NOT EXISTS inventarios.inventarios_sede_3
    PARTITION OF inventarios.inventarios FOR VALUES IN (3);
CREATE TABLE IF NOT EXISTS inventarios.inventarios_sede_4
    PARTITION OF inventarios.inventarios FOR VALUES IN (4);
CREATE TABLE IF NOT EXISTS inventarios.inventarios_sede_5
    PARTITION OF inventarios.inventarios FOR VALUES IN (5);

ALTER TABLE inventarios.inventarios_sede_1
    DROP CONSTRAINT IF EXISTS chk_frag_inv_sede_1,
    ADD CONSTRAINT chk_frag_inv_sede_1 CHECK (id_sede = 1);
ALTER TABLE inventarios.inventarios_sede_2
    DROP CONSTRAINT IF EXISTS chk_frag_inv_sede_2,
    ADD CONSTRAINT chk_frag_inv_sede_2 CHECK (id_sede = 2);
ALTER TABLE inventarios.inventarios_sede_3
    DROP CONSTRAINT IF EXISTS chk_frag_inv_sede_3,
    ADD CONSTRAINT chk_frag_inv_sede_3 CHECK (id_sede = 3);
ALTER TABLE inventarios.inventarios_sede_4
    DROP CONSTRAINT IF EXISTS chk_frag_inv_sede_4,
    ADD CONSTRAINT chk_frag_inv_sede_4 CHECK (id_sede = 4);
ALTER TABLE inventarios.inventarios_sede_5
    DROP CONSTRAINT IF EXISTS chk_frag_inv_sede_5,
    ADD CONSTRAINT chk_frag_inv_sede_5 CHECK (id_sede = 5);

CREATE TABLE IF NOT EXISTS inventarios.ajustes_inventario_sede_1
    PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (1);
CREATE TABLE IF NOT EXISTS inventarios.ajustes_inventario_sede_2
    PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (2);
CREATE TABLE IF NOT EXISTS inventarios.ajustes_inventario_sede_3
    PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (3);
CREATE TABLE IF NOT EXISTS inventarios.ajustes_inventario_sede_4
    PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (4);
CREATE TABLE IF NOT EXISTS inventarios.ajustes_inventario_sede_5
    PARTITION OF inventarios.ajustes_inventario FOR VALUES IN (5);

ALTER TABLE inventarios.ajustes_inventario_sede_1
    DROP CONSTRAINT IF EXISTS chk_frag_ajustes_sede_1,
    ADD CONSTRAINT chk_frag_ajustes_sede_1 CHECK (id_sede = 1);
ALTER TABLE inventarios.ajustes_inventario_sede_2
    DROP CONSTRAINT IF EXISTS chk_frag_ajustes_sede_2,
    ADD CONSTRAINT chk_frag_ajustes_sede_2 CHECK (id_sede = 2);
ALTER TABLE inventarios.ajustes_inventario_sede_3
    DROP CONSTRAINT IF EXISTS chk_frag_ajustes_sede_3,
    ADD CONSTRAINT chk_frag_ajustes_sede_3 CHECK (id_sede = 3);
ALTER TABLE inventarios.ajustes_inventario_sede_4
    DROP CONSTRAINT IF EXISTS chk_frag_ajustes_sede_4,
    ADD CONSTRAINT chk_frag_ajustes_sede_4 CHECK (id_sede = 4);
ALTER TABLE inventarios.ajustes_inventario_sede_5
    DROP CONSTRAINT IF EXISTS chk_frag_ajustes_sede_5,
    ADD CONSTRAINT chk_frag_ajustes_sede_5 CHECK (id_sede = 5);



-- ============================================================================
-- BLOQUE 6: INVENTARIOS, TRANSFERENCIAS Y AJUSTES
-- Ejecutar en BD: inventarios (db.fohderjgkhwytgqkossg.supabase.co)
-- Requiere dblink hacia: infraestructura (Bloque 1) y transporte (Bloque 5)
-- ============================================================================
CREATE EXTENSION IF NOT EXISTS dblink;
SET search_path TO public, extensions;

CREATE OR REPLACE FUNCTION public.dblink_conn_infraestructura()
RETURNS text AS $$
    SELECT $$host=db.bmczssqghdhbdgljqrmi.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_transporte()
RETURNS text AS $$
    SELECT $$host=db.iyfbwiglguhhalxqruoi.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

-- Validación previa para evitar violación FK 23503 si faltan despachos en transporte
DO $$
DECLARE
    cnt_trf BIGINT;
BEGIN
    SELECT cnt INTO cnt_trf FROM dblink(
        public.dblink_conn_transporte(),
        'SELECT COUNT(*)::bigint FROM transporte.despachos_transporte WHERE tipo_operacion = ''TRANSFERENCIA_SEDE'''
    ) AS t(cnt BIGINT);
    IF COALESCE(cnt_trf, 0) = 0 THEN
        RAISE EXCEPTION 'Faltan despachos TRANSFERENCIA_SEDE en transporte: ejecute primero 05_transporte.sql o RepararDatosFaltantesDBLink.sql';
    END IF;
END $$;

BEGIN;

WITH almacenes_remotos AS (
    SELECT id_sede, id_almacen
    FROM dblink(
        public.dblink_conn_infraestructura(),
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
    public.dblink_conn_transporte(),
    $$SELECT id_relacion, id_despacho FROM transporte.despachos_transporte WHERE tipo_operacion = 'TRANSFERENCIA_SEDE'$$
) AS dsp(id_relacion UUID, id_despacho UUID)
  ON dsp.id_relacion = ('018f0000-000a-7000-8000-' || LPAD(TO_HEX(300 + i), 12, '0'))::uuid
ON CONFLICT (id_transferencia) DO NOTHING;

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

COMMIT;
