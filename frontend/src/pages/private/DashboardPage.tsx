import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  Boxes,
  CheckCircle2,
  DollarSign,
  Loader2,
  Radio,
  RefreshCw,
  ShoppingBag,
  TrendingUp,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../components/ToastProvider";
import { apiRequest, HttpError } from "../../lib/apiClient";
import { canAccess, getVisibleNavModules } from "../../lib/rbac";
import type { ResumenAdministrativo } from "../../types/reports";

export function DashboardPage() {
  const { user } = useAuth();
  const { notify } = useToast();

  const canViewReports =
    canAccess(user, "reportes", "vw_ventas", "SELECT") ||
    canAccess(user, "reportes", "vw_inventarios", "SELECT");

  const [resumen, setResumen] = useState<ResumenAdministrativo | null>(null);
  const [loading, setLoading] = useState(canViewReports);

  const loadResumen = useCallback(async () => {
    if (!canViewReports) return;
    setLoading(true);
    try {
      const data = await apiRequest<ResumenAdministrativo>(
        "/reportes/api/v1/administrativos/resumen/"
      );
      setResumen(data);
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "No se pudieron cargar KPIs.", "error");
    } finally {
      setLoading(false);
    }
  }, [canViewReports, notify]);

  useEffect(() => {
    loadResumen();
  }, [loadResumen]);

  const quickModules = getVisibleNavModules(user).filter((m) => m.id !== "dashboard");

  const sedeEntries = Object.entries(resumen?.ventas.ventas_por_sede ?? {}).sort(
    ([a], [b]) => Number(a) - Number(b)
  );
  const maxSedeVenta = Math.max(
    1,
    ...sedeEntries.map(([, val]) => Number(val) || 0)
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white tracking-tight">
            Bienvenido, {user?.nombre_completo || user?.username}
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Rol <span className="text-blue-300 font-medium">{user?.rol}</span> · Sede #
            {user?.id_sede} · Organización <span className="font-mono">{user?.tenant_id}</span>
          </p>
        </div>

        {canViewReports && (
          <button
            type="button"
            onClick={loadResumen}
            className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-900 hover:bg-slate-800 px-3.5 py-2 text-xs font-medium text-slate-200 transition-colors"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Actualizar KPIs
          </button>
        )}
      </div>

      {canViewReports && (
        <>
          {loading ? (
            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-10 text-center text-slate-400">
              <Loader2 className="h-6 w-6 animate-spin mx-auto mb-2 text-blue-400" />
              Consolidando métricas federadas...
            </div>
          ) : resumen ? (
            <div className="space-y-6">
              {/* Tarjetas KPI */}
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
                  <div className="flex items-center justify-between text-xs text-slate-400">
                    <span>Ventas Consolidadas</span>
                    <DollarSign className="h-4 w-4 text-emerald-400" />
                  </div>
                  <p className="mt-2 text-2xl font-semibold text-white font-mono">
                    ${resumen.ventas.total_ventas_valor.toLocaleString()}
                  </p>
                  <p className="mt-1 text-xs text-slate-400">
                    {resumen.ventas.pedidos_confirmados} confirmados de {resumen.ventas.total_pedidos} pedidos
                  </p>
                </div>

                <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
                  <div className="flex items-center justify-between text-xs text-slate-400">
                    <span>Tasa Rechazo SAGA</span>
                    <TrendingUp className="h-4 w-4 text-blue-400" />
                  </div>
                  <p className="mt-2 text-2xl font-semibold text-white font-mono">
                    {resumen.ventas.tasa_rechazo_saga_pct}%
                  </p>
                  <p className="mt-1 text-xs text-slate-400">
                    {resumen.ventas.pedidos_cancelados} pedidos cancelados / compensados
                  </p>
                </div>

                <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
                  <div className="flex items-center justify-between text-xs text-slate-400">
                    <span>Stock Disponible Total</span>
                    <Boxes className="h-4 w-4 text-sky-400" />
                  </div>
                  <p className="mt-2 text-2xl font-semibold text-white font-mono">
                    {resumen.inventarios.total_existencia_disponible.toLocaleString()}
                  </p>
                  <p className="mt-1 text-xs text-slate-400">
                    {resumen.inventarios.total_existencia_reservada.toLocaleString()} uds reservadas
                  </p>
                </div>

                <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
                  <div className="flex items-center justify-between text-xs text-slate-400">
                    <span>Alertas Críticas Stock</span>
                    <AlertTriangle
                      className={
                        resumen.inventarios.items_bajo_stock_minimo > 0
                          ? "h-4 w-4 text-amber-400"
                          : "h-4 w-4 text-emerald-400"
                      }
                    />
                  </div>
                  <p className="mt-2 text-2xl font-semibold text-white font-mono">
                    {resumen.inventarios.items_bajo_stock_minimo}
                  </p>
                  <p className="mt-1 text-xs text-slate-400">
                    De {resumen.inventarios.total_items_registrados} registros de inventario
                  </p>
                </div>
              </div>

              {/* Ventas por Sede + Estado Pub/Sub */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                <div className="lg:col-span-2 rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <h2 className="text-sm font-semibold text-white flex items-center gap-2">
                      <ShoppingBag className="h-4 w-4 text-blue-400" />
                      Distribución de Ventas por Sede
                    </h2>
                    <Link
                      to="/reportes"
                      className="text-xs text-blue-400 hover:text-blue-300 inline-flex items-center gap-1"
                    >
                      Ver reportes completos
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Link>
                  </div>

                  {sedeEntries.length === 0 ? (
                    <p className="text-xs text-slate-400">
                      Aún no existen ventas registradas para graficar.
                    </p>
                  ) : (
                    <div className="space-y-3">
                      {sedeEntries.map(([sedeId, monto]) => {
                        const pct = Math.max(4, Math.round((Number(monto) / maxSedeVenta) * 100));
                        return (
                          <div key={sedeId} className="space-y-1">
                            <div className="flex justify-between text-xs">
                              <span className="text-slate-300">Sede #{sedeId}</span>
                              <span className="font-mono text-white">
                                ${Number(monto).toLocaleString()}
                              </span>
                            </div>
                            <div className="h-2.5 w-full rounded-full bg-slate-800 overflow-hidden">
                              <div
                                className="h-full rounded-full bg-blue-500 transition-all"
                                style={{ width: `${pct}%` }}
                              />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>

                <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
                  <div className="flex items-center justify-between">
                    <h2 className="text-sm font-semibold text-white flex items-center gap-2">
                      <Radio className="h-4 w-4 text-emerald-400" />
                      Suscriptor Pub/Sub
                    </h2>
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 px-2 py-0.5 text-[10px] font-medium text-emerald-300">
                      <CheckCircle2 className="h-3 w-3" />
                      Activo
                    </span>
                  </div>
                  <dl className="space-y-2 text-xs">
                    <div className="flex justify-between gap-2">
                      <dt className="text-slate-400">Canal Redis</dt>
                      <dd className="font-mono text-blue-300">{resumen.pubsub_status.canal}</dd>
                    </div>
                    <div className="flex justify-between gap-2">
                      <dt className="text-slate-400">Suscriptor único</dt>
                      <dd className="font-mono text-slate-200">
                        {resumen.pubsub_status.suscriptor}
                      </dd>
                    </div>
                    <div className="flex justify-between gap-2">
                      <dt className="text-slate-400">Eventos recientes</dt>
                      <dd className="font-mono text-white">
                        {resumen.pubsub_status.eventos_recientes}
                      </dd>
                    </div>
                  </dl>
                  {resumen.pubsub_status.ultimo_refresco && (
                    <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-[11px] space-y-1">
                      <p className="text-slate-400 flex items-center gap-1">
                        <Activity className="h-3 w-3 text-blue-400" />
                        Último cambio sincronizado
                      </p>
                      <p className="font-mono text-slate-200">
                        {resumen.pubsub_status.ultimo_refresco.esquema_origen}.
                        {resumen.pubsub_status.ultimo_refresco.tabla_origen} (
                        {resumen.pubsub_status.ultimo_refresco.operacion})
                      </p>
                      <p className="text-slate-500">
                        {new Date(
                          resumen.pubsub_status.ultimo_refresco.fecha_disparo
                        ).toLocaleString()}
                      </p>
                    </div>
                  )}
                </div>
              </div>
            </div>
          ) : null}
        </>
      )}

      {/* Accesos rápidos según RBAC */}
      <div className="space-y-3">
        <h2 className="text-sm font-semibold text-white">
          Módulos habilitados para tu perfil ({quickModules.length})
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {quickModules.map((mod) => (
            <Link
              key={mod.id}
              to={mod.path}
              className="group rounded-xl border border-slate-800 bg-slate-900/70 hover:border-blue-500/40 hover:bg-slate-900 p-4 flex items-center justify-between transition-colors"
            >
              <div>
                <p className="text-[11px] font-medium uppercase tracking-wider text-slate-500">
                  {mod.group}
                </p>
                <p className="mt-0.5 text-sm font-medium text-slate-100 group-hover:text-blue-300 transition-colors">
                  {mod.label}
                </p>
              </div>
              <ArrowRight className="h-4 w-4 text-slate-500 group-hover:text-blue-400 transition-colors" />
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
