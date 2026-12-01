-- ============================================================================
-- FASE 6: Vistas Administrativas Materializadas, Bitácora de Refresco y
-- Función/Trigger de Sincronización Automática para reportes.
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS reportes;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS reportes.eventos_refresco_vistas (
    id_evento UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    esquema_origen VARCHAR(40) NOT NULL,
    tabla_origen VARCHAR(80) NOT NULL,
    operacion VARCHAR(20) NOT NULL,
    fecha_disparo TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    estado VARCHAR(20) NOT NULL DEFAULT 'PROCESADO',
    detalle TEXT DEFAULT ''
);

CREATE INDEX IF NOT EXISTS idx_reportes_eventos_fecha
    ON reportes.eventos_refresco_vistas (fecha_disparo DESC);

-- Vistas administrativas materializadas (idempotentes)
DO $$
BEGIN
    IF to_regclass('reportes.mv_resumen_ventas_sede') IS NULL THEN
        IF to_regclass('reportes.vw_pedidos_venta_consolidado') IS NOT NULL THEN
            BEGIN
                EXECUTE $sql$
                    CREATE MATERIALIZED VIEW reportes.mv_resumen_ventas_sede AS
                    SELECT
                        id_sede,
                        COUNT(*)::INT AS total_pedidos,
                        COUNT(*) FILTER (WHERE estado IN ('CONFIRMADO', 'DESPACHADO', 'ENTREGADO'))::INT AS pedidos_confirmados,
                        COUNT(*) FILTER (WHERE estado = 'CANCELADO' OR rechazo = TRUE)::INT AS pedidos_cancelados,
                        COALESCE(SUM(total_registrado) FILTER (WHERE NOT rechazo), 0)::NUMERIC(14,2) AS monto_total
                    FROM reportes.vw_pedidos_venta_consolidado
                    GROUP BY id_sede
                    WITH DATA;
                $sql$;
            EXCEPTION WHEN OTHERS THEN
                EXECUTE $sql$
                    CREATE MATERIALIZED VIEW reportes.mv_resumen_ventas_sede AS
                    SELECT 1::INT AS id_sede, 0::INT AS total_pedidos, 0::INT AS pedidos_confirmados,
                           0::INT AS pedidos_cancelados, 0::NUMERIC(14,2) AS monto_total
                    WHERE FALSE
                    WITH NO DATA;
                $sql$;
            END;
        END IF;
    END IF;
END $$;

DO $$
BEGIN
    IF to_regclass('reportes.mv_alertas_inventario') IS NULL THEN
        IF to_regclass('reportes.vw_inventarios_consolidado') IS NOT NULL THEN
            BEGIN
                EXECUTE $sql$
                    CREATE MATERIALIZED VIEW reportes.mv_alertas_inventario AS
                    SELECT
                        id_sede,
                        id_almacen,
                        id_producto,
                        existencia_fisica,
                        existencia_reservada,
                        existencia_disponible,
                        stock_minimo,
                        (existencia_disponible <= stock_minimo) AS requiere_reposicion
                    FROM reportes.vw_inventarios_consolidado
                    WHERE existencia_disponible <= stock_minimo
                    WITH DATA;
                $sql$;
            EXCEPTION WHEN OTHERS THEN
                EXECUTE $sql$
                    CREATE MATERIALIZED VIEW reportes.mv_alertas_inventario AS
                    SELECT 1::INT AS id_sede, 1::INT AS id_almacen, 1::INT AS id_producto,
                           0::INT AS existencia_fisica, 0::INT AS existencia_reservada,
                           0::INT AS existencia_disponible, 0::INT AS stock_minimo,
                           FALSE AS requiere_reposicion
                    WHERE FALSE
                    WITH NO DATA;
                $sql$;
            END;
        END IF;
    END IF;
END $$;

DO $$
BEGIN
    IF to_regclass('reportes.mv_resumen_ventas_sede') IS NOT NULL THEN
        CREATE UNIQUE INDEX IF NOT EXISTS uidx_mv_resumen_ventas_sede
            ON reportes.mv_resumen_ventas_sede (id_sede);
    END IF;
    IF to_regclass('reportes.mv_alertas_inventario') IS NOT NULL THEN
        CREATE UNIQUE INDEX IF NOT EXISTS uidx_mv_alertas_inventario
            ON reportes.mv_alertas_inventario (id_sede, id_almacen, id_producto);
    END IF;
END $$;

-- Función invocada tanto por Triggers PostgreSQL como por el suscriptor único Redis Pub/Sub
CREATE OR REPLACE FUNCTION reportes.fn_refrescar_vistas_administrativas(
    p_esquema VARCHAR,
    p_tabla VARCHAR,
    p_operacion VARCHAR
)
RETURNS UUID
LANGUAGE plpgsql
AS $$
DECLARE
    v_event_id UUID;
    v_status VARCHAR(20) := 'PROCESADO';
    v_detalle TEXT := 'Vistas administrativas actualizadas';
BEGIN
    BEGIN
        IF to_regclass('reportes.mv_resumen_ventas_sede') IS NOT NULL THEN
            REFRESH MATERIALIZED VIEW reportes.mv_resumen_ventas_sede;
        END IF;
        IF to_regclass('reportes.mv_alertas_inventario') IS NOT NULL THEN
            REFRESH MATERIALIZED VIEW reportes.mv_alertas_inventario;
        END IF;
    EXCEPTION WHEN OTHERS THEN
        v_status := 'PARCIAL';
        v_detalle := LEFT(SQLERRM, 200);
    END;

    INSERT INTO reportes.eventos_refresco_vistas (
        esquema_origen, tabla_origen, operacion, estado, detalle
    )
    VALUES (
        COALESCE(NULLIF(p_esquema, ''), 'reportes'),
        COALESCE(NULLIF(p_tabla, ''), 'vistas'),
        COALESCE(NULLIF(p_operacion, ''), 'REFRESH'),
        v_status,
        v_detalle
    )
    RETURNING id_evento INTO v_event_id;

    PERFORM pg_notify(
        'reportes_cambios',
        json_build_object(
            'id_evento', v_event_id,
            'esquema', p_esquema,
            'tabla', p_tabla,
            'operacion', p_operacion,
            'estado', v_status
        )::text
    );

    RETURN v_event_id;
END;
$$;

-- Función trigger reutilizable en tablas administrativas/transaccionales locales
CREATE OR REPLACE FUNCTION reportes.trg_refrescar_desde_auditoria()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    PERFORM pg_notify(
        'reportes_cambios',
        json_build_object(
            'esquema', TG_TABLE_SCHEMA,
            'tabla', TG_TABLE_NAME,
            'operacion', TG_OP
        )::text
    );
    RETURN NULL;
END;
$$;

-- Trigger de semilla sobre reportes.eventos_refresco_vistas deshabilitado para evitar loops;
-- Los triggers operativos se crean en cada esquema origen hacia pg_notify + reportes.
