import React, { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, CheckCircle2, Loader2, Mail } from "lucide-react";
import { AuthLayout } from "../../components/AuthLayout";
import { apiRequest } from "../../lib/apiClient";

export function ForgotPasswordPage() {
  const [correo, setCorreo] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [sentMessage, setSentMessage] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);
    if (!correo.trim()) {
      setErrorMsg("Ingresa tu correo corporativo.");
      return;
    }

    setSubmitting(true);
    try {
      const resp = await apiRequest<{ message?: string }>(
        "/identidad/api/v1/auth/password-reset/request/",
        {
          method: "POST",
          skipAuthRefresh: true,
          body: { correo: correo.trim() },
        }
      );
      setSentMessage(
        resp?.message ||
          "Si el correo existe en nuestro sistema, recibirás instrucciones para restablecer tu contraseña."
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "No se pudo procesar la solicitud.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout
      title="Recuperar contraseña"
      subtitle="Te enviaremos un enlace temporal para restablecer tu acceso."
    >
      {sentMessage ? (
        <div className="space-y-4">
          <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-4 text-sm text-emerald-200 flex items-start gap-2.5">
            <CheckCircle2 className="h-5 w-5 text-emerald-400 shrink-0 mt-0.5" />
            <div>
              <p className="font-medium text-emerald-100">Solicitud recibida</p>
              <p className="mt-1 text-xs text-emerald-200/90">{sentMessage}</p>
            </div>
          </div>
          <Link
            to="/login"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-blue-400 hover:text-blue-300"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Volver al inicio de sesión
          </Link>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          {errorMsg && (
            <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-3.5 py-2.5 text-xs text-red-200">
              {errorMsg}
            </div>
          )}

          <div>
            <label htmlFor="correo" className="block text-xs font-medium text-slate-300 mb-1.5">
              Correo electrónico corporativo
            </label>
            <div className="relative">
              <Mail className="h-4 w-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                id="correo"
                type="email"
                autoComplete="email"
                value={correo}
                onChange={(e) => setCorreo(e.target.value)}
                placeholder="nombre@empresa.com"
                className="w-full rounded-lg bg-slate-950 border border-slate-800 pl-9 pr-3 py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
                required
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full flex items-center justify-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-60 px-4 py-2.5 text-sm font-medium text-white transition-colors"
          >
            {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
            <span>{submitting ? "Enviando..." : "Enviar enlace de recuperación"}</span>
          </button>

          <div className="pt-2 text-center">
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-slate-200"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Volver al inicio de sesión
            </Link>
          </div>
        </form>
      )}
    </AuthLayout>
  );
}
