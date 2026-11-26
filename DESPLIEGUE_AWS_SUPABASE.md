# Guía de Despliegue: Docker Hub + AWS EC2 (Nginx) + Supabase (9 Bases de Datos)

## 1. Orden de Ejecución SQL en Supabase (con `dblink` y Particiones 1..5)

Como los 9 microservicios viven en **9 proyectos independientes de PostgreSQL en Supabase**, todas las relaciones inter-servicio del DDL y de la carga histórica se resuelven de forma nativa mediante **`dblink`** usando los hosts configurados en tu `.env`.

Para evitar copiar fragmentos manualmente, tienes **dos opciones**:
* **Opción A (Recomendada — Un archivo listo por proyecto Supabase):** Ejecuta en el *SQL Editor* de cada proyecto el script autocontenido de [`scripts/sql_por_microservicio/`](scripts/sql_por_microservicio/) en este **orden estricto** (del `01` al `09`):

| Orden | Proyecto Supabase (Host `.env`) | Script autocontenido | Dependencias `dblink` |
| :---: | :--- | :--- | :--- |
| **01** | `infraestructura` (`db.bmczssqghdhbdgljqrmi.supabase.co`) | [`01_infraestructura.sql`](scripts/sql_por_microservicio/01_infraestructura.sql) | Ninguna |
| **02** | `catalogo` (`db.vpevdalmgboggmedflfa.supabase.co`) | [`02_catalogo.sql`](scripts/sql_por_microservicio/02_catalogo.sql) | Ninguna |
| **03** | `identidad` (`db.lyqrfovkwehdruzarohg.supabase.co`) | [`03_identidad.sql`](scripts/sql_por_microservicio/03_identidad.sql) | `infraestructura` (01) |
| **04** | `terceros` (`db.yjhcazrggoggxbfxeyur.supabase.co`) | [`04_terceros.sql`](scripts/sql_por_microservicio/04_terceros.sql) | `catalogo` (02) |
| **05** | `transporte` (`db.iyfbwiglguhhalxqruoi.supabase.co`) | [`05_transporte.sql`](scripts/sql_por_microservicio/05_transporte.sql) | Ninguna |
| **06** | `inventarios` (`db.fohderjgkhwytgqkossg.supabase.co`) | [`06_inventarios.sql`](scripts/sql_por_microservicio/06_inventarios.sql) | `infraestructura` (01), `transporte` (05) |
| **07** | `compras` (`db.meeteiojviaikxituqcj.supabase.co`) | [`07_compras.sql`](scripts/sql_por_microservicio/07_compras.sql) | `catalogo` (02), `transporte` (05) |
| **08** | `ventas` (`db.ijxqrhcvitukgepnoabd.supabase.co`) | [`08_ventas.sql`](scripts/sql_por_microservicio/08_ventas.sql) | `terceros` (04), `transporte` (05) |
| **09** | `reportes` (`db.onawecjabxmbiagdytqw.supabase.co`) | [`09_reportes.sql`](scripts/sql_por_microservicio/09_reportes.sql) | `inventarios` (06), `ventas` (08) |

* **Opción B (Archivos maestros):** En cada instancia ejecuta primero [`scripts/supabase_prerequisite_uuidv7.sql`](scripts/supabase_prerequisite_uuidv7.sql), luego la sección del microservicio en [`DDLTablas.sql`](DDLTablas.sql), la sección de [`DDLFragmentacionHorizontal.sql`](DDLFragmentacionHorizontal.sql) (en `inventarios`, `ventas` y `reportes`) y por último su bloque correspondiente en [`DatosHistoricos.sql`](DatosHistoricos.sql) siguiendo el mismo orden de arriba.

> [!NOTE]
> Si alguno de tus proyectos gratuitos de Supabase tuviera restringida la conectividad saliente IPv6 hacia `db.<ref>.supabase.co`, edita la función `public.dblink_conn_<servicio>()` correspondiente reemplazando `host=db.<ref>.supabase.co user=postgres` por tu **Session Pooler IPv4** (`host=aws-0-<REGION>.pooler.supabase.com user=postgres.<ref>`).

---

## 2. Ajuste Crítico de `.env` en EC2: Session Pooler IPv4 de Supabase

Las cadenas directas `db.<project-ref>.supabase.co:5432` de Supabase resuelven **únicamente por IPv6** (salvo add-on IPv4 dedicado). Dentro de una red `bridge` de Docker y en instancias EC2 IPv4 estándar, la conexión directa desde los contenedores fallará con `Network is unreachable`.

Reemplaza en tu `.env` de EC2 las 9 variables `*_DB_URL` usando el **Session Pooler (Supavisor)** de cada proyecto Supabase (disponible en *Project Settings $\rightarrow$ Database $\rightarrow$ Connection string $\rightarrow$ Session pooler*, puerto `5432`):

```env
# Formato Session Pooler IPv4 (mantiene compatibilidad con search_path y SSL)
INFRAESTRUCTURA_DB_URL=postgresql://postgres.bmczssqghdhbdgljqrmi:<PASSWORD>@aws-0-<REGION>.pooler.supabase.com:5432/postgres?sslmode=require
CATALOGO_DB_URL=postgresql://postgres.vpevdalmgboggmedflfa:<PASSWORD>@aws-0-<REGION>.pooler.supabase.com:5432/postgres?sslmode=require
TERCEROS_DB_URL=postgresql://postgres.yjhcazrggoggxbfxeyur:<PASSWORD>@aws-0-<REGION>.pooler.supabase.com:5432/postgres?sslmode=require
TRANSPORTE_DB_URL=postgresql://postgres.iyfbwiglguhhalxqruoi:<PASSWORD>@aws-0-<REGION>.pooler.supabase.com:5432/postgres?sslmode=require
COMPRAS_DB_URL=postgresql://postgres.meeteiojviaikxituqcj:<PASSWORD>@aws-0-<REGION>.pooler.supabase.com:5432/postgres?sslmode=require
INVENTARIOS_DB_URL=postgresql://postgres.fohderjgkhwytgqkossg:<PASSWORD>@aws-0-<REGION>.pooler.supabase.com:5432/postgres?sslmode=require
VENTAS_DB_URL=postgresql://postgres.ijxqrhcvitukgepnoabd:<PASSWORD>@aws-0-<REGION>.pooler.supabase.com:5432/postgres?sslmode=require
IDENTIDAD_DB_URL=postgresql://postgres.lyqrfovkwehdruzarohg:<PASSWORD>@aws-0-<REGION>.pooler.supabase.com:5432/postgres?sslmode=require
REPORTES_DB_URL=postgresql://postgres.onawecjabxmbiagdytqw:<PASSWORD>@aws-0-<REGION>.pooler.supabase.com:5432/postgres?sslmode=require
```

> [!TIP]
> También puedes usar el puerto `6543` (Transaction Pooler): el helper `shared_kernel.infrastructure.db_config` detecta automáticamente el puerto `6543` y aplica `SET search_path TO <esquema>, public;` tras establecer la conexión. Para producción se recomienda definir además `JWT_SECRET_KEY` y `DJANGO_DEBUG=False` en el entorno.

---

## 3. Construcción y Publicación en Docker Hub (Máquina Local)

1. Inicia sesión en Docker Hub:
   ```bash
   docker login
   ```
2. Construye y publica las 9 imágenes `linux/amd64` (`sebastadev/ms-*:latest`):
   * **PowerShell (Windows):**
     ```powershell
     .\scripts\build_and_push.ps1
     ```
   * **Bash (Linux/macOS):**
     ```bash
     chmod +x scripts/build_and_push.sh
     ./scripts/build_and_push.sh
     ```

---

## 4. Despliegue en AWS EC2 con Docker Compose + Nginx

En la instancia EC2 (con los archivos `docker-compose.yml`, `nginx.conf` y `.env` actualizados):

```bash
docker compose pull
docker compose up -d
docker compose ps
```

### Tabla de Rutas Públicas a través de Nginx (Puerto 80)

| Microservicio | Healthcheck | Prefijo API REST v1 |
| :--- | :--- | :--- |
| `infraestructura` | `GET http://<EC2_IP>/infraestructura/health/` | `http://<EC2_IP>/infraestructura/api/v1/sedes/` |
| `catalogo` | `GET http://<EC2_IP>/catalogo/health/` | `http://<EC2_IP>/catalogo/api/v1/productos/` |
| `terceros` | `GET http://<EC2_IP>/terceros/health/` | `http://<EC2_IP>/terceros/api/v1/clientes/` |
| `transporte` | `GET http://<EC2_IP>/transporte/health/` | `http://<EC2_IP>/transporte/api/v1/despachos/` |
| `compras` | `GET http://<EC2_IP>/compras/health/` | `http://<EC2_IP>/compras/api/v1/ordenes/` |
| `inventarios` | `GET http://<EC2_IP>/inventarios/health/` | `http://<EC2_IP>/inventarios/api/v1/inventarios/` |
| `ventas` | `GET http://<EC2_IP>/ventas/health/` | `http://<EC2_IP>/ventas/api/v1/pedidos/` |
| `identidad` | `GET http://<EC2_IP>/identidad/health/` | `http://<EC2_IP>/identidad/api/v1/auth/login/` |
| `reportes` | `GET http://<EC2_IP>/reportes/health/` | `http://<EC2_IP>/reportes/api/v1/ventas/kpis/` |
