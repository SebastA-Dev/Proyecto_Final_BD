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
-- 9. MICROSERVICIO DE REPORTES CORPORATIVOS (reportes)
-- Vistas consolidadas de solo lectura con integración UNION ALL vía dblink
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS reportes;
CREATE EXTENSION IF NOT EXISTS dblink;
SET search_path TO reportes, public, extensions;

CREATE OR REPLACE FUNCTION public.dblink_conn_inventarios()
RETURNS text AS $$
    SELECT $$host=db.fohderjgkhwytgqkossg.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE FUNCTION public.dblink_conn_ventas()
RETURNS text AS $$
    SELECT $$host=db.ijxqrhcvitukgepnoabd.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

CREATE OR REPLACE VIEW reportes.vw_inventarios_consolidado AS
SELECT * FROM dblink(
    public.dblink_conn_inventarios(),
    $q$
    SELECT id_sede, id_almacen, id_producto, id_ubicacion, existencia_fisica, existencia_reservada,
           (existencia_fisica - existencia_reservada) AS existencia_disponible, stock_minimo, fecha_actualizacion
    FROM inventarios.inventarios_sede_1
    UNION ALL
    SELECT id_sede, id_almacen, id_producto, id_ubicacion, existencia_fisica, existencia_reservada,
           (existencia_fisica - existencia_reservada) AS existencia_disponible, stock_minimo, fecha_actualizacion
    FROM inventarios.inventarios_sede_2
    UNION ALL
    SELECT id_sede, id_almacen, id_producto, id_ubicacion, existencia_fisica, existencia_reservada,
           (existencia_fisica - existencia_reservada) AS existencia_disponible, stock_minimo, fecha_actualizacion
    FROM inventarios.inventarios_sede_3
    UNION ALL
    SELECT id_sede, id_almacen, id_producto, id_ubicacion, existencia_fisica, existencia_reservada,
           (existencia_fisica - existencia_reservada) AS existencia_disponible, stock_minimo, fecha_actualizacion
    FROM inventarios.inventarios_sede_4
    UNION ALL
    SELECT id_sede, id_almacen, id_producto, id_ubicacion, existencia_fisica, existencia_reservada,
           (existencia_fisica - existencia_reservada) AS existencia_disponible, stock_minimo, fecha_actualizacion
    FROM inventarios.inventarios_sede_5
    $q$
) AS t(
    id_sede INT,
    id_almacen INT,
    id_producto INT,
    id_ubicacion INT,
    existencia_fisica INT,
    existencia_reservada INT,
    existencia_disponible INT,
    stock_minimo INT,
    fecha_actualizacion TIMESTAMP
);

CREATE OR REPLACE VIEW reportes.vw_ajustes_inventario_consolidado AS
SELECT * FROM dblink(
    public.dblink_conn_inventarios(),
    $q$
    SELECT id_ajuste, id_sede, id_almacen, id_producto, id_empleado_autoriza, tipo_ajuste::varchar(30),
           cantidad_ajustada, fecha_ajuste, justificacion, estado::varchar(20), rechazo
    FROM inventarios.ajustes_inventario_sede_1
    UNION ALL
    SELECT id_ajuste, id_sede, id_almacen, id_producto, id_empleado_autoriza, tipo_ajuste::varchar(30),
           cantidad_ajustada, fecha_ajuste, justificacion, estado::varchar(20), rechazo
    FROM inventarios.ajustes_inventario_sede_2
    UNION ALL
    SELECT id_ajuste, id_sede, id_almacen, id_producto, id_empleado_autoriza, tipo_ajuste::varchar(30),
           cantidad_ajustada, fecha_ajuste, justificacion, estado::varchar(20), rechazo
    FROM inventarios.ajustes_inventario_sede_3
    UNION ALL
    SELECT id_ajuste, id_sede, id_almacen, id_producto, id_empleado_autoriza, tipo_ajuste::varchar(30),
           cantidad_ajustada, fecha_ajuste, justificacion, estado::varchar(20), rechazo
    FROM inventarios.ajustes_inventario_sede_4
    UNION ALL
    SELECT id_ajuste, id_sede, id_almacen, id_producto, id_empleado_autoriza, tipo_ajuste::varchar(30),
           cantidad_ajustada, fecha_ajuste, justificacion, estado::varchar(20), rechazo
    FROM inventarios.ajustes_inventario_sede_5
    $q$
) AS t(
    id_ajuste UUID,
    id_sede INT,
    id_almacen INT,
    id_producto INT,
    id_empleado_autoriza INT,
    tipo_ajuste VARCHAR(30),
    cantidad_ajustada INT,
    fecha_ajuste TIMESTAMP,
    justificacion VARCHAR(250),
    estado VARCHAR(20),
    rechazo BOOLEAN
);

CREATE OR REPLACE VIEW reportes.vw_pedidos_venta_consolidado AS
SELECT * FROM dblink(
    public.dblink_conn_ventas(),
    $q$
    SELECT id_pedido, id_sede, id_relacion, id_almacen, id_cliente, id_direccion_entrega,
           id_empleado, id_despacho, fecha_pedido, estado::varchar(20), total_registrado, rechazo
    FROM ventas.pedidos_venta_sede_1
    UNION ALL
    SELECT id_pedido, id_sede, id_relacion, id_almacen, id_cliente, id_direccion_entrega,
           id_empleado, id_despacho, fecha_pedido, estado::varchar(20), total_registrado, rechazo
    FROM ventas.pedidos_venta_sede_2
    UNION ALL
    SELECT id_pedido, id_sede, id_relacion, id_almacen, id_cliente, id_direccion_entrega,
           id_empleado, id_despacho, fecha_pedido, estado::varchar(20), total_registrado, rechazo
    FROM ventas.pedidos_venta_sede_3
    UNION ALL
    SELECT id_pedido, id_sede, id_relacion, id_almacen, id_cliente, id_direccion_entrega,
           id_empleado, id_despacho, fecha_pedido, estado::varchar(20), total_registrado, rechazo
    FROM ventas.pedidos_venta_sede_4
    UNION ALL
    SELECT id_pedido, id_sede, id_relacion, id_almacen, id_cliente, id_direccion_entrega,
           id_empleado, id_despacho, fecha_pedido, estado::varchar(20), total_registrado, rechazo
    FROM ventas.pedidos_venta_sede_5
    $q$
) AS t(
    id_pedido UUID,
    id_sede INT,
    id_relacion UUID,
    id_almacen INT,
    id_cliente INT,
    id_direccion_entrega UUID,
    id_empleado INT,
    id_despacho UUID,
    fecha_pedido DATE,
    estado VARCHAR(20),
    total_registrado NUMERIC(14,2),
    rechazo BOOLEAN
);

CREATE OR REPLACE VIEW reportes.vw_detalle_pedido_consolidado AS
SELECT * FROM dblink(
    public.dblink_conn_ventas(),
    $q$
    SELECT id_pedido, id_sede, id_producto, cantidad, precio_unitario
    FROM ventas.detalle_pedido_sede_1
    UNION ALL
    SELECT id_pedido, id_sede, id_producto, cantidad, precio_unitario
    FROM ventas.detalle_pedido_sede_2
    UNION ALL
    SELECT id_pedido, id_sede, id_producto, cantidad, precio_unitario
    FROM ventas.detalle_pedido_sede_3
    UNION ALL
    SELECT id_pedido, id_sede, id_producto, cantidad, precio_unitario
    FROM ventas.detalle_pedido_sede_4
    UNION ALL
    SELECT id_pedido, id_sede, id_producto, cantidad, precio_unitario
    FROM ventas.detalle_pedido_sede_5
    $q$
) AS t(
    id_pedido UUID,
    id_sede INT,
    id_producto INT,
    cantidad INT,
    precio_unitario NUMERIC(12,2)
);

CREATE OR REPLACE VIEW reportes.vw_pagos_consolidado AS
SELECT * FROM dblink(
    public.dblink_conn_ventas(),
    $q$
    SELECT id_pago, id_pedido, id_sede, fecha_pago, valor, medio_pago::varchar(30), estado::varchar(20), rechazo
    FROM ventas.pagos_sede_1
    UNION ALL
    SELECT id_pago, id_pedido, id_sede, fecha_pago, valor, medio_pago::varchar(30), estado::varchar(20), rechazo
    FROM ventas.pagos_sede_2
    UNION ALL
    SELECT id_pago, id_pedido, id_sede, fecha_pago, valor, medio_pago::varchar(30), estado::varchar(20), rechazo
    FROM ventas.pagos_sede_3
    UNION ALL
    SELECT id_pago, id_pedido, id_sede, fecha_pago, valor, medio_pago::varchar(30), estado::varchar(20), rechazo
    FROM ventas.pagos_sede_4
    UNION ALL
    SELECT id_pago, id_pedido, id_sede, fecha_pago, valor, medio_pago::varchar(30), estado::varchar(20), rechazo
    FROM ventas.pagos_sede_5
    $q$
) AS t(
    id_pago UUID,
    id_pedido UUID,
    id_sede INT,
    fecha_pago DATE,
    valor NUMERIC(14,2),
    medio_pago VARCHAR(30),
    estado VARCHAR(20),
    rechazo BOOLEAN
);
