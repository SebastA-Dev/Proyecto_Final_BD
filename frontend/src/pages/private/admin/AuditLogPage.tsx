import { useCallback, useEffect, useState } from "react";
import { Loader2, RefreshCw, Search } from "lucide-react";
import { Pagination } from "../../../components/Pagination";
import { useToast } from "../../../components/ToastProvider";
import { apiRequest, HttpError } from "../../../lib/apiClient";
import type { AuditoriaRecord, PaginatedResponse } from "../../../types/admin";

const ACCION_BADGE: Record<string, string> = {
  SELECT: "bg-sky-500/10 text-sky-300 border-sky-500/30",
  INSERT: "bg-emerald-500/10 text-emerald-300 border-emerald-500/30",
  UPDATE: "bg-amber-500/10 text-amber-300 border-amber-500/30",
  DELETE: "bg-red-500/10 text-red-300 border-red-500/30",
};

export function AuditLogPage() {
  const { notify } = useToast();

  const [logs, setLogs] = useState<AuditoriaRecord[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);

  const [idUsuario, setIdUsuario] = useState("");
  const [accion, setAccion] = useState("");
  const [objeto, setObjeto] = useState("");
  const [fechaDesde, setFechaDesde] = useState("");
  const [fechaHasta, setFechaHasta] = useState("");

  const pageSize = 20;

  const fetchLogs = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        limite: "200",
        page: String(page),
        page_size: String(pageSize),
      });
      if (idUsuario.trim()) params.set("id_usuario", idUsuario.trim());
      if (accion) params.set("accion", accion);
      if (objeto.trim()) params.set("objeto", objeto.trim());
      if (fechaDesde) params.set("fecha_desde", fechaDesde);
      if (fechaHasta) params.set("fecha_hasta", fechaHasta);

      const res = await apiRequest<PaginatedResponse<AuditoriaRecord>>(
        `/identidad/api/v1/auditoria/?${params.toString()}`
      );
      setLogs(res.results);
      setTotal(res.count);
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error cargando auditoría.", "error");
    } finally {
      setLoading(false);
    }
  }, [page, idUsuario, accion, objeto, fechaDesde, fechaHasta, notify]);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white tracking-tight">Auditoría Forense</h1>
          <p className="mt-1 text-sm text-slate-400">
            Registro inmutable de inicios de sesión, cambios de credenciales y mutaciones RBAC.
          </p>
        </div>

        <button
          type="button"
          onClick={fetchLogs}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-900 hover:bg-slate-800 px-3.5 py-2 text-xs font-medium text-slate-200 transition-colors"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Actualizar
        </button>
      </div>

      {/* Filtros */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="relative">
          <Search className="h-4 w-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={objeto}
            onChange={(e) => {
              setObjeto(e.target.value);
              setPage(1);
            }}
            placeholder="Objeto (ej. auth/login)..."
            className="w-full rounded-lg bg-slate-900 border border-slate-800 pl-9 pr-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>

        <input
          type="number"
          min={1}
          value={idUsuario}
          onChange={(e) => {
            setIdUsuario(e.target.value);
            setPage(1);
          }}
          placeholder="ID Usuario..."
          className="rounded-lg bg-slate-900 border border-slate-800 px-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
        />

        <select
          value={accion}
          onChange={(e) => {
            setAccion(e.target.value);
            setPage(1);
          }}
          aria-label="Filtrar por acción"
          className="rounded-lg bg-slate-900 border border-slate-800 px-3 py-2 text-xs text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
        >
          <option value="">Todas las acciones</option>
          <option value="SELECT">SELECT</option>
          <option value="INSERT">INSERT</option>
          <option value="UPDATE">UPDATE</option>
          <option value="DELETE">DELETE</option>
        </select>

        <input
          type="date"
          value={fechaDesde}
          onChange={(e) => {
            setFechaDesde(e.target.value);
            setPage(1);
          }}
          aria-label="Fecha desde"
          className="rounded-lg bg-slate-900 border border-slate-800 px-3 py-2 text-xs text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
        />

        <input
          type="date"
          value={fechaHasta}
          onChange={(e) => {
            setFechaHasta(e.target.value);
            setPage(1);
          }}
          aria-label="Fecha hasta"
          className="rounded-lg bg-slate-900 border border-slate-800 px-3 py-2 text-xs text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
        />
      </div>

      {/* Tabla */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Fecha y Hora</th>
                <th className="py-3 px-4">Usuario ID</th>
                <th className="py-3 px-4">Acción</th>
                <th className="py-3 px-4">Objeto Consultado / Recurso</th>
                <th className="py-3 px-4">UUID Evento</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {loading ? (
                <tr>
                  <td colSpan={5} className="py-10 text-center text-slate-400">
                    <Loader2 className="h-5 w-5 animate-spin mx-auto mb-2 text-blue-400" />
                    Cargando registros de auditoría...
                  </td>
                </tr>
              ) : logs.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-10 text-center text-slate-400">
                    No existen eventos registrados con los filtros seleccionados.
                  </td>
                </tr>
              ) : (
                logs.map((row) => (
                  <tr key={row.id_auditoria} className="hover:bg-slate-800/30">
                    <td className="py-3 px-4 text-slate-300 whitespace-nowrap">
                      {new Date(row.fecha_hora).toLocaleString()}
                    </td>
                    <td className="py-3 px-4 font-mono text-slate-300">
                      {row.id_usuario ? `#${row.id_usuario}` : "Sistema / Anónimo"}
                    </td>
                    <td className="py-3 px-4">
                      <span
                        className={[
                          "inline-flex rounded-md border px-2 py-0.5 text-[11px] font-medium",
                          ACCION_BADGE[row.accion] ?? "bg-slate-800 text-slate-300 border-slate-700",
                        ].join(" ")}
                      >
                        {row.accion}
                      </span>
                    </td>
                    <td className="py-3 px-4 font-mono text-slate-200">{row.objeto_consultado}</td>
                    <td className="py-3 px-4 font-mono text-[11px] text-slate-500">
                      {row.id_auditoria}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        <Pagination page={page} pageSize={pageSize} totalCount={total} onPageChange={setPage} />
      </div>
    </div>
  );
}
