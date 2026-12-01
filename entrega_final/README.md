# Entrega Final — Proyecto Bases de Datos (Arquitectura de Microservicios en PostgreSQL)

Estructura organizada de acuerdo con la **Sección 12 (Entregables)** del proyecto.

## Entregables organizados (01 al 11)

| Carpeta | Entregable (Sec. 12) | Contenido incluido | Estado |
|---|---|---|---|
| `01_documento_proyecto/` | 1. Descripción del problema, alcance, supuestos y reglas de negocio | `Doc.tex` | ✅ Completo (base) |
| `02_diagrama_arquitectura/` | 2. Diagrama de arquitectura de microservicios | `Arquitectura Microservicios.drawio` | ✅ Completo |
| `03_modelo_conceptual_er/` | 3. Modelo conceptual Entidad–Relación | `MER.drawio.xml` | ✅ Completo |
| `04_modelo_relacional_3fn_diccionario/` | 4. Modelo relacional 3FN y diccionario de datos | `README.md` (referencia a Sec. 2.2 y 2.3 de `Doc.tex`) | ⚠️ Revisar anexo 1FN→3FN |
| `05_esquemas_servicios_fragmentos_vistas/` | 5. Esquemas, servicios, fragmentos y vistas de integración | `Endpoints.txt` + `README.md` (ref. Sec. 2.4 de `Doc.tex`) | ✅ Completo |
| `06_scripts_ddl_esquemas_tablas/` | 6. Scripts SQL de creación de esquemas, tablas y restricciones | `DDLTablas.sql`, `supabase_prerequisite_uuidv7.sql` y `por_microservicio/` (`01` a `08`) | ✅ Completo |
| `07_scripts_datos_prueba/` | 7. Scripts de inserción de datos de prueba | `Datos Historicos_ DDL Microservicios.sql` | ✅ Completo |
| `08_scripts_roles_permisos/` | 8. Scripts de usuarios, roles, `GRANT` y `REVOKE` | `Seguridad.sql`, `03c_identidad_fase2_rbac.sql` | ⚠️ Falta `REVOKE` + demo 2 permitidos / 2 denegados |
| `09_scripts_fragmentacion_vistas_unificadas/` | 9. Fragmentación horizontal y vistas unificadas | `DDLFragmentacionHorizontal (Sin Microservicios activos).sql`, `09_reportes.sql`, `09b_reportes_triggers_seed.sql` | ✅ Completo |
| `10_scripts_vistas_sql/` | 10. Diez vistas SQL obligatorias | `10_vistas_sus_pruebas.sql` | ✅ Completo |
| `11_scripts_veinte_consultas_avanzadas/` | 11. Veinte consultas avanzadas numeradas | `11. Scripts de las veinte consultas avanzadas numeradas.sql` | ✅ Completo |

## Pendientes por completar (Entregables 12 al 15)
- **12.** Resultados y evidencias de las 20 consultas y de las 10 pruebas mínimas de verificación (Sección 11).
- **13.** Análisis e interpretación de resultados de las 20 consultas.
- **14.** Manual de instalación y ejecución en PostgreSQL / pgAdmin / `psql`.
- **15.** Conclusiones, limitaciones y posibles extensiones.
