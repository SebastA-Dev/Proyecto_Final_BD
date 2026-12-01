# Entrega Final — Proyecto Bases de Datos (Arquitectura de Microservicios en PostgreSQL)

<h2>
Integrantes <br>
Sebastian Avendaño Rodriguez <br>
Catalina Nieto <br>
</h2> <br>
Repo link: https://github.com/SebastA-Dev/Proyecto_Final_BD

Estructura organizada de acuerdo con la documentación, diagramas y scripts del proyecto:

## Estructura de carpetas

- **`01_documentacion_pdf/`** — Documentación final compilada en PDF:
  - `Doc.pdf` (Documento del proyecto: problema, alcance, supuestos, reglas de negocio, esquemas, diccionario de datos, normalización 1FN–3FN, distribución, matriz de roles, pruebas mínimas, análisis de las 20 consultas, conclusiones, limitaciones y extensiones)
  - `Manual.pdf` (Manual de instalación, ejecución paso a paso en PostgreSQL / `psql` / `pgAdmin 4`, despliegue distribuido con `dblink` y extensión opcional en Docker)
  - `evidencias consultas.pdf` (Evidencias de ejecución y resultados de las consultas SQL)
- **`02_fuentes_latex/`** — Fuentes LaTeX originales:
  - `Doc.tex`
  - `Manual.tex`
- **`03_diagramas/`** — Diagramas editables del sistema:
  - `Arquitectura Microservicios.drawio`
  - `MER.drawio.xml`
- **`04_scripts_sql/`** — Todos los scripts SQL ordenados por etapa de ejecución:
  - `01_ddl_esquemas_tablas/` (`supabase_prerequisite_uuidv7.sql`, `DDLTablas.sql` y `por_microservicio/01..08`)
  - `02_datos_prueba/` (`Datos Historicos_ DDL Microservicios.sql`)
  - `03_roles_permisos/` (`Seguridad.sql`, `03c_identidad_fase2_rbac.sql`)
  - `04_fragmentacion_vistas_unificadas/` (`DDLFragmentacionHorizontal (Sin Microservicios activos).sql`, `09_reportes.sql`, `09b_reportes_triggers_seed.sql`)
  - `05_vistas_sql/` (`10_vistas_sus_pruebas.sql`)
  - `06_veinte_consultas_avanzadas/` (`11. Scripts de las veinte consultas avanzadas numeradas.sql`)
- **`05_contratos_api/`** — Contratos de endpoints REST:
  - `Endpoints.txt`
