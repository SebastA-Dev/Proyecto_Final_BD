import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Boxes,
  Database,
  Loader2,
  Play,
  Radio,
  RefreshCw,
} from "lucide-react";
import { Pagination } from "../../components/Pagination";
import { PermissionGate } from "../../components/PermissionGate";
import { useToast } from "../../components/ToastProvider";
import { useAuth } from "../../context/AuthContext";
import { usePagination } from "../../hooks/usePagination";
import { apiRequest, HttpError } from "../../lib/apiClient";
import type {
  AlertaInventario,
  ConsultaAvanzadaMeta,
  ConsultaAvanzadaResultado,
  EventoRefresco,
  InventarioConsolidado,
  PedidoConsolidado,
  ResumenAdministrativo,
} from "../../types/reports";

type ReportsTab = "ventas" | "inventarios" | "avanzadas" | "pubsub";

export function ReportsPage() {
  const { user } = useAuth();
  const { notify } = useToast();
  const [tab, setTab] = useState<ReportsTab>("ventas");
  const [sedeFilter, setSedeFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [refreshingManual, setRefreshingManual] = useState(false);

  const [resumen, setResumen] = useState<ResumenAdministrativo | null>(null);
  const [pedidos, setPedidos] = useState<PedidoConsolidado[]>([]);
  const [inventarios, setInventarios] = useState<InventarioConsolidado[]>([]);
  const [alertas, setAlertas] = useState<AlertaInventario[]>([]);
  const [eventos, setEventos] = useState<EventoRefresco[]>([]);

  // 20 Consultas Avanzadas
  const [catalogoConsultas, setCatalogoConsultas] = useState<ConsultaAvanzadaMeta[]>([]);
  const [selectedQuery, setSelectedQuery] = useState<number>(1);
  const [qSede, setQSede] = useState<string>(String(user?.id_sede ?? 1));
  const [qSedeComparar, setQSedeComparar] = useState<string>("2");
  const [qDias, setQDias] = useState<string>("30");
  const [runningQuery, setRunningQuery] = useState(false);
  const [queryResult, setQueryResult] = useState<ConsultaAvanzadaResultado | null>(null);

  const pedPager = usePagination(pedidos, 15);
  const invPager = usePagination(inventarios, 15);
  const evtPager = usePagination(eventos, 15);
  const queryPager = usePagination(queryResult?.filas ?? [], 15);

  const loadReports = useCallback(async () => {
    setLoading(true);
    try {
      const qs = sedeFilter ? `?id_sede=${encodeURIComponent(sedeFilter)}` : "";
      const [resData, pedData, invData, alertData, evtData, catData] = await Promise.all([
        apiRequest<ResumenAdministrativo>(`/reportes/api/v1/administrativos/resumen/${qs}`),
        apiRequest<PedidoConsolidado[]>(`/reportes/api/v1/ventas/pedidos/${qs}`),
        apiRequest<InventarioConsolidado[]>(`/reportes/api/v1/inventarios/consolidado/${qs}`),
        apiRequest<AlertaInventario[]>(`/reportes/api/v1/inventarios/alertas/${qs}`),
        apiRequest<{ canal: string; eventos: EventoRefresco[] }>(
          "/reportes/api/v1/administrativos/eventos-refresco/?limite=100"
        ),
        apiRequest<ConsultaAvanzadaMeta[]>(
          "/reportes/api/v1/administrativos/consultas-avanzadas/"
        ),
      ]);
      setResumen(resData);
      setPedidos(Array.isArray(pedData) ? pedData : []);
      setInventarios(Array.isArray(invData) ? invData : []);
      setAlertas(Array.isArray(alertData) ? alertData : []);
      setEventos(Array.isArray(evtData?.eventos) ? evtData.eventos : []);
      setCatalogoConsultas(Array.isArray(catData) ? catData : []);
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error cargando reportes.", "error");
    } finally {
      setLoading(false);
    }
  }, [sedeFilter, notify]);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  const activeQueryMeta = useMemo(
    () => catalogoConsultas.find((c) => c.numero === selectedQuery) ?? null,
    [catalogoConsultas, selectedQuery]
  );

  const runAdvancedQuery = useCallback(
    async (num = selectedQuery) => {
      setRunningQuery(true);
      try {
        const params = new URLSearchParams({
          numero: String(num),
          id_sede: qSede || "1",
          id_sede_comparar: qSedeComparar || "2",
          dias: qDias || "30",
        });
        const res = await apiRequest<ConsultaAvanzadaResultado>(
          `/reportes/api/v1/administrativos/consultas-avanzadas/ejecutar/?${params.toString()}`
        );
        setQueryResult(res);
      } catch (err) {
        notify(
          err instanceof HttpError ? err.message : "Error ejecutando la consulta avanzada.",
          "error"
        );
      } finally {
        setRunningQuery(false);
      }
    },
    [selectedQuery, qSede, qSedeComparar, qDias, notify]
  );

  useEffect(() => {
    if (tab === "avanzadas" && !queryResult && catalogoConsultas.length > 0) {
      runAdvancedQuery(selectedQuery);
    }
  }, [tab, queryResult, catalogoConsultas.length, selectedQuery, runAdvancedQuery]);

  const handleManualPubSubRefresh = async () => {
    setRefreshingManual(true);
    try {
      await apiRequest("/reportes/api/v1/administrativos/refrescar/", {
        method: "POST",
        body: {},
      });
      notify("Evento de refresco publicado en Redis Pub/Sub y vistas sincronizadas.", "success");
      await loadReports();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "No se pudo refrescar.", "error");
    } finally {
      setRefreshingManual(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white tracking-tight">
            Reportes Corporativos
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Consolidación multi-BD sincronizada por eventos Pub/Sub (Redis) y las 20 consultas avanzadas.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={sedeFilter}
            onChange={(e) => setSedeFilter(e.target.value)}
            aria-label="Filtrar reportes por sede"
            className="rounded-lg bg-slate-900 border border-slate-800 px-3 py-2 text-xs text-slate-200"
          >
            <option value="">Todas las sedes</option>
            <option value="1">Sede #1</option>
            <option value="2">Sede #2</option>
            <option value="3">Sede #3</option>
            <option value="4">Sede #4</option>
            <option value="5">Sede #5</option>
          </select>

          <button
            type="button"
            onClick={loadReports}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 hover:bg-slate-800 px-3 py-2 text-xs font-medium text-slate-200"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Recargar
          </button>

          <PermissionGate access={{ esquema: "reportes", tabla: "vw_ventas", accion: "INSERT" }}>
            <button
              type="button"
              onClick={handleManualPubSubRefresh}
              disabled={refreshingManual}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-60 px-3.5 py-2 text-xs font-medium text-white"
            >
              {refreshingManual ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Radio className="h-3.5 w-3.5" />
              )}
              Publicar Refresco Pub/Sub
            </button>
          </PermissionGate>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        <button
          type="button"
          onClick={() => setTab("ventas")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
            tab === "ventas"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <BarChart3 className="h-4 w-4" />
          Ventas Consolidadas ({pedidos.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("inventarios")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
            tab === "inventarios"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <Boxes className="h-4 w-4" />
          Inventario y Alertas ({alertas.length} críticas)
        </button>
        <button
          type="button"
          onClick={() => setTab("avanzadas")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
            tab === "avanzadas"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <Database className="h-4 w-4" />
          Consultas Avanzadas ({catalogoConsultas.length || 20})
        </button>
        <button
          type="button"
          onClick={() => setTab("pubsub")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
            tab === "pubsub"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <Activity className="h-4 w-4" />
          Bitácora Pub/Sub & Triggers ({eventos.length})
        </button>
      </div>

      {loading ? (
        <div className="py-12 text-center text-slate-400">
          <Loader2 className="h-6 w-6 animate-spin mx-auto mb-2 text-blue-400" />
          Cargando vistas analíticas...
        </div>
      ) : tab === "ventas" ? (
        <div className="space-y-4">
          {resumen && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
                <p className="text-slate-400">Total Ventas</p>
                <p className="mt-1 text-lg font-semibold font-mono text-white">
                  ${resumen.ventas.total_ventas_valor.toLocaleString()}
                </p>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
                <p className="text-slate-400">Total Pedidos</p>
                <p className="mt-1 text-lg font-semibold font-mono text-white">
                  {resumen.ventas.total_pedidos}
                </p>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
                <p className="text-slate-400">Confirmados</p>
                <p className="mt-1 text-lg font-semibold font-mono text-emerald-300">
                  {resumen.ventas.pedidos_confirmados}
                </p>
              </div>
              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
                <p className="text-slate-400">Rechazo SAGA</p>
                <p className="mt-1 text-lg font-semibold font-mono text-amber-300">
                  {resumen.ventas.tasa_rechazo_saga_pct}%
                </p>
              </div>
            </div>
          )}

          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">ID Pedido</th>
                  <th className="py-3 px-4">Sede</th>
                  <th className="py-3 px-4">Cliente</th>
                  <th className="py-3 px-4">Fecha</th>
                  <th className="py-3 px-4 text-right">Total</th>
                  <th className="py-3 px-4">Estado</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {pedPager.pageItems.map((p) => (
                  <tr key={p.id_pedido} className="hover:bg-slate-800/30">
                    <td className="py-3 px-4 font-mono text-slate-300">{p.id_pedido}</td>
                    <td className="py-3 px-4 text-slate-300">Sede #{p.id_sede}</td>
                    <td className="py-3 px-4 text-slate-300">Cliente #{p.id_cliente}</td>
                    <td className="py-3 px-4 text-slate-400">{p.fecha_pedido}</td>
                    <td className="py-3 px-4 text-right font-mono text-white">
                      ${Number(p.total_registrado).toLocaleString()}
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={[
                          "inline-flex rounded-md border px-2 py-0.5 text-[11px]",
                          p.rechazo
                            ? "border-red-500/30 bg-red-500/10 text-red-300"
                            : "border-blue-500/30 bg-blue-500/10 text-blue-300",
                        ].join(" ")}
                      >
                        {p.estado}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <Pagination
              page={pedPager.page}
              pageSize={pedPager.pageSize}
              totalCount={pedPager.totalCount}
              onPageChange={pedPager.setPage}
            />
          </div>
        </div>
      ) : tab === "inventarios" ? (
        <div className="space-y-6">
          {alertas.length > 0 && (
            <div className="rounded-2xl border border-amber-500/30 bg-amber-500/5 p-5 space-y-3">
              <h2 className="text-sm font-semibold text-amber-200 flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 text-amber-400" />
                Alertas Críticas de Reabastecimiento ({alertas.length})
              </h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 text-xs">
                {alertas.slice(0, 12).map((a, idx) => (
                  <div
                    key={`${a.id_sede}-${a.id_almacen}-${a.id_producto}-${idx}`}
                    className="rounded-xl border border-amber-500/20 bg-slate-950/70 p-3 flex justify-between items-center"
                  >
                    <div>
                      <p className="font-medium text-white">
                        Sede #{a.id_sede} · Almacén #{a.id_almacen}
                      </p>
                      <p className="text-slate-400 font-mono">Producto #{a.id_producto}</p>
                    </div>
                    <div className="text-right font-mono">
                      <p className="text-red-400 font-semibold">Disp: {a.existencia_disponible}</p>
                      <p className="text-slate-500">Mín: {a.stock_minimo}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Sede</th>
                  <th className="py-3 px-4">Almacén</th>
                  <th className="py-3 px-4">Producto</th>
                  <th className="py-3 px-4 text-right">Física</th>
                  <th className="py-3 px-4 text-right">Reservada</th>
                  <th className="py-3 px-4 text-right">Disponible</th>
                  <th className="py-3 px-4 text-right">Mínimo</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {invPager.pageItems.map((item, idx) => (
                  <tr key={`${item.id_almacen}-${item.id_producto}-${idx}`}>
                    <td className="py-3 px-4 text-slate-300">Sede #{item.id_sede}</td>
                    <td className="py-3 px-4 text-slate-300">Almacén #{item.id_almacen}</td>
                    <td className="py-3 px-4 font-mono text-white">#{item.id_producto}</td>
                    <td className="py-3 px-4 text-right font-mono text-slate-200">
                      {item.existencia_fisica}
                    </td>
                    <td className="py-3 px-4 text-right font-mono text-amber-300">
                      {item.existencia_reservada}
                    </td>
                    <td
                      className={[
                        "py-3 px-4 text-right font-mono font-semibold",
                        item.bajo_stock_minimo ? "text-red-400" : "text-emerald-300",
                      ].join(" ")}
                    >
                      {item.existencia_disponible}
                    </td>
                    <td className="py-3 px-4 text-right font-mono text-slate-400">
                      {item.stock_minimo}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <Pagination
              page={invPager.page}
              pageSize={invPager.pageSize}
              totalCount={invPager.totalCount}
              onPageChange={invPager.setPage}
            />
          </div>
        </div>
      ) : tab === "avanzadas" ? (
        <div className="space-y-4">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-3 items-end">
              <div className="lg:col-span-5">
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Consulta avanzada (Sección 5)
                </label>
                <select
                  value={selectedQuery}
                  onChange={(e) => setSelectedQuery(Number(e.target.value))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                >
                  {catalogoConsultas.map((c) => (
                    <option key={c.numero} value={c.numero}>
                      #{c.numero} [{c.categoria}] — {c.titulo}
                    </option>
                  ))}
                </select>
              </div>

              <div className="lg:col-span-2">
                <label className="block text-xs font-medium text-slate-400 mb-1.5">
                  Sede principal
                </label>
                <select
                  value={qSede}
                  onChange={(e) => setQSede(e.target.value)}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-slate-200"
                >
                  {[1, 2, 3, 4, 5].map((n) => (
                    <option key={n} value={n}>
                      Sede #{n}
                    </option>
                  ))}
                </select>
              </div>

              <div className="lg:col-span-2">
                <label className="block text-xs font-medium text-slate-400 mb-1.5">
                  Sede comparar
                </label>
                <select
                  value={qSedeComparar}
                  onChange={(e) => setQSedeComparar(e.target.value)}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-slate-200"
                >
                  {[1, 2, 3, 4, 5].map((n) => (
                    <option key={n} value={n}>
                      Sede #{n}
                    </option>
                  ))}
                </select>
              </div>

              <div className="lg:col-span-1">
                <label className="block text-xs font-medium text-slate-400 mb-1.5">Días</label>
                <input
                  type="number"
                  min={1}
                  value={qDias}
                  onChange={(e) => setQDias(e.target.value)}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-2.5 py-2 text-xs text-white"
                />
              </div>

              <div className="lg:col-span-2">
                <button
                  type="button"
                  onClick={() => runAdvancedQuery(selectedQuery)}
                  disabled={runningQuery}
                  className="w-full inline-flex items-center justify-center gap-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-60 px-3.5 py-2 text-xs font-medium text-white"
                >
                  {runningQuery ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <Play className="h-3.5 w-3.5" />
                  )}
                  Ejecutar
                </button>
              </div>
            </div>

            {activeQueryMeta && (
              <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3.5 text-xs space-y-1">
                <p className="text-slate-200 font-medium">{activeQueryMeta.descripcion}</p>
                <p className="font-mono text-[11px] text-blue-300">
                  SQL / Operación: {activeQueryMeta.sql_resumen}
                </p>
              </div>
            )}
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
            {runningQuery ? (
              <div className="py-12 text-center text-slate-400">
                <Loader2 className="h-6 w-6 animate-spin mx-auto mb-2 text-blue-400" />
                Ejecutando consulta #{selectedQuery}...
              </div>
            ) : queryResult ? (
              <>
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
                    <tr>
                      {queryResult.columnas.map((col) => (
                        <th key={col} className="py-3 px-4 font-mono">
                          {col}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/70">
                    {queryPager.pageItems.length === 0 ? (
                      <tr>
                        <td
                          colSpan={Math.max(1, queryResult.columnas.length)}
                          className="py-10 text-center text-slate-400"
                        >
                          La consulta no devolvió filas para los parámetros seleccionados.
                        </td>
                      </tr>
                    ) : (
                      queryPager.pageItems.map((row, idx) => (
                        <tr key={idx} className="hover:bg-slate-800/30">
                          {queryResult.columnas.map((col) => (
                            <td key={col} className="py-2.5 px-4 text-slate-200 whitespace-nowrap">
                              {String(row[col] ?? "—")}
                            </td>
                          ))}
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
                <Pagination
                  page={queryPager.page}
                  pageSize={queryPager.pageSize}
                  totalCount={queryPager.totalCount}
                  onPageChange={queryPager.setPage}
                />
              </>
            ) : null}
          </div>
        </div>
      ) : (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Fecha Disparo</th>
                <th className="py-3 px-4">Origen / Canal</th>
                <th className="py-3 px-4">Esquema.Tabla</th>
                <th className="py-3 px-4">Operación</th>
                <th className="py-3 px-4">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {evtPager.pageItems.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-10 text-center text-slate-400">
                    No hay eventos recientes de sincronización registrados.
                  </td>
                </tr>
              ) : (
                evtPager.pageItems.map((ev, idx) => (
                  <tr key={`${ev.id_evento}-${idx}`} className="hover:bg-slate-800/30">
                    <td className="py-3 px-4 text-slate-300 whitespace-nowrap">
                      {ev.fecha_disparo ? new Date(ev.fecha_disparo).toLocaleString() : "—"}
                    </td>
                    <td className="py-3 px-4 font-mono text-blue-300">{ev.origen}</td>
                    <td className="py-3 px-4 font-mono text-slate-100">
                      {ev.esquema_origen}.{ev.tabla_origen}
                    </td>
                    <td className="py-3 px-4 text-amber-300">{ev.operacion}</td>
                    <td className="py-3 px-4 text-emerald-300">{ev.estado}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
          <Pagination
            page={evtPager.page}
            pageSize={evtPager.pageSize}
            totalCount={evtPager.totalCount}
            onPageChange={evtPager.setPage}
          />
        </div>
      )}
    </div>
  );
}
