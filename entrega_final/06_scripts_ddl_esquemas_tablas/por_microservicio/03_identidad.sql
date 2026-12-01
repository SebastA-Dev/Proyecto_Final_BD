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
-- 8. MICROSERVICIO DE IDENTIDAD Y ACCESOS (identidad)
-- ============================================================================
CREATE SCHEMA IF NOT EXISTS identidad;

CREATE TYPE identidad.estado_empleado_enum AS ENUM (
    'ACTIVO', 
    'SUSPENDIDO', 
    'RETIRADO'
);

CREATE TYPE identidad.rol_usuario_enum AS ENUM (
    'ADMINISTRADOR', 
    'GERENCIA', 
    'RESPONSABLE_INVENTARIO', 
    'RESPONSABLE_COMPRAS', 
    'VENDEDOR', 
    'AUDITOR'
);

CREATE TYPE identidad.estado_usuario_enum AS ENUM (
    'ACTIVO', 
    'BLOQUEADO', 
    'INACTIVO'
);

CREATE TYPE identidad.accion_auditoria_enum AS ENUM (
    'SELECT', 
    'INSERT', 
    'UPDATE', 
    'DELETE', 
    'LOGIN', 
    'ACCESO_DENEGADO'
);

-- TABLA 33: identidad.empleados
CREATE TABLE identidad.empleados (
    -- Columnas
    id_empleado SERIAL,
    id_sede INT NOT NULL,                          -- REF infraestructura.sedes
    num_documento VARCHAR(30) NOT NULL,
    nombre_completo VARCHAR(150) NOT NULL,
    cargo VARCHAR(80) NOT NULL,
    correo VARCHAR(120) NOT NULL,
    estado identidad.estado_empleado_enum NOT NULL DEFAULT 'ACTIVO',

    -- FKs
    -- (id_sede es REF inter-esquema hacia infraestructura.sedes)

    -- Constraints
    CONSTRAINT pk_empleados PRIMARY KEY (id_empleado),
    CONSTRAINT uq_empleados_documento UNIQUE (num_documento),
    CONSTRAINT uq_empleados_correo UNIQUE (correo)
);

-- TABLA 34: identidad.usuarios
CREATE TABLE identidad.usuarios (
    -- Columnas
    id_usuario SERIAL,
    id_empleado INT NOT NULL,
    nombre_usuario VARCHAR(50) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    rol identidad.rol_usuario_enum NOT NULL,
    estado identidad.estado_usuario_enum NOT NULL DEFAULT 'ACTIVO',
    fecha_creacion TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    -- FKs
    CONSTRAINT fk_usuarios_empleado FOREIGN KEY (id_empleado) 
        REFERENCES identidad.empleados(id_empleado) ON DELETE RESTRICT,

    -- Constraints
    CONSTRAINT pk_usuarios PRIMARY KEY (id_usuario),
    CONSTRAINT uq_usuarios_empleado UNIQUE (id_empleado),
    CONSTRAINT uq_usuarios_nombre_usuario UNIQUE (nombre_usuario)
);

-- TABLA 35: identidad.auditoria_accesos
CREATE TABLE identidad.auditoria_accesos (
    -- Columnas
    id_auditoria UUID NOT NULL DEFAULT public.gen_uuidv7(),
    id_usuario INT NOT NULL,
    fecha_hora TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    accion identidad.accion_auditoria_enum NOT NULL,
    objeto_consultado VARCHAR(120) NOT NULL,

    -- FKs
    CONSTRAINT fk_auditoria_usuario FOREIGN KEY (id_usuario) 
        REFERENCES identidad.usuarios(id_usuario) ON DELETE CASCADE,

    -- Constraints
    CONSTRAINT pk_auditoria_accesos PRIMARY KEY (id_auditoria)
);



-- ============================================================================
-- BLOQUE 3: IDENTIDAD Y ACCESOS (20 Empleados y 20 Usuarios con Roles)
-- Ejecutar en BD: identidad (db.lyqrfovkwehdruzarohg.supabase.co)
-- Requiere dblink hacia: infraestructura (Bloque 1)
-- ============================================================================
CREATE EXTENSION IF NOT EXISTS dblink;
SET search_path TO public, extensions;

CREATE OR REPLACE FUNCTION public.dblink_conn_infraestructura()
RETURNS text AS $$
    SELECT $$host=db.bmczssqghdhbdgljqrmi.supabase.co port=5432 dbname=postgres user=postgres password='2k26Animogok.' sslmode=require$$;
$$ LANGUAGE SQL IMMUTABLE;

BEGIN;

WITH sedes_remotas AS (
    SELECT id_sede
    FROM dblink(
        public.dblink_conn_infraestructura(),
        'SELECT id_sede FROM infraestructura.sedes'
    ) AS s(id_sede INT)
),
datos_empleados(id_empleado, id_sede, num_documento, nombre_completo, cargo, correo, estado) AS (
    VALUES
    (1, 1, '80123401', 'Carlos Mario Gómez Ortiz', 'Gerente Regional Bogotá', 'cgomez@empresa.com.co', 'ACTIVO'),
    (2, 1, '52194802', 'Andrea Carolina Restrepo Mesa', 'Jefe Almacén Bogotá', 'arestrepo@empresa.com.co', 'ACTIVO'),
    (3, 1, '10182903', 'Felipe Andrés Torres Peña', 'Ejecutivo de Ventas Bogotá', 'ftorres@empresa.com.co', 'ACTIVO'),
    (4, 1, '10204904', 'Laura Daniela Rojas Silva', 'Ejecutiva de Ventas Bogotá', 'lrojas@empresa.com.co', 'ACTIVO'),
    (5, 1, '79482005', 'Juan Pablo Vargas Niño', 'Comprador Especialista Bogotá', 'jvargas@empresa.com.co', 'ACTIVO'),
    (6, 2, '16789006', 'Ricardo Silva Ortiz', 'Gerente Regional Cali', 'rsilva@empresa.com.co', 'ACTIVO'),
    (7, 2, '31456707', 'Marcela Patricia Duque Castro', 'Jefe Almacén Cali', 'mduque@empresa.com.co', 'ACTIVO'),
    (8, 2, '11442908', 'Camilo Ernesto Peña Vidal', 'Ejecutivo de Ventas Cali', 'cpena@empresa.com.co', 'ACTIVO'),
    (9, 3, '72345609', 'Gustavo Adolfo Blanco Meza', 'Gerente Regional Barranquilla', 'gblanco@empresa.com.co', 'ACTIVO'),
    (10, 3, '32890110', 'Tatiana Paola Morales Soto', 'Jefe Almacén Barranquilla', 'tmorales@empresa.com.co', 'ACTIVO'),
    (11, 3, '10452911', 'Sandra Milena Castro Ruiz', 'Ejecutiva de Ventas Barranquilla', 'scastro@empresa.com.co', 'ACTIVO'),
    (12, 4, '71234512', 'Alejandro Zuluaga Mesa', 'Gerente Regional Medellín', 'azuluaga@empresa.com.co', 'ACTIVO'),
    (13, 4, '43567813', 'Paula Andrea Echeverri Hoyos', 'Jefe Almacén Medellín', 'pecheverri@empresa.com.co', 'ACTIVO'),
    (14, 4, '10372914', 'Mateo David Londoño Vélez', 'Ejecutivo de Ventas Medellín', 'mlondono@empresa.com.co', 'ACTIVO'),
    (15, 4, '10364915', 'Valentina Ríos Henao', 'Ejecutiva de Ventas Medellín', 'vrios@empresa.com.co', 'ACTIVO'),
    (16, 5, '19876516', 'Roberto Carlos Mendoza Pardo', 'Director General Operaciones CEDI', 'rmendoza@empresa.com.co', 'ACTIVO'),
    (17, 5, '79345617', 'Oscar Javier Benítez Leal', 'Director Nacional Compras CEDI', 'obenitez@empresa.com.co', 'ACTIVO'),
    (18, 5, '52890118', 'Diana Marcela Cárdenas Gil', 'Auditora Líder Corporativa', 'dcardenas@empresa.com.co', 'ACTIVO'),
    (19, 5, '80456719', 'Jorge Eliecer Ospina Cruz', 'Auditor Senior de Procesos', 'jospina@empresa.com.co', 'ACTIVO'),
    (20, 5, '10152920', 'Diego Fernando Marín Lozano', 'Jefe Logística y Distribución CEDI', 'dmarin@empresa.com.co', 'ACTIVO')
)
INSERT INTO identidad.empleados (id_empleado, id_sede, num_documento, nombre_completo, cargo, correo, estado)
SELECT d.id_empleado, s.id_sede, d.num_documento, d.nombre_completo, d.cargo, d.correo, d.estado::identidad.estado_empleado_enum
FROM datos_empleados d
JOIN sedes_remotas s ON s.id_sede = d.id_sede
ON CONFLICT (id_empleado) DO NOTHING;
SELECT setval('identidad.empleados_id_empleado_seq', GREATEST(COALESCE((SELECT MAX(id_empleado) FROM identidad.empleados), 1), 20), true);

INSERT INTO identidad.usuarios (id_usuario, id_empleado, nombre_usuario, password_hash, rol, estado) VALUES
(1, 1, 'admin_carlos', 'pbkdf2_sha256$1000000$Wnv211UjYb7JyLIeAnL8vx$BSv1aGBxqQrVhoYJq2xwOAKyv4KvK4pdoQuVEINgT4A=', 'ADMINISTRADOR', 'ACTIVO'),
(2, 2, 'inv_andrea', 'pbkdf2_sha256$1000000$qynXP1VOjyxQjFkkKZdVFM$IFjJ4SYbTHc6Dj0k9ibnEvpcvcWoq4eBTE8ADaWN0Q0=', 'RESPONSABLE_INVENTARIO', 'ACTIVO'),
(3, 3, 'vend_felipe', 'pbkdf2_sha256$1000000$dFg1JyyYqMAhKFyitdpsS0$uA3ill0EQbaZN900G3MfENqjqP7D8z64fulFulEdmLg=', 'VENDEDOR', 'ACTIVO'),
(4, 4, 'vend_laura', 'pbkdf2_sha256$1000000$96W7ESbFjbYbsDLgHuZ1I2$FUmrDelFHBGae8yfSoSls7U3kPX9kf3V4X4uL8HT/gI=', 'VENDEDOR', 'ACTIVO'),
(5, 5, 'comp_juan', 'pbkdf2_sha256$1000000$7TwFBhGkJlEhyo2iHvTvaQ$XmV+7CswRl8WesYn9sX9ybOI/xgKxbAVj9ZUTQcY28A=', 'RESPONSABLE_COMPRAS', 'ACTIVO'),
(6, 6, 'ger_ricardo', 'pbkdf2_sha256$1000000$39duvBiganSWSMwj8J0fSx$J4kzC/ec2Pv2KjhlnO7n0OvrK6x1Ex2FgExjkrrJjF8=', 'GERENCIA', 'ACTIVO'),
(7, 7, 'inv_marcela', 'pbkdf2_sha256$1000000$Q9dggg7Y7bv7JaTtVLwHrs$E1vY0K9PxRuEcQC/Gg8QwrxfUmfOeLKCzV/u1GKeVbo=', 'RESPONSABLE_INVENTARIO', 'ACTIVO'),
(8, 8, 'vend_camilo', 'pbkdf2_sha256$1000000$PNNTD4ZxQee9WGweVHFmFN$wN0kGA0waVsDEweUQbDkYMjMr+ZznhJDYye82nkr/M8=', 'VENDEDOR', 'ACTIVO'),
(9, 9, 'ger_gustavo', 'pbkdf2_sha256$1000000$Wo1TcrSwMnHTGaINTLaGh6$TyzuO125fU9ojTMji4WfOQLl4hJOIYasJ0oICgDKYcM=', 'GERENCIA', 'ACTIVO'),
(10, 10, 'inv_tatiana', 'pbkdf2_sha256$1000000$0TWOHPeyQ5ZOmBeTydBhdh$Ry6Fe88noaxKmXiQA4/b9H5der+/kpsYVIM+bt4Wfmo=', 'RESPONSABLE_INVENTARIO', 'ACTIVO'),
(11, 11, 'vend_sandra', 'pbkdf2_sha256$1000000$2TPXsZWZTW0s1s2mQuTp2K$6f5caB2kG3F8k7LDvX/NN5V2tMyFJOU5rmz92ZkiCl0=', 'VENDEDOR', 'ACTIVO'),
(12, 12, 'ger_alejandro', 'pbkdf2_sha256$1000000$zXSTygwbBGHScroNiUJw7o$n0/4IJmsNXAemrhhrKsdfAlkq9TdU0Mv3ScEK/cRl7o=', 'GERENCIA', 'ACTIVO'),
(13, 13, 'inv_paula', 'pbkdf2_sha256$1000000$eDWv9DnhYlLvH1spW4CjQQ$Limb1j6e6iBH1kFV8Lj80PigR6j8RTshu2nUqpN2IKs=', 'RESPONSABLE_INVENTARIO', 'ACTIVO'),
(14, 14, 'vend_mateo', 'pbkdf2_sha256$1000000$tjxBqpZX8jXGmE7ccH01Mu$WaQ6sRNJqiyvGARK+r+hHOm92VGFdZMFkvATaxeRdwU=', 'VENDEDOR', 'ACTIVO'),
(15, 15, 'vend_valentina', 'pbkdf2_sha256$1000000$53e7HJxmcz7TzobzmSHUUz$rEGvO0a6Xk5QFbbeli6Z8w/u/iT0qi+uQQvtWc4hYng=', 'VENDEDOR', 'ACTIVO'),
(16, 16, 'admin_roberto', 'pbkdf2_sha256$1000000$HybSVnGQAnXWe04CZgzRbb$a20GwaYy/jrhxGPHjC7v0km88xhotcdDA1K0VNqvKmE=', 'ADMINISTRADOR', 'ACTIVO'),
(17, 17, 'comp_oscar', 'pbkdf2_sha256$1000000$9zib5C69MzeP71AGuXfmZf$GtRbfPnbe520WRmnjpAMf5MrIUa63kh7LBOsdutda90=', 'RESPONSABLE_COMPRAS', 'ACTIVO'),
(18, 18, 'audit_diana', 'pbkdf2_sha256$1000000$nH6Tx0TCpsHttVvqpX0Obc$J/u0TJzOGjl/h7bMdII59XVufTIWJ3X8X03CpgPTDhs=', 'AUDITOR', 'ACTIVO'),
(19, 19, 'audit_jorge', 'pbkdf2_sha256$1000000$tWV5Qh5DIPZgOl4FdfGj1S$zVzntY9emHERn5I3ndFkoMKyFyB7GJNwvmvalHsN4xA=', 'AUDITOR', 'ACTIVO'),
(20, 20, 'inv_diego', 'pbkdf2_sha256$1000000$9kqvhGxpT2EnuLhSgEBNY1$0u75tGVfHyXRaRA8/rC7xDIMNrD6a9Lz8wcAt+Yx+bs=', 'RESPONSABLE_INVENTARIO', 'ACTIVO')
ON CONFLICT (id_usuario) DO NOTHING;
SELECT setval('identidad.usuarios_id_usuario_seq', GREATEST(COALESCE((SELECT MAX(id_usuario) FROM identidad.usuarios), 1), 20), true);

COMMIT;
