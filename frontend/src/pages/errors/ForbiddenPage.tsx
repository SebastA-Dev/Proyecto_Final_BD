import { Link } from "react-router-dom";
import { ArrowLeft, ShieldAlert } from "lucide-react";

export function ForbiddenPage() {
  return (
    <div className="min-h-[70vh] flex items-center justify-center px-4">
      <div className="max-w-md w-full rounded-2xl border border-red-500/20 bg-slate-900/90 p-8 text-center shadow-xl">
        <div className="mx-auto mb-4 h-12 w-12 rounded-xl bg-red-500/10 border border-red-500/30 flex items-center justify-center text-red-400">
          <ShieldAlert className="h-6 w-6" />
        </div>
        <p className="text-xs font-semibold uppercase tracking-widest text-red-400">Error 403</p>
        <h1 className="mt-1 text-xl font-semibold text-white">Acceso denegado</h1>
        <p className="mt-2 text-sm text-slate-400">
          Tu rol actual no cuenta con permisos RBAC para consultar o operar este módulo.
        </p>
        <Link
          to="/dashboard"
          className="mt-6 inline-flex items-center gap-2 rounded-lg bg-slate-800 hover:bg-slate-700 px-4 py-2 text-sm font-medium text-slate-100 transition-colors"
        >
          <ArrowLeft className="h-4 w-4" />
          Volver al Dashboard
        </Link>
      </div>
    </div>
  );
}
