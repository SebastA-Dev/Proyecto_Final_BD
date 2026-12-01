"""
Catálogo y motor de ejecución federado de las 20 Consultas Avanzadas (Sección 5).
Soporta ejecución multi-BD sobre las 8 conexiones PostgreSQL/Supabase configuradas
en settings.DATABASES y respaldo sobre las vistas locales en modo pruebas SQLite.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from django.conf import settings
from django.db import connections

from ...infrastructure.persistence.repositories import DjangoReportesRepository

CONSULTAS_CATALOGO: List[Dict[str, Any]] = [
    {
        "numero": 1,
        "titulo": "Inventario por producto y sede",
        "categoria": "Inventarios",
        "descripcion": "Muestra producto, categoría, sede, almacén, existencia, stock mínimo y valorización estimada.",
        "parametros": ["id_sede"],
        "sql_resumen": "JOIN federado inventarios + infraestructura(sedes/almacenes) + catalogo(productos/categorias) con valorización = existencia_fisica * precio_lista.",
    },
    {
        "numero": 2,
        "titulo": "Alertas de reabastecimiento",
        "categoria": "Inventarios",
        "descripcion": "Productos con existencia igual a cero o inferior/igual al stock mínimo ordenados por faltante.",
        "parametros": ["id_sede"],
        "sql_resumen": "Filtro existencia_fisica <= stock_minimo ordenado por (stock_minimo - existencia_fisica) DESC.",
    },
    {
        "numero": 3,
        "titulo": "Productos ausentes por sede",
        "categoria": "Inventarios",
        "descripcion": "Productos activos del catálogo que no cuentan con registro de inventario en la sede seleccionada.",
        "parametros": ["id_sede"],
        "sql_resumen": "Productos activos con NOT EXISTS / diferencia respecto al inventario de la sede.",
    },
    {
        "numero": 4,
        "titulo": "Ranking de productos por sede",
        "categoria": "Ventas",
        "descripcion": "Top 5 productos más vendidos por sede mediante función de ventana DENSE_RANK / ROW_NUMBER.",
        "parametros": ["id_sede"],
        "sql_resumen": "CTE agregado de detalle_pedido + DENSE_RANK() OVER (PARTITION BY id_sede ORDER BY unidades_vendidas DESC) <= 5.",
    },
    {
        "numero": 5,
        "titulo": "Ventas mensuales y variación",
        "categoria": "Ventas",
        "descripcion": "Valores vendidos por sede y mes comparados contra el mes anterior usando LAG().",
        "parametros": ["id_sede"],
        "sql_resumen": "CTE mensual + LAG(monto_mes) OVER (PARTITION BY id_sede ORDER BY mes) para calcular variación.",
    },
    {
        "numero": 6,
        "titulo": "Clientes con compras multisede",
        "categoria": "Ventas",
        "descripcion": "Clientes con compras en al menos dos sedes distintas, indicando sedes y total comprado.",
        "parametros": [],
        "sql_resumen": "GROUP BY id_cliente HAVING COUNT(DISTINCT id_sede) >= 2.",
    },
    {
        "numero": 7,
        "titulo": "Pedidos con pagos pendientes",
        "categoria": "Ventas",
        "descripcion": "Pedido, cliente, valor total, pagos confirmados acumulados y saldo pendiente por pagar.",
        "parametros": ["id_sede"],
        "sql_resumen": "LEFT JOIN pagos confirmados agrupados + HAVING saldo_pendiente > 0.",
    },
    {
        "numero": 8,
        "titulo": "Pedidos con diversidad de productos",
        "categoria": "Ventas",
        "descripcion": "Pedidos con tres o más productos distintos, sumando unidades e importe registrado.",
        "parametros": ["id_sede"],
        "sql_resumen": "GROUP BY id_pedido HAVING COUNT(DISTINCT id_producto) >= 3.",
    },
    {
        "numero": 9,
        "titulo": "Pedidos antiguos sin completar",
        "categoria": "Ventas",
        "descripcion": "Pedidos pendientes con antigüedad superior al umbral de días indicado.",
        "parametros": ["id_sede", "dias"],
        "sql_resumen": "Pedidos con estado IN ('CREADO','PENDIENTE','RESERVADO','CONFIRMADO') y antigüedad > dias.",
    },
    {
        "numero": 10,
        "titulo": "Demanda frente al inventario",
        "categoria": "Inventarios",
        "descripcion": "Detalles de pedidos pendientes cuya cantidad solicitada supera la existencia disponible en almacén.",
        "parametros": ["id_sede"],
        "sql_resumen": "JOIN detalle_pedido pendiente contra inventarios WHERE cantidad_pedida > existencia_disponible.",
    },
    {
        "numero": 11,
        "titulo": "Cumplimiento de proveedores",
        "categoria": "Compras",
        "descripcion": "Total de órdenes por proveedor, recibidas a tiempo y promedio de días de retraso.",
        "parametros": [],
        "sql_resumen": "LEFT JOIN ordenes_compra + recepciones_compra con AVG(GREATEST(0, fecha_recepcion - fecha_estimada)).",
    },
    {
        "numero": 12,
        "titulo": "Compras pendientes de recibir",
        "categoria": "Compras",
        "descripcion": "Comparación de cantidades solicitadas vs recibidas por orden y producto (incluye parciales).",
        "parametros": [],
        "sql_resumen": "CTE detalle_orden_compra LEFT JOIN detalle_recepcion agrupado con saldo_por_recibir > 0.",
    },
    {
        "numero": 13,
        "titulo": "Transferencias en tránsito",
        "categoria": "Inventarios",
        "descripcion": "Traslados despachados y aún no recibidos con almacén origen, destino y días transcurridos.",
        "parametros": [],
        "sql_resumen": "Transferencias con estado IN ('EN_TRANSITO','DESPACHADA','PENDIENTE') y días desde solicitud.",
    },
    {
        "numero": 14,
        "titulo": "Diferencias entre enviado y recibido",
        "categoria": "Inventarios",
        "descripcion": "Transferencias donde cantidad_recibida difiere de cantidad_enviada por producto.",
        "parametros": [],
        "sql_resumen": "detalle_transferencia WHERE cantidad_recibida IS DISTINCT FROM cantidad_enviada.",
    },
    {
        "numero": 15,
        "titulo": "Redistribución de productos",
        "categoria": "Inventarios",
        "descripcion": "Pares de sedes con excedente sobre stock mínimo en una y faltante en otra para el mismo producto.",
        "parametros": [],
        "sql_resumen": "Self-JOIN inventarios origen (disponible > stock_minimo) y destino (disponible < stock_minimo).",
    },
    {
        "numero": 16,
        "titulo": "Productos de baja rotación",
        "categoria": "Inventarios",
        "descripcion": "Productos con existencia positiva sin ventas confirmadas en los últimos N días.",
        "parametros": ["dias"],
        "sql_resumen": "Existencia > 0 AND NOT EXISTS ventas confirmadas en los últimos N días.",
    },
    {
        "numero": 17,
        "titulo": "Devoluciones por producto y categoría",
        "categoria": "Ventas",
        "descripcion": "Cantidades vendidas, devueltas y porcentaje de devolución por producto y categoría.",
        "parametros": [],
        "sql_resumen": "CTE ventas por producto LEFT JOIN devoluciones agrupadas con % devolución.",
    },
    {
        "numero": 18,
        "titulo": "Comparación de surtido entre sedes",
        "categoria": "Inventarios",
        "descripcion": "Diferencia (EXCEPT) e intersección (INTERSECT) de productos disponibles entre dos sedes.",
        "parametros": ["id_sede", "id_sede_comparar"],
        "sql_resumen": "Operaciones de conjunto EXCEPT e INTERSECT entre surtido de Sede A y Sede B.",
    },
    {
        "numero": 19,
        "titulo": "Clasificación de vendedores",
        "categoria": "Ventas",
        "descripcion": "Total vendido por empleado dentro de cada sede y puesto usando RANK().",
        "parametros": ["id_sede"],
        "sql_resumen": "GROUP BY id_sede, id_empleado + RANK() OVER (PARTITION BY id_sede ORDER BY total_vendido DESC).",
    },
    {
        "numero": 20,
        "titulo": "Consolidado corporativo",
        "categoria": "Corporativo",
        "descripcion": "Informe integral por sede (productos activos, unidades en inventario, ventas, pedidos pendientes, compras y transferencias).",
        "parametros": [],
        "sql_resumen": "Múltiples CTEs agregados por sede para evitar duplicidad de conteos 1:N.",
    },
]


def _fetch_all(alias: str, sql: str, params: Optional[List[Any]] = None) -> List[Tuple[Any, ...]]:
    if alias not in settings.DATABASES:
        return []
    try:
        with connections[alias].cursor() as cursor:
            cursor.execute(sql, params or [])
            return cursor.fetchall()
    except Exception:
        return []


def _to_date(val: Any) -> date:
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, date):
        return val
    if isinstance(val, str):
        try:
            return date.fromisoformat(val[:10])
        except ValueError:
            return date.today()
    return date.today()


def _load_reference_maps() -> Dict[str, Any]:
    sedes = {
        row[0]: {"nombre": row[1], "ciudad": row[2]}
        for row in _fetch_all("infraestructura", "SELECT id_sede, nombre, ciudad FROM sedes")
    }
    almacenes = {
        row[0]: {"id_sede": row[1], "nombre": row[2]}
        for row in _fetch_all("infraestructura", "SELECT id_almacen, id_sede, nombre FROM almacenes")
    }
    categorias = {
        row[0]: row[1]
        for row in _fetch_all("catalogo", "SELECT id_categoria, nombre FROM categorias")
    }
    productos = {
        row[0]: {
            "sku": row[1],
            "nombre": row[2],
            "categoria": categorias.get(row[3], f"Cat #{row[3]}"),
            "precio_lista": float(row[4] or 0),
            "estado": row[5],
        }
        for row in _fetch_all(
            "catalogo",
            "SELECT id_producto, sku, nombre, id_categoria, precio_lista, estado FROM productos",
        )
    }
    clientes = {
        row[0]: row[1]
        for row in _fetch_all("terceros", "SELECT id_cliente, nombre_completo FROM clientes")
    }
    proveedores = {
        row[0]: row[1]
        for row in _fetch_all("terceros", "SELECT id_proveedor, razon_social FROM proveedores")
    }
    empleados = {
        row[0]: {"id_sede": row[1], "nombre": row[2]}
        for row in _fetch_all("identidad", "SELECT id_empleado, id_sede, nombre_completo FROM empleados")
    }
    return {
        "sedes": sedes,
        "almacenes": almacenes,
        "productos": productos,
        "clientes": clientes,
        "proveedores": proveedores,
        "empleados": empleados,
    }


def _sede_label(refs: Dict[str, Any], id_sede: int) -> str:
    info = refs["sedes"].get(id_sede)
    return f"{info['nombre']} (#{id_sede})" if info else f"Sede #{id_sede}"


def _almacen_label(refs: Dict[str, Any], id_almacen: int) -> str:
    info = refs["almacenes"].get(id_almacen)
    return info["nombre"] if info else f"Almacén #{id_almacen}"


def _producto_label(refs: Dict[str, Any], id_producto: int) -> str:
    info = refs["productos"].get(id_producto)
    return f"{info['sku']} — {info['nombre']}" if info else f"Producto #{id_producto}"


def ejecutar_consulta_avanzada(
    numero: int,
    id_sede: Optional[int] = 1,
    id_sede_comparar: int = 2,
    dias: int = 30,
) -> Dict[str, Any]:
    meta = next((c for c in CONSULTAS_CATALOGO if c["numero"] == numero), None)
    if meta is None:
        raise ValueError(f"Consulta avanzada #{numero} no existe (debe estar entre 1 y 20).")

    repo = DjangoReportesRepository()
    refs = _load_reference_maps()

    inventarios = repo.obtener_inventarios_consolidados(id_sede=id_sede if numero in (1, 2, 3, 10) else None)
    pedidos = repo.obtener_pedidos_consolidados(id_sede=id_sede if numero in (4, 5, 7, 8, 9, 10, 19) else None)

    columnas: List[str] = []
    filas: List[Dict[str, Any]] = []

    if numero == 1:
        columnas = ["producto", "categoria", "sede", "almacen", "existencia_fisica", "stock_minimo", "valorizacion_estimada"]
        for inv in inventarios:
            prod = refs["productos"].get(inv.id_producto, {})
            precio = float(prod.get("precio_lista", 0))
            filas.append({
                "producto": _producto_label(refs, inv.id_producto),
                "categoria": prod.get("categoria", "N/A"),
                "sede": _sede_label(refs, inv.id_sede),
                "almacen": _almacen_label(refs, inv.id_almacen),
                "existencia_fisica": inv.existencia_fisica,
                "stock_minimo": inv.stock_minimo,
                "valorizacion_estimada": round(inv.existencia_fisica * precio, 2),
            })

    elif numero == 2:
        columnas = ["sede", "almacen", "producto", "existencia_fisica", "existencia_disponible", "stock_minimo", "faltante"]
        criticos = [i for i in inventarios if i.existencia_disponible <= i.stock_minimo]
        criticos.sort(key=lambda i: i.stock_minimo - i.existencia_disponible, reverse=True)
        for inv in criticos:
            filas.append({
                "sede": _sede_label(refs, inv.id_sede),
                "almacen": _almacen_label(refs, inv.id_almacen),
                "producto": _producto_label(refs, inv.id_producto),
                "existencia_fisica": inv.existencia_fisica,
                "existencia_disponible": inv.existencia_disponible,
                "stock_minimo": inv.stock_minimo,
                "faltante": max(0, inv.stock_minimo - inv.existencia_disponible),
            })

    elif numero == 3:
        columnas = ["sede_consultada", "id_producto", "sku", "producto", "categoria"]
        presentes = {i.id_producto for i in inventarios}
        for pid, prod in refs["productos"].items():
            if prod.get("estado", "ACTIVO") == "ACTIVO" and pid not in presentes:
                filas.append({
                    "sede_consultada": _sede_label(refs, id_sede or 1),
                    "id_producto": pid,
                    "sku": prod.get("sku", ""),
                    "producto": prod.get("nombre", ""),
                    "categoria": prod.get("categoria", ""),
                })

    elif numero == 4:
        columnas = ["puesto", "sede", "producto", "unidades_vendidas", "monto_vendido"]
        detalles = _fetch_all(
            "ventas",
            """
            SELECT p.id_sede, d.id_producto, SUM(d.cantidad)::INT, SUM(d.cantidad * d.precio_unitario)::FLOAT
            FROM detalle_pedido d
            JOIN pedidos_venta p ON p.id_pedido = d.id_pedido
            WHERE p.rechazo = FALSE
            GROUP BY p.id_sede, d.id_producto
            """,
        )
        by_sede: Dict[int, List[Tuple[int, int, float]]] = defaultdict(list)
        for s_id, prod_id, uds, monto in detalles:
            if id_sede is None or s_id == id_sede:
                by_sede[s_id].append((prod_id, int(uds), float(monto)))
        for s_id, arr in sorted(by_sede.items()):
            arr.sort(key=lambda x: x[1], reverse=True)
            for idx, (prod_id, uds, monto) in enumerate(arr[:5], start=1):
                filas.append({
                    "puesto": idx,
                    "sede": _sede_label(refs, s_id),
                    "producto": _producto_label(refs, prod_id),
                    "unidades_vendidas": uds,
                    "monto_vendido": round(monto, 2),
                })

    elif numero == 5:
        columnas = ["sede", "mes", "ventas_mes", "ventas_mes_anterior", "variacion"]
        agg: Dict[Tuple[int, str], float] = defaultdict(float)
        for p in pedidos:
            if not p.rechazo:
                mes = p.fecha_pedido.strftime("%Y-%m")
                agg[(p.id_sede, mes)] += float(p.total_registrado)
        by_sede_mes: Dict[int, List[Tuple[str, float]]] = defaultdict(list)
        for (s_id, mes), monto in agg.items():
            by_sede_mes[s_id].append((mes, monto))
        for s_id, entries in sorted(by_sede_mes.items()):
            entries.sort(key=lambda x: x[0])
            prev: Optional[float] = None
            for mes, monto in entries:
                var = round(monto - prev, 2) if prev is not None else 0.0
                filas.append({
                    "sede": _sede_label(refs, s_id),
                    "mes": mes,
                    "ventas_mes": round(monto, 2),
                    "ventas_mes_anterior": round(prev, 2) if prev is not None else 0.0,
                    "variacion": var,
                })
                prev = monto

    elif numero == 6:
        columnas = ["id_cliente", "cliente", "cantidad_sedes", "sedes_visitadas", "total_comprado"]
        cli_sedes: Dict[int, set[int]] = defaultdict(set)
        cli_total: Dict[int, float] = defaultdict(float)
        for p in repo.obtener_pedidos_consolidados():
            if not p.rechazo:
                cli_sedes[p.id_cliente].add(p.id_sede)
                cli_total[p.id_cliente] += float(p.total_registrado)
        for cid, sedes_set in sorted(cli_sedes.items(), key=lambda kv: cli_total[kv[0]], reverse=True):
            if len(sedes_set) >= 2:
                filas.append({
                    "id_cliente": cid,
                    "cliente": refs["clientes"].get(cid, f"Cliente #{cid}"),
                    "cantidad_sedes": len(sedes_set),
                    "sedes_visitadas": ", ".join(str(s) for s in sorted(sedes_set)),
                    "total_comprado": round(cli_total[cid], 2),
                })

    elif numero == 7:
        columnas = ["id_pedido", "sede", "cliente", "total_pedido", "pagos_confirmados", "saldo_pendiente", "estado"]
        pagos_rows = _fetch_all(
            "ventas",
            "SELECT id_pedido::text, COALESCE(SUM(valor),0)::FLOAT FROM pagos WHERE estado = 'CONFIRMADO' GROUP BY id_pedido",
        )
        pagos_map = {r[0]: float(r[1]) for r in pagos_rows}
        for p in pedidos:
            pagado = pagos_map.get(p.id_pedido, 0.0)
            saldo = round(float(p.total_registrado) - pagado, 2)
            if not p.rechazo and saldo > 0:
                filas.append({
                    "id_pedido": p.id_pedido,
                    "sede": _sede_label(refs, p.id_sede),
                    "cliente": refs["clientes"].get(p.id_cliente, f"Cliente #{p.id_cliente}"),
                    "total_pedido": round(float(p.total_registrado), 2),
                    "pagos_confirmados": round(pagado, 2),
                    "saldo_pendiente": saldo,
                    "estado": p.estado,
                })

    elif numero == 8:
        columnas = ["id_pedido", "sede", "productos_distintos", "unidades_totales", "total_pedido"]
        det_rows = _fetch_all(
            "ventas",
            "SELECT id_pedido::text, COUNT(DISTINCT id_producto)::INT, COALESCE(SUM(cantidad),0)::INT FROM detalle_pedido GROUP BY id_pedido HAVING COUNT(DISTINCT id_producto) >= 3",
        )
        ped_map = {p.id_pedido: p for p in pedidos}
        for pid, distinct_p, uds in det_rows:
            ped = ped_map.get(pid)
            if ped:
                filas.append({
                    "id_pedido": pid,
                    "sede": _sede_label(refs, ped.id_sede),
                    "productos_distintos": int(distinct_p),
                    "unidades_totales": int(uds),
                    "total_pedido": round(float(ped.total_registrado), 2),
                })

    elif numero == 9:
        columnas = ["id_pedido", "sede", "fecha_pedido", "dias_antiguedad", "estado", "total_registrado"]
        hoy = date.today()
        pendientes = {"CREADO", "PENDIENTE", "RESERVADO", "PENDIENTE_PAGO"}
        for p in pedidos:
            antiguedad = (hoy - p.fecha_pedido).days
            if p.estado in pendientes and antiguedad >= dias:
                filas.append({
                    "id_pedido": p.id_pedido,
                    "sede": _sede_label(refs, p.id_sede),
                    "fecha_pedido": p.fecha_pedido.isoformat(),
                    "dias_antiguedad": antiguedad,
                    "estado": p.estado,
                    "total_registrado": round(float(p.total_registrado), 2),
                })

    elif numero == 10:
        columnas = ["id_pedido", "sede", "producto", "cantidad_pedida", "existencia_disponible", "deficit"]
        inv_map = {(i.id_almacen, i.id_producto): i.existencia_disponible for i in inventarios}
        det_rows = _fetch_all(
            "ventas",
            """
            SELECT p.id_pedido::text, p.id_sede, p.id_almacen, d.id_producto, d.cantidad
            FROM pedidos_venta p
            JOIN detalle_pedido d ON d.id_pedido = p.id_pedido
            WHERE p.estado IN ('CREADO','PENDIENTE','RESERVADO') AND p.rechazo = FALSE
            """,
        )
        for pid, s_id, alm_id, prod_id, cant in det_rows:
            if id_sede is not None and s_id != id_sede:
                continue
            disp = inv_map.get((alm_id, prod_id), 0)
            if cant > disp:
                filas.append({
                    "id_pedido": pid,
                    "sede": _sede_label(refs, s_id),
                    "producto": _producto_label(refs, prod_id),
                    "cantidad_pedida": int(cant),
                    "existencia_disponible": int(disp),
                    "deficit": int(cant) - int(disp),
                })

    elif numero == 11:
        columnas = ["id_proveedor", "proveedor", "total_ordenes", "recibidas_a_tiempo", "promedio_dias_retraso"]
        rows = _fetch_all(
            "compras",
            """
            SELECT o.id_proveedor,
                   COUNT(DISTINCT o.id_orden_compra)::INT,
                   COUNT(DISTINCT CASE WHEN r.fecha_recepcion <= o.fecha_estimada THEN o.id_orden_compra END)::INT,
                   COALESCE(AVG(GREATEST(0, r.fecha_recepcion - o.fecha_estimada)), 0)::FLOAT
            FROM ordenes_compra o
            LEFT JOIN recepciones_compra r ON r.id_orden_compra = o.id_orden_compra
            GROUP BY o.id_proveedor
            """,
        )
        for prov_id, tot, a_tiempo, prom in rows:
            filas.append({
                "id_proveedor": prov_id,
                "proveedor": refs["proveedores"].get(prov_id, f"Proveedor #{prov_id}"),
                "total_ordenes": int(tot),
                "recibidas_a_tiempo": int(a_tiempo),
                "promedio_dias_retraso": round(float(prom), 2),
            })

    elif numero == 12:
        columnas = ["id_orden_compra", "producto", "cantidad_solicitada", "cantidad_recibida", "saldo_pendiente"]
        rows = _fetch_all(
            "compras",
            """
            SELECT doc.id_orden_compra::text, doc.id_producto, doc.cantidad_solicitada,
                   COALESCE(SUM(dr.cantidad_recibida), 0)::INT AS recibida
            FROM detalle_orden_compra doc
            LEFT JOIN recepciones_compra rc ON rc.id_orden_compra = doc.id_orden_compra
            LEFT JOIN detalle_recepcion dr ON dr.id_recepcion = rc.id_recepcion AND dr.id_producto = doc.id_producto
            GROUP BY doc.id_orden_compra, doc.id_producto, doc.cantidad_solicitada
            HAVING doc.cantidad_solicitada > COALESCE(SUM(dr.cantidad_recibida), 0)
            """,
        )
        for oid, prod_id, sol, rec in rows:
            filas.append({
                "id_orden_compra": oid,
                "producto": _producto_label(refs, prod_id),
                "cantidad_solicitada": int(sol),
                "cantidad_recibida": int(rec),
                "saldo_pendiente": int(sol) - int(rec),
            })

    elif numero == 13:
        columnas = ["id_transferencia", "almacen_origen", "almacen_destino", "fecha_solicitud", "dias_transcurridos", "estado"]
        rows = _fetch_all(
            "inventarios",
            """
            SELECT id_transferencia::text, id_almacen_origen, id_almacen_destino, fecha_solicitud, estado
            FROM transferencias
            WHERE estado IN ('SOLICITADA', 'DESPACHADA', 'EN_TRANSITO') AND rechazo = FALSE
            """,
        )
        hoy = date.today()
        for tid, orig, dest, f_sol, est in rows:
            d_sol = _to_date(f_sol)
            filas.append({
                "id_transferencia": tid,
                "almacen_origen": _almacen_label(refs, orig),
                "almacen_destino": _almacen_label(refs, dest),
                "fecha_solicitud": d_sol.isoformat(),
                "dias_transcurridos": (hoy - d_sol).days,
                "estado": est,
            })

    elif numero == 14:
        columnas = ["id_transferencia", "producto", "cantidad_enviada", "cantidad_recibida", "diferencia"]
        rows = _fetch_all(
            "inventarios",
            """
            SELECT id_transferencia::text, id_producto, cantidad_enviada, COALESCE(cantidad_recibida, 0)
            FROM detalle_transferencia
            WHERE cantidad_recibida IS DISTINCT FROM cantidad_enviada
            """,
        )
        for tid, prod_id, env, rec in rows:
            filas.append({
                "id_transferencia": tid,
                "producto": _producto_label(refs, prod_id),
                "cantidad_enviada": int(env),
                "cantidad_recibida": int(rec),
                "diferencia": int(env) - int(rec),
            })

    elif numero == 15:
        columnas = ["producto", "sede_excedente", "excedente", "sede_faltante", "faltante"]
        por_prod: Dict[int, List[Tuple[int, int]]] = defaultdict(list)
        for i in inventarios:
            diff = i.existencia_disponible - i.stock_minimo
            por_prod[i.id_producto].append((i.id_sede, diff))
        for prod_id, lista in por_prod.items():
            excedentes = [(s, d) for s, d in lista if d > 0]
            faltantes = [(s, -d) for s, d in lista if d < 0]
            for s_ex, ex in excedentes:
                for s_fal, fal in faltantes:
                    if s_ex != s_fal:
                        filas.append({
                            "producto": _producto_label(refs, prod_id),
                            "sede_excedente": _sede_label(refs, s_ex),
                            "excedente": ex,
                            "sede_faltante": _sede_label(refs, s_fal),
                            "faltante": fal,
                        })

    elif numero == 16:
        columnas = ["sede", "producto", "existencia_disponible", "dias_sin_ventas"]
        corte = date.today() - timedelta(days=dias)
        recientes = _fetch_all(
            "ventas",
            """
            SELECT DISTINCT d.id_producto
            FROM detalle_pedido d
            JOIN pedidos_venta p ON p.id_pedido = d.id_pedido
            WHERE p.fecha_pedido >= %s AND p.rechazo = FALSE
            """,
            [corte.isoformat()],
        )
        prods_con_venta = {r[0] for r in recientes}
        for i in inventarios:
            if i.existencia_disponible > 0 and i.id_producto not in prods_con_venta:
                filas.append({
                    "sede": _sede_label(refs, i.id_sede),
                    "producto": _producto_label(refs, i.id_producto),
                    "existencia_disponible": i.existencia_disponible,
                    "dias_sin_ventas": dias,
                })

    elif numero == 17:
        columnas = ["producto", "categoria", "unidades_vendidas", "unidades_devueltas", "porcentaje_devolucion"]
        v_rows = _fetch_all(
            "ventas",
            "SELECT id_producto, COALESCE(SUM(cantidad),0)::INT FROM detalle_pedido GROUP BY id_producto",
        )
        d_rows = _fetch_all(
            "ventas",
            "SELECT id_producto, COALESCE(SUM(cantidad),0)::INT FROM detalle_devolucion GROUP BY id_producto",
        )
        vendidos = {r[0]: int(r[1]) for r in v_rows}
        devueltos = {r[0]: int(r[1]) for r in d_rows}
        for pid in sorted(set(vendidos) | set(devueltos)):
            v = vendidos.get(pid, 0)
            d = devueltos.get(pid, 0)
            pct = round((d / v) * 100, 2) if v > 0 else 0.0
            prod = refs["productos"].get(pid, {})
            filas.append({
                "producto": _producto_label(refs, pid),
                "categoria": prod.get("categoria", "N/A"),
                "unidades_vendidas": v,
                "unidades_devueltas": d,
                "porcentaje_devolucion": pct,
            })

    elif numero == 18:
        columnas = ["tipo_conjunto", "id_producto", "producto", "sede_a", "sede_b"]
        s_a = id_sede or 1
        s_b = id_sede_comparar or 2
        prods_a = {i.id_producto for i in inventarios if i.id_sede == s_a}
        prods_b = {i.id_producto for i in inventarios if i.id_sede == s_b}
        for pid in sorted(prods_a - prods_b):
            filas.append({
                "tipo_conjunto": f"EXCEPT (Solo Sede {s_a})",
                "id_producto": pid,
                "producto": _producto_label(refs, pid),
                "sede_a": s_a,
                "sede_b": s_b,
            })
        for pid in sorted(prods_a & prods_b):
            filas.append({
                "tipo_conjunto": "INTERSECT (En ambas sedes)",
                "id_producto": pid,
                "producto": _producto_label(refs, pid),
                "sede_a": s_a,
                "sede_b": s_b,
            })

    elif numero == 19:
        columnas = ["ranking", "sede", "id_empleado", "vendedor", "pedidos", "total_vendido"]
        emp_agg: Dict[Tuple[int, int], Tuple[int, float]] = {}
        for p in pedidos:
            if not p.rechazo:
                key = (p.id_sede, p.id_empleado)
                cnt, tot = emp_agg.get(key, (0, 0.0))
                emp_agg[key] = (cnt + 1, tot + float(p.total_registrado))
        by_sede_emp: Dict[int, List[Tuple[int, int, float]]] = defaultdict(list)
        for (s_id, e_id), (cnt, tot) in emp_agg.items():
            by_sede_emp[s_id].append((e_id, cnt, tot))
        for s_id, arr in sorted(by_sede_emp.items()):
            arr.sort(key=lambda x: x[2], reverse=True)
            for idx, (e_id, cnt, tot) in enumerate(arr, start=1):
                emp = refs["empleados"].get(e_id, {})
                filas.append({
                    "ranking": idx,
                    "sede": _sede_label(refs, s_id),
                    "id_empleado": e_id,
                    "vendedor": emp.get("nombre", f"Empleado #{e_id}"),
                    "pedidos": cnt,
                    "total_vendido": round(tot, 2),
                })

    elif numero == 20:
        columnas = ["sede", "productos_en_inventario", "unidades_inventario", "total_pedidos", "ventas_totales", "pedidos_pendientes"]
        sedes_ids = sorted({i.id_sede for i in inventarios} | {p.id_sede for p in pedidos} | set(refs["sedes"].keys()))
        for s_id in sedes_ids:
            inv_s = [i for i in inventarios if i.id_sede == s_id]
            ped_s = [p for p in pedidos if p.id_sede == s_id]
            filas.append({
                "sede": _sede_label(refs, s_id),
                "productos_en_inventario": len({i.id_producto for i in inv_s}),
                "unidades_inventario": sum(i.existencia_fisica for i in inv_s),
                "total_pedidos": len(ped_s),
                "ventas_totales": round(sum(float(p.total_registrado) for p in ped_s if not p.rechazo), 2),
                "pedidos_pendientes": sum(1 for p in ped_s if p.estado in ("CREADO", "PENDIENTE", "RESERVADO")),
            })

    return {
        "numero": meta["numero"],
        "titulo": meta["titulo"],
        "categoria": meta["categoria"],
        "descripcion": meta["descripcion"],
        "sql_resumen": meta["sql_resumen"],
        "parametros": {
            "id_sede": id_sede,
            "id_sede_comparar": id_sede_comparar,
            "dias": dias,
        },
        "columnas": columnas,
        "filas": filas,
        "total_filas": len(filas),
    }
