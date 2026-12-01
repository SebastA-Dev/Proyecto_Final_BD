import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  Edit2,
  KeyRound,
  Loader2,
  Plus,
  Search,
  UserCheck,
  UserCog,
  Users,
} from "lucide-react";
import { Modal } from "../../../components/Modal";
import { Pagination } from "../../../components/Pagination";
import { PermissionGate } from "../../../components/PermissionGate";
import { useToast } from "../../../components/ToastProvider";
import { useAuth } from "../../../context/AuthContext";
import { apiRequest, HttpError } from "../../../lib/apiClient";
import { canAccess } from "../../../lib/rbac";
import type {
  EmpleadoRecord,
  EstadoEmpleado,
  EstadoUsuario,
  PaginatedResponse,
  SedeOption,
  UsuarioRecord,
} from "../../../types/admin";

const SYSTEM_ROLE_CODES = [
  "ADMINISTRADOR",
  "GERENCIA",
  "AUDITOR",
  "RESPONSABLE_INVENTARIO",
  "RESPONSABLE_COMPRAS",
  "VENDEDOR",
  "COORDINADOR_TRANSPORTE",
];

const USER_STATUS_BADGE: Record<EstadoUsuario, string> = {
  ACTIVO: "bg-emerald-500/10 text-emerald-300 border-emerald-500/30",
  BLOQUEADO: "bg-red-500/10 text-red-300 border-red-500/30",
  INACTIVO: "bg-slate-800 text-slate-400 border-slate-700",
};

const EMP_STATUS_BADGE: Record<EstadoEmpleado, string> = {
  ACTIVO: "bg-emerald-500/10 text-emerald-300 border-emerald-500/30",
  SUSPENDIDO: "bg-amber-500/10 text-amber-300 border-amber-500/30",
  RETIRADO: "bg-red-500/10 text-red-300 border-red-500/30",
};

type AdminTab = "usuarios" | "empleados";

export function UsersAdminPage() {
  const { user } = useAuth();
  const { notify } = useToast();

  const [tab, setTab] = useState<AdminTab>("usuarios");

  // Sedes & catálogo de empleados para cruce de nombres
  const [sedes, setSedes] = useState<SedeOption[]>([]);
  const [allEmpleados, setAllEmpleados] = useState<EmpleadoRecord[]>([]);
  const [usedEmpleadoIds, setUsedEmpleadoIds] = useState<Set<number>>(new Set());

  // Usuarios state
  const [usuarios, setUsuarios] = useState<UsuarioRecord[]>([]);
  const [uTotal, setUTotal] = useState(0);
  const [uPage, setUPage] = useState(1);
  const [uSearch, setUSearch] = useState("");
  const [uRolFilter, setURolFilter] = useState("");
  const [uEstadoFilter, setUEstadoFilter] = useState("");
  const [uLoading, setULoading] = useState(false);

  // Empleados state
  const [empleados, setEmpleados] = useState<EmpleadoRecord[]>([]);
  const [eTotal, setETotal] = useState(0);
  const [ePage, setEPage] = useState(1);
  const [eSearch, setESearch] = useState("");
  const [eSedeFilter, setESedeFilter] = useState("");
  const [eEstadoFilter, setEEstadoFilter] = useState("");
  const [eLoading, setELoading] = useState(false);

  // Modales Usuarios
  const [createUserOpen, setCreateUserOpen] = useState(false);
  const [editUserTarget, setEditUserTarget] = useState<UsuarioRecord | null>(null);
  const [newUserForm, setNewUserForm] = useState({
    id_empleado: "",
    nombre_usuario: "",
    password: "",
    rol: "VENDEDOR",
  });
  const [editUserForm, setEditUserForm] = useState({
    rol: "VENDEDOR",
    estado: "ACTIVO" as EstadoUsuario,
    password: "",
  });
  const [savingUser, setSavingUser] = useState(false);

  // Modales Empleados
  const [createEmpOpen, setCreateEmpOpen] = useState(false);
  const [editEmpTarget, setEditEmpTarget] = useState<EmpleadoRecord | null>(null);
  const [newEmpForm, setNewEmpForm] = useState({
    id_sede: "1",
    num_documento: "",
    nombre_completo: "",
    cargo: "",
    correo: "",
  });
  const [editEmpForm, setEditEmpForm] = useState({
    id_sede: "1",
    nombre_completo: "",
    cargo: "",
    correo: "",
    estado: "ACTIVO" as EstadoEmpleado,
  });
  const [savingEmp, setSavingEmp] = useState(false);

  const pageSize = 15;

  const canReadEmpleados = canAccess(user, "identidad", "empleados", "SELECT");
  const canReadSedes = canAccess(user, "infraestructura", "sedes", "SELECT");

  const loadReferenceData = useCallback(async () => {
    try {
      const usrs = await apiRequest<UsuarioRecord[]>("/identidad/api/v1/usuarios/");
      if (Array.isArray(usrs)) {
        setUsedEmpleadoIds(new Set(usrs.map((u) => u.id_empleado)));
      }
    } catch {
      // Ignorado si no aplica
    }
    if (canReadEmpleados) {
      try {
        const emps = await apiRequest<EmpleadoRecord[]>("/identidad/api/v1/empleados/");
        if (Array.isArray(emps)) setAllEmpleados(emps);
      } catch {
        // Ignorado si no aplica
      }
    }
    if (canReadSedes) {
      try {
        const s = await apiRequest<SedeOption[]>("/infraestructura/api/v1/sedes/");
        if (Array.isArray(s)) setSedes(s);
      } catch {
        // Ignorado si no aplica
      }
    }
  }, [canReadEmpleados, canReadSedes]);

  const fetchUsuarios = useCallback(async () => {
    setULoading(true);
    try {
      const params = new URLSearchParams({
        page: String(uPage),
        page_size: String(pageSize),
      });
      if (uSearch.trim()) params.set("search", uSearch.trim());
      if (uRolFilter) params.set("rol", uRolFilter);
      if (uEstadoFilter) params.set("estado", uEstadoFilter);

      const res = await apiRequest<PaginatedResponse<UsuarioRecord>>(
        `/identidad/api/v1/usuarios/?${params.toString()}`
      );
      setUsuarios(res.results);
      setUTotal(res.count);
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error cargando usuarios.", "error");
    } finally {
      setULoading(false);
    }
  }, [uPage, uSearch, uRolFilter, uEstadoFilter, notify]);

  const fetchEmpleados = useCallback(async () => {
    if (!canReadEmpleados) return;
    setELoading(true);
    try {
      const params = new URLSearchParams({
        page: String(ePage),
        page_size: String(pageSize),
      });
      if (eSearch.trim()) params.set("search", eSearch.trim());
      if (eSedeFilter) params.set("id_sede", eSedeFilter);
      if (eEstadoFilter) params.set("estado", eEstadoFilter);

      const res = await apiRequest<PaginatedResponse<EmpleadoRecord>>(
        `/identidad/api/v1/empleados/?${params.toString()}`
      );
      setEmpleados(res.results);
      setETotal(res.count);
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error cargando empleados.", "error");
    } finally {
      setELoading(false);
    }
  }, [canReadEmpleados, ePage, eSearch, eSedeFilter, eEstadoFilter, notify]);

  useEffect(() => {
    loadReferenceData();
  }, [loadReferenceData]);

  useEffect(() => {
    if (tab === "usuarios") {
      fetchUsuarios();
    } else {
      fetchEmpleados();
    }
  }, [tab, fetchUsuarios, fetchEmpleados]);

  const empleadoMap = useMemo(() => {
    const map = new Map<number, EmpleadoRecord>();
    allEmpleados.forEach((e) => map.set(e.id_empleado, e));
    return map;
  }, [allEmpleados]);

  const sedeMap = useMemo(() => {
    const map = new Map<number, SedeOption>();
    sedes.forEach((s) => map.set(s.id_sede, s));
    return map;
  }, [sedes]);

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    if (newUserForm.password.length < 8) {
      notify("La contraseña debe tener al menos 8 caracteres.", "error");
      return;
    }
    setSavingUser(true);
    try {
      await apiRequest("/identidad/api/v1/usuarios/", {
        method: "POST",
        body: {
          id_empleado: Number(newUserForm.id_empleado),
          nombre_usuario: newUserForm.nombre_usuario.trim(),
          password: newUserForm.password,
          rol: newUserForm.rol,
        },
      });
      notify("Usuario creado exitosamente.", "success");
      setCreateUserOpen(false);
      setNewUserForm({ id_empleado: "", nombre_usuario: "", password: "", rol: "VENDEDOR" });
      loadReferenceData();
      fetchUsuarios();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "No se pudo crear el usuario.", "error");
    } finally {
      setSavingUser(false);
    }
  };

  const openEditUser = (u: UsuarioRecord) => {
    setEditUserTarget(u);
    setEditUserForm({
      rol: u.rol,
      estado: u.estado,
      password: "",
    });
  };

  const handleEditUser = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editUserTarget) return;
    if (editUserForm.password && editUserForm.password.length < 8) {
      notify("Si ingresas una nueva contraseña, debe tener mínimo 8 caracteres.", "error");
      return;
    }

    setSavingUser(true);
    try {
      const payload: Record<string, string> = {
        rol: editUserForm.rol,
        estado: editUserForm.estado,
      };
      if (editUserForm.password) {
        payload.password = editUserForm.password;
      }

      await apiRequest(`/identidad/api/v1/usuarios/${editUserTarget.id_usuario}/`, {
        method: "PATCH",
        body: payload,
      });
      notify("Usuario actualizado correctamente.", "success");
      setEditUserTarget(null);
      fetchUsuarios();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "No se pudo actualizar el usuario.", "error");
    } finally {
      setSavingUser(false);
    }
  };

  const handleForceReset = async (u: UsuarioRecord) => {
    try {
      await apiRequest(`/identidad/api/v1/usuarios/${u.id_usuario}/reset-password/`, {
        method: "POST",
        body: {},
      });
      notify(
        `Se generó una solicitud de restablecimiento de contraseña para ${u.nombre_usuario}.`,
        "info"
      );
    } catch (err) {
      notify(
        err instanceof HttpError ? err.message : "Error al solicitar restablecimiento.",
        "error"
      );
    }
  };

  const handleCreateEmp = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingEmp(true);
    try {
      await apiRequest("/identidad/api/v1/empleados/", {
        method: "POST",
        body: {
          id_sede: Number(newEmpForm.id_sede),
          num_documento: newEmpForm.num_documento.trim(),
          nombre_completo: newEmpForm.nombre_completo.trim(),
          cargo: newEmpForm.cargo.trim(),
          correo: newEmpForm.correo.trim(),
        },
      });
      notify("Empleado registrado correctamente.", "success");
      setCreateEmpOpen(false);
      setNewEmpForm({
        id_sede: sedes[0] ? String(sedes[0].id_sede) : "1",
        num_documento: "",
        nombre_completo: "",
        cargo: "",
        correo: "",
      });
      loadReferenceData();
      fetchEmpleados();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "No se pudo registrar el empleado.", "error");
    } finally {
      setSavingEmp(false);
    }
  };

  const openEditEmp = (emp: EmpleadoRecord) => {
    setEditEmpTarget(emp);
    setEditEmpForm({
      id_sede: String(emp.id_sede),
      nombre_completo: emp.nombre_completo,
      cargo: emp.cargo,
      correo: emp.correo,
      estado: emp.estado,
    });
  };

  const handleEditEmp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editEmpTarget) return;
    setSavingEmp(true);
    try {
      await apiRequest(`/identidad/api/v1/empleados/${editEmpTarget.id_empleado}/`, {
        method: "PATCH",
        body: {
          id_sede: Number(editEmpForm.id_sede),
          nombre_completo: editEmpForm.nombre_completo.trim(),
          cargo: editEmpForm.cargo.trim(),
          correo: editEmpForm.correo.trim(),
          estado: editEmpForm.estado,
        },
      });
      notify("Empleado actualizado correctamente.", "success");
      setEditEmpTarget(null);
      loadReferenceData();
      fetchEmpleados();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "No se pudo actualizar el empleado.", "error");
    } finally {
      setSavingEmp(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white tracking-tight">
            Usuarios y Empleados
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Administración corporativa de cuentas, roles asignados, estados y ficha de empleados.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <PermissionGate access={{ esquema: "identidad", tabla: "empleados", accion: "INSERT" }}>
            <button
              type="button"
              onClick={() => setCreateEmpOpen(true)}
              className="inline-flex items-center gap-2 rounded-lg border border-slate-700 bg-slate-900 hover:bg-slate-800 px-3.5 py-2 text-xs font-medium text-slate-100 transition-colors"
            >
              <Plus className="h-4 w-4" />
              Nuevo Empleado
            </button>
          </PermissionGate>
          <PermissionGate access={{ esquema: "identidad", tabla: "usuarios", accion: "INSERT" }}>
            <button
              type="button"
              onClick={() => setCreateUserOpen(true)}
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 px-3.5 py-2 text-xs font-medium text-white transition-colors"
            >
              <Plus className="h-4 w-4" />
              Nuevo Usuario
            </button>
          </PermissionGate>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-2 border-b border-slate-800 pb-3">
        <button
          type="button"
          onClick={() => setTab("usuarios")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium transition-colors",
            tab === "usuarios"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <UserCog className="h-4 w-4" />
          Cuentas de Usuario
        </button>
        {canReadEmpleados && (
          <button
            type="button"
            onClick={() => setTab("empleados")}
            className={[
              "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium transition-colors",
              tab === "empleados"
                ? "bg-blue-600 text-white"
                : "bg-slate-900 text-slate-300 hover:bg-slate-800",
            ].join(" ")}
          >
            <Users className="h-4 w-4" />
            Empleados
          </button>
        )}
      </div>

      {/* Tab Usuarios */}
      {tab === "usuarios" && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
            <div className="sm:col-span-2 relative">
              <Search className="h-4 w-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={uSearch}
                onChange={(e) => {
                  setUSearch(e.target.value);
                  setUPage(1);
                }}
                placeholder="Buscar por nombre de usuario..."
                className="w-full rounded-lg bg-slate-900 border border-slate-800 pl-9 pr-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <select
              value={uRolFilter}
              onChange={(e) => {
                setURolFilter(e.target.value);
                setUPage(1);
              }}
              aria-label="Filtrar por rol"
              className="rounded-lg bg-slate-900 border border-slate-800 px-3 py-2 text-xs text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="">Todos los roles</option>
              {SYSTEM_ROLE_CODES.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>

            <select
              value={uEstadoFilter}
              onChange={(e) => {
                setUEstadoFilter(e.target.value);
                setUPage(1);
              }}
              aria-label="Filtrar por estado"
              className="rounded-lg bg-slate-900 border border-slate-800 px-3 py-2 text-xs text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="">Todos los estados</option>
              <option value="ACTIVO">ACTIVO</option>
              <option value="BLOQUEADO">BLOQUEADO</option>
              <option value="INACTIVO">INACTIVO</option>
            </select>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="py-3 px-4">ID</th>
                    <th className="py-3 px-4">Usuario</th>
                    <th className="py-3 px-4">Empleado vinculado</th>
                    <th className="py-3 px-4">Rol</th>
                    <th className="py-3 px-4">Estado</th>
                    <th className="py-3 px-4">Creación</th>
                    <th className="py-3 px-4 text-right">Acciones</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {uLoading ? (
                    <tr>
                      <td colSpan={7} className="py-10 text-center text-slate-400">
                        <Loader2 className="h-5 w-5 animate-spin mx-auto mb-2 text-blue-400" />
                        Cargando usuarios...
                      </td>
                    </tr>
                  ) : usuarios.length === 0 ? (
                    <tr>
                      <td colSpan={7} className="py-10 text-center text-slate-400">
                        No se encontraron cuentas de usuario con los filtros actuales.
                      </td>
                    </tr>
                  ) : (
                    usuarios.map((u) => {
                      const emp = empleadoMap.get(u.id_empleado);
                      return (
                        <tr key={u.id_usuario} className="hover:bg-slate-800/30">
                          <td className="py-3 px-4 font-mono text-slate-400">#{u.id_usuario}</td>
                          <td className="py-3 px-4 font-medium text-white">{u.nombre_usuario}</td>
                          <td className="py-3 px-4 text-slate-300">
                            {emp ? (
                              <div>
                                <p className="font-medium text-slate-200">{emp.nombre_completo}</p>
                                <p className="text-[11px] text-slate-500">{emp.correo}</p>
                              </div>
                            ) : (
                              <span className="text-slate-500">Empleado #{u.id_empleado}</span>
                            )}
                          </td>
                          <td className="py-3 px-4">
                            <span className="inline-flex rounded-md bg-blue-500/10 border border-blue-500/25 px-2 py-0.5 text-[11px] font-medium text-blue-300">
                              {u.rol}
                            </span>
                          </td>
                          <td className="py-3 px-4">
                            <span
                              className={[
                                "inline-flex rounded-md border px-2 py-0.5 text-[11px] font-medium",
                                USER_STATUS_BADGE[u.estado],
                              ].join(" ")}
                            >
                              {u.estado}
                            </span>
                          </td>
                          <td className="py-3 px-4 text-slate-400">
                            {new Date(u.fecha_creacion).toLocaleDateString()}
                          </td>
                          <td className="py-3 px-4 text-right">
                            <PermissionGate
                              access={{ esquema: "identidad", tabla: "usuarios", accion: "UPDATE" }}
                            >
                              <div className="inline-flex items-center gap-1.5">
                                <button
                                  type="button"
                                  onClick={() => openEditUser(u)}
                                  title="Editar rol / estado"
                                  className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2.5 py-1 text-[11px] text-slate-200"
                                >
                                  <Edit2 className="h-3 w-3" />
                                  Editar
                                </button>
                                <button
                                  type="button"
                                  onClick={() => handleForceReset(u)}
                                  title="Enviar restablecimiento de contraseña"
                                  className="inline-flex items-center gap-1 rounded-md border border-amber-500/30 bg-amber-500/10 hover:bg-amber-500/20 px-2.5 py-1 text-[11px] text-amber-200"
                                >
                                  <KeyRound className="h-3 w-3" />
                                  Reset
                                </button>
                              </div>
                            </PermissionGate>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
            <Pagination
              page={uPage}
              pageSize={pageSize}
              totalCount={uTotal}
              onPageChange={setUPage}
            />
          </div>
        </div>
      )}

      {/* Tab Empleados */}
      {tab === "empleados" && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
            <div className="sm:col-span-2 relative">
              <Search className="h-4 w-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="text"
                value={eSearch}
                onChange={(e) => {
                  setESearch(e.target.value);
                  setEPage(1);
                }}
                placeholder="Buscar por nombre, documento o correo..."
                className="w-full rounded-lg bg-slate-900 border border-slate-800 pl-9 pr-3 py-2 text-xs text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            </div>

            <select
              value={eSedeFilter}
              onChange={(e) => {
                setESedeFilter(e.target.value);
                setEPage(1);
              }}
              aria-label="Filtrar por sede"
              className="rounded-lg bg-slate-900 border border-slate-800 px-3 py-2 text-xs text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="">Todas las sedes</option>
              {sedes.map((s) => (
                <option key={s.id_sede} value={s.id_sede}>
                  {s.nombre} (#{s.id_sede})
                </option>
              ))}
            </select>

            <select
              value={eEstadoFilter}
              onChange={(e) => {
                setEEstadoFilter(e.target.value);
                setEPage(1);
              }}
              aria-label="Filtrar por estado empleado"
              className="rounded-lg bg-slate-900 border border-slate-800 px-3 py-2 text-xs text-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="">Todos los estados</option>
              <option value="ACTIVO">ACTIVO</option>
              <option value="SUSPENDIDO">SUSPENDIDO</option>
              <option value="RETIRADO">RETIRADO</option>
            </select>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="py-3 px-4">Documento</th>
                    <th className="py-3 px-4">Nombre completo</th>
                    <th className="py-3 px-4">Cargo</th>
                    <th className="py-3 px-4">Sede</th>
                    <th className="py-3 px-4">Correo</th>
                    <th className="py-3 px-4">Estado</th>
                    <th className="py-3 px-4 text-right">Acciones</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {eLoading ? (
                    <tr>
                      <td colSpan={7} className="py-10 text-center text-slate-400">
                        <Loader2 className="h-5 w-5 animate-spin mx-auto mb-2 text-blue-400" />
                        Cargando empleados...
                      </td>
                    </tr>
                  ) : empleados.length === 0 ? (
                    <tr>
                      <td colSpan={7} className="py-10 text-center text-slate-400">
                        No se encontraron empleados con los filtros actuales.
                      </td>
                    </tr>
                  ) : (
                    empleados.map((emp) => {
                      const sede = sedeMap.get(emp.id_sede);
                      return (
                        <tr key={emp.id_empleado} className="hover:bg-slate-800/30">
                          <td className="py-3 px-4 font-mono text-slate-300">
                            {emp.num_documento}
                          </td>
                          <td className="py-3 px-4 font-medium text-white">
                            {emp.nombre_completo}
                          </td>
                          <td className="py-3 px-4 text-slate-300">{emp.cargo}</td>
                          <td className="py-3 px-4 text-slate-300">
                            {sede ? `${sede.nombre} (#${emp.id_sede})` : `Sede #${emp.id_sede}`}
                          </td>
                          <td className="py-3 px-4 text-slate-400">{emp.correo}</td>
                          <td className="py-3 px-4">
                            <span
                              className={[
                                "inline-flex rounded-md border px-2 py-0.5 text-[11px] font-medium",
                                EMP_STATUS_BADGE[emp.estado],
                              ].join(" ")}
                            >
                              {emp.estado}
                            </span>
                          </td>
                          <td className="py-3 px-4 text-right">
                            <PermissionGate
                              access={{
                                esquema: "identidad",
                                tabla: "empleados",
                                accion: "UPDATE",
                              }}
                            >
                              <button
                                type="button"
                                onClick={() => openEditEmp(emp)}
                                className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-950 hover:bg-slate-800 px-2.5 py-1 text-[11px] text-slate-200"
                              >
                                <Edit2 className="h-3 w-3" />
                                Editar
                              </button>
                            </PermissionGate>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
            <Pagination
              page={ePage}
              pageSize={pageSize}
              totalCount={eTotal}
              onPageChange={setEPage}
            />
          </div>
        </div>
      )}

      {/* Modal Nuevo Usuario */}
      <Modal
        open={createUserOpen}
        title="Crear cuenta de usuario"
        subtitle="Vincula un empleado activo a una credencial de acceso y rol RBAC."
        onClose={() => setCreateUserOpen(false)}
      >
        <form onSubmit={handleCreateUser} className="space-y-4">
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <label className="block text-xs font-medium text-slate-300">Empleado activo sin usuario</label>
              <PermissionGate access={{ esquema: "identidad", tabla: "empleados", accion: "INSERT" }}>
                <button
                  type="button"
                  onClick={() => {
                    setCreateUserOpen(false);
                    setCreateEmpOpen(true);
                  }}
                  className="text-[11px] text-blue-400 hover:text-blue-300"
                >
                  + Crear empleado nuevo
                </button>
              </PermissionGate>
            </div>
            <select
              value={newUserForm.id_empleado}
              onChange={(e) => setNewUserForm((f) => ({ ...f, id_empleado: e.target.value }))}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
              required
            >
              <option value="">Selecciona un empleado disponible...</option>
              {allEmpleados
                .filter((e) => e.estado === "ACTIVO" && !usedEmpleadoIds.has(e.id_empleado))
                .map((e) => (
                  <option key={e.id_empleado} value={e.id_empleado}>
                    {e.nombre_completo} ({e.num_documento}) — {e.cargo}
                  </option>
                ))}
            </select>
            {allEmpleados.filter((e) => e.estado === "ACTIVO" && !usedEmpleadoIds.has(e.id_empleado)).length === 0 && (
              <p className="mt-1.5 text-[11px] text-amber-300">
                Todos los empleados activos ya tienen usuario. Registra primero un empleado nuevo.
              </p>
            )}
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Nombre de usuario
            </label>
            <input
              type="text"
              value={newUserForm.nombre_usuario}
              onChange={(e) => setNewUserForm((f) => ({ ...f, nombre_usuario: e.target.value }))}
              placeholder="ej. jperez"
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
              required
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Contraseña inicial (mínimo 8 caracteres)
            </label>
            <input
              type="password"
              value={newUserForm.password}
              onChange={(e) => setNewUserForm((f) => ({ ...f, password: e.target.value }))}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
              required
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Rol RBAC</label>
            <select
              value={newUserForm.rol}
              onChange={(e) => setNewUserForm((f) => ({ ...f, rol: e.target.value }))}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              {SYSTEM_ROLE_CODES.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </div>
          <div className="pt-2 flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setCreateUserOpen(false)}
              className="rounded-lg border border-slate-700 px-3.5 py-2 text-xs text-slate-300 hover:bg-slate-800"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={savingUser}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-60 px-4 py-2 text-xs font-medium text-white"
            >
              {savingUser && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              Crear usuario
            </button>
          </div>
        </form>
      </Modal>

      {/* Modal Editar Usuario */}
      <Modal
        open={Boolean(editUserTarget)}
        title={`Editar usuario: ${editUserTarget?.nombre_usuario ?? ""}`}
        subtitle="Modifica el rol asignado, el estado de la cuenta o establece una contraseña temporal."
        onClose={() => setEditUserTarget(null)}
      >
        <form onSubmit={handleEditUser} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Rol RBAC</label>
            <select
              value={editUserForm.rol}
              onChange={(e) => setEditUserForm((f) => ({ ...f, rol: e.target.value }))}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              {SYSTEM_ROLE_CODES.map((r) => (
                <option key={r} value={r}>
                  {r}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Estado</label>
            <select
              value={editUserForm.estado}
              onChange={(e) =>
                setEditUserForm((f) => ({ ...f, estado: e.target.value as EstadoUsuario }))
              }
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="ACTIVO">ACTIVO</option>
              <option value="BLOQUEADO">BLOQUEADO</option>
              <option value="INACTIVO">INACTIVO</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Nueva contraseña (opcional)
            </label>
            <input
              type="password"
              value={editUserForm.password}
              onChange={(e) => setEditUserForm((f) => ({ ...f, password: e.target.value }))}
              placeholder="Dejar vacío para no cambiar"
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white placeholder-slate-600 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>
          <div className="pt-2 flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setEditUserTarget(null)}
              className="rounded-lg border border-slate-700 px-3.5 py-2 text-xs text-slate-300 hover:bg-slate-800"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={savingUser}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-60 px-4 py-2 text-xs font-medium text-white"
            >
              {savingUser ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <UserCheck className="h-3.5 w-3.5" />
              )}
              Guardar cambios
            </button>
          </div>
        </form>
      </Modal>

      {/* Modal Nuevo Empleado */}
      <Modal
        open={createEmpOpen}
        title="Registrar empleado"
        subtitle="Crea la ficha corporativa del empleado antes de asignarle credenciales."
        onClose={() => setCreateEmpOpen(false)}
      >
        <form onSubmit={handleCreateEmp} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Sede</label>
              {sedes.length > 0 ? (
                <select
                  value={newEmpForm.id_sede}
                  onChange={(e) => setNewEmpForm((f) => ({ ...f, id_sede: e.target.value }))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
                >
                  {sedes.map((s) => (
                    <option key={s.id_sede} value={s.id_sede}>
                      {s.nombre} (#{s.id_sede})
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="number"
                  min={1}
                  value={newEmpForm.id_sede}
                  onChange={(e) => setNewEmpForm((f) => ({ ...f, id_sede: e.target.value }))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  required
                />
              )}
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Número de documento
              </label>
              <input
                type="text"
                value={newEmpForm.num_documento}
                onChange={(e) => setNewEmpForm((f) => ({ ...f, num_documento: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Nombre completo
            </label>
            <input
              type="text"
              value={newEmpForm.nombre_completo}
              onChange={(e) => setNewEmpForm((f) => ({ ...f, nombre_completo: e.target.value }))}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
              required
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Cargo</label>
              <input
                type="text"
                value={newEmpForm.cargo}
                onChange={(e) => setNewEmpForm((f) => ({ ...f, cargo: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Correo corporativo
              </label>
              <input
                type="email"
                value={newEmpForm.correo}
                onChange={(e) => setNewEmpForm((f) => ({ ...f, correo: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
          </div>
          <div className="pt-2 flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setCreateEmpOpen(false)}
              className="rounded-lg border border-slate-700 px-3.5 py-2 text-xs text-slate-300 hover:bg-slate-800"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={savingEmp}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-60 px-4 py-2 text-xs font-medium text-white"
            >
              {savingEmp && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              Registrar empleado
            </button>
          </div>
        </form>
      </Modal>

      {/* Modal Editar Empleado */}
      <Modal
        open={Boolean(editEmpTarget)}
        title={`Editar empleado: ${editEmpTarget?.nombre_completo ?? ""}`}
        subtitle="Si marcas el empleado como SUSPENDIDO o RETIRADO, no podrá iniciar sesión."
        onClose={() => setEditEmpTarget(null)}
      >
        <form onSubmit={handleEditEmp} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Sede</label>
              {sedes.length > 0 ? (
                <select
                  value={editEmpForm.id_sede}
                  onChange={(e) => setEditEmpForm((f) => ({ ...f, id_sede: e.target.value }))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                >
                  {sedes.map((s) => (
                    <option key={s.id_sede} value={s.id_sede}>
                      {s.nombre} (#{s.id_sede})
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="number"
                  min={1}
                  value={editEmpForm.id_sede}
                  onChange={(e) => setEditEmpForm((f) => ({ ...f, id_sede: e.target.value }))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  required
                />
              )}
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Estado</label>
              <select
                value={editEmpForm.estado}
                onChange={(e) =>
                  setEditEmpForm((f) => ({ ...f, estado: e.target.value as EstadoEmpleado }))
                }
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="ACTIVO">ACTIVO</option>
                <option value="SUSPENDIDO">SUSPENDIDO</option>
                <option value="RETIRADO">RETIRADO</option>
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">
              Nombre completo
            </label>
            <input
              type="text"
              value={editEmpForm.nombre_completo}
              onChange={(e) => setEditEmpForm((f) => ({ ...f, nombre_completo: e.target.value }))}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
              required
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Cargo</label>
              <input
                type="text"
                value={editEmpForm.cargo}
                onChange={(e) => setEditEmpForm((f) => ({ ...f, cargo: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Correo</label>
              <input
                type="email"
                value={editEmpForm.correo}
                onChange={(e) => setEditEmpForm((f) => ({ ...f, correo: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
          </div>
          <div className="pt-2 flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setEditEmpTarget(null)}
              className="rounded-lg border border-slate-700 px-3.5 py-2 text-xs text-slate-300 hover:bg-slate-800"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={savingEmp}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-60 px-4 py-2 text-xs font-medium text-white"
            >
              {savingEmp && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              Guardar cambios
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
