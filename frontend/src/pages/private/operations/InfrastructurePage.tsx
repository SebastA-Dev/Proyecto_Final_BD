import React, { useCallback, useEffect, useMemo, useState } from "react";
import { Building2, Loader2, Plus, Warehouse } from "lucide-react";
import { ConfirmDeleteModal } from "../../../components/ConfirmDeleteModal";
import { Modal } from "../../../components/Modal";
import { Pagination } from "../../../components/Pagination";
import { PermissionGate } from "../../../components/PermissionGate";
import { RowActions } from "../../../components/RowActions";
import { useToast } from "../../../components/ToastProvider";
import { useAuth } from "../../../context/AuthContext";
import { usePagination } from "../../../hooks/usePagination";
import { apiRequest, HttpError } from "../../../lib/apiClient";
import { canAccess } from "../../../lib/rbac";
import type { AlmacenRecord, SedeRecord } from "../../../types/operations";

type InfraTab = "sedes" | "almacenes";

export function InfrastructurePage() {
  const { user } = useAuth();
  const { notify } = useToast();
  const [tab, setTab] = useState<InfraTab>("sedes");
  const [sedes, setSedes] = useState<SedeRecord[]>([]);
  const [almacenes, setAlmacenes] = useState<AlmacenRecord[]>([]);
  const [loading, setLoading] = useState(true);

  const sedesPager = usePagination(sedes, 15);
  const almacenesPager = usePagination(almacenes, 15);

  const [sedeModal, setSedeModal] = useState(false);
  const [editingSedeId, setEditingSedeId] = useState<number | null>(null);
  const [almacenModal, setAlmacenModal] = useState(false);
  const [editingAlmacenId, setEditingAlmacenId] = useState<number | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<{
    kind: "sede" | "almacen";
    id: number;
    label: string;
  } | null>(null);
  const [saving, setSaving] = useState(false);

  const canActSedes =
    canAccess(user, "infraestructura", "sedes", "UPDATE") ||
    canAccess(user, "infraestructura", "sedes", "DELETE");
  const canActAlmacenes =
    canAccess(user, "infraestructura", "almacenes", "UPDATE") ||
    canAccess(user, "infraestructura", "almacenes", "DELETE");

  const [sedeForm, setSedeForm] = useState({
    nombre: "",
    ciudad: "",
    direccion: "",
    tipo_sede: "MIXTA",
    telefono_contacto: "",
    estado: "ACTIVA",
  });

  const [almacenForm, setAlmacenForm] = useState({
    id_sede: "1",
    nombre: "",
    tipo_almacen: "PRINCIPAL",
    area_metros_cuadrados: "500",
    estado: "ACTIVO",
  });

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [s, a] = await Promise.all([
        apiRequest<SedeRecord[]>("/infraestructura/api/v1/sedes/"),
        apiRequest<AlmacenRecord[]>("/infraestructura/api/v1/almacenes/"),
      ]);
      setSedes(Array.isArray(s) ? s : []);
      setAlmacenes(Array.isArray(a) ? a : []);
      if (Array.isArray(s) && s.length > 0) {
        setAlmacenForm((f) => ({ ...f, id_sede: String(s[0].id_sede) }));
      }
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error cargando infraestructura.", "error");
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const sedeMap = useMemo(() => {
    const m = new Map<number, SedeRecord>();
    sedes.forEach((s) => m.set(s.id_sede, s));
    return m;
  }, [sedes]);

  const openCreateSede = () => {
    setEditingSedeId(null);
    setSedeForm({
      nombre: "",
      ciudad: "",
      direccion: "",
      tipo_sede: "MIXTA",
      telefono_contacto: "",
      estado: "ACTIVA",
    });
    setSedeModal(true);
  };

  const openEditSede = (s: SedeRecord) => {
    setEditingSedeId(s.id_sede);
    setSedeForm({
      nombre: s.nombre,
      ciudad: s.ciudad,
      direccion: s.direccion,
      tipo_sede: s.tipo_sede,
      telefono_contacto: s.telefono_contacto,
      estado: s.estado,
    });
    setSedeModal(true);
  };

  const openCreateAlmacen = () => {
    setEditingAlmacenId(null);
    setAlmacenForm({
      id_sede: sedes[0] ? String(sedes[0].id_sede) : "1",
      nombre: "",
      tipo_almacen: "PRINCIPAL",
      area_metros_cuadrados: "500",
      estado: "ACTIVO",
    });
    setAlmacenModal(true);
  };

  const openEditAlmacen = (a: AlmacenRecord) => {
    setEditingAlmacenId(a.id_almacen);
    setAlmacenForm({
      id_sede: String(a.id_sede),
      nombre: a.nombre,
      tipo_almacen: a.tipo_almacen,
      area_metros_cuadrados: String(a.area_metros_cuadrados),
      estado: a.estado,
    });
    setAlmacenModal(true);
  };

  const handleSaveSede = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      if (editingSedeId !== null) {
        await apiRequest(`/infraestructura/api/v1/sedes/${editingSedeId}/`, {
          method: "PATCH",
          body: sedeForm,
        });
        notify("Sede actualizada correctamente.", "success");
      } else {
        await apiRequest("/infraestructura/api/v1/sedes/", {
          method: "POST",
          body: {
            nombre: sedeForm.nombre,
            ciudad: sedeForm.ciudad,
            direccion: sedeForm.direccion,
            tipo_sede: sedeForm.tipo_sede,
            telefono_contacto: sedeForm.telefono_contacto,
          },
        });
        notify("Sede registrada correctamente.", "success");
      }
      setSedeModal(false);
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error guardando sede.", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleSaveAlmacen = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        id_sede: Number(almacenForm.id_sede),
        nombre: almacenForm.nombre,
        tipo_almacen: almacenForm.tipo_almacen,
        area_metros_cuadrados: Number(almacenForm.area_metros_cuadrados),
        ...(editingAlmacenId !== null ? { estado: almacenForm.estado } : {}),
      };
      if (editingAlmacenId !== null) {
        await apiRequest(`/infraestructura/api/v1/almacenes/${editingAlmacenId}/`, {
          method: "PATCH",
          body: payload,
        });
        notify("Almacén actualizado correctamente.", "success");
      } else {
        await apiRequest("/infraestructura/api/v1/almacenes/", {
          method: "POST",
          body: payload,
        });
        notify("Almacén registrado correctamente.", "success");
      }
      setAlmacenModal(false);
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error guardando almacén.", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setSaving(true);
    try {
      const url =
        deleteTarget.kind === "sede"
          ? `/infraestructura/api/v1/sedes/${deleteTarget.id}/`
          : `/infraestructura/api/v1/almacenes/${deleteTarget.id}/`;
      await apiRequest(url, { method: "DELETE" });
      notify(
        deleteTarget.kind === "sede" ? "Sede eliminada." : "Almacén eliminado.",
        "success"
      );
      setDeleteTarget(null);
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "No se pudo eliminar el registro.", "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white tracking-tight">
            Infraestructura y Sedes
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Red física de sedes operativas, centros de distribución y almacenes.
          </p>
        </div>

        {tab === "sedes" ? (
          <PermissionGate access={{ esquema: "infraestructura", tabla: "sedes", accion: "INSERT" }}>
            <button
              type="button"
              onClick={openCreateSede}
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 px-3.5 py-2 text-xs font-medium text-white"
            >
              <Plus className="h-4 w-4" />
              Nueva Sede
            </button>
          </PermissionGate>
        ) : (
          <PermissionGate
            access={{ esquema: "infraestructura", tabla: "almacenes", accion: "INSERT" }}
          >
            <button
              type="button"
              onClick={openCreateAlmacen}
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 px-3.5 py-2 text-xs font-medium text-white"
            >
              <Plus className="h-4 w-4" />
              Nuevo Almacén
            </button>
          </PermissionGate>
        )}
      </div>

      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        <button
          type="button"
          onClick={() => setTab("sedes")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium transition-colors",
            tab === "sedes"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <Building2 className="h-4 w-4" />
          Sedes ({sedes.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("almacenes")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium transition-colors",
            tab === "almacenes"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <Warehouse className="h-4 w-4" />
          Almacenes ({almacenes.length})
        </button>
      </div>

      {loading ? (
        <div className="py-12 text-center text-slate-400">
          <Loader2 className="h-6 w-6 animate-spin mx-auto mb-2 text-blue-400" />
          Cargando infraestructura...
        </div>
      ) : tab === "sedes" ? (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">ID</th>
                <th className="py-3 px-4">Nombre</th>
                <th className="py-3 px-4">Ciudad</th>
                <th className="py-3 px-4">Dirección</th>
                <th className="py-3 px-4">Tipo</th>
                <th className="py-3 px-4">Teléfono</th>
                <th className="py-3 px-4">Estado</th>
                {canActSedes && <th className="py-3 px-4 text-right">Acciones</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {sedesPager.pageItems.map((s) => (
                <tr key={s.id_sede} className="hover:bg-slate-800/30">
                  <td className="py-3 px-4 font-mono text-slate-400">#{s.id_sede}</td>
                  <td className="py-3 px-4 font-medium text-white">{s.nombre}</td>
                  <td className="py-3 px-4 text-slate-300">{s.ciudad}</td>
                  <td className="py-3 px-4 text-slate-400">{s.direccion}</td>
                  <td className="py-3 px-4 text-blue-300">{s.tipo_sede}</td>
                  <td className="py-3 px-4 text-slate-300">{s.telefono_contacto}</td>
                  <td className="py-3 px-4 text-emerald-300">{s.estado}</td>
                  {canActSedes && (
                    <RowActions
                      esquema="infraestructura"
                      tabla="sedes"
                      onEdit={() => openEditSede(s)}
                      onDelete={() =>
                        setDeleteTarget({ kind: "sede", id: s.id_sede, label: s.nombre })
                      }
                    />
                  )}
                </tr>
              ))}
            </tbody>
          </table>
          <Pagination
            page={sedesPager.page}
            pageSize={sedesPager.pageSize}
            totalCount={sedesPager.totalCount}
            onPageChange={sedesPager.setPage}
          />
        </div>
      ) : (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">ID</th>
                <th className="py-3 px-4">Almacén</th>
                <th className="py-3 px-4">Sede</th>
                <th className="py-3 px-4">Tipo</th>
                <th className="py-3 px-4">Área (m²)</th>
                <th className="py-3 px-4">Estado</th>
                {canActAlmacenes && <th className="py-3 px-4 text-right">Acciones</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {almacenesPager.pageItems.map((a) => (
                <tr key={a.id_almacen} className="hover:bg-slate-800/30">
                  <td className="py-3 px-4 font-mono text-slate-400">#{a.id_almacen}</td>
                  <td className="py-3 px-4 font-medium text-white">{a.nombre}</td>
                  <td className="py-3 px-4 text-slate-300">
                    {sedeMap.get(a.id_sede)?.nombre ?? `Sede #${a.id_sede}`}
                  </td>
                  <td className="py-3 px-4 text-blue-300">{a.tipo_almacen}</td>
                  <td className="py-3 px-4 text-slate-300">{a.area_metros_cuadrados}</td>
                  <td className="py-3 px-4 text-emerald-300">{a.estado}</td>
                  {canActAlmacenes && (
                    <RowActions
                      esquema="infraestructura"
                      tabla="almacenes"
                      onEdit={() => openEditAlmacen(a)}
                      onDelete={() =>
                        setDeleteTarget({ kind: "almacen", id: a.id_almacen, label: a.nombre })
                      }
                    />
                  )}
                </tr>
              ))}
            </tbody>
          </table>
          <Pagination
            page={almacenesPager.page}
            pageSize={almacenesPager.pageSize}
            totalCount={almacenesPager.totalCount}
            onPageChange={almacenesPager.setPage}
          />
        </div>
      )}

      <Modal
        open={sedeModal}
        title={editingSedeId !== null ? `Editar Sede #${editingSedeId}` : "Nueva Sede"}
        subtitle="Registra o actualiza una sede comercial o centro de distribución."
        onClose={() => setSedeModal(false)}
      >
        <form onSubmit={handleSaveSede} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Nombre de la sede
            </label>
            <input
              type="text"
              placeholder="Ej. Sede Norte Bogotá"
              value={sedeForm.nombre}
              onChange={(e) => setSedeForm((f) => ({ ...f, nombre: e.target.value }))}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
              required
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Ciudad</label>
              <input
                type="text"
                placeholder="Ej. Bogotá"
                value={sedeForm.ciudad}
                onChange={(e) => setSedeForm((f) => ({ ...f, ciudad: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Tipo de sede
              </label>
              <select
                value={sedeForm.tipo_sede}
                onChange={(e) => setSedeForm((f) => ({ ...f, tipo_sede: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="PUNTO_VENTA">Punto de venta</option>
                <option value="CENTRO_DISTRIBUCION">Centro de distribución</option>
                <option value="MIXTA">Mixta (venta y bodega)</option>
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Dirección física
            </label>
            <input
              type="text"
              placeholder="Ej. Calle 80 # 45-12"
              value={sedeForm.direccion}
              onChange={(e) => setSedeForm((f) => ({ ...f, direccion: e.target.value }))}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
              required
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Teléfono de contacto
              </label>
              <input
                type="text"
                placeholder="Ej. 601-555-0100"
                value={sedeForm.telefono_contacto}
                onChange={(e) => setSedeForm((f) => ({ ...f, telefono_contacto: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
            {editingSedeId !== null && (
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Estado</label>
                <select
                  value={sedeForm.estado}
                  onChange={(e) => setSedeForm((f) => ({ ...f, estado: e.target.value }))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                >
                  <option value="ACTIVA">ACTIVA</option>
                  <option value="INACTIVA">INACTIVA</option>
                  <option value="ACTIVO">ACTIVO</option>
                  <option value="INACTIVO">INACTIVO</option>
                </select>
              </div>
            )}
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setSedeModal(false)}
              className="rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-medium text-white"
            >
              Guardar
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={almacenModal}
        title={editingAlmacenId !== null ? `Editar Almacén #${editingAlmacenId}` : "Nuevo Almacén"}
        subtitle="Administra una bodega o almacén vinculado a una sede existente."
        onClose={() => setAlmacenModal(false)}
      >
        <form onSubmit={handleSaveAlmacen} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Sede asociada
            </label>
            <select
              value={almacenForm.id_sede}
              onChange={(e) => setAlmacenForm((f) => ({ ...f, id_sede: e.target.value }))}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
            >
              {sedes.map((s) => (
                <option key={s.id_sede} value={s.id_sede}>
                  {s.nombre} (#{s.id_sede})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Nombre del almacén
            </label>
            <input
              type="text"
              placeholder="Ej. Bodega Central Piso 1"
              value={almacenForm.nombre}
              onChange={(e) => setAlmacenForm((f) => ({ ...f, nombre: e.target.value }))}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
              required
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Tipo de almacén
              </label>
              <select
                value={almacenForm.tipo_almacen}
                onChange={(e) => setAlmacenForm((f) => ({ ...f, tipo_almacen: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="PRINCIPAL">Principal</option>
                <option value="DESPACHO">Despacho</option>
                <option value="CUARENTENA">Cuarentena</option>
                <option value="TRANSITO">Tránsito</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Área total (m²)
              </label>
              <input
                type="number"
                step="0.01"
                min={1}
                placeholder="500"
                value={almacenForm.area_metros_cuadrados}
                onChange={(e) =>
                  setAlmacenForm((f) => ({ ...f, area_metros_cuadrados: e.target.value }))
                }
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
          </div>
          {editingAlmacenId !== null && (
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Estado</label>
              <select
                value={almacenForm.estado}
                onChange={(e) => setAlmacenForm((f) => ({ ...f, estado: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="ACTIVO">ACTIVO</option>
                <option value="INACTIVO">INACTIVO</option>
              </select>
            </div>
          )}
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setAlmacenModal(false)}
              className="rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-medium text-white"
            >
              Guardar
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDeleteModal
        open={deleteTarget !== null}
        title={deleteTarget?.kind === "sede" ? "Eliminar Sede" : "Eliminar Almacén"}
        description={`¿Confirmas eliminar "${deleteTarget?.label ?? ""}"? Esta acción no se puede deshacer.`}
        deleting={saving}
        onConfirm={handleConfirmDelete}
        onClose={() => setDeleteTarget(null)}
      />
    </div>
  );
}
