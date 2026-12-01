import React, { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { AlertCircle, ChevronDown, ChevronUp, Loader2, Lock, User } from "lucide-react";
import { AuthLayout } from "../../components/AuthLayout";
import { useAuth } from "../../context/AuthContext";
import { HttpError } from "../../lib/apiClient";

export function LoginPage() {
  const { login, isAuthenticated, sessionExpiredNotice, clearSessionExpiredNotice } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const searchParams = new URLSearchParams(location.search);
  const nextPath = searchParams.get("next") || "/dashboard";

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [tenantId, setTenantId] = useState("default-tenant");
  const [showTenant, setShowTenant] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (isAuthenticated) {
      navigate(nextPath, { replace: true });
    }
  }, [isAuthenticated, navigate, nextPath]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    clearSessionExpiredNotice();

    if (!username.trim() || !password) {
      setErrorMsg("Ingresa tu usuario y contraseña corporativa.");
      return;
    }

    setSubmitting(true);
    try {
      await login({
        nombre_usuario: username.trim(),
        password,
        tenant_id: tenantId.trim() || "default-tenant",
      });
      navigate(nextPath, { replace: true });
    } catch (err) {
      if (err instanceof HttpError) {
        if (err.status === 401) {
          setErrorMsg(err.message || "Credenciales inválidas.");
        } else if (err.status === 403) {
          setErrorMsg(err.message || "Usuario o empleado inactivo. Contacta a un administrador.");
        } else {
          setErrorMsg(err.message);
        }
      } else {
        setErrorMsg("No se pudo conectar con el servicio de autenticación.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout
      title="Iniciar sesión"
      subtitle="Accede con tus credenciales corporativas para continuar."
    >
      {sessionExpiredNotice && (
        <div
          role="status"
          className="mb-4 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3.5 py-2.5 text-xs text-amber-200 flex items-start gap-2"
        >
          <AlertCircle className="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />
          <span>Tu sesión expiró o fue revocada. Inicia sesión nuevamente.</span>
        </div>
      )}

      {errorMsg && (
        <div
          role="alert"
          className="mb-4 rounded-lg border border-red-500/30 bg-red-500/10 px-3.5 py-2.5 text-xs text-red-200 flex items-start gap-2"
        >
          <AlertCircle className="h-4 w-4 text-red-400 shrink-0 mt-0.5" />
          <span>{errorMsg}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label htmlFor="username" className="block text-xs font-medium text-slate-300 mb-1.5">
            Usuario corporativo
          </label>
          <div className="relative">
            <User className="h-4 w-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              id="username"
              name="username"
              type="text"
              autoComplete="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="ej. admin"
              className="w-full rounded-lg bg-slate-950 border border-slate-800 pl-9 pr-3 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              required
            />
          </div>
        </div>

        <div>
          <div className="flex items-center justify-between mb-1.5">
            <label htmlFor="password" className="block text-xs font-medium text-slate-300">
              Contraseña
            </label>
            <Link
              to="/forgot-password"
              className="text-xs text-blue-400 hover:text-blue-300 transition-colors"
            >
              ¿Olvidaste tu contraseña?
            </Link>
          </div>
          <div className="relative">
            <Lock className="h-4 w-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              id="password"
              name="password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              className="w-full rounded-lg bg-slate-950 border border-slate-800 pl-9 pr-3 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              required
            />
          </div>
        </div>

        <div className="pt-1">
          <button
            type="button"
            onClick={() => setShowTenant((v) => !v)}
            className="inline-flex items-center gap-1 text-xs text-slate-400 hover:text-slate-200 transition-colors"
          >
            {showTenant ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
            <span>Opciones de organización (Tenant)</span>
          </button>

          {showTenant && (
            <div className="mt-2">
              <label htmlFor="tenant_id" className="block text-xs font-medium text-slate-400 mb-1">
                Tenant ID
              </label>
              <input
                id="tenant_id"
                name="tenant_id"
                type="text"
                value={tenantId}
                onChange={(e) => setTenantId(e.target.value)}
                placeholder="default-tenant"
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-slate-200 placeholder-slate-600 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>
          )}
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="w-full flex items-center justify-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-60 disabled:cursor-not-allowed px-4 py-2.5 text-sm font-medium text-white transition-colors shadow-lg shadow-blue-600/20"
        >
          {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
          <span>{submitting ? "Validando credenciales..." : "Ingresar al portal"}</span>
        </button>
      </form>
    </AuthLayout>
  );
}
