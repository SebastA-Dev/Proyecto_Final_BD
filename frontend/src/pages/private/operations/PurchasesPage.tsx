import React, { useCallback, useEffect, useMemo, useState } from "react";
import { Loader2, Plus, Trash2 } from "lucide-react";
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
  AlmacenRecord,
  OrdenCompraRecord,
  ProductoRecord,
  ProveedorRecord,
} from "../../../types/operations";

interface OrdenLineItem {
  id_producto: string;
  cantidad_solicitada: number;
  costo_unitario: number;
}

export function PurchasesPage() {
  const { user } = useAuth();
  const { notify } = useToast();
  const [ordenes, setOrdenes] = useState<OrdenCompraRecord[]>([]);
  const [proveedores, setProveedores] = useState<ProveedorRecord[]>([]);
  const [almacenes, setAlmacenes] = useState<AlmacenRecord[]>([]);
  const [productos, setProductos] = useState<ProductoRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const ordenesPager = usePagination(ordenes, 15);

  const [modalOpen, setModalOpen] = useState(false);
  const [editOrden, setEditOrden] = useState<OrdenCompraRecord | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<OrdenCompraRecord | null>(null);
  const [saving, setSaving] = useState(false);

  const canActOrden =
    canAccess(user, "compras", "ordenes_compra", "UPDATE") ||
    canAccess(user, "compras", "ordenes_compra", "DELETE");
  const [header, setHeader] = useState({
    id_proveedor: "1",
    id_almacen_destino: "1",
    fecha_estimada: new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 10),
  });
  const [items, setItems] = useState<OrdenLineItem[]>([
    { id_producto: "1", cantidad_solicitada: 10, costo_unitario: 100 },
  ]);

  const canReadTerceros = canAccess(user, "terceros", "proveedores", "SELECT");
  const canReadInfra = canAccess(user, "infraestructura", "almacenes", "SELECT");
  const canReadCatalogo = canAccess(user, "catalogo", "productos", "SELECT");

  const loadRefs = useCallback(async () => {
    const reqs: Promise<void>[] = [];
    if (canReadTerceros) {
      reqs.push(
        apiRequest<ProveedorRecord[]>("/terceros/api/v1/proveedores/")
          .then((res) => {
            if (Array.isArray(res) && res.length > 0) {
              setProveedores(res);
              setHeader((h) => ({ ...h, id_proveedor: String(res[0].id_proveedor) }));
            }
          })
          .catch(() => {})
      );
    }
    if (canReadInfra) {
      reqs.push(
        apiRequest<AlmacenRecord[]>("/infraestructura/api/v1/almacenes/")
          .then((res) => {
            if (Array.isArray(res) && res.length > 0) {
              setAlmacenes(res);
              setHeader((h) => ({ ...h, id_almacen_destino: String(res[0].id_almacen) }));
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
              setItems([
                {
                  id_producto: String(res[0].id_producto),
                  cantidad_solicitada: 10,
                  costo_unitario: Number(res[0].precio_lista),
                },
              ]);
            }
          })
          .catch(() => {})
      );
    }
    await Promise.all(reqs);
  }, [canReadTerceros, canReadInfra, canReadCatalogo]);

  const loadOrdenes = useCallback(async () => {
    setLoading(true);
    try {
      const data = await apiRequest<OrdenCompraRecord[]>("/compras/api/v1/ordenes/");
      setOrdenes(Array.isArray(data) ? data : []);
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error cargando órdenes de compra.", "error");
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    loadOrdenes();
    loadRefs();
  }, [loadOrdenes, loadRefs]);

  const provMap = useMemo(() => {
    const m = new Map<number, ProveedorRecord>();
    proveedores.forEach((p) => m.set(p.id_proveedor, p));
    return m;
  }, [proveedores]);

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

  const totalOrden = useMemo(
    () =>
      items.reduce(
        (acc, it) => acc + (Number(it.cantidad_solicitada) || 0) * (Number(it.costo_unitario) || 0),
        0
      ),
    [items]
  );

  const handleProductSelect = (idx: number, prodId: string) => {
    const prod = prodMap.get(Number(prodId));
    setItems((prev) =>
      prev.map((ln, i) =>
        i === idx
          ? {
              ...ln,
              id_producto: prodId,
              costo_unitario: prod ? Number(prod.precio_lista) : ln.costo_unitario,
            }
          : ln
      )
    );
  };

  const addLine = () => {
    const first = productos[0];
    setItems((prev) => [
      ...prev,
      {
        id_producto: first ? String(first.id_producto) : "1",
        cantidad_solicitada: 10,
        costo_unitario: first ? Number(first.precio_lista) : 100,
      },
    ]);
  };

  const removeLine = (idx: number) => {
    setItems((prev) => (prev.length > 1 ? prev.filter((_, i) => i !== idx) : prev));
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return;
    setSaving(true);
    try {
      await apiRequest("/compras/api/v1/ordenes/", {
        method: "POST",
        body: {
          id_relacion: crypto.randomUUID(),
          id_proveedor: Number(header.id_proveedor),
          id_almacen_destino: Number(header.id_almacen_destino),
          id_empleado: user.id_empleado,
          fecha_estimada: header.fecha_estimada,
          items: items.map((it) => ({
            id_producto: Number(it.id_producto),
            cantidad_solicitada: Number(it.cantidad_solicitada),
            costo_unitario: Number(it.costo_unitario),
          })),
        },
      });
      notify("Orden de compra emitida.", "success");
      setModalOpen(false);
      loadOrdenes();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error emitiendo orden de compra.", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleSaveEditOrden = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editOrden) return;
    setSaving(true);
    try {
      await apiRequest(`/compras/api/v1/ordenes/${editOrden.id_orden_compra}/`, {
        method: "PATCH",
        body: {
          estado: editOrden.estado,
          fecha_estimada: editOrden.fecha_estimada,
          id_almacen_destino: Number(editOrden.id_almacen_destino),
        },
      });
      notify("Orden de compra actualizada.", "success");
      setEditOrden(null);
      loadOrdenes();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error actualizando orden.", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteOrden = async () => {
    if (!deleteTarget) return;
    setSaving(true);
    try {
      await apiRequest(`/compras/api/v1/ordenes/${deleteTarget.id_orden_compra}/`, {
        method: "DELETE",
      });
      notify("Orden de compra eliminada.", "success");
      setDeleteTarget(null);
      loadOrdenes();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "No se pudo eliminar la orden.", "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white tracking-tight">
            Compras y Abastecimiento
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Órdenes de compra a proveedores y seguimiento de recepciones en almacén.
          </p>
        </div>

        <PermissionGate access={{ esquema: "compras", tabla: "ordenes_compra", accion: "INSERT" }}>
          <button
            type="button"
            onClick={() => setModalOpen(true)}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 px-3.5 py-2 text-xs font-medium text-white"
          >
            <Plus className="h-4 w-4" />
            Nueva Orden de Compra
          </button>
        </PermissionGate>
      </div>

      {loading ? (
        <div className="py-12 text-center text-slate-400">
          <Loader2 className="h-6 w-6 animate-spin mx-auto mb-2 text-blue-400" />
          Cargando órdenes de compra...
        </div>
      ) : (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">Orden</th>
                <th className="py-3 px-4">Proveedor</th>
                <th className="py-3 px-4">Almacén Destino</th>
                <th className="py-3 px-4">Fecha Orden</th>
                <th className="py-3 px-4">Entrega Estimada</th>
                <th className="py-3 px-4 text-right">Total</th>
                <th className="py-3 px-4">Estado</th>
                {canActOrden && <th className="py-3 px-4 text-right">Acciones</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {ordenesPager.pageItems.map((o) => (
                <tr key={o.id_orden_compra} className="hover:bg-slate-800/30">
                  <td className="py-3 px-4 font-mono text-slate-300">{o.id_orden_compra}</td>
                  <td className="py-3 px-4 text-slate-200">
                    {provMap.get(o.id_proveedor)?.razon_social ?? `Proveedor #${o.id_proveedor}`}
                  </td>
                  <td className="py-3 px-4 text-slate-300">
                    {almMap.get(o.id_almacen_destino)?.nombre ?? `Almacén #${o.id_almacen_destino}`}
                  </td>
                  <td className="py-3 px-4 text-slate-400">{o.fecha_orden}</td>
                  <td className="py-3 px-4 text-slate-400">{o.fecha_estimada}</td>
                  <td className="py-3 px-4 text-right font-mono text-white">
                    ${Number(o.total_orden).toLocaleString()}
                  </td>
                  <td className="py-3 px-4">
                    <span className="inline-flex rounded-md bg-blue-500/10 border border-blue-500/25 px-2 py-0.5 text-[11px] text-blue-300">
                      {o.estado}
                    </span>
                  </td>
                  {canActOrden && (
                    <RowActions
                      esquema="compras"
                      tabla="ordenes_compra"
                      onEdit={() => setEditOrden(o)}
                      onDelete={() => setDeleteTarget(o)}
                    />
                  )}
                </tr>
              ))}
            </tbody>
          </table>
          <Pagination
            page={ordenesPager.page}
            pageSize={ordenesPager.pageSize}
            totalCount={ordenesPager.totalCount}
            onPageChange={ordenesPager.setPage}
          />
        </div>
      )}

      <Modal
        open={modalOpen}
        title="Emitir Orden de Compra"
        subtitle="Selecciona el proveedor, el almacén receptor y los productos a solicitar."
        maxWidthClass="max-w-2xl"
        onClose={() => setModalOpen(false)}
      >
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Proveedor</label>
              {proveedores.length > 0 ? (
                <select
                  value={header.id_proveedor}
                  onChange={(e) => setHeader((h) => ({ ...h, id_proveedor: e.target.value }))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                  required
                >
                  {proveedores.map((p) => (
                    <option key={p.id_proveedor} value={p.id_proveedor}>
                      {p.razon_social} ({p.ciudad})
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="number"
                  min={1}
                  value={header.id_proveedor}
                  onChange={(e) => setHeader((h) => ({ ...h, id_proveedor: e.target.value }))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  required
                />
              )}
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Almacén destino
              </label>
              {almacenes.length > 0 ? (
                <select
                  value={header.id_almacen_destino}
                  onChange={(e) =>
                    setHeader((h) => ({ ...h, id_almacen_destino: e.target.value }))
                  }
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                  required
                >
                  {almacenes.map((a) => (
                    <option key={a.id_almacen} value={a.id_almacen}>
                      {a.nombre} (Sede #{a.id_sede})
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="number"
                  min={1}
                  value={header.id_almacen_destino}
                  onChange={(e) =>
                    setHeader((h) => ({ ...h, id_almacen_destino: e.target.value }))
                  }
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  required
                />
              )}
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Fecha estimada de entrega en rampa
            </label>
            <input
              type="date"
              value={header.fecha_estimada}
              onChange={(e) => setHeader((h) => ({ ...h, fecha_estimada: e.target.value }))}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
              required
            />
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5 space-y-3">
            <div className="flex items-center justify-between">
              <p className="text-xs font-semibold text-slate-200">Ítems de la orden</p>
              <button
                type="button"
                onClick={addLine}
                className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-900 hover:bg-slate-800 px-2.5 py-1 text-[11px] text-slate-200"
              >
                <Plus className="h-3 w-3" />
                Agregar ítem
              </button>
            </div>

            {items.map((it, idx) => (
              <div
                key={idx}
                className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-end border-b border-slate-800/60 pb-2.5 last:border-b-0 last:pb-0"
              >
                <div className="sm:col-span-6">
                  <label className="block text-[11px] text-slate-400 mb-1">Producto</label>
                  {productos.length > 0 ? (
                    <select
                      value={it.id_producto}
                      onChange={(e) => handleProductSelect(idx, e.target.value)}
                      className="w-full rounded-lg bg-slate-900 border border-slate-800 px-2.5 py-1.5 text-xs text-white"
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
                      value={it.id_producto}
                      onChange={(e) => handleProductSelect(idx, e.target.value)}
                      className="w-full rounded-lg bg-slate-900 border border-slate-800 px-2.5 py-1.5 text-xs text-white"
                      required
                    />
                  )}
                </div>

                <div className="sm:col-span-2">
                  <label className="block text-[11px] text-slate-400 mb-1">Cantidad</label>
                  <input
                    type="number"
                    min={1}
                    value={it.cantidad_solicitada}
                    onChange={(e) =>
                      setItems((prev) =>
                        prev.map((ln, i) =>
                          i === idx ? { ...ln, cantidad_solicitada: Number(e.target.value) } : ln
                        )
                      )
                    }
                    className="w-full rounded-lg bg-slate-900 border border-slate-800 px-2.5 py-1.5 text-xs text-white"
                    required
                  />
                </div>

                <div className="sm:col-span-3">
                  <label className="block text-[11px] text-slate-400 mb-1">Costo unitario</label>
                  <input
                    type="number"
                    step="0.01"
                    min={0.01}
                    value={it.costo_unitario}
                    onChange={(e) =>
                      setItems((prev) =>
                        prev.map((ln, i) =>
                          i === idx ? { ...ln, costo_unitario: Number(e.target.value) } : ln
                        )
                      )
                    }
                    className="w-full rounded-lg bg-slate-900 border border-slate-800 px-2.5 py-1.5 text-xs text-white"
                    required
                  />
                </div>

                <div className="sm:col-span-1 flex justify-end">
                  <button
                    type="button"
                    disabled={items.length <= 1}
                    onClick={() => removeLine(idx)}
                    aria-label="Quitar ítem"
                    className="p-1.5 text-slate-400 hover:text-red-400 disabled:opacity-30"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))}

            <div className="pt-1 flex justify-between items-center text-xs">
              <span className="text-slate-400">
                Comprador: <strong className="text-slate-200">{user?.nombre_completo}</strong>
              </span>
              <span className="font-mono text-sm font-semibold text-emerald-300">
                Total orden: ${totalOrden.toLocaleString()}
              </span>
            </div>
          </div>

          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="rounded-lg border border-slate-700 px-3.5 py-2 text-xs text-slate-300 hover:bg-slate-800"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={saving}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 disabled:opacity-60 px-4 py-2 text-xs font-medium text-white"
            >
              {saving && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
              Emitir Orden
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={editOrden !== null}
        title="Editar Orden de Compra"
        subtitle={editOrden?.id_orden_compra}
        onClose={() => setEditOrden(null)}
      >
        {editOrden && (
          <form onSubmit={handleSaveEditOrden} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Estado</label>
              <select
                value={editOrden.estado}
                onChange={(e) => setEditOrden({ ...editOrden, estado: e.target.value })}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="EMITIDA">EMITIDA</option>
                <option value="RECIBIDA_PARCIAL">RECIBIDA_PARCIAL</option>
                <option value="COMPLETADA">COMPLETADA</option>
                <option value="CANCELADA">CANCELADA</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Fecha estimada</label>
              <input
                type="date"
                value={editOrden.fecha_estimada}
                onChange={(e) => setEditOrden({ ...editOrden, fecha_estimada: e.target.value })}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setEditOrden(null)} className="rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300">Cancelar</button>
              <button type="submit" disabled={saving} className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-medium text-white">Guardar</button>
            </div>
          </form>
        )}
      </Modal>

      <ConfirmDeleteModal
        open={deleteTarget !== null}
        title="Eliminar Orden de Compra"
        description={`¿Confirmas eliminar la orden ${deleteTarget?.id_orden_compra ?? ""}?`}
        deleting={saving}
        onConfirm={handleDeleteOrden}
        onClose={() => setDeleteTarget(null)}
      />
    </div>
  );
}
