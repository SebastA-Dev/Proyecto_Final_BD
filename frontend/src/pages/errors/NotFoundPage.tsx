import { Link } from "react-router-dom";
import { ArrowLeft, Compass } from "lucide-react";

export function NotFoundPage() {
  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex items-center justify-center px-4">
      <div className="max-w-md w-full rounded-2xl border border-slate-800 bg-slate-900 p-8 text-center shadow-xl">
        <div className="mx-auto mb-4 h-12 w-12 rounded-xl bg-slate-800 flex items-center justify-center text-slate-400">
          <Compass className="h-6 w-6" />
        </div>
        <p className="text-xs font-semibold uppercase tracking-widest text-blue-400">Error 404</p>
        <h1 className="mt-1 text-xl font-semibold text-white">Página no encontrada</h1>
        <p className="mt-2 text-sm text-slate-400">
          La ruta solicitada no existe dentro del portal empresarial.
        </p>
        <Link
          to="/dashboard"
          className="mt-6 inline-flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 px-4 py-2 text-sm font-medium text-white transition-colors"
        >
          <ArrowLeft className="h-4 w-4" />
          Ir al inicio
        </Link>
      </div>
    </div>
  );
}
