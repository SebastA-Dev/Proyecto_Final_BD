-- ============================================================================
-- FASE 2 (IDEA 2): RBAC JERÁRQUICO DE 2 NIVELES (rol_esquemas + rol_tablas)
-- Esquema: identidad (ejecución idempotente)
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS identidad;

DROP TABLE IF EXISTS identidad.rol_permisos CASCADE;
DROP TABLE IF EXISTS identidad.permisos CASCADE;

CREATE TABLE IF NOT EXISTS identidad.roles (
    id_rol SERIAL PRIMARY KEY,
    codigo VARCHAR(40) NOT NULL UNIQUE,
    nombre VARCHAR(100) NOT NULL,
    descripcion VARCHAR(255) NOT NULL DEFAULT '',
    es_sistema BOOLEAN NOT NULL DEFAULT FALSE,
    estado VARCHAR(20) NOT NULL DEFAULT 'ACTIVO'
);

CREATE TABLE IF NOT EXISTS identidad.rol_esquemas (
    id_rol_esquema SERIAL PRIMARY KEY,
    id_rol INT NOT NULL REFERENCES identidad.roles(id_rol) ON DELETE CASCADE,
    esquema VARCHAR(40) NOT NULL,
    nivel_acceso VARCHAR(30) NOT NULL DEFAULT 'NINGUNO'
        CHECK (nivel_acceso IN ('NINGUNO', 'LECTURA', 'LECTURA_ESCRITURA', 'TOTAL')),
    CONSTRAINT uq_rol_esquema UNIQUE (id_rol, esquema)
);

CREATE TABLE IF NOT EXISTS identidad.rol_tablas (
    id_rol_tabla SERIAL PRIMARY KEY,
    id_rol INT NOT NULL REFERENCES identidad.roles(id_rol) ON DELETE CASCADE,
    esquema VARCHAR(40) NOT NULL,
    tabla VARCHAR(60) NOT NULL,
    puede_select BOOLEAN NOT NULL DEFAULT FALSE,
    puede_insert BOOLEAN NOT NULL DEFAULT FALSE,
    puede_update BOOLEAN NOT NULL DEFAULT FALSE,
    puede_delete BOOLEAN NOT NULL DEFAULT FALSE,
    CONSTRAINT uq_rol_tabla UNIQUE (id_rol, esquema, tabla)
);

ALTER TABLE identidad.usuarios
    ADD COLUMN IF NOT EXISTS id_rol INT REFERENCES identidad.roles(id_rol) ON DELETE RESTRICT;
