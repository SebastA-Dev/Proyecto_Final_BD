-- ============================================================================
-- FASE 1: SESIONES PERSISTENTES Y TOKENS DE RESTABLECIMIENTO DE CONTRASEÑA
-- Esquema: identidad (ejecución idempotente)
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS identidad;

CREATE TABLE IF NOT EXISTS identidad.sesiones (
    id_sesion UUID PRIMARY KEY DEFAULT public.gen_uuidv7(),
    id_usuario INT NOT NULL REFERENCES identidad.usuarios(id_usuario) ON DELETE CASCADE,
    token_hash VARCHAR(64) NOT NULL UNIQUE,
    tenant_id VARCHAR(80) NOT NULL DEFAULT 'default-tenant',
    user_agent VARCHAR(255) NOT NULL DEFAULT '',
    ip_origen VARCHAR(64) NOT NULL DEFAULT '',
    creada_en TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expira_en TIMESTAMP NOT NULL,
    revocado_en TIMESTAMP NULL
);

CREATE INDEX IF NOT EXISTS idx_sesiones_usuario ON identidad.sesiones(id_usuario);
CREATE INDEX IF NOT EXISTS idx_sesiones_expira ON identidad.sesiones(expira_en);

CREATE TABLE IF NOT EXISTS identidad.password_reset_tokens (
    id_token UUID PRIMARY KEY DEFAULT public.gen_uuidv7(),
    id_usuario INT NOT NULL REFERENCES identidad.usuarios(id_usuario) ON DELETE CASCADE,
    token_hash VARCHAR(64) NOT NULL UNIQUE,
    creado_en TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expira_en TIMESTAMP NOT NULL,
    usado_en TIMESTAMP NULL
);

CREATE INDEX IF NOT EXISTS idx_reset_tokens_usuario ON identidad.password_reset_tokens(id_usuario);
