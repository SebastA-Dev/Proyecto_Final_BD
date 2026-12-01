import React, { useCallback, useEffect, useState } from "react";
import { Building, Loader2, Plus, Users } from "lucide-react";
import { Modal } from "../../../components/Modal";
import { Pagination } from "../../../components/Pagination";
import { PermissionGate } from "../../../components/PermissionGate";
import { useToast } from "../../../components/ToastProvider";
import { usePagination } from "../../../hooks/usePagination";
import { apiRequest, HttpError } from "../../../lib/apiClient";
import type { ClienteRecord, ProveedorRecord, SegmentoRecord } from "../../../types/operations";

type TercerosTab = "clientes" | "proveedores";

export function TercerosPage() {
  const { notify } = useToast();
  const [tab, setTab] = useState<TercerosTab>("clientes");
  const [clientes, setClientes] = useState<ClienteRecord[]>([]);
  const [proveedores, setProveedores] = useState<ProveedorRecord[]>([]);
  const [segmentos, setSegmentos] = useState<SegmentoRecord[]>([]);
  const [loading, setLoading] = useState(true);

  const clientesPager = usePagination(clientes, 15);
  const provPager = usePagination(proveedores, 15);

  const [clienteModal, setClienteModal] = useState(false);
  const [saving, setSaving] = useState(false);
  const [clienteForm, setClienteForm] = useState({
    id_segmento: "1",
    tipo_documento: "NIT",
    num_documento: "",
    nombre_completo: "",
    correo: "",
    telefono: "",
    ambito_cliente: "NACIONAL",
    cupo_credito: "0",
  });

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [c, p, s] = await Promise.all([
        apiRequest<ClienteRecord[]>("/terceros/api/v1/clientes/"),
        apiRequest<ProveedorRecord[]>("/terceros/api/v1/proveedores/"),
        apiRequest<SegmentoRecord[]>("/terceros/api/v1/segmentos/"),
      ]);
      setClientes(Array.isArray(c) ? c : []);
      setProveedores(Array.isArray(p) ? p : []);
      setSegmentos(Array.isArray(s) ? s : []);
      if (Array.isArray(s) && s.length > 0) {
        setClienteForm((f) => ({ ...f, id_segmento: String(s[0].id_segmento) }));
      }
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error cargando terceros.", "error");
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleCreateCliente = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await apiRequest("/terceros/api/v1/clientes/", {
        method: "POST",
        body: {
          ...clienteForm,
          id_segmento: Number(clienteForm.id_segmento),
          cupo_credito: Number(clienteForm.cupo_credito || 0),
        },
      });
      notify("Cliente registrado.", "success");
      setClienteModal(false);
      setClienteForm((f) => ({
        ...f,
        num_documento: "",
        nombre_completo: "",
        correo: "",
        telefono: "",
      }));
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "No se pudo crear el cliente.", "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white tracking-tight">
            Clientes y Terceros
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Directorio de clientes, segmentos comerciales y proveedores autorizados.
          </p>
        </div>

        {tab === "clientes" && (
          <PermissionGate access={{ esquema: "terceros", tabla: "clientes", accion: "INSERT" }}>
            <button
              type="button"
              onClick={() => setClienteModal(true)}
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 px-3.5 py-2 text-xs font-medium text-white"
            >
              <Plus className="h-4 w-4" />
              Nuevo Cliente
            </button>
          </PermissionGate>
        )}
      </div>

      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        <button
          type="button"
          onClick={() => setTab("clientes")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
            tab === "clientes"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <Users className="h-4 w-4" />
          Clientes ({clientes.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("proveedores")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
            tab === "proveedores"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <Building className="h-4 w-4" />
          Proveedores ({proveedores.length})
        </button>
      </div>

      {loading ? (
        <div className="py-12 text-center text-slate-400">
          <Loader2 className="h-6 w-6 animate-spin mx-auto mb-2 text-blue-400" />
          Cargando terceros...
        </div>
      ) : tab === "clientes" ? (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Documento</th>
                <th className="py-3 px-4">Nombre / Razón Social</th>
                <th className="py-3 px-4">Ámbito</th>
                <th className="py-3 px-4">Correo</th>
                <th className="py-3 px-4 text-right">Cupo Crédito</th>
                <th className="py-3 px-4">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {clientesPager.pageItems.map((c) => (
                <tr key={c.id_cliente} className="hover:bg-slate-800/30">
                  <td className="py-3 px-4 font-mono text-slate-300">
                    {c.tipo_documento} {c.num_documento}
                  </td>
                  <td className="py-3 px-4 font-medium text-white">{c.nombre_completo}</td>
                  <td className="py-3 px-4 text-blue-300">{c.ambito_cliente}</td>
                  <td className="py-3 px-4 text-slate-400">{c.correo}</td>
                  <td className="py-3 px-4 text-right font-mono text-slate-200">
                    ${Number(c.cupo_credito).toLocaleString()}
                  </td>
                  <td className="py-3 px-4 text-emerald-300">{c.estado}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <Pagination
            page={clientesPager.page}
            pageSize={clientesPager.pageSize}
            totalCount={clientesPager.totalCount}
            onPageChange={clientesPager.setPage}
          />
        </div>
      ) : (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Identificación</th>
                <th className="py-3 px-4">Razón Social</th>
                <th className="py-3 px-4">Ciudad</th>
                <th className="py-3 px-4">Correo</th>
                <th className="py-3 px-4">Teléfono</th>
                <th className="py-3 px-4">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {provPager.pageItems.map((p) => (
                <tr key={p.id_proveedor} className="hover:bg-slate-800/30">
                  <td className="py-3 px-4 font-mono text-slate-300">{p.identificacion}</td>
                  <td className="py-3 px-4 font-medium text-white">{p.razon_social}</td>
                  <td className="py-3 px-4 text-slate-300">{p.ciudad}</td>
                  <td className="py-3 px-4 text-slate-400">{p.correo}</td>
                  <td className="py-3 px-4 text-slate-300">{p.telefono}</td>
                  <td className="py-3 px-4 text-emerald-300">{p.estado}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <Pagination
            page={provPager.page}
            pageSize={provPager.pageSize}
            totalCount={provPager.totalCount}
            onPageChange={provPager.setPage}
          />
        </div>
      )}

      <Modal
        open={clienteModal}
        title="Nuevo Cliente"
        subtitle="Registra la ficha comercial y el segmento de descuento del cliente."
        onClose={() => setClienteModal(false)}
      >
        <form onSubmit={handleCreateCliente} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Tipo de documento
              </label>
              <select
                value={clienteForm.tipo_documento}
                onChange={(e) => setClienteForm((f) => ({ ...f, tipo_documento: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="NIT">NIT</option>
                <option value="CC">Cédula (CC)</option>
                <option value="CE">Cédula Extranjería (CE)</option>
                <option value="PASAPORTE">Pasaporte</option>
                <option value="TAX_ID">Tax ID Internacional</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Número de documento
              </label>
              <input
                type="text"
                placeholder="Ej. 900123456-1"
                value={clienteForm.num_documento}
                onChange={(e) => setClienteForm((f) => ({ ...f, num_documento: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Nombre completo o razón social
            </label>
            <input
              type="text"
              placeholder="Ej. Distribuidora Andina S.A.S."
              value={clienteForm.nombre_completo}
              onChange={(e) => setClienteForm((f) => ({ ...f, nombre_completo: e.target.value }))}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
              required
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Correo electrónico
              </label>
              <input
                type="email"
                placeholder="compras@cliente.com"
                value={clienteForm.correo}
                onChange={(e) => setClienteForm((f) => ({ ...f, correo: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Teléfono</label>
              <input
                type="text"
                placeholder="Ej. 300-555-0199"
                value={clienteForm.telefono}
                onChange={(e) => setClienteForm((f) => ({ ...f, telefono: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Segmento comercial
              </label>
              <select
                value={clienteForm.id_segmento}
                onChange={(e) => setClienteForm((f) => ({ ...f, id_segmento: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                {segmentos.map((s) => (
                  <option key={s.id_segmento} value={s.id_segmento}>
                    {s.nombre_segmento}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Cupo de crédito (COP)
              </label>
              <input
                type="number"
                min={0}
                placeholder="0"
                value={clienteForm.cupo_credito}
                onChange={(e) => setClienteForm((f) => ({ ...f, cupo_credito: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
              />
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setClienteModal(false)}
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
    </div>
  );
}
