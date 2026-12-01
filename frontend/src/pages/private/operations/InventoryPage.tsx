import React, { useCallback, useEffect, useMemo, useState } from "react";
import { AlertTriangle, ArrowLeftRight, Boxes, ClipboardCheck, Loader2, Plus } from "lucide-react";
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
  AjusteRecord,
  AlmacenRecord,
  InventarioRecord,
  ProductoRecord,
  SedeRecord,
  TransferenciaRecord,
} from "../../../types/operations";

type InvTab = "stock" | "transferencias" | "ajustes";

export function InventoryPage() {
  const { user } = useAuth();
  const { notify } = useToast();
  const [tab, setTab] = useState<InvTab>("stock");
  const [sedeFilter, setSedeFilter] = useState(String(user?.id_sede ?? 1));
  const [items, setItems] = useState<InventarioRecord[]>([]);
  const [transferencias, setTransferencias] = useState<TransferenciaRecord[]>([]);
  const [ajustes, setAjustes] = useState<AjusteRecord[]>([]);
  const [loading, setLoading] = useState(true);

  const [sedes, setSedes] = useState<SedeRecord[]>([]);
  const [almacenes, setAlmacenes] = useState<AlmacenRecord[]>([]);
  const [productos, setProductos] = useState<ProductoRecord[]>([]);

  const stockPager = usePagination(items, 15);
  const transfPager = usePagination(transferencias, 15);
  const ajustePager = usePagination(ajustes, 15);

  const [ajusteModal, setAjusteModal] = useState(false);
  const [editStock, setEditStock] = useState<InventarioRecord | null>(null);
  const [editTransf, setEditTransf] = useState<TransferenciaRecord | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<{
    url: string;
    label: string;
  } | null>(null);
  const [saving, setSaving] = useState(false);

  const canActStock =
    canAccess(user, "inventarios", "inventarios", "UPDATE") ||
    canAccess(user, "inventarios", "inventarios", "DELETE");
  const canActTransf =
    canAccess(user, "inventarios", "transferencias", "UPDATE") ||
    canAccess(user, "inventarios", "transferencias", "DELETE");
  const [ajusteForm, setAjusteForm] = useState({
    id_sede: String(user?.id_sede ?? 1),
    id_almacen: "1",
    id_producto: "1",
    tipo_ajuste: "SOBRANTE_CONTEO",
    cantidad_ajustada: "1",
    justificacion: "",
  });

  const canReadInfra = canAccess(user, "infraestructura", "sedes", "SELECT");
  const canReadCatalogo = canAccess(user, "catalogo", "productos", "SELECT");

  const loadRefs = useCallback(async () => {
    const reqs: Promise<void>[] = [];
    if (canReadInfra) {
      reqs.push(
        apiRequest<SedeRecord[]>("/infraestructura/api/v1/sedes/")
          .then((res) => {
            if (Array.isArray(res)) setSedes(res);
          })
          .catch(() => {})
      );
      reqs.push(
        apiRequest<AlmacenRecord[]>("/infraestructura/api/v1/almacenes/")
          .then((res) => {
            if (Array.isArray(res) && res.length > 0) {
              setAlmacenes(res);
            }
          })
          .catch(() => {})
      );
    }
    if (canReadCatalogo) {
      reqs.push(
        apiRequest<ProductoRecord[]>("/catalogo/api/v1/productos/")
          .then((res) => {
            if (Array.isArray(res) && res.length > 0) {
              setProductos(res);
              setAjusteForm((f) => ({ ...f, id_producto: String(res[0].id_producto) }));
            }
          })
          .catch(() => {})
      );
    }
    await Promise.all(reqs);
  }, [canReadInfra, canReadCatalogo]);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const qs = `?id_sede=${encodeURIComponent(sedeFilter || "1")}`;
      const [inv, tr, aj] = await Promise.all([
        apiRequest<InventarioRecord[]>(`/inventarios/api/v1/inventarios/${qs}`),
        apiRequest<TransferenciaRecord[]>("/inventarios/api/v1/transferencias/"),
        apiRequest<AjusteRecord[]>(`/inventarios/api/v1/ajustes/${qs}`),
      ]);
      setItems(Array.isArray(inv) ? inv : []);
      setTransferencias(Array.isArray(tr) ? tr : []);
      setAjustes(Array.isArray(aj) ? aj : []);
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error cargando inventarios.", "error");
    } finally {
      setLoading(false);
    }
  }, [sedeFilter, notify]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    loadRefs();
  }, [loadRefs]);

  const sedeMap = useMemo(() => {
    const m = new Map<number, SedeRecord>();
    sedes.forEach((s) => m.set(s.id_sede, s));
    return m;
  }, [sedes]);

  const almMap = useMemo(() => {
    const m = new Map<number, AlmacenRecord>();
    almacenes.forEach((a) => m.set(a.id_almacen, a));
    return m;
  }, [almacenes]);

  const prodMap = useMemo(() => {
    const m = new Map<number, ProductoRecord>();
    productos.forEach((p) => m.set(p.id_producto, p));
    return m;
  }, [productos]);

  const almacenesDeSedeModal = useMemo(() => {
    const sid = Number(ajusteForm.id_sede);
    const list = almacenes.filter((a) => a.id_sede === sid);
    return list.length > 0 ? list : almacenes;
  }, [almacenes, ajusteForm.id_sede]);

  useEffect(() => {
    if (almacenesDeSedeModal.length > 0) {
      const valid = almacenesDeSedeModal.some(
        (a) => String(a.id_almacen) === ajusteForm.id_almacen
      );
      if (!valid) {
        setAjusteForm((f) => ({ ...f, id_almacen: String(almacenesDeSedeModal[0].id_almacen) }));
      }
    }
  }, [almacenesDeSedeModal, ajusteForm.id_almacen]);

  const handleCreateAjuste = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return;
    setSaving(true);
    try {
      await apiRequest("/inventarios/api/v1/ajustes/", {
        method: "POST",
        body: {
          id_sede: Number(ajusteForm.id_sede),
          id_almacen: Number(ajusteForm.id_almacen),
          id_producto: Number(ajusteForm.id_producto),
          id_empleado_autoriza: user.id_empleado,
          tipo_ajuste: ajusteForm.tipo_ajuste,
          cantidad_ajustada: Number(ajusteForm.cantidad_ajustada),
          justificacion: ajusteForm.justificacion.trim(),
        },
      });
      notify("Ajuste de inventario registrado.", "success");
      setAjusteModal(false);
      setAjusteForm((f) => ({ ...f, justificacion: "", cantidad_ajustada: "1" }));
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error registrando ajuste.", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleSaveEditStock = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editStock) return;
    setSaving(true);
    try {
      await apiRequest(
        `/inventarios/api/v1/inventarios/${editStock.id_sede}/${editStock.id_almacen}/${editStock.id_producto}/`,
        {
          method: "PATCH",
          body: {
            existencia_fisica: Number(editStock.existencia_fisica),
            existencia_reservada: Number(editStock.existencia_reservada),
            stock_minimo: Number(editStock.stock_minimo),
          },
        }
      );
      notify("Existencia de inventario actualizada.", "success");
      setEditStock(null);
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error actualizando inventario.", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleSaveEditTransf = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editTransf) return;
    setSaving(true);
    try {
      await apiRequest(`/inventarios/api/v1/transferencias/${editTransf.id_transferencia}/`, {
        method: "PATCH",
        body: { estado: editTransf.estado },
      });
      notify("Transferencia actualizada.", "success");
      setEditTransf(null);
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error actualizando transferencia.", "error");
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
            Inventarios y Stock
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Existencias físicas, reservas activas, transferencias entre almacenes y ajustes.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={sedeFilter}
            onChange={(e) => setSedeFilter(e.target.value)}
            aria-label="Filtrar inventario por sede"
            className="rounded-lg bg-slate-900 border border-slate-800 px-3 py-2 text-xs text-slate-200"
          >
            {sedes.length > 0
              ? sedes.map((s) => (
                  <option key={s.id_sede} value={s.id_sede}>
                    {s.nombre} (#{s.id_sede})
                  </option>
                ))
              : [1, 2, 3, 4, 5].map((id) => (
                  <option key={id} value={id}>
                    Sede #{id}
                  </option>
                ))}
          </select>

          <PermissionGate access={{ esquema: "inventarios", tabla: "ajustes_inventario", accion: "INSERT" }}>
            <button
              type="button"
              onClick={() => setAjusteModal(true)}
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 px-3.5 py-2 text-xs font-medium text-white"
            >
              <Plus className="h-4 w-4" />
              Registrar Ajuste
            </button>
          </PermissionGate>
        </div>
      </div>

      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        <button
          type="button"
          onClick={() => setTab("stock")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
            tab === "stock"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <Boxes className="h-4 w-4" />
          Existencias ({items.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("transferencias")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
            tab === "transferencias"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <ArrowLeftRight className="h-4 w-4" />
          Transferencias ({transferencias.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("ajustes")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
            tab === "ajustes"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <ClipboardCheck className="h-4 w-4" />
          Ajustes ({ajustes.length})
        </button>
      </div>

      {loading ? (
        <div className="py-12 text-center text-slate-400">
          <Loader2 className="h-6 w-6 animate-spin mx-auto mb-2 text-blue-400" />
          Cargando inventarios...
        </div>
      ) : tab === "stock" ? (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Sede</th>
                <th className="py-3 px-4">Almacén</th>
                <th className="py-3 px-4">Producto</th>
                <th className="py-3 px-4">Ubicación</th>
                <th className="py-3 px-4 text-right">Física</th>
                <th className="py-3 px-4 text-right">Reservada</th>
                <th className="py-3 px-4 text-right">Disponible</th>
                <th className="py-3 px-4 text-right">Mínimo</th>
                {canActStock && <th className="py-3 px-4 text-right">Acciones</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {stockPager.pageItems.map((row, idx) => {
                const low = row.existencia_disponible <= row.stock_minimo;
                const prod = prodMap.get(row.id_producto);
                return (
                  <tr key={`${row.id_almacen}-${row.id_producto}-${idx}`} className="hover:bg-slate-800/30">
                    <td className="py-3 px-4 text-slate-300">
                      {sedeMap.get(row.id_sede)?.nombre ?? `Sede #${row.id_sede}`}
                    </td>
                    <td className="py-3 px-4 text-slate-300">
                      {almMap.get(row.id_almacen)?.nombre ?? `Almacén #${row.id_almacen}`}
                    </td>
                    <td className="py-3 px-4 text-white">
                      {prod ? `${prod.sku} — ${prod.nombre}` : `#${row.id_producto}`}
                    </td>
                    <td className="py-3 px-4 font-mono text-slate-400">#{row.id_ubicacion}</td>
                    <td className="py-3 px-4 text-right font-mono text-slate-200">
                      {row.existencia_fisica}
                    </td>
                    <td className="py-3 px-4 text-right font-mono text-amber-300">
                      {row.existencia_reservada}
                    </td>
                    <td className="py-3 px-4 text-right font-mono font-semibold">
                      <span className={low ? "text-red-400 inline-flex items-center gap-1" : "text-emerald-300"}>
                        {low && <AlertTriangle className="h-3.5 w-3.5" />}
                        {row.existencia_disponible}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-right font-mono text-slate-400">
                      {row.stock_minimo}
                    </td>
                    {canActStock && (
                      <RowActions
                        esquema="inventarios"
                        tabla="inventarios"
                        onEdit={() => setEditStock(row)}
                        onDelete={() =>
                          setDeleteTarget({
                            url: `/inventarios/api/v1/inventarios/${row.id_sede}/${row.id_almacen}/${row.id_producto}/`,
                            label: prod ? `${prod.sku} (Alm #${row.id_almacen})` : `Prod #${row.id_producto}`,
                          })
                        }
                      />
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
          <Pagination
            page={stockPager.page}
            pageSize={stockPager.pageSize}
            totalCount={stockPager.totalCount}
            onPageChange={stockPager.setPage}
          />
        </div>
      ) : tab === "transferencias" ? (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">ID Transferencia</th>
                <th className="py-3 px-4">Origen</th>
                <th className="py-3 px-4">Destino</th>
                <th className="py-3 px-4">Fecha</th>
                <th className="py-3 px-4">Estado</th>
                {canActTransf && <th className="py-3 px-4 text-right">Acciones</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {transfPager.pageItems.map((t) => (
                <tr key={t.id_transferencia}>
                  <td className="py-3 px-4 font-mono text-slate-300">{t.id_transferencia}</td>
                  <td className="py-3 px-4 text-slate-300">
                    {almMap.get(t.id_almacen_origen)?.nombre ?? `Almacén #${t.id_almacen_origen}`}
                  </td>
                  <td className="py-3 px-4 text-slate-300">
                    {almMap.get(t.id_almacen_destino)?.nombre ?? `Almacén #${t.id_almacen_destino}`}
                  </td>
                  <td className="py-3 px-4 text-slate-400">{t.fecha_solicitud}</td>
                  <td className="py-3 px-4 text-blue-300">{t.estado}</td>
                  {canActTransf && (
                    <RowActions
                      esquema="inventarios"
                      tabla="transferencias"
                      onEdit={() => setEditTransf(t)}
                      onDelete={() =>
                        setDeleteTarget({
                          url: `/inventarios/api/v1/transferencias/${t.id_transferencia}/`,
                          label: `Transferencia ${t.id_transferencia}`,
                        })
                      }
                    />
                  )}
                </tr>
              ))}
            </tbody>
          </table>
          <Pagination
            page={transfPager.page}
            pageSize={transfPager.pageSize}
            totalCount={transfPager.totalCount}
            onPageChange={transfPager.setPage}
          />
        </div>
      ) : (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Fecha</th>
                <th className="py-3 px-4">Tipo</th>
                <th className="py-3 px-4">Almacén / Producto</th>
                <th className="py-3 px-4 text-right">Cantidad</th>
                <th className="py-3 px-4">Justificación</th>
                <th className="py-3 px-4">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {ajustePager.pageItems.map((a) => (
                <tr key={a.id_ajuste}>
                  <td className="py-3 px-4 text-slate-400">
                    {new Date(a.fecha_ajuste).toLocaleString()}
                  </td>
                  <td className="py-3 px-4 text-amber-300">{a.tipo_ajuste}</td>
                  <td className="py-3 px-4 text-slate-300">
                    {almMap.get(a.id_almacen)?.nombre ?? `Alm #${a.id_almacen}`} /{" "}
                    {prodMap.get(a.id_producto)?.nombre ?? `Prod #${a.id_producto}`}
                  </td>
                  <td className="py-3 px-4 text-right font-mono text-white">
                    {a.cantidad_ajustada}
                  </td>
                  <td className="py-3 px-4 text-slate-300">{a.justificacion}</td>
                  <td className="py-3 px-4 text-emerald-300">{a.estado}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <Pagination
            page={ajustePager.page}
            pageSize={ajustePager.pageSize}
            totalCount={ajustePager.totalCount}
            onPageChange={ajustePager.setPage}
          />
        </div>
      )}

      <Modal
        open={ajusteModal}
        title="Registrar Ajuste de Inventario"
        subtitle="Ajusta manualmente las existencias por conteo físico, merma o avería."
        onClose={() => setAjusteModal(false)}
      >
        <form onSubmit={handleCreateAjuste} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Sede</label>
              {sedes.length > 0 ? (
                <select
                  value={ajusteForm.id_sede}
                  onChange={(e) => setAjusteForm((f) => ({ ...f, id_sede: e.target.value }))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                  required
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
                  value={ajusteForm.id_sede}
                  onChange={(e) => setAjusteForm((f) => ({ ...f, id_sede: e.target.value }))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  required
                />
              )}
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Almacén</label>
              {almacenesDeSedeModal.length > 0 ? (
                <select
                  value={ajusteForm.id_almacen}
                  onChange={(e) => setAjusteForm((f) => ({ ...f, id_almacen: e.target.value }))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                  required
                >
                  {almacenesDeSedeModal.map((a) => (
                    <option key={a.id_almacen} value={a.id_almacen}>
                      {a.nombre} ({a.tipo_almacen})
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="number"
                  min={1}
                  value={ajusteForm.id_almacen}
                  onChange={(e) => setAjusteForm((f) => ({ ...f, id_almacen: e.target.value }))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  required
                />
              )}
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">Producto</label>
            {productos.length > 0 ? (
              <select
                value={ajusteForm.id_producto}
                onChange={(e) => setAjusteForm((f) => ({ ...f, id_producto: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                required
              >
                {productos.map((p) => (
                  <option key={p.id_producto} value={p.id_producto}>
                    {p.sku} — {p.nombre}
                  </option>
                ))}
              </select>
            ) : (
              <input
                type="number"
                min={1}
                value={ajusteForm.id_producto}
                onChange={(e) => setAjusteForm((f) => ({ ...f, id_producto: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Tipo de ajuste
              </label>
              <select
                value={ajusteForm.tipo_ajuste}
                onChange={(e) => setAjusteForm((f) => ({ ...f, tipo_ajuste: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="SOBRANTE_CONTEO">Sobrante por conteo (+)</option>
                <option value="FALTANTE_CONTEO">Faltante por conteo (-)</option>
                <option value="MERMA_AVERIA">Merma o avería (-)</option>
                <option value="BAJA_VENCIMIENTO">Baja por vencimiento (-)</option>
                <option value="PERDIDA_ROBO">Pérdida o robo (-)</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Cantidad a ajustar
              </label>
              <input
                type="number"
                min={1}
                value={ajusteForm.cantidad_ajustada}
                onChange={(e) =>
                  setAjusteForm((f) => ({ ...f, cantidad_ajustada: e.target.value }))
                }
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Justificación operativa
            </label>
            <textarea
              rows={2}
              placeholder="Ej. Conteo cíclico mensual de estantería A-12"
              value={ajusteForm.justificacion}
              onChange={(e) => setAjusteForm((f) => ({ ...f, justificacion: e.target.value }))}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
              required
            />
          </div>

          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setAjusteModal(false)}
              className="rounded-lg border border-slate-700 px-3.5 py-2 text-xs text-slate-300 hover:bg-slate-800"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-blue-600 hover:bg-blue-500 px-4 py-2 text-xs font-medium text-white"
            >
              Registrar
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={editStock !== null}
        title="Editar Existencias de Inventario"
        subtitle={
          editStock
            ? `${prodMap.get(editStock.id_producto)?.nombre ?? `Producto #${editStock.id_producto}`} — Almacén #${editStock.id_almacen}`
            : undefined
        }
        onClose={() => setEditStock(null)}
      >
        {editStock && (
          <form onSubmit={handleSaveEditStock} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Existencia física</label>
                <input
                  type="number"
                  min={0}
                  value={editStock.existencia_fisica}
                  onChange={(e) =>
                    setEditStock({ ...editStock, existencia_fisica: Number(e.target.value) })
                  }
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Reservada</label>
                <input
                  type="number"
                  min={0}
                  value={editStock.existencia_reservada}
                  onChange={(e) =>
                    setEditStock({ ...editStock, existencia_reservada: Number(e.target.value) })
                  }
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  required
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Stock mínimo</label>
                <input
                  type="number"
                  min={0}
                  value={editStock.stock_minimo}
                  onChange={(e) =>
                    setEditStock({ ...editStock, stock_minimo: Number(e.target.value) })
                  }
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  required
                />
              </div>
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setEditStock(null)} className="rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300">Cancelar</button>
              <button type="submit" disabled={saving} className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-medium text-white">Guardar</button>
            </div>
          </form>
        )}
      </Modal>

      <Modal
        open={editTransf !== null}
        title="Editar Transferencia"
        subtitle={editTransf?.id_transferencia}
        onClose={() => setEditTransf(null)}
      >
        {editTransf && (
          <form onSubmit={handleSaveEditTransf} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Estado</label>
              <select
                value={editTransf.estado}
                onChange={(e) => setEditTransf({ ...editTransf, estado: e.target.value })}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="SOLICITADA">SOLICITADA</option>
                <option value="EN_TRANSITO">EN_TRANSITO</option>
                <option value="RECIBIDA">RECIBIDA</option>
                <option value="RECIBIDA_CON_DIFERENCIA">RECIBIDA_CON_DIFERENCIA</option>
                <option value="CANCELADA">CANCELADA</option>
              </select>
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setEditTransf(null)} className="rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300">Cancelar</button>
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
