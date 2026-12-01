import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Check, KeyRound, Loader2, LogOut, Shield, User } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../components/ToastProvider";
import { apiRequest, HttpError } from "../../lib/apiClient";
import type { NivelAcceso } from "../../types/auth";

type TabId = "identidad" | "seguridad" | "politicas";

const NIVEL_BADGE: Record<NivelAcceso, string> = {
  NINGUNO: "bg-slate-800 text-slate-400 border-slate-700",
  LECTURA: "bg-sky-500/10 text-sky-300 border-sky-500/30",
  LECTURA_ESCRITURA: "bg-amber-500/10 text-amber-300 border-amber-500/30",
  TOTAL: "bg-emerald-500/10 text-emerald-300 border-emerald-500/30",
};

export function ProfilePage() {
  const { user, refreshProfile, logoutAll } = useAuth();
  const { notify } = useToast();
  const navigate = useNavigate();

  const [tab, setTab] = useState<TabId>("identidad");

  const [nombreCompleto, setNombreCompleto] = useState(user?.nombre_completo ?? "");
  const [correo, setCorreo] = useState(user?.correo ?? "");
  const [savingProfile, setSavingProfile] = useState(false);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [savingPassword, setSavingPassword] = useState(false);
  const [revokingAll, setRevokingAll] = useState(false);

  if (!user) return null;

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingProfile(true);
    try {
      await apiRequest("/identidad/api/v1/auth/me/", {
        method: "PATCH",
        body: {
          nombre_completo: nombreCompleto.trim(),
          correo: correo.trim(),
        },
      });
      await refreshProfile();
      notify("Perfil actualizado correctamente.", "success");
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error actualizando el perfil.", "error");
    } finally {
      setSavingProfile(false);
    }
  };

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (newPassword.length < 8) {
      notify("La nueva contraseña debe tener al menos 8 caracteres.", "error");
      return;
    }
    if (newPassword !== confirmPassword) {
      notify("La confirmación de contraseña no coincide.", "error");
      return;
    }

    setSavingPassword(true);
    try {
      await apiRequest("/identidad/api/v1/auth/change-password/", {
        method: "POST",
        body: {
          current_password: currentPassword,
          new_password: newPassword,
        },
      });
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      notify("Contraseña actualizada correctamente.", "success");
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "No se pudo cambiar la contraseña.", "error");
    } finally {
      setSavingPassword(false);
    }
  };

  const handleLogoutAll = async () => {
    setRevokingAll(true);
    try {
      await logoutAll();
      notify("Se revocaron todas tus sesiones activas.", "info");
      navigate("/login", { replace: true });
    } finally {
      setRevokingAll(false);
    }
  };

  const esquemaEntries = Object.entries(user.politicas?.esquemas ?? {});
  const tablaEntries = Object.entries(user.politicas?.tablas ?? {});

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-white tracking-tight">Mi Perfil y Seguridad</h1>
        <p className="mt-1 text-sm text-slate-400">
          Administra tus datos corporativos, credenciales de acceso y consulta tus políticas RBAC vigentes.
        </p>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        <button
          type="button"
          onClick={() => setTab("identidad")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium transition-colors",
            tab === "identidad"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <User className="h-4 w-4" />
          Identidad
        </button>
        <button
          type="button"
          onClick={() => setTab("seguridad")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium transition-colors",
            tab === "seguridad"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <KeyRound className="h-4 w-4" />
          Seguridad y Sesiones
        </button>
        <button
          type="button"
          onClick={() => setTab("politicas")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium transition-colors",
            tab === "politicas"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <Shield className="h-4 w-4" />
          Políticas RBAC Efectivas
        </button>
      </div>

      {tab === "identidad" && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-3">
            <h2 className="text-sm font-semibold text-white">Ficha de Empleado</h2>
            <dl className="space-y-2.5 text-xs">
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Usuario</dt>
                <dd className="font-medium text-slate-100">{user.username}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Rol asignado</dt>
                <dd className="font-medium text-blue-300">{user.rol}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Documento</dt>
                <dd className="text-slate-200">{user.num_documento}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Cargo</dt>
                <dd className="text-slate-200">{user.cargo}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Sede</dt>
                <dd className="text-slate-200">#{user.id_sede}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Tenant</dt>
                <dd className="text-slate-200">{user.tenant_id}</dd>
              </div>
              <div className="flex justify-between gap-2">
                <dt className="text-slate-400">Estado cuenta</dt>
                <dd className="text-emerald-300">{user.estado_usuario}</dd>
              </div>
            </dl>
          </div>

          <form
            onSubmit={handleSaveProfile}
            className="lg:col-span-2 rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-4"
          >
            <h2 className="text-sm font-semibold text-white">Editar información de contacto</h2>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Nombre completo
              </label>
              <input
                type="text"
                value={nombreCompleto}
                onChange={(e) => setNombreCompleto(e.target.value)}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Correo corporativo
              </label>
              <input
                type="email"
                value={correo}
                onChange={(e) => setCorreo(e.target.value)}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                required
              />
            </div>
            <div className="pt-2">
              <button
                type="submit"
                disabled={savingProfile}
                className="inline-flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-60 px-4 py-2 text-xs font-medium text-white transition-colors"
              >
                {savingProfile ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Check className="h-4 w-4" />
                )}
                Guardar cambios
              </button>
            </div>
          </form>
        </div>
      )}

      {tab === "seguridad" && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <form
            onSubmit={handleChangePassword}
            className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-4"
          >
            <h2 className="text-sm font-semibold text-white">Cambiar contraseña</h2>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Contraseña actual
              </label>
              <input
                type="password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Nueva contraseña (mínimo 8 caracteres)
              </label>
              <input
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Confirmar nueva contraseña
              </label>
              <input
                type="password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                required
              />
            </div>
            <button
              type="submit"
              disabled={savingPassword}
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-60 px-4 py-2 text-xs font-medium text-white transition-colors"
            >
              {savingPassword && <Loader2 className="h-4 w-4 animate-spin" />}
              Actualizar contraseña
            </button>
          </form>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 flex flex-col justify-between space-y-4">
            <div>
              <h2 className="text-sm font-semibold text-white">Control de sesiones activas</h2>
              <p className="mt-2 text-xs text-slate-400 leading-relaxed">
                Si sospechas que dejaste una sesión abierta en otro equipo, puedes revocar todos
                tus tokens de actualización activos de forma inmediata.
              </p>
            </div>
            <div>
              <button
                type="button"
                onClick={handleLogoutAll}
                disabled={revokingAll}
                className="inline-flex items-center gap-2 rounded-lg border border-red-500/30 bg-red-500/10 hover:bg-red-500/20 px-4 py-2 text-xs font-medium text-red-200 transition-colors"
              >
                {revokingAll ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <LogOut className="h-4 w-4" />
                )}
                Cerrar sesión en todos los dispositivos
              </button>
            </div>
          </div>
        </div>
      )}

      {tab === "politicas" && (
        <div className="space-y-6">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
            <h2 className="text-sm font-semibold text-white mb-4">
              Permisos por esquema ({user.rol})
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {esquemaEntries.map(([esquema, nivel]) => (
                <div
                  key={esquema}
                  className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/70 px-3.5 py-2.5"
                >
                  <span className="text-xs font-mono text-slate-200">{esquema}</span>
                  <span
                    className={[
                      "rounded-md border px-2 py-0.5 text-[11px] font-medium",
                      NIVEL_BADGE[nivel],
                    ].join(" ")}
                  >
                    {nivel}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
            <h2 className="text-sm font-semibold text-white mb-4">
              Excepciones granulares por tabla
            </h2>
            {tablaEntries.length === 0 ? (
              <p className="text-xs text-slate-400">
                Este rol hereda únicamente las políticas a nivel de esquema sin excepciones por tabla.
              </p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="text-slate-400 border-b border-slate-800">
                    <tr>
                      <th className="py-2 pr-4">Tabla</th>
                      <th className="py-2 px-3">SELECT</th>
                      <th className="py-2 px-3">INSERT</th>
                      <th className="py-2 px-3">UPDATE</th>
                      <th className="py-2 px-3">DELETE</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/70">
                    {tablaEntries.map(([tabla, perms]) => (
                      <tr key={tabla}>
                        <td className="py-2.5 pr-4 font-mono text-slate-200">{tabla}</td>
                        {(["select", "insert", "update", "delete"] as const).map((op) => (
                          <td key={op} className="py-2.5 px-3">
                            <span
                              className={
                                perms[op] ? "text-emerald-400 font-medium" : "text-slate-600"
                              }
                            >
                              {perms[op] ? "Sí" : "—"}
                            </span>
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
