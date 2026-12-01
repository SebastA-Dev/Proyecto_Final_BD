# 05 — Esquemas, Servicios, Fragmentos por Sede y Vistas de Integración

- **Documentación arquitectónica y justificación de distribución**: Ver `../01_documento_proyecto/Doc.tex` -> **Sección 2.4 (`\subsection{Diseño de la Estrategia de Distribución, Fragmentación Horizontal y Control de Transacciones}`)**, que detalla:
  - Separación lógica por esquema de microservicio.
  - Condición de fragmentación horizontal por `id_sede` (`1..5`) sobre inventarios y ventas.
  - Mecanismo de consolidación (`UNION ALL` / vistas federadas vía `dblink`).
  - Distinción explícita entre simulación académica multi-esquema y despliegue físico independiente.
- **Contratos / Endpoints de integración entre servicios**: Ver `Endpoints.txt` en esta carpeta.
