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
-- 5. MICROSERVICIO DE COMPRAS Y ABASTECIMIENTO (compras)
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS compras;

CREATE TYPE compras.estado_orden_enum AS ENUM (
    'EMITIDA', 
    'RECIBIDA_PARCIAL', 
    'COMPLETADA', 
    'CANCELADA'
);

CREATE TYPE compras.estado_recepcion_enum AS ENUM (
    'ACEPTADA_TOTAL', 
    'ACEPTADA_PARCIAL', 
    'RECHAZADA'
);

-- TABLA 19: compras.ordenes_compra
CREATE TABLE compras.ordenes_compra (
    -- Columnas
    id_orden_compra UUID NOT NULL,
    id_relacion UUID NOT NULL,
    id_proveedor INT NOT NULL,                     -- REF terceros.proveedores
    id_almacen_destino INT NOT NULL,               -- REF infraestructura.almacenes
    id_empleado INT NOT NULL,                      -- REF identidad.empleados
    fecha_orden DATE NOT NULL DEFAULT CURRENT_DATE,
    fecha_estimada DATE NOT NULL,
    estado compras.estado_orden_enum NOT NULL,
    rechazo BOOLEAN NOT NULL DEFAULT FALSE,

    -- FKs
    -- (Relaciones inter-esquema documentadas como REF)

    -- Constraints
    CONSTRAINT pk_ordenes_compra PRIMARY KEY (id_orden_compra),
    CONSTRAINT chk_fecha_estimada_orden CHECK (fecha_estimada >= fecha_orden)
);

-- TABLA 20: compras.detalle_orden_compra
CREATE TABLE compras.detalle_orden_compra (
    -- Columnas
    id_orden_compra UUID NOT NULL,
    id_producto INT NOT NULL,                      -- REF catalogo.productos
    cantidad_solicitada INT NOT NULL,
    costo_unitario NUMERIC(12,2) NOT NULL,

    -- FKs
    CONSTRAINT fk_detalle_oc_orden FOREIGN KEY (id_orden_compra) 
        REFERENCES compras.ordenes_compra(id_orden_compra) ON DELETE CASCADE,

    -- Constraints
    CONSTRAINT pk_detalle_orden_compra PRIMARY KEY (id_orden_compra, id_producto),
    CONSTRAINT chk_cant_solicitada_positiva CHECK (cantidad_solicitada > 0),
    CONSTRAINT chk_costo_unitario_positivo CHECK (costo_unitario > 0)
);

-- TABLA 21: compras.recepciones_compra
CREATE TABLE compras.recepciones_compra (
    -- Columnas
    id_recepcion UUID NOT NULL DEFAULT public.gen_uuidv7(),
    id_relacion UUID NOT NULL,
    id_orden_compra UUID NOT NULL,
    id_despacho UUID NOT NULL,                     -- REF transporte.despachos_transporte
    fecha_recepcion DATE NOT NULL DEFAULT CURRENT_DATE,
    estado compras.estado_recepcion_enum NOT NULL,
    rechazo BOOLEAN NOT NULL DEFAULT FALSE,

    -- FKs
    CONSTRAINT fk_recepciones_orden_compra FOREIGN KEY (id_orden_compra) 
        REFERENCES compras.ordenes_compra(id_orden_compra) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_recepciones_compra PRIMARY KEY (id_recepcion)
);

-- TABLA 22: compras.detalle_recepcion
CREATE TABLE compras.detalle_recepcion (
    -- Columnas
    id_recepcion UUID NOT NULL,
    id_producto INT NOT NULL,                      -- REF catalogo.productos
    cantidad_recibida INT NOT NULL,

    -- FKs
    CONSTRAINT fk_detalle_rec_recepcion FOREIGN KEY (id_recepcion) 
        REFERENCES compras.recepciones_compra(id_recepcion) ON DELETE CASCADE,

    -- Constraints
    CONSTRAINT pk_detalle_recepcion PRIMARY KEY (id_recepcion, id_producto),
    CONSTRAINT chk_cant_recibida_positiva CHECK (cantidad_recibida > 0)
);



-- ============================================================================
-- BLOQUE 7: COMPRAS Y ABASTECIMIENTO (60 Órdenes, Detalles y 52 Recepciones)
-- Ejecutar en BD: compras (db.meeteiojviaikxituqcj.supabase.co)
-- Requiere dblink hacia: catalogo (Bloque 2) y transporte (Bloque 5)
-- ============================================================================
CREATE EXTENSION IF NOT EXISTS dblink;
SET search_path TO public, extensions;

CREATE OR REPLACE FUNCTION public.dblink_conn_catalogo()
RETURNS text AS $$
    SELECT $$host=db.vpevdalmgboggmedflfa.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_transporte()
RETURNS text AS $$
    SELECT $$host=db.iyfbwiglguhhalxqruoi.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

-- Validación previa para evitar violación FK 23503 si faltan despachos en transporte
DO $$
DECLARE
    cnt_cmp BIGINT;
BEGIN
    SELECT cnt INTO cnt_cmp FROM dblink(
        public.dblink_conn_transporte(),
        'SELECT COUNT(*)::bigint FROM transporte.despachos_transporte WHERE tipo_operacion = ''RECEPCION_COMPRA'''
    ) AS t(cnt BIGINT);
    IF COALESCE(cnt_cmp, 0) = 0 THEN
        RAISE EXCEPTION 'Faltan despachos RECEPCION_COMPRA en transporte: ejecute primero 05_transporte.sql o RepararDatosFaltantesDBLink.sql';
    END IF;
END $$;

BEGIN;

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
    public.dblink_conn_catalogo(),
    'SELECT id_producto, precio_lista FROM catalogo.productos'
) AS p(id_producto INT, precio_lista NUMERIC(12,2))
  ON p.id_producto = (((i * 3) % 75) + 1)
ON CONFLICT (id_orden_compra, id_producto) DO NOTHING;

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
    public.dblink_conn_transporte(),
    $$SELECT id_relacion, id_despacho FROM transporte.despachos_transporte WHERE tipo_operacion = 'RECEPCION_COMPRA'$$
) AS dsp(id_relacion UUID, id_despacho UUID)
  ON dsp.id_relacion = ('018f0000-000a-7000-8000-' || LPAD(TO_HEX(100 + i), 12, '0'))::uuid
ON CONFLICT (id_recepcion) DO NOTHING;

INSERT INTO compras.detalle_recepcion (id_recepcion, id_producto, cantidad_recibida)
SELECT r.id_recepcion,
       ((i * 3) % 75) + 1,
       CASE WHEN i BETWEEN 43 AND 52 THEN 50 ELSE 100 END
FROM generate_series(1, 52) AS i
JOIN compras.recepciones_compra r
  ON r.id_recepcion = ('018f0000-0004-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid
ON CONFLICT (id_recepcion, id_producto) DO NOTHING;

COMMIT;
