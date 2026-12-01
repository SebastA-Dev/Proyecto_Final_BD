import React, { useCallback, useEffect, useState } from "react";
import { Building, Car, Loader2, Plus, Truck, UserCheck } from "lucide-react";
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
import type {
  ConductorRecord,
  DespachoRecord,
  EmpresaTransporteRecord,
  VehiculoRecord,
} from "../../../types/operations";

type TransTab = "despachos" | "empresas" | "vehiculos" | "conductores";

export function TransportPage() {
  const { user } = useAuth();
  const { notify } = useToast();
  const [tab, setTab] = useState<TransTab>("despachos");
  const [despachos, setDespachos] = useState<DespachoRecord[]>([]);
  const [empresas, setEmpresas] = useState<EmpresaTransporteRecord[]>([]);
  const [vehiculos, setVehiculos] = useState<VehiculoRecord[]>([]);
  const [conductores, setConductores] = useState<ConductorRecord[]>([]);
  const [loading, setLoading] = useState(true);

  const despPager = usePagination(despachos, 15);
  const empPager = usePagination(empresas, 15);
  const vehPager = usePagination(vehiculos, 15);
  const condPager = usePagination(conductores, 15);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingDespachoId, setEditingDespachoId] = useState<string | null>(null);
  const [editEmp, setEditEmp] = useState<EmpresaTransporteRecord | null>(null);
  const [editVeh, setEditVeh] = useState<VehiculoRecord | null>(null);
  const [editCond, setEditCond] = useState<ConductorRecord | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<{
    url: string;
    label: string;
  } | null>(null);
  const [saving, setSaving] = useState(false);

  const canActDesp =
    canAccess(user, "transporte", "despachos_transporte", "UPDATE") ||
    canAccess(user, "transporte", "despachos_transporte", "DELETE");
  const canActEmp =
    canAccess(user, "transporte", "empresas_transporte", "UPDATE") ||
    canAccess(user, "transporte", "empresas_transporte", "DELETE");
  const canActVeh =
    canAccess(user, "transporte", "vehiculos", "UPDATE") ||
    canAccess(user, "transporte", "vehiculos", "DELETE");
  const canActCond =
    canAccess(user, "transporte", "conductores", "UPDATE") ||
    canAccess(user, "transporte", "conductores", "DELETE");

  const [form, setForm] = useState({
    id_vehiculo: "1",
    id_conductor: "1",
    numero_guia: "",
    tipo_operacion: "DESPACHO_VENTA",
    modalidad_envio: "TERRESTRE_URBANO",
    fecha_salida: new Date().toISOString().slice(0, 16),
    costo_flete: "0",
    estado_envio: "PROGRAMADO",
  });

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [d, e, v, c] = await Promise.all([
        apiRequest<DespachoRecord[]>("/transporte/api/v1/despachos/"),
        apiRequest<EmpresaTransporteRecord[]>("/transporte/api/v1/empresas/"),
        apiRequest<VehiculoRecord[]>("/transporte/api/v1/vehiculos/"),
        apiRequest<ConductorRecord[]>("/transporte/api/v1/conductores/"),
      ]);
      setDespachos(Array.isArray(d) ? d : []);
      setEmpresas(Array.isArray(e) ? e : []);
      setVehiculos(Array.isArray(v) ? v : []);
      setConductores(Array.isArray(c) ? c : []);
      if (Array.isArray(v) && v.length > 0) {
        setForm((f) => ({ ...f, id_vehiculo: String(v[0].id_vehiculo) }));
      }
      if (Array.isArray(c) && c.length > 0) {
        setForm((f) => ({ ...f, id_conductor: String(c[0].id_conductor) }));
      }
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error cargando transporte.", "error");
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const openCreateDespacho = () => {
    setEditingDespachoId(null);
    setForm({
      id_vehiculo: vehiculos[0] ? String(vehiculos[0].id_vehiculo) : "1",
      id_conductor: conductores[0] ? String(conductores[0].id_conductor) : "1",
      numero_guia: "",
      tipo_operacion: "DESPACHO_VENTA",
      modalidad_envio: "TERRESTRE_URBANO",
      fecha_salida: new Date().toISOString().slice(0, 16),
      costo_flete: "0",
      estado_envio: "PROGRAMADO",
    });
    setModalOpen(true);
  };

  const openEditDespacho = (d: DespachoRecord) => {
    setEditingDespachoId(d.id_despacho);
    setForm({
      id_vehiculo: String(d.id_vehiculo),
      id_conductor: String(d.id_conductor),
      numero_guia: d.numero_guia,
      tipo_operacion: d.tipo_operacion,
      modalidad_envio: d.modalidad_envio,
      fecha_salida: d.fecha_salida ? d.fecha_salida.slice(0, 16) : new Date().toISOString().slice(0, 16),
      costo_flete: String(d.costo_flete),
      estado_envio: d.estado_envio,
    });
    setModalOpen(true);
  };

  const handleSaveDespacho = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      if (editingDespachoId !== null) {
        await apiRequest(`/transporte/api/v1/despachos/${editingDespachoId}/`, {
          method: "PATCH",
          body: {
            id_vehiculo: Number(form.id_vehiculo),
            id_conductor: Number(form.id_conductor),
            numero_guia: form.numero_guia.trim(),
            tipo_operacion: form.tipo_operacion,
            modalidad_envio: form.modalidad_envio,
            costo_flete: Number(form.costo_flete || 0),
            estado_envio: form.estado_envio,
          },
        });
        notify("Despacho actualizado.", "success");
      } else {
        await apiRequest("/transporte/api/v1/despachos/", {
          method: "POST",
          body: {
            id_relacion: crypto.randomUUID(),
            id_vehiculo: Number(form.id_vehiculo),
            id_conductor: Number(form.id_conductor),
            numero_guia: form.numero_guia.trim(),
            tipo_operacion: form.tipo_operacion,
            modalidad_envio: form.modalidad_envio,
            fecha_salida: new Date(form.fecha_salida).toISOString(),
            costo_flete: Number(form.costo_flete || 0),
          },
        });
        notify("Despacho programado.", "success");
      }
      setModalOpen(false);
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error guardando despacho.", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleSaveEmpresa = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editEmp) return;
    setSaving(true);
    try {
      await apiRequest(`/transporte/api/v1/empresas/${editEmp.id_transportadora}/`, {
        method: "PATCH",
        body: {
          razon_social: editEmp.razon_social,
          telefono: editEmp.telefono,
          correo: editEmp.correo,
          es_flota_propia: editEmp.es_flota_propia,
          estado: editEmp.estado,
        },
      });
      notify("Empresa actualizada.", "success");
      setEditEmp(null);
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error actualizando empresa.", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleSaveVehiculo = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editVeh) return;
    setSaving(true);
    try {
      await apiRequest(`/transporte/api/v1/vehiculos/${editVeh.id_vehiculo}/`, {
        method: "PATCH",
        body: {
          placa: editVeh.placa,
          tipo_vehiculo: editVeh.tipo_vehiculo,
          capacidad_kg: Number(editVeh.capacidad_kg),
          estado: editVeh.estado,
        },
      });
      notify("Vehículo actualizado.", "success");
      setEditVeh(null);
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error actualizando vehículo.", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleSaveConductor = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editCond) return;
    setSaving(true);
    try {
      await apiRequest(`/transporte/api/v1/conductores/${editCond.id_conductor}/`, {
        method: "PATCH",
        body: {
          nombre_completo: editCond.nombre_completo,
          categoria_licencia: editCond.categoria_licencia,
          telefono: editCond.telefono,
          estado: editCond.estado,
        },
      });
      notify("Conductor actualizado.", "success");
      setEditCond(null);
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error actualizando conductor.", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setSaving(true);
    try {
      await apiRequest(deleteTarget.url, { method: "DELETE" });
      notify("Registro eliminado.", "success");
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
            Logística y Transporte
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Programación de despachos, transportadoras, flota vehicular y conductores.
          </p>
        </div>

        <PermissionGate
          access={{ esquema: "transporte", tabla: "despachos_transporte", accion: "INSERT" }}
        >
          <button
            type="button"
            onClick={openCreateDespacho}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 px-3.5 py-2 text-xs font-medium text-white"
          >
            <Plus className="h-4 w-4" />
            Programar Despacho
          </button>
        </PermissionGate>
      </div>

      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        <button
          type="button"
          onClick={() => setTab("despachos")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
            tab === "despachos"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <Truck className="h-4 w-4" />
          Despachos ({despachos.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("empresas")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
            tab === "empresas"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <Building className="h-4 w-4" />
          Empresas ({empresas.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("vehiculos")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
            tab === "vehiculos"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <Car className="h-4 w-4" />
          Vehículos ({vehiculos.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("conductores")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
            tab === "conductores"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <UserCheck className="h-4 w-4" />
          Conductores ({conductores.length})
        </button>
      </div>

      {loading ? (
        <div className="py-12 text-center text-slate-400">
          <Loader2 className="h-6 w-6 animate-spin mx-auto mb-2 text-blue-400" />
          Cargando transporte...
        </div>
      ) : tab === "despachos" ? (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Guía</th>
                <th className="py-3 px-4">Operación</th>
                <th className="py-3 px-4">Modalidad</th>
                <th className="py-3 px-4">Vehículo / Conductor</th>
                <th className="py-3 px-4 text-right">Flete</th>
                <th className="py-3 px-4">Estado</th>
                {canActDesp && <th className="py-3 px-4 text-right">Acciones</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {despPager.pageItems.map((d) => (
                <tr key={d.id_despacho} className="hover:bg-slate-800/30">
                  <td className="py-3 px-4 font-mono text-blue-300">{d.numero_guia}</td>
                  <td className="py-3 px-4 text-slate-200">{d.tipo_operacion}</td>
                  <td className="py-3 px-4 text-slate-300">{d.modalidad_envio}</td>
                  <td className="py-3 px-4 font-mono text-slate-400">
                    Veh #{d.id_vehiculo} / Cond #{d.id_conductor}
                  </td>
                  <td className="py-3 px-4 text-right font-mono text-white">
                    ${Number(d.costo_flete).toLocaleString()}
                  </td>
                  <td className="py-3 px-4 text-emerald-300">{d.estado_envio}</td>
                  {canActDesp && (
                    <RowActions
                      esquema="transporte"
                      tabla="despachos_transporte"
                      onEdit={() => openEditDespacho(d)}
                      onDelete={() =>
                        setDeleteTarget({
                          url: `/transporte/api/v1/despachos/${d.id_despacho}/`,
                          label: `Despacho ${d.numero_guia}`,
                        })
                      }
                    />
                  )}
                </tr>
              ))}
            </tbody>
          </table>
          <Pagination
            page={despPager.page}
            pageSize={despPager.pageSize}
            totalCount={despPager.totalCount}
            onPageChange={despPager.setPage}
          />
        </div>
      ) : tab === "empresas" ? (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Identificación</th>
                <th className="py-3 px-4">Razón Social</th>
                <th className="py-3 px-4">Flota Propia</th>
                <th className="py-3 px-4">Correo</th>
                <th className="py-3 px-4">Estado</th>
                {canActEmp && <th className="py-3 px-4 text-right">Acciones</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {empPager.pageItems.map((e) => (
                <tr key={e.id_transportadora}>
                  <td className="py-3 px-4 font-mono text-slate-300">{e.identificacion}</td>
                  <td className="py-3 px-4 font-medium text-white">{e.razon_social}</td>
                  <td className="py-3 px-4 text-slate-300">{e.es_flota_propia ? "Sí" : "No"}</td>
                  <td className="py-3 px-4 text-slate-400">{e.correo}</td>
                  <td className="py-3 px-4 text-emerald-300">{e.estado}</td>
                  {canActEmp && (
                    <RowActions
                      esquema="transporte"
                      tabla="empresas_transporte"
                      onEdit={() => setEditEmp(e)}
                      onDelete={() =>
                        setDeleteTarget({
                          url: `/transporte/api/v1/empresas/${e.id_transportadora}/`,
                          label: e.razon_social,
                        })
                      }
                    />
                  )}
                </tr>
              ))}
            </tbody>
          </table>
          <Pagination
            page={empPager.page}
            pageSize={empPager.pageSize}
            totalCount={empPager.totalCount}
            onPageChange={empPager.setPage}
          />
        </div>
      ) : tab === "vehiculos" ? (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Placa</th>
                <th className="py-3 px-4">Tipo</th>
                <th className="py-3 px-4 text-right">Capacidad (kg)</th>
                <th className="py-3 px-4">Estado</th>
                {canActVeh && <th className="py-3 px-4 text-right">Acciones</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {vehPager.pageItems.map((v) => (
                <tr key={v.id_vehiculo}>
                  <td className="py-3 px-4 font-mono text-blue-300">{v.placa}</td>
                  <td className="py-3 px-4 text-slate-200">{v.tipo_vehiculo}</td>
                  <td className="py-3 px-4 text-right font-mono text-slate-300">{v.capacidad_kg}</td>
                  <td className="py-3 px-4 text-emerald-300">{v.estado}</td>
                  {canActVeh && (
                    <RowActions
                      esquema="transporte"
                      tabla="vehiculos"
                      onEdit={() => setEditVeh(v)}
                      onDelete={() =>
                        setDeleteTarget({
                          url: `/transporte/api/v1/vehiculos/${v.id_vehiculo}/`,
                          label: `Vehículo ${v.placa}`,
                        })
                      }
                    />
                  )}
                </tr>
              ))}
            </tbody>
          </table>
          <Pagination
            page={vehPager.page}
            pageSize={vehPager.pageSize}
            totalCount={vehPager.totalCount}
            onPageChange={vehPager.setPage}
          />
        </div>
      ) : (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Documento</th>
                <th className="py-3 px-4">Nombre</th>
                <th className="py-3 px-4">Licencia</th>
                <th className="py-3 px-4">Teléfono</th>
                <th className="py-3 px-4">Estado</th>
                {canActCond && <th className="py-3 px-4 text-right">Acciones</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {condPager.pageItems.map((c) => (
                <tr key={c.id_conductor}>
                  <td className="py-3 px-4 font-mono text-slate-300">{c.num_documento}</td>
                  <td className="py-3 px-4 font-medium text-white">{c.nombre_completo}</td>
                  <td className="py-3 px-4 text-blue-300">{c.categoria_licencia}</td>
                  <td className="py-3 px-4 text-slate-300">{c.telefono}</td>
                  <td className="py-3 px-4 text-emerald-300">{c.estado}</td>
                  {canActCond && (
                    <RowActions
                      esquema="transporte"
                      tabla="conductores"
                      onEdit={() => setEditCond(c)}
                      onDelete={() =>
                        setDeleteTarget({
                          url: `/transporte/api/v1/conductores/${c.id_conductor}/`,
                          label: c.nombre_completo,
                        })
                      }
                    />
                  )}
                </tr>
              ))}
            </tbody>
          </table>
          <Pagination
            page={condPager.page}
            pageSize={condPager.pageSize}
            totalCount={condPager.totalCount}
            onPageChange={condPager.setPage}
          />
        </div>
      )}

      <Modal
        open={modalOpen}
        title={editingDespachoId ? `Editar Despacho ${form.numero_guia}` : "Programar Despacho"}
        subtitle="Asigna vehículo, conductor, modalidad y estado del despacho."
        onClose={() => setModalOpen(false)}
      >
        <form onSubmit={handleSaveDespacho} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Número de guía de transporte
            </label>
            <input
              type="text"
              placeholder="Ej. GUIA-2026-0001"
              value={form.numero_guia}
              onChange={(e) => setForm((f) => ({ ...f, numero_guia: e.target.value }))}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white font-mono"
              required
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Vehículo</label>
              <select
                value={form.id_vehiculo}
                onChange={(e) => setForm((f) => ({ ...f, id_vehiculo: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                {vehiculos.map((v) => (
                  <option key={v.id_vehiculo} value={v.id_vehiculo}>
                    {v.placa} ({v.tipo_vehiculo})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Conductor</label>
              <select
                value={form.id_conductor}
                onChange={(e) => setForm((f) => ({ ...f, id_conductor: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                {conductores.map((c) => (
                  <option key={c.id_conductor} value={c.id_conductor}>
                    {c.nombre_completo} ({c.categoria_licencia})
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Tipo de operación
              </label>
              <select
                value={form.tipo_operacion}
                onChange={(e) => setForm((f) => ({ ...f, tipo_operacion: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="DESPACHO_VENTA">Despacho de venta a cliente</option>
                <option value="RECEPCION_COMPRA">Recepción de orden de compra</option>
                <option value="TRANSFERENCIA_SEDE">Transferencia entre sedes</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Modalidad de envío
              </label>
              <select
                value={form.modalidad_envio}
                onChange={(e) => setForm((f) => ({ ...f, modalidad_envio: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="TERRESTRE_URBANO">Terrestre urbano</option>
                <option value="TERRESTRE_NACIONAL">Terrestre nacional</option>
                <option value="AEREO">Aéreo</option>
                <option value="MARITIMO">Marítimo</option>
              </select>
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Fecha y hora de salida
              </label>
              <input
                type="datetime-local"
                value={form.fecha_salida}
                onChange={(e) => setForm((f) => ({ ...f, fecha_salida: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Costo de flete (COP)
              </label>
              <input
                type="number"
                step="0.01"
                min={0}
                placeholder="0.00"
                value={form.costo_flete}
                onChange={(e) => setForm((f) => ({ ...f, costo_flete: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
              />
            </div>
          </div>
          {editingDespachoId && (
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Estado envío</label>
              <select
                value={form.estado_envio}
                onChange={(e) => setForm((f) => ({ ...f, estado_envio: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="PROGRAMADO">PROGRAMADO</option>
                <option value="EN_TRANSITO">EN_TRANSITO</option>
                <option value="ENTREGADO">ENTREGADO</option>
                <option value="INCIDENCIA">INCIDENCIA</option>
                <option value="CANCELADO">CANCELADO</option>
              </select>
            </div>
          )}
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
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
        open={editEmp !== null}
        title={`Editar Transportadora #${editEmp?.id_transportadora ?? ""}`}
        onClose={() => setEditEmp(null)}
      >
        {editEmp && (
          <form onSubmit={handleSaveEmpresa} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Razón social</label>
              <input
                type="text"
                value={editEmp.razon_social}
                onChange={(e) => setEditEmp({ ...editEmp, razon_social: e.target.value })}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Correo</label>
                <input
                  type="email"
                  value={editEmp.correo}
                  onChange={(e) => setEditEmp({ ...editEmp, correo: e.target.value })}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Teléfono</label>
                <input
                  type="text"
                  value={editEmp.telefono}
                  onChange={(e) => setEditEmp({ ...editEmp, telefono: e.target.value })}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  required
                />
              </div>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Estado</label>
              <select
                value={editEmp.estado}
                onChange={(e) => setEditEmp({ ...editEmp, estado: e.target.value })}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="ACTIVO">ACTIVO</option>
                <option value="INACTIVO">INACTIVO</option>
              </select>
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setEditEmp(null)} className="rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300">Cancelar</button>
              <button type="submit" disabled={saving} className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-medium text-white">Guardar</button>
            </div>
          </form>
        )}
      </Modal>

      <Modal
        open={editVeh !== null}
        title={`Editar Vehículo #${editVeh?.id_vehiculo ?? ""}`}
        onClose={() => setEditVeh(null)}
      >
        {editVeh && (
          <form onSubmit={handleSaveVehiculo} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Placa</label>
                <input
                  type="text"
                  value={editVeh.placa}
                  onChange={(e) => setEditVeh({ ...editVeh, placa: e.target.value })}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white font-mono"
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Capacidad (kg)</label>
                <input
                  type="number"
                  step="0.01"
                  min={1}
                  value={editVeh.capacidad_kg}
                  onChange={(e) => setEditVeh({ ...editVeh, capacidad_kg: e.target.value })}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  required
                />
              </div>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Estado</label>
              <select
                value={editVeh.estado}
                onChange={(e) => setEditVeh({ ...editVeh, estado: e.target.value })}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="DISPONIBLE">DISPONIBLE</option>
                <option value="EN_RUTA">EN_RUTA</option>
                <option value="MANTENIMIENTO">MANTENIMIENTO</option>
                <option value="INACTIVO">INACTIVO</option>
              </select>
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setEditVeh(null)} className="rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300">Cancelar</button>
              <button type="submit" disabled={saving} className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-medium text-white">Guardar</button>
            </div>
          </form>
        )}
      </Modal>

      <Modal
        open={editCond !== null}
        title={`Editar Conductor #${editCond?.id_conductor ?? ""}`}
        onClose={() => setEditCond(null)}
      >
        {editCond && (
          <form onSubmit={handleSaveConductor} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Nombre completo</label>
              <input
                type="text"
                value={editCond.nombre_completo}
                onChange={(e) => setEditCond({ ...editCond, nombre_completo: e.target.value })}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Teléfono</label>
                <input
                  type="text"
                  value={editCond.telefono}
                  onChange={(e) => setEditCond({ ...editCond, telefono: e.target.value })}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Estado</label>
                <select
                  value={editCond.estado}
                  onChange={(e) => setEditCond({ ...editCond, estado: e.target.value })}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                >
                  <option value="ACTIVO">ACTIVO</option>
                  <option value="INACTIVO">INACTIVO</option>
                </select>
              </div>
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setEditCond(null)} className="rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300">Cancelar</button>
              <button type="submit" disabled={saving} className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-medium text-white">Guardar</button>
            </div>
          </form>
        )}
      </Modal>

      <ConfirmDeleteModal
        open={deleteTarget !== null}
        title="Confirmar Eliminación"
        description={`¿Confirmas eliminar "${deleteTarget?.label ?? ""}"? Esta acción no se puede deshacer.`}
        deleting={saving}
        onConfirm={handleConfirmDelete}
        onClose={() => setDeleteTarget(null)}
      />
    </div>
  );
}
