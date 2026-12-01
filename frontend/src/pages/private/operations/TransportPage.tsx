import React, { useCallback, useEffect, useState } from "react";
import { Building, Car, Loader2, Plus, Truck, UserCheck } from "lucide-react";
import { Modal } from "../../../components/Modal";
import { Pagination } from "../../../components/Pagination";
import { PermissionGate } from "../../../components/PermissionGate";
import { useToast } from "../../../components/ToastProvider";
import { usePagination } from "../../../hooks/usePagination";
import { apiRequest, HttpError } from "../../../lib/apiClient";
import type {
  ConductorRecord,
  DespachoRecord,
  EmpresaTransporteRecord,
  VehiculoRecord,
} from "../../../types/operations";

type TransTab = "despachos" | "empresas" | "vehiculos" | "conductores";

export function TransportPage() {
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
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({
    id_vehiculo: "1",
    id_conductor: "1",
    numero_guia: "",
    tipo_operacion: "DESPACHO_VENTA",
    modalidad_envio: "TERRESTRE_URBANO",
    fecha_salida: new Date().toISOString().slice(0, 16),
    costo_flete: "0",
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

  const handleCreateDespacho = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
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
      setModalOpen(false);
      setForm((f) => ({ ...f, numero_guia: "" }));
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error programando despacho.", "error");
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
            onClick={() => setModalOpen(true)}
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
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {vehPager.pageItems.map((v) => (
                <tr key={v.id_vehiculo}>
                  <td className="py-3 px-4 font-mono text-blue-300">{v.placa}</td>
                  <td className="py-3 px-4 text-slate-200">{v.tipo_vehiculo}</td>
                  <td className="py-3 px-4 text-right font-mono text-slate-300">{v.capacidad_kg}</td>
                  <td className="py-3 px-4 text-emerald-300">{v.estado}</td>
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
        title="Programar Despacho"
        subtitle="Asigna vehículo, conductor, modalidad y fecha de salida para el despacho."
        onClose={() => setModalOpen(false)}
      >
        <form onSubmit={handleCreateDespacho} className="space-y-4">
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
              Programar
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
