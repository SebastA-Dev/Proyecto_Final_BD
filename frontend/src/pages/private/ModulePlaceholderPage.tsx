import { Layers, ShieldCheck } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { canAccess, type AccessRule } from "../../lib/rbac";

interface ModulePlaceholderPageProps {
  title: string;
  description: string;
  phaseLabel: string;
  rule?: AccessRule;
}

export function ModulePlaceholderPage({
  title,
  description,
  phaseLabel,
  rule,
}: ModulePlaceholderPageProps) {
  const { user } = useAuth();

  const canWrite = rule
    ? canAccess(user, rule.esquema, rule.tabla, "INSERT") ||
      canAccess(user, rule.esquema, rule.tabla, "UPDATE")
    : false;
  const canDelete = rule ? canAccess(user, rule.esquema, rule.tabla, "DELETE") : false;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-blue-500/10 border border-blue-500/25 px-3 py-1 text-[11px] font-medium text-blue-300">
            <Layers className="h-3 w-3" />
            {phaseLabel}
          </span>
          <h1 className="mt-2 text-2xl font-semibold text-white tracking-tight">{title}</h1>
          <p className="mt-1 text-sm text-slate-400">{description}</p>
        </div>
      </div>

      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
        <div className="flex items-start gap-3">
          <div className="h-10 w-10 rounded-xl bg-slate-800 flex items-center justify-center text-blue-400 shrink-0">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div className="space-y-2">
            <h2 className="text-sm font-semibold text-white">
              Módulo habilitado por RBAC para tu rol ({user?.rol})
            </h2>
            <p className="text-xs text-slate-400 leading-relaxed">
              La ruta, navegación dinámica y validación de permisos ya están conectadas al modelo
              RBAC en vivo. La interfaz operativa completa de este módulo se implementará en{" "}
              <span className="text-slate-200 font-medium">{phaseLabel}</span>.
            </p>
            {rule && (
              <div className="pt-2 flex flex-wrap gap-2 text-[11px]">
                <span className="rounded-md bg-slate-950 border border-slate-800 px-2.5 py-1 font-mono text-slate-300">
                  Recurso: {rule.esquema}
                  {rule.tabla ? `.${rule.tabla}` : ""}
                </span>
                <span className="rounded-md bg-emerald-500/10 border border-emerald-500/25 px-2.5 py-1 text-emerald-300">
                  SELECT: Permitido
                </span>
                <span
                  className={[
                    "rounded-md border px-2.5 py-1",
                    canWrite
                      ? "bg-amber-500/10 border-amber-500/25 text-amber-300"
                      : "bg-slate-950 border-slate-800 text-slate-500",
                  ].join(" ")}
                >
                  INSERT/UPDATE: {canWrite ? "Permitido" : "Solo lectura"}
                </span>
                <span
                  className={[
                    "rounded-md border px-2.5 py-1",
                    canDelete
                      ? "bg-red-500/10 border-red-500/25 text-red-300"
                      : "bg-slate-950 border-slate-800 text-slate-500",
                  ].join(" ")}
                >
                  DELETE: {canDelete ? "Permitido" : "Denegado"}
                </span>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
