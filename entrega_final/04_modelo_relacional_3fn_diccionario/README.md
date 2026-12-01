# 04 — Modelo Relacional, Normalización 3FN y Diccionario de Datos

El modelo relacional normalizado hasta la Tercera Forma Normal (3FN) y el diccionario completo de datos por microservicio se encuentran documentados en:

- `../01_documento_proyecto/Doc.tex`:
  - **Sección 2.2 (`\subsection{Esquema de Tablas por Microservicio}`)**: Definición relacional en 3FN de los 9 microservicios (`infraestructura`, `catalogo`, `terceros`, `transporte`, `compras`, `inventarios`, `ventas`, `identidad`, `reportes`).
  - **Sección 2.3 (`\subsection{Diccionario de Datos}`)**: Atributos, tipos PostgreSQL, llaves primarias (`PK`), foráneas (`FK`), restricciones `UNIQUE`/`CHECK`/`NOT NULL` y semántica de dominio.

> **Pendiente de complemento (si el docente lo requiere explícito):** Anexo con la traza paso a paso de formas normales (1FN → 2FN → 3FN) en `Doc.tex`.
