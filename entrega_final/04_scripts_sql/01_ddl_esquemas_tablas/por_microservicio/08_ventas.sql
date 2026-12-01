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
-- 7. MICROSERVICIO DE VENTAS Y PAGOS (ventas)
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS ventas;

CREATE TYPE ventas.estado_pedido_enum AS ENUM (
    'PENDIENTE', 
    'CONFIRMADO', 
    'DESPACHADO', 
    'ENTREGADO', 
    'CANCELADO'
);

CREATE TYPE ventas.medio_pago_enum AS ENUM (
    'TRANSFERENCIA', 
    'TARJETA_CREDITO', 
    'TARJETA_DEBITO', 
    'EFECTIVO', 
    'CHEQUE', 
    'CREDITO_DIRECTO'
);

CREATE TYPE ventas.estado_pago_enum AS ENUM (
    'PENDIENTE', 
    'CONFIRMADO', 
    'RECHAZADO', 
    'ANULADO'
);

CREATE TYPE ventas.tipo_motivo_enum AS ENUM (
    'DEFECTO_FABRICA', 
    'AVERIA_ENTREGA', 
    'ERROR_DESPACHO', 
    'PRODUCTO_VENCIDO', 
    'DESISTIMIENTO_CLIENTE', 
    'INCUMPLIMIENTO_ENTREGA'
);

CREATE TYPE ventas.estado_general_enum AS ENUM (
    'ACTIVO', 
    'INACTIVO'
);

CREATE TYPE ventas.estado_devolucion_enum AS ENUM (
    'SOLICITADA', 
    'APROBADA', 
    'RECHAZADA', 
    'PROCESADA'
);

CREATE TYPE ventas.condicion_producto_enum AS ENUM (
    'APTO_REVENTA', 
    'AVERIADO', 
    'DEFECTUOSO', 
    'VENCIDO'
);

-- TABLA 27: ventas.pedidos_venta (Fragmentada horizontalmente por id_sede)
CREATE TABLE ventas.pedidos_venta (
    -- Columnas
    id_pedido UUID NOT NULL DEFAULT public.gen_uuidv7(),
    id_sede INT NOT NULL,                          -- REF infraestructura.sedes
    id_relacion UUID NOT NULL,
    id_almacen INT NOT NULL,                       -- REF infraestructura.almacenes
    id_cliente INT NOT NULL,                       -- REF terceros.clientes
    id_direccion_entrega UUID NOT NULL,            -- REF terceros.direcciones_cliente (UUID inmutable)
    id_empleado INT NOT NULL,                      -- REF identidad.empleados
    id_despacho UUID,                              -- REF transporte.despachos_transporte
    fecha_pedido DATE NOT NULL DEFAULT CURRENT_DATE,
    estado ventas.estado_pedido_enum NOT NULL,
    total_registrado NUMERIC(14,2) NOT NULL,
    rechazo BOOLEAN NOT NULL DEFAULT FALSE,

    -- FKs
    -- (Relaciones inter-esquema documentadas como REF)

    -- Constraints
    CONSTRAINT pk_pedidos_venta PRIMARY KEY (id_pedido, id_sede),
    CONSTRAINT uq_pedidos_venta_id_sede UNIQUE (id_pedido, id_sede),
    CONSTRAINT chk_total_registrado_positivo CHECK (total_registrado > 0)
) PARTITION BY LIST (id_sede);

-- Fragmentos Físicos Locales de Pedidos de Venta por Sede (Nodos 1 a 5)
CREATE TABLE ventas.pedidos_venta_sede_1 PARTITION OF ventas.pedidos_venta FOR VALUES IN (1);
CREATE TABLE ventas.pedidos_venta_sede_2 PARTITION OF ventas.pedidos_venta FOR VALUES IN (2);
CREATE TABLE ventas.pedidos_venta_sede_3 PARTITION OF ventas.pedidos_venta FOR VALUES IN (3);
CREATE TABLE ventas.pedidos_venta_sede_4 PARTITION OF ventas.pedidos_venta FOR VALUES IN (4);
CREATE TABLE ventas.pedidos_venta_sede_5 PARTITION OF ventas.pedidos_venta FOR VALUES IN (5);

-- TABLA 28: ventas.detalle_pedido
CREATE TABLE ventas.detalle_pedido (
    -- Columnas
    id_pedido UUID NOT NULL,
    id_sede INT NOT NULL,
    id_producto INT NOT NULL,                      -- REF catalogo.productos
    cantidad INT NOT NULL,
    precio_unitario NUMERIC(12,2) NOT NULL,

    -- FKs
    CONSTRAINT fk_detalle_pedido_cabecera FOREIGN KEY (id_pedido, id_sede) 
        REFERENCES ventas.pedidos_venta(id_pedido, id_sede) ON DELETE CASCADE,

    -- Constraints
    CONSTRAINT pk_detalle_pedido PRIMARY KEY (id_pedido, id_sede, id_producto),
    CONSTRAINT chk_cantidad_pedido_positiva CHECK (cantidad > 0),
    CONSTRAINT chk_precio_unitario_positivo CHECK (precio_unitario > 0)
) PARTITION BY LIST (id_sede);

-- Fragmentos Físicos Derivados de Detalle de Pedido por Sede (Nodos 1 a 5)
CREATE TABLE ventas.detalle_pedido_sede_1 PARTITION OF ventas.detalle_pedido FOR VALUES IN (1);
CREATE TABLE ventas.detalle_pedido_sede_2 PARTITION OF ventas.detalle_pedido FOR VALUES IN (2);
CREATE TABLE ventas.detalle_pedido_sede_3 PARTITION OF ventas.detalle_pedido FOR VALUES IN (3);
CREATE TABLE ventas.detalle_pedido_sede_4 PARTITION OF ventas.detalle_pedido FOR VALUES IN (4);
CREATE TABLE ventas.detalle_pedido_sede_5 PARTITION OF ventas.detalle_pedido FOR VALUES IN (5);

-- TABLA 29: ventas.pagos
CREATE TABLE ventas.pagos (
    -- Columnas
    id_pago UUID NOT NULL DEFAULT public.gen_uuidv7(),
    id_pedido UUID NOT NULL,
    id_sede INT NOT NULL,
    fecha_pago DATE NOT NULL DEFAULT CURRENT_DATE,
    valor NUMERIC(14,2) NOT NULL,
    medio_pago ventas.medio_pago_enum NOT NULL,
    estado ventas.estado_pago_enum NOT NULL,
    rechazo BOOLEAN NOT NULL DEFAULT FALSE,

    -- FKs
    CONSTRAINT fk_pagos_pedido FOREIGN KEY (id_pedido, id_sede) 
        REFERENCES ventas.pedidos_venta(id_pedido, id_sede) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_pagos PRIMARY KEY (id_pago, id_sede),
    CONSTRAINT chk_valor_pago_positivo CHECK (valor > 0)
) PARTITION BY LIST (id_sede);

-- Fragmentos Físicos Derivados de Pagos por Sede (Nodos 1 a 5)
CREATE TABLE ventas.pagos_sede_1 PARTITION OF ventas.pagos FOR VALUES IN (1);
CREATE TABLE ventas.pagos_sede_2 PARTITION OF ventas.pagos FOR VALUES IN (2);
CREATE TABLE ventas.pagos_sede_3 PARTITION OF ventas.pagos FOR VALUES IN (3);
CREATE TABLE ventas.pagos_sede_4 PARTITION OF ventas.pagos FOR VALUES IN (4);
CREATE TABLE ventas.pagos_sede_5 PARTITION OF ventas.pagos FOR VALUES IN (5);

-- TABLA 30: ventas.motivos_devolucion
CREATE TABLE ventas.motivos_devolucion (
    -- Columnas
    id_motivo SERIAL,
    codigo_motivo VARCHAR(20) NOT NULL,
    tipo_motivo ventas.tipo_motivo_enum NOT NULL,
    descripcion VARCHAR(200) NOT NULL,
    afecta_inventario_disponible BOOLEAN NOT NULL,
    estado ventas.estado_general_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    -- (Sin llaves foráneas)

    -- Constraints
    CONSTRAINT pk_motivos_devolucion PRIMARY KEY (id_motivo),
    CONSTRAINT uq_motivos_codigo UNIQUE (codigo_motivo),
    CONSTRAINT uq_motivos_tipo UNIQUE (tipo_motivo)
);

-- TABLA 31: ventas.devoluciones
CREATE TABLE ventas.devoluciones (
    -- Columnas
    id_devolucion UUID NOT NULL DEFAULT public.gen_uuidv7(),
    id_relacion UUID NOT NULL,
    id_pedido UUID NOT NULL,
    id_sede INT NOT NULL,
    id_motivo INT NOT NULL,
    fecha_solicitud DATE NOT NULL DEFAULT CURRENT_DATE,
    estado ventas.estado_devolucion_enum NOT NULL,
    rechazo BOOLEAN NOT NULL DEFAULT FALSE,

    -- FKs
    CONSTRAINT fk_devoluciones_pedido FOREIGN KEY (id_pedido, id_sede) 
        REFERENCES ventas.pedidos_venta(id_pedido, id_sede) ON DELETE RESTRICT,
    CONSTRAINT fk_devoluciones_motivo FOREIGN KEY (id_motivo) 
        REFERENCES ventas.motivos_devolucion(id_motivo) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_devoluciones PRIMARY KEY (id_devolucion)
);

-- TABLA 32: ventas.detalle_devolucion
CREATE TABLE ventas.detalle_devolucion (
    -- Columnas
    id_devolucion UUID NOT NULL,
    id_producto INT NOT NULL,                      -- REF catalogo.productos
    cantidad INT NOT NULL,
    condicion_producto ventas.condicion_producto_enum NOT NULL,

    -- FKs
    CONSTRAINT fk_detalle_dev_devolucion FOREIGN KEY (id_devolucion) 
        REFERENCES ventas.devoluciones(id_devolucion) ON DELETE CASCADE,

    -- Constraints
    CONSTRAINT pk_detalle_devolucion PRIMARY KEY (id_devolucion, id_producto),
    CONSTRAINT chk_cantidad_devuelta_positiva CHECK (cantidad > 0)
);



-- ============================================================================
-- SECCIÓN 2 (BD ventas): PARTICIONES SEDES 1 A 5 Y BLINDAJE CHECK
-- ============================================================================

CREATE TABLE IF NOT EXISTS ventas.pedidos_venta_sede_1
    PARTITION OF ventas.pedidos_venta FOR VALUES IN (1);
CREATE TABLE IF NOT EXISTS ventas.pedidos_venta_sede_2
    PARTITION OF ventas.pedidos_venta FOR VALUES IN (2);
CREATE TABLE IF NOT EXISTS ventas.pedidos_venta_sede_3
    PARTITION OF ventas.pedidos_venta FOR VALUES IN (3);
CREATE TABLE IF NOT EXISTS ventas.pedidos_venta_sede_4
    PARTITION OF ventas.pedidos_venta FOR VALUES IN (4);
CREATE TABLE IF NOT EXISTS ventas.pedidos_venta_sede_5
    PARTITION OF ventas.pedidos_venta FOR VALUES IN (5);

ALTER TABLE ventas.pedidos_venta_sede_1
    DROP CONSTRAINT IF EXISTS chk_frag_pedidos_sede_1,
    ADD CONSTRAINT chk_frag_pedidos_sede_1 CHECK (id_sede = 1);
ALTER TABLE ventas.pedidos_venta_sede_2
    DROP CONSTRAINT IF EXISTS chk_frag_pedidos_sede_2,
    ADD CONSTRAINT chk_frag_pedidos_sede_2 CHECK (id_sede = 2);
ALTER TABLE ventas.pedidos_venta_sede_3
    DROP CONSTRAINT IF EXISTS chk_frag_pedidos_sede_3,
    ADD CONSTRAINT chk_frag_pedidos_sede_3 CHECK (id_sede = 3);
ALTER TABLE ventas.pedidos_venta_sede_4
    DROP CONSTRAINT IF EXISTS chk_frag_pedidos_sede_4,
    ADD CONSTRAINT chk_frag_pedidos_sede_4 CHECK (id_sede = 4);
ALTER TABLE ventas.pedidos_venta_sede_5
    DROP CONSTRAINT IF EXISTS chk_frag_pedidos_sede_5,
    ADD CONSTRAINT chk_frag_pedidos_sede_5 CHECK (id_sede = 5);

CREATE TABLE IF NOT EXISTS ventas.detalle_pedido_sede_1
    PARTITION OF ventas.detalle_pedido FOR VALUES IN (1);
CREATE TABLE IF NOT EXISTS ventas.detalle_pedido_sede_2
    PARTITION OF ventas.detalle_pedido FOR VALUES IN (2);
CREATE TABLE IF NOT EXISTS ventas.detalle_pedido_sede_3
    PARTITION OF ventas.detalle_pedido FOR VALUES IN (3);
CREATE TABLE IF NOT EXISTS ventas.detalle_pedido_sede_4
    PARTITION OF ventas.detalle_pedido FOR VALUES IN (4);
CREATE TABLE IF NOT EXISTS ventas.detalle_pedido_sede_5
    PARTITION OF ventas.detalle_pedido FOR VALUES IN (5);

ALTER TABLE ventas.detalle_pedido_sede_1
    DROP CONSTRAINT IF EXISTS chk_frag_det_ped_sede_1,
    ADD CONSTRAINT chk_frag_det_ped_sede_1 CHECK (id_sede = 1);
ALTER TABLE ventas.detalle_pedido_sede_2
    DROP CONSTRAINT IF EXISTS chk_frag_det_ped_sede_2,
    ADD CONSTRAINT chk_frag_det_ped_sede_2 CHECK (id_sede = 2);
ALTER TABLE ventas.detalle_pedido_sede_3
    DROP CONSTRAINT IF EXISTS chk_frag_det_ped_sede_3,
    ADD CONSTRAINT chk_frag_det_ped_sede_3 CHECK (id_sede = 3);
ALTER TABLE ventas.detalle_pedido_sede_4
    DROP CONSTRAINT IF EXISTS chk_frag_det_ped_sede_4,
    ADD CONSTRAINT chk_frag_det_ped_sede_4 CHECK (id_sede = 4);
ALTER TABLE ventas.detalle_pedido_sede_5
    DROP CONSTRAINT IF EXISTS chk_frag_det_ped_sede_5,
    ADD CONSTRAINT chk_frag_det_ped_sede_5 CHECK (id_sede = 5);

CREATE TABLE IF NOT EXISTS ventas.pagos_sede_1
    PARTITION OF ventas.pagos FOR VALUES IN (1);
CREATE TABLE IF NOT EXISTS ventas.pagos_sede_2
    PARTITION OF ventas.pagos FOR VALUES IN (2);
CREATE TABLE IF NOT EXISTS ventas.pagos_sede_3
    PARTITION OF ventas.pagos FOR VALUES IN (3);
CREATE TABLE IF NOT EXISTS ventas.pagos_sede_4
    PARTITION OF ventas.pagos FOR VALUES IN (4);
CREATE TABLE IF NOT EXISTS ventas.pagos_sede_5
    PARTITION OF ventas.pagos FOR VALUES IN (5);

ALTER TABLE ventas.pagos_sede_1
    DROP CONSTRAINT IF EXISTS chk_frag_pagos_sede_1,
    ADD CONSTRAINT chk_frag_pagos_sede_1 CHECK (id_sede = 1);
ALTER TABLE ventas.pagos_sede_2
    DROP CONSTRAINT IF EXISTS chk_frag_pagos_sede_2,
    ADD CONSTRAINT chk_frag_pagos_sede_2 CHECK (id_sede = 2);
ALTER TABLE ventas.pagos_sede_3
    DROP CONSTRAINT IF EXISTS chk_frag_pagos_sede_3,
    ADD CONSTRAINT chk_frag_pagos_sede_3 CHECK (id_sede = 3);
ALTER TABLE ventas.pagos_sede_4
    DROP CONSTRAINT IF EXISTS chk_frag_pagos_sede_4,
    ADD CONSTRAINT chk_frag_pagos_sede_4 CHECK (id_sede = 4);
ALTER TABLE ventas.pagos_sede_5
    DROP CONSTRAINT IF EXISTS chk_frag_pagos_sede_5,
    ADD CONSTRAINT chk_frag_pagos_sede_5 CHECK (id_sede = 5);



-- ============================================================================
-- BLOQUE 8: VENTAS, PAGOS Y DEVOLUCIONES (300 Pedidos, Pagos y 20 Devoluciones)
-- Ejecutar en BD: ventas (db.ijxqrhcvitukgepnoabd.supabase.co)
-- Requiere dblink hacia: terceros (Bloque 4) y transporte (Bloque 5)
-- ============================================================================
CREATE EXTENSION IF NOT EXISTS dblink;
SET search_path TO public, extensions;

CREATE OR REPLACE FUNCTION public.dblink_conn_terceros()
RETURNS text AS $$
    SELECT $$host=db.yjhcazrggoggxbfxeyur.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_transporte()
RETURNS text AS $$
    SELECT $$host=db.iyfbwiglguhhalxqruoi.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

BEGIN;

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
        public.dblink_conn_terceros(),
        'SELECT id_cliente, id_direccion FROM terceros.direcciones_cliente WHERE es_principal = TRUE'
    ) AS dir(id_cliente INT, id_direccion UUID)
),
despachos_ventas AS (
    SELECT id_relacion, id_despacho
    FROM dblink(
        public.dblink_conn_transporte(),
        $$SELECT id_relacion, id_despacho FROM transporte.despachos_transporte WHERE tipo_operacion = 'DESPACHO_VENTA'$$
    ) AS dsp(id_relacion UUID, id_despacho UUID)
)
INSERT INTO ventas.pedidos_venta (id_pedido, id_sede, id_relacion, id_almacen, id_cliente, id_direccion_entrega, id_empleado, id_despacho, fecha_pedido, estado, total_registrado, rechazo)
SELECT ('018f0000-0006-7000-8000-' || LPAD(TO_HEX(i), 12, '0'))::uuid,
       CASE WHEN i <= 90 THEN 1 WHEN i <= 160 THEN 2 WHEN i <= 220 THEN 3 ELSE 4 END AS s_id,
       ('018f0000-000a-7000-8000-' || LPAD(TO_HEX(1000 + i), 12, '0'))::uuid,
       CASE WHEN i <= 90 THEN 1 WHEN i <= 160 THEN 2 WHEN i <= 220 THEN 3 ELSE 4 END AS alm_id,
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

COMMIT;
