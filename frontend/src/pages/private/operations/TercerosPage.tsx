import React, { useCallback, useEffect, useState } from "react";
import { Building, Loader2, Plus, Users } from "lucide-react";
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
  ClienteRecord,
  PaisRecord,
  ProveedorRecord,
  SegmentoRecord,
} from "../../../types/operations";

type TercerosTab = "clientes" | "proveedores";

export function TercerosPage() {
  const { user } = useAuth();
  const { notify } = useToast();
  const [tab, setTab] = useState<TercerosTab>("clientes");
  const [clientes, setClientes] = useState<ClienteRecord[]>([]);
  const [proveedores, setProveedores] = useState<ProveedorRecord[]>([]);
  const [segmentos, setSegmentos] = useState<SegmentoRecord[]>([]);
  const [paises, setPaises] = useState<PaisRecord[]>([]);
  const [loading, setLoading] = useState(true);

  const clientesPager = usePagination(clientes, 15);
  const provPager = usePagination(proveedores, 15);

  const [clienteModal, setClienteModal] = useState(false);
  const [editingClienteId, setEditingClienteId] = useState<number | null>(null);
  const [provModal, setProvModal] = useState(false);
  const [editingProvId, setEditingProvId] = useState<number | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<{
    kind: "cliente" | "proveedor";
    id: number;
    label: string;
  } | null>(null);
  const [saving, setSaving] = useState(false);

  const canReadPaises = canAccess(user, "catalogo", "paises", "SELECT");
  const canActClientes =
    canAccess(user, "terceros", "clientes", "UPDATE") ||
    canAccess(user, "terceros", "clientes", "DELETE");
  const canActProveedores =
    canAccess(user, "terceros", "proveedores", "UPDATE") ||
    canAccess(user, "terceros", "proveedores", "DELETE");

  const [clienteForm, setClienteForm] = useState({
    id_segmento: "1",
    tipo_documento: "NIT",
    num_documento: "",
    nombre_completo: "",
    correo: "",
    telefono: "",
    ambito_cliente: "NACIONAL",
    cupo_credito: "0",
    estado: "ACTIVO",
  });
  const [provForm, setProvForm] = useState({
    identificacion: "",
    razon_social: "",
    id_pais: "1",
    ciudad: "",
    correo: "",
    telefono: "",
    estado: "ACTIVO",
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
      if (canReadPaises) {
        apiRequest<PaisRecord[]>("/catalogo/api/v1/paises/")
          .then((ps) => {
            if (Array.isArray(ps) && ps.length > 0) {
              setPaises(ps);
              setProvForm((f) => ({ ...f, id_pais: String(ps[0].id_pais) }));
            }
          })
          .catch(() => {});
      }
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error cargando terceros.", "error");
    } finally {
      setLoading(false);
    }
  }, [notify, canReadPaises]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const openCreateCliente = () => {
    setEditingClienteId(null);
    setClienteForm({
      id_segmento: segmentos[0] ? String(segmentos[0].id_segmento) : "1",
      tipo_documento: "NIT",
      num_documento: "",
      nombre_completo: "",
      correo: "",
      telefono: "",
      ambito_cliente: "NACIONAL",
      cupo_credito: "0",
      estado: "ACTIVO",
    });
    setClienteModal(true);
  };

  const openEditCliente = (c: ClienteRecord) => {
    setEditingClienteId(c.id_cliente);
    setClienteForm({
      id_segmento: String(c.id_segmento),
      tipo_documento: c.tipo_documento,
      num_documento: c.num_documento,
      nombre_completo: c.nombre_completo,
      correo: c.correo,
      telefono: c.telefono,
      ambito_cliente: c.ambito_cliente,
      cupo_credito: String(c.cupo_credito),
      estado: c.estado,
    });
    setClienteModal(true);
  };

  const handleSaveCliente = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        ...clienteForm,
        id_segmento: Number(clienteForm.id_segmento),
        cupo_credito: Number(clienteForm.cupo_credito || 0),
      };
      if (editingClienteId !== null) {
        await apiRequest(`/terceros/api/v1/clientes/${editingClienteId}/`, {
          method: "PATCH",
          body: payload,
        });
        notify("Cliente actualizado correctamente.", "success");
      } else {
        await apiRequest("/terceros/api/v1/clientes/", {
          method: "POST",
          body: payload,
        });
        notify("Cliente registrado.", "success");
      }
      setClienteModal(false);
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "No se pudo guardar el cliente.", "error");
    } finally {
      setSaving(false);
    }
  };

  const openCreateProv = () => {
    setEditingProvId(null);
    setProvForm({
      identificacion: "",
      razon_social: "",
      id_pais: paises[0] ? String(paises[0].id_pais) : "1",
      ciudad: "",
      correo: "",
      telefono: "",
      estado: "ACTIVO",
    });
    setProvModal(true);
  };

  const openEditProv = (p: ProveedorRecord) => {
    setEditingProvId(p.id_proveedor);
    setProvForm({
      identificacion: p.identificacion,
      razon_social: p.razon_social,
      id_pais: String(p.id_pais),
      ciudad: p.ciudad,
      correo: p.correo,
      telefono: p.telefono,
      estado: p.estado,
    });
    setProvModal(true);
  };

  const handleSaveProv = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        ...provForm,
        id_pais: Number(provForm.id_pais),
      };
      if (editingProvId !== null) {
        await apiRequest(`/terceros/api/v1/proveedores/${editingProvId}/`, {
          method: "PATCH",
          body: payload,
        });
        notify("Proveedor actualizado correctamente.", "success");
      } else {
        await apiRequest("/terceros/api/v1/proveedores/", {
          method: "POST",
          body: payload,
        });
        notify("Proveedor registrado.", "success");
      }
      setProvModal(false);
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "No se pudo guardar el proveedor.", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setSaving(true);
    try {
      const url =
        deleteTarget.kind === "cliente"
          ? `/terceros/api/v1/clientes/${deleteTarget.id}/`
          : `/terceros/api/v1/proveedores/${deleteTarget.id}/`;
      await apiRequest(url, { method: "DELETE" });
      notify("Registro eliminado correctamente.", "success");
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
            Clientes y Terceros
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Directorio de clientes, segmentos comerciales y proveedores autorizados.
          </p>
        </div>

        {tab === "clientes" ? (
          <PermissionGate access={{ esquema: "terceros", tabla: "clientes", accion: "INSERT" }}>
            <button
              type="button"
              onClick={openCreateCliente}
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 px-3.5 py-2 text-xs font-medium text-white"
            >
              <Plus className="h-4 w-4" />
              Nuevo Cliente
            </button>
          </PermissionGate>
        ) : (
          <PermissionGate access={{ esquema: "terceros", tabla: "proveedores", accion: "INSERT" }}>
            <button
              type="button"
              onClick={openCreateProv}
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 px-3.5 py-2 text-xs font-medium text-white"
            >
              <Plus className="h-4 w-4" />
              Nuevo Proveedor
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
                {canActClientes && <th className="py-3 px-4 text-right">Acciones</th>}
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
                  {canActClientes && (
                    <RowActions
                      esquema="terceros"
                      tabla="clientes"
                      onEdit={() => openEditCliente(c)}
                      onDelete={() =>
                        setDeleteTarget({
                          kind: "cliente",
                          id: c.id_cliente,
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
                {canActProveedores && <th className="py-3 px-4 text-right">Acciones</th>}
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
                  {canActProveedores && (
                    <RowActions
                      esquema="terceros"
                      tabla="proveedores"
                      onEdit={() => openEditProv(p)}
                      onDelete={() =>
                        setDeleteTarget({
                          kind: "proveedor",
                          id: p.id_proveedor,
                          label: p.razon_social,
                        })
                      }
                    />
                  )}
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
        title={editingClienteId !== null ? `Editar Cliente #${editingClienteId}` : "Nuevo Cliente"}
        subtitle="Administra la ficha comercial y el segmento de descuento del cliente."
        onClose={() => setClienteModal(false)}
      >
        <form onSubmit={handleSaveCliente} className="space-y-4">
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
          {editingClienteId !== null && (
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Estado</label>
              <select
                value={clienteForm.estado}
                onChange={(e) => setClienteForm((f) => ({ ...f, estado: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="ACTIVO">ACTIVO</option>
                <option value="INACTIVO">INACTIVO</option>
                <option value="BLOQUEADO">BLOQUEADO</option>
              </select>
            </div>
          )}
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

      <Modal
        open={provModal}
        title={editingProvId !== null ? `Editar Proveedor #${editingProvId}` : "Nuevo Proveedor"}
        subtitle="Administra los datos fiscales y de contacto del proveedor."
        onClose={() => setProvModal(false)}
      >
        <form onSubmit={handleSaveProv} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Identificación / NIT
              </label>
              <input
                type="text"
                value={provForm.identificacion}
                onChange={(e) => setProvForm((f) => ({ ...f, identificacion: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Ciudad</label>
              <input
                type="text"
                value={provForm.ciudad}
                onChange={(e) => setProvForm((f) => ({ ...f, ciudad: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">Razón social</label>
            <input
              type="text"
              value={provForm.razon_social}
              onChange={(e) => setProvForm((f) => ({ ...f, razon_social: e.target.value }))}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
              required
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Correo</label>
              <input
                type="email"
                value={provForm.correo}
                onChange={(e) => setProvForm((f) => ({ ...f, correo: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Teléfono</label>
              <input
                type="text"
                value={provForm.telefono}
                onChange={(e) => setProvForm((f) => ({ ...f, telefono: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">País</label>
              {paises.length > 0 ? (
                <select
                  value={provForm.id_pais}
                  onChange={(e) => setProvForm((f) => ({ ...f, id_pais: e.target.value }))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                >
                  {paises.map((pa) => (
                    <option key={pa.id_pais} value={pa.id_pais}>
                      {pa.nombre} ({pa.codigo_iso})
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="number"
                  min={1}
                  value={provForm.id_pais}
                  onChange={(e) => setProvForm((f) => ({ ...f, id_pais: e.target.value }))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                />
              )}
            </div>
            {editingProvId !== null && (
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Estado</label>
                <select
                  value={provForm.estado}
                  onChange={(e) => setProvForm((f) => ({ ...f, estado: e.target.value }))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                >
                  <option value="ACTIVO">ACTIVO</option>
                  <option value="INACTIVO">INACTIVO</option>
                </select>
              </div>
            )}
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setProvModal(false)}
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
        title="Confirmar Eliminación"
        description={`¿Confirmas eliminar "${deleteTarget?.label ?? ""}"? Esta acción no se puede deshacer.`}
        deleting={saving}
        onConfirm={handleConfirmDelete}
        onClose={() => setDeleteTarget(null)}
      />
    </div>
  );
}
