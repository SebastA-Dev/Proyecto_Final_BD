import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  Check,
  Loader2,
  Lock,
  Plus,
  Save,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { Modal } from "../../../components/Modal";
import { PermissionGate } from "../../../components/PermissionGate";
import { useToast } from "../../../components/ToastProvider";
import { useAuth } from "../../../context/AuthContext";
import { apiRequest, HttpError } from "../../../lib/apiClient";
import { canAccess } from "../../../lib/rbac";
import type { RolRecord, RolTablaRegla } from "../../../types/admin";
import type { NivelAcceso } from "../../../types/auth";

const NIVELES: NivelAcceso[] = ["NINGUNO", "LECTURA", "LECTURA_ESCRITURA", "TOTAL"];

const NIVEL_STYLE: Record<NivelAcceso, string> = {
  NINGUNO: "border-slate-700 bg-slate-950 text-slate-400",
  LECTURA: "border-sky-500/40 bg-sky-500/10 text-sky-300",
  LECTURA_ESCRITURA: "border-amber-500/40 bg-amber-500/10 text-amber-300",
  TOTAL: "border-emerald-500/40 bg-emerald-500/10 text-emerald-300",
};

export function RolesAdminPage() {
  const { user, refreshProfile } = useAuth();
  const { notify } = useToast();

  const [roles, setRoles] = useState<RolRecord[]>([]);
  const [catalogo, setCatalogo] = useState<Record<string, string[]>>({});
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);

  // Draft de edición del rol seleccionado
  const [draftEsquemas, setDraftEsquemas] = useState<Record<string, NivelAcceso>>({});
  const [draftTablas, setDraftTablas] = useState<RolTablaRegla[]>([]);
  const [savingPolicies, setSavingPolicies] = useState(false);

  // Añadir excepción de tabla
  const [newRuleSchema, setNewRuleSchema] = useState("");
  const [newRuleTable, setNewRuleTable] = useState("");

  // Modal nuevo rol
  const [createOpen, setCreateOpen] = useState(false);
  const [newRolForm, setNewRolForm] = useState({
    codigo: "",
    nombre: "",
    descripcion: "",
  });
  const [creatingRol, setCreatingRol] = useState(false);

  const canUpdateRoles = canAccess(user, "identidad", "roles", "UPDATE");
  const canDeleteRoles = canAccess(user, "identidad", "roles", "DELETE");

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [rolesData, esquemasData] = await Promise.all([
        apiRequest<RolRecord[]>("/identidad/api/v1/roles/"),
        apiRequest<Record<string, string[]>>("/identidad/api/v1/esquemas/"),
      ]);
      setRoles(rolesData);
      setCatalogo(esquemasData);

      const schemaNames = Object.keys(esquemasData);
      if (schemaNames.length > 0 && !newRuleSchema) {
        setNewRuleSchema(schemaNames[0]);
        setNewRuleTable(esquemasData[schemaNames[0]]?.[0] ?? "");
      }

      if (rolesData.length > 0) {
        setSelectedId((prev) =>
          prev && rolesData.some((r) => r.id_rol === prev) ? prev : rolesData[0].id_rol
        );
      }
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error cargando roles RBAC.", "error");
    } finally {
      setLoading(false);
    }
  }, [notify, newRuleSchema]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const selectedRole = useMemo(
    () => roles.find((r) => r.id_rol === selectedId) ?? null,
    [roles, selectedId]
  );

  // Sincronizar draft cuando cambia el rol seleccionado o catálogo
  useEffect(() => {
    if (!selectedRole) return;
    const schemaNames = Object.keys(catalogo);
    const fullEsquemas: Record<string, NivelAcceso> = {};
    for (const sch of schemaNames) {
      fullEsquemas[sch] = selectedRole.esquemas?.[sch] ?? "NINGUNO";
    }
    setDraftEsquemas(fullEsquemas);
    setDraftTablas(selectedRole.tablas ? selectedRole.tablas.map((t) => ({ ...t })) : []);
  }, [selectedRole, catalogo]);

  const handleSchemaLevelChange = (esquema: string, nivel: NivelAcceso) => {
    setDraftEsquemas((prev) => ({ ...prev, [esquema]: nivel }));
  };

  const handleAddTableRule = () => {
    if (!newRuleSchema || !newRuleTable) return;
    const exists = draftTablas.some(
      (t) => t.esquema === newRuleSchema && t.tabla === newRuleTable
    );
    if (exists) {
      notify(`La tabla ${newRuleSchema}.${newRuleTable} ya tiene una excepción.`, "info");
      return;
    }
    setDraftTablas((prev) => [
      ...prev,
      {
        esquema: newRuleSchema,
        tabla: newRuleTable,
        puede_select: true,
        puede_insert: false,
        puede_update: false,
        puede_delete: false,
      },
    ]);
  };

  const toggleTableFlag = (
    index: number,
    flag: "puede_select" | "puede_insert" | "puede_update" | "puede_delete"
  ) => {
    setDraftTablas((prev) =>
      prev.map((row, i) => (i === index ? { ...row, [flag]: !row[flag] } : row))
    );
  };

  const removeTableRule = (index: number) => {
    setDraftTablas((prev) => prev.filter((_, i) => i !== index));
  };

  const handleSavePolicies = async () => {
    if (!selectedRole) return;
    setSavingPolicies(true);
    try {
      const updated = await apiRequest<RolRecord>(
        `/identidad/api/v1/roles/${selectedRole.id_rol}/politicas/`,
        {
          method: "PUT",
          body: {
            esquemas: draftEsquemas,
            tablas: draftTablas,
          },
        }
      );
      setRoles((prev) => prev.map((r) => (r.id_rol === updated.id_rol ? updated : r)));
      notify(`Políticas guardadas para el rol ${updated.codigo}.`, "success");
      if (user?.rol === updated.codigo) {
        await refreshProfile();
      }
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "No se pudieron guardar las políticas.", "error");
    } finally {
      setSavingPolicies(false);
    }
  };

  const handleCreateRol = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreatingRol(true);
    try {
      const created = await apiRequest<RolRecord>("/identidad/api/v1/roles/", {
        method: "POST",
        body: {
          codigo: newRolForm.codigo.trim().toUpperCase(),
          nombre: newRolForm.nombre.trim(),
          descripcion: newRolForm.descripcion.trim(),
        },
      });
      notify(`Rol ${created.codigo} creado.`, "success");
      setCreateOpen(false);
      setNewRolForm({ codigo: "", nombre: "", descripcion: "" });
      await fetchData();
      setSelectedId(created.id_rol);
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "No se pudo crear el rol.", "error");
    } finally {
      setCreatingRol(false);
    }
  };

  const handleDeleteRol = async (rol: RolRecord) => {
    if (rol.es_sistema) return;
    try {
      await apiRequest(`/identidad/api/v1/roles/${rol.id_rol}/`, { method: "DELETE" });
      notify(`Rol ${rol.codigo} eliminado.`, "info");
      setSelectedId(null);
      fetchData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "No se pudo eliminar el rol.", "error");
    }
  };

  if (loading) {
    return (
      <div className="py-16 flex flex-col items-center justify-center text-slate-400">
        <Loader2 className="h-6 w-6 animate-spin text-blue-400 mb-2" />
        <p className="text-sm">Cargando matriz RBAC...</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white tracking-tight">
            Roles y Políticas RBAC
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Configura permisos por esquema (Nivel 1) y excepciones granulares por tabla (Nivel 2).
          </p>
        </div>

        <PermissionGate access={{ esquema: "identidad", tabla: "roles", accion: "INSERT" }}>
          <button
            type="button"
            onClick={() => setCreateOpen(true)}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 px-3.5 py-2 text-xs font-medium text-white transition-colors"
          >
            <Plus className="h-4 w-4" />
            Nuevo Rol
          </button>
        </PermissionGate>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Lista de roles */}
        <div className="lg:col-span-4 space-y-2">
          {roles.map((r) => {
            const active = r.id_rol === selectedId;
            return (
              <button
                key={r.id_rol}
                type="button"
                onClick={() => setSelectedId(r.id_rol)}
                className={[
                  "w-full text-left rounded-xl border p-3.5 transition-colors",
                  active
                    ? "border-blue-500/50 bg-blue-600/10"
                    : "border-slate-800 bg-slate-900/70 hover:bg-slate-800/60",
                ].join(" ")}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-white">{r.codigo}</span>
                  <div className="flex items-center gap-1.5">
                    {r.es_sistema && (
                      <span className="inline-flex items-center gap-1 rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">
                        <Lock className="h-2.5 w-2.5" />
                        Sistema
                      </span>
                    )}
                    <span
                      className={[
                        "rounded px-1.5 py-0.5 text-[10px] font-medium",
                        r.estado === "ACTIVO"
                          ? "bg-emerald-500/10 text-emerald-300"
                          : "bg-slate-800 text-slate-400",
                      ].join(" ")}
                    >
                      {r.estado}
                    </span>
                  </div>
                </div>
                <p className="mt-1 text-xs font-medium text-slate-300">{r.nombre}</p>
                {r.descripcion && (
                  <p className="mt-1 text-[11px] text-slate-500 line-clamp-2">{r.descripcion}</p>
                )}
              </button>
            );
          })}
        </div>

        {/* Detalle y matriz editable */}
        <div className="lg:col-span-8 space-y-6">
          {selectedRole ? (
            <>
              <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 flex flex-wrap items-start justify-between gap-4">
                <div className="flex items-start gap-3">
                  <div className="h-10 w-10 rounded-xl bg-blue-600/15 border border-blue-500/30 flex items-center justify-center text-blue-400 shrink-0">
                    <ShieldCheck className="h-5 w-5" />
                  </div>
                  <div>
                    <h2 className="text-base font-semibold text-white">{selectedRole.nombre}</h2>
                    <p className="text-xs font-mono text-blue-300">{selectedRole.codigo}</p>
                    {selectedRole.descripcion && (
                      <p className="mt-1 text-xs text-slate-400">{selectedRole.descripcion}</p>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  {canDeleteRoles && !selectedRole.es_sistema && (
                    <button
                      type="button"
                      onClick={() => handleDeleteRol(selectedRole)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-red-500/30 bg-red-500/10 hover:bg-red-500/20 px-3 py-1.5 text-xs font-medium text-red-200"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                      Eliminar
                    </button>
                  )}
                  {canUpdateRoles && (
                    <button
                      type="button"
                      onClick={handleSavePolicies}
                      disabled={savingPolicies}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-60 px-3.5 py-2 text-xs font-medium text-white"
                    >
                      {savingPolicies ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <Save className="h-3.5 w-3.5" />
                      )}
                      Guardar Políticas
                    </button>
                  )}
                </div>
              </div>

              {/* Nivel 1: Esquemas */}
              <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
                <div>
                  <h3 className="text-sm font-semibold text-white">
                    Nivel 1 — Acceso por Esquema de Microservicio
                  </h3>
                  <p className="text-xs text-slate-400 mt-0.5">
                    Define el nivel base para todas las tablas dentro de cada esquema.
                  </p>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {Object.keys(catalogo).map((esquema) => {
                    const nivel = draftEsquemas[esquema] ?? "NINGUNO";
                    return (
                      <div
                        key={esquema}
                        className="flex items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-950/70 px-3.5 py-2.5"
                      >
                        <div>
                          <p className="text-xs font-mono font-medium text-slate-100">{esquema}</p>
                          <p className="text-[11px] text-slate-500">
                            {catalogo[esquema].length} tablas
                          </p>
                        </div>

                        <select
                          value={nivel}
                          disabled={!canUpdateRoles}
                          onChange={(e) =>
                            handleSchemaLevelChange(esquema, e.target.value as NivelAcceso)
                          }
                          aria-label={`Nivel para ${esquema}`}
                          className={[
                            "rounded-lg border px-2.5 py-1.5 text-[11px] font-medium focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-60",
                            NIVEL_STYLE[nivel],
                          ].join(" ")}
                        >
                          {NIVELES.map((n) => (
                            <option key={n} value={n} className="bg-slate-900 text-slate-100">
                              {n}
                            </option>
                          ))}
                        </select>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Nivel 2: Excepciones por tabla */}
              <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h3 className="text-sm font-semibold text-white">
                      Nivel 2 — Excepciones Granulares por Tabla
                    </h3>
                    <p className="text-xs text-slate-400 mt-0.5">
                      Sobrescribe permisos específicos (SELECT, INSERT, UPDATE, DELETE) sobre tablas puntuales.
                    </p>
                  </div>
                </div>

                {canUpdateRoles && (
                  <div className="flex flex-wrap items-center gap-2 rounded-xl border border-slate-800 bg-slate-950/60 p-3">
                    <select
                      value={newRuleSchema}
                      onChange={(e) => {
                        const sch = e.target.value;
                        setNewRuleSchema(sch);
                        setNewRuleTable(catalogo[sch]?.[0] ?? "");
                      }}
                      className="rounded-lg bg-slate-900 border border-slate-800 px-2.5 py-1.5 text-xs text-slate-200"
                    >
                      {Object.keys(catalogo).map((sch) => (
                        <option key={sch} value={sch}>
                          {sch}
                        </option>
                      ))}
                    </select>

                    <select
                      value={newRuleTable}
                      onChange={(e) => setNewRuleTable(e.target.value)}
                      className="rounded-lg bg-slate-900 border border-slate-800 px-2.5 py-1.5 text-xs text-slate-200"
                    >
                      {(catalogo[newRuleSchema] ?? []).map((tbl) => (
                        <option key={tbl} value={tbl}>
                          {tbl}
                        </option>
                      ))}
                    </select>

                    <button
                      type="button"
                      onClick={handleAddTableRule}
                      className="inline-flex items-center gap-1 rounded-lg bg-slate-800 hover:bg-slate-700 px-3 py-1.5 text-xs font-medium text-slate-100"
                    >
                      <Plus className="h-3.5 w-3.5" />
                      Agregar excepción
                    </button>
                  </div>
                )}

                {draftTablas.length === 0 ? (
                  <p className="text-xs text-slate-400">
                    Sin excepciones granulares configuradas. Se aplican únicamente los niveles por esquema.
                  </p>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead className="text-slate-400 border-b border-slate-800">
                        <tr>
                          <th className="py-2 pr-4">Recurso (esquema.tabla)</th>
                          <th className="py-2 px-3 text-center">SELECT</th>
                          <th className="py-2 px-3 text-center">INSERT</th>
                          <th className="py-2 px-3 text-center">UPDATE</th>
                          <th className="py-2 px-3 text-center">DELETE</th>
                          {canUpdateRoles && <th className="py-2 pl-3 text-right">Quitar</th>}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800/70">
                        {draftTablas.map((row, idx) => (
                          <tr key={`${row.esquema}.${row.tabla}`}>
                            <td className="py-2.5 pr-4 font-mono text-slate-200">
                              {row.esquema}.{row.tabla}
                            </td>
                            {(
                              [
                                "puede_select",
                                "puede_insert",
                                "puede_update",
                                "puede_delete",
                              ] as const
                            ).map((flag) => (
                              <td key={flag} className="py-2.5 px-3 text-center">
                                <input
                                  type="checkbox"
                                  checked={row[flag]}
                                  disabled={!canUpdateRoles}
                                  onChange={() => toggleTableFlag(idx, flag)}
                                  className="h-4 w-4 rounded border-slate-700 bg-slate-950 text-blue-600 focus:ring-blue-500"
                                />
                              </td>
                            ))}
                            {canUpdateRoles && (
                              <td className="py-2.5 pl-3 text-right">
                                <button
                                  type="button"
                                  onClick={() => removeTableRule(idx)}
                                  aria-label="Eliminar excepción"
                                  className="p-1 text-slate-400 hover:text-red-400"
                                >
                                  <Trash2 className="h-3.5 w-3.5" />
                                </button>
                              </td>
                            )}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </>
          ) : (
            <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-8 text-center text-xs text-slate-400">
              Selecciona un rol para inspeccionar o editar sus políticas.
            </div>
          )}
        </div>
      </div>

      {/* Modal Nuevo Rol */}
      <Modal
        open={createOpen}
        title="Crear nuevo rol RBAC"
        subtitle="Después de crearlo podrás asignarle permisos por esquema y tabla."
        onClose={() => setCreateOpen(false)}
      >
        <form onSubmit={handleCreateRol} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Código (mayúsculas sin espacios)
            </label>
            <input
              type="text"
              value={newRolForm.codigo}
              onChange={(e) => setNewRolForm((f) => ({ ...f, codigo: e.target.value }))}
              placeholder="ej. SUPERVISOR_SEDE"
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white font-mono"
              required
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Nombre</label>
            <input
              type="text"
              value={newRolForm.nombre}
              onChange={(e) => setNewRolForm((f) => ({ ...f, nombre: e.target.value }))}
              placeholder="Supervisor de Sede"
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
              required
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Descripción</label>
            <textarea
              rows={2}
              value={newRolForm.descripcion}
              onChange={(e) => setNewRolForm((f) => ({ ...f, descripcion: e.target.value }))}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
            />
          </div>
          <div className="pt-2 flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setCreateOpen(false)}
              className="rounded-lg border border-slate-700 px-3.5 py-2 text-xs text-slate-300 hover:bg-slate-800"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={creatingRol}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-60 px-4 py-2 text-xs font-medium text-white"
            >
              {creatingRol ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Check className="h-3.5 w-3.5" />
              )}
              Crear Rol
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
