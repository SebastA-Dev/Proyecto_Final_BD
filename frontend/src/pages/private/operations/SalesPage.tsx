import React, { useCallback, useEffect, useMemo, useState } from "react";
import { CreditCard, Loader2, Plus, RotateCcw, ShoppingCart, Trash2 } from "lucide-react";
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
  ClienteRecord,
  DevolucionRecord,
  DireccionClienteRecord,
  PagoRecord,
  PedidoVentaRecord,
  ProductoRecord,
  SedeRecord,
} from "../../../types/operations";

type SalesTab = "pedidos" | "pagos" | "devoluciones";

interface PedidoLineItem {
  id_producto: string;
  cantidad: number;
  precio_unitario: number;
}

export function SalesPage() {
  const { user } = useAuth();
  const { notify } = useToast();
  const [tab, setTab] = useState<SalesTab>("pedidos");
  const [pedidos, setPedidos] = useState<PedidoVentaRecord[]>([]);
  const [pagos, setPagos] = useState<PagoRecord[]>([]);
  const [devoluciones, setDevoluciones] = useState<DevolucionRecord[]>([]);
  const [loading, setLoading] = useState(true);

  // Catálogos de referencia para selectores intuitivos
  const [sedes, setSedes] = useState<SedeRecord[]>([]);
  const [almacenes, setAlmacenes] = useState<AlmacenRecord[]>([]);
  const [clientes, setClientes] = useState<ClienteRecord[]>([]);
  const [productos, setProductos] = useState<ProductoRecord[]>([]);
  const [direcciones, setDirecciones] = useState<DireccionClienteRecord[]>([]);
  const [loadingDirs, setLoadingDirs] = useState(false);

  const pedidosPager = usePagination(pedidos, 15);
  const pagosPager = usePagination(pagos, 15);
  const devsPager = usePagination(devoluciones, 15);

  const [pedidoModal, setPedidoModal] = useState(false);
  const [pagoModal, setPagoModal] = useState(false);
  const [editPedido, setEditPedido] = useState<PedidoVentaRecord | null>(null);
  const [editPago, setEditPago] = useState<PagoRecord | null>(null);
  const [editDev, setEditDev] = useState<DevolucionRecord | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<{
    url: string;
    label: string;
  } | null>(null);
  const [saving, setSaving] = useState(false);

  const canActPedidos =
    canAccess(user, "ventas", "pedidos_venta", "UPDATE") ||
    canAccess(user, "ventas", "pedidos_venta", "DELETE");
  const canActPagos =
    canAccess(user, "ventas", "pagos", "UPDATE") ||
    canAccess(user, "ventas", "pagos", "DELETE");
  const canActDevs =
    canAccess(user, "ventas", "devoluciones", "UPDATE") ||
    canAccess(user, "ventas", "devoluciones", "DELETE");

  const [pedidoHeader, setPedidoHeader] = useState({
    id_sede: String(user?.id_sede ?? 1),
    id_almacen: "",
    id_cliente: "",
    id_direccion_entrega: "",
  });
  const [pedidoItems, setPedidoItems] = useState<PedidoLineItem[]>([
    { id_producto: "", cantidad: 1, precio_unitario: 0 },
  ]);

  const [pagoForm, setPagoForm] = useState({
    id_pedido: "",
    id_sede: String(user?.id_sede ?? 1),
    valor: "",
    medio_pago: "TRANSFERENCIA",
  });

  const canReadClientes = canAccess(user, "terceros", "clientes", "SELECT");
  const canReadCatalogo = canAccess(user, "catalogo", "productos", "SELECT");
  const canReadInfra = canAccess(user, "infraestructura", "sedes", "SELECT");

  const loadReferenceCatalogs = useCallback(async () => {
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
            if (Array.isArray(res)) setAlmacenes(res);
          })
          .catch(() => {})
      );
    }

    if (canReadClientes) {
      reqs.push(
        apiRequest<ClienteRecord[]>("/terceros/api/v1/clientes/")
          .then((res) => {
            if (Array.isArray(res) && res.length > 0) {
              setClientes(res);
              setPedidoHeader((h) =>
                h.id_cliente ? h : { ...h, id_cliente: String(res[0].id_cliente) }
              );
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
              setPedidoItems((lines) =>
                lines.map((ln, idx) =>
                  idx === 0 && !ln.id_producto
                    ? {
                        ...ln,
                        id_producto: String(res[0].id_producto),
                        precio_unitario: Number(res[0].precio_lista),
                      }
                    : ln
                )
              );
            }
          })
          .catch(() => {})
      );
    }

    await Promise.all(reqs);
  }, [canReadInfra, canReadClientes, canReadCatalogo]);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [ped, pag, dev] = await Promise.all([
        apiRequest<PedidoVentaRecord[]>("/ventas/api/v1/pedidos/"),
        apiRequest<PagoRecord[]>("/ventas/api/v1/pagos/"),
        apiRequest<DevolucionRecord[]>("/ventas/api/v1/devoluciones/"),
      ]);
      setPedidos(Array.isArray(ped) ? ped : []);
      setPagos(Array.isArray(pag) ? pag : []);
      setDevoluciones(Array.isArray(dev) ? dev : []);
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error cargando ventas.", "error");
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    loadData();
    loadReferenceCatalogs();
  }, [loadData, loadReferenceCatalogs]);

  // Al cambiar de cliente, cargar automáticamente sus direcciones de entrega
  useEffect(() => {
    if (!pedidoHeader.id_cliente || !canReadClientes) {
      setDirecciones([]);
      return;
    }
    let active = true;
    setLoadingDirs(true);
    apiRequest<DireccionClienteRecord[]>(
      `/terceros/api/v1/direcciones/?id_cliente=${encodeURIComponent(pedidoHeader.id_cliente)}`
    )
      .then((res) => {
        if (!active) return;
        const list = Array.isArray(res) ? res : [];
        setDirecciones(list);
        const principal = list.find((d) => d.es_principal) ?? list[0];
        setPedidoHeader((h) => ({
          ...h,
          id_direccion_entrega: principal ? principal.id_direccion : "",
        }));
      })
      .catch(() => {
        if (active) setDirecciones([]);
      })
      .finally(() => {
        if (active) setLoadingDirs(false);
      });
    return () => {
      active = false;
    };
  }, [pedidoHeader.id_cliente, canReadClientes]);

  // Filtrar almacenes según sede elegida
  const almacenesDeSede = useMemo(() => {
    const sid = Number(pedidoHeader.id_sede);
    const filtered = almacenes.filter((a) => a.id_sede === sid);
    return filtered.length > 0 ? filtered : almacenes;
  }, [almacenes, pedidoHeader.id_sede]);

  useEffect(() => {
    if (almacenesDeSede.length > 0) {
      const currentValid = almacenesDeSede.some(
        (a) => String(a.id_almacen) === pedidoHeader.id_almacen
      );
      if (!currentValid) {
        setPedidoHeader((h) => ({
          ...h,
          id_almacen: String(almacenesDeSede[0].id_almacen),
        }));
      }
    }
  }, [almacenesDeSede, pedidoHeader.id_almacen]);

  const clienteMap = useMemo(() => {
    const m = new Map<number, ClienteRecord>();
    clientes.forEach((c) => m.set(c.id_cliente, c));
    return m;
  }, [clientes]);

  const sedeMap = useMemo(() => {
    const m = new Map<number, SedeRecord>();
    sedes.forEach((s) => m.set(s.id_sede, s));
    return m;
  }, [sedes]);

  const productoMap = useMemo(() => {
    const m = new Map<number, ProductoRecord>();
    productos.forEach((p) => m.set(p.id_producto, p));
    return m;
  }, [productos]);

  const totalPedidoEstimado = useMemo(
    () =>
      pedidoItems.reduce(
        (acc, item) => acc + (Number(item.cantidad) || 0) * (Number(item.precio_unitario) || 0),
        0
      ),
    [pedidoItems]
  );

  const handleProductChange = (idx: number, prodId: string) => {
    const prod = productoMap.get(Number(prodId));
    setPedidoItems((lines) =>
      lines.map((ln, i) =>
        i === idx
          ? {
              ...ln,
              id_producto: prodId,
              precio_unitario: prod ? Number(prod.precio_lista) : ln.precio_unitario,
            }
          : ln
      )
    );
  };

  const addPedidoLine = () => {
    const defaultProd = productos[0];
    setPedidoItems((lines) => [
      ...lines,
      {
        id_producto: defaultProd ? String(defaultProd.id_producto) : "",
        cantidad: 1,
        precio_unitario: defaultProd ? Number(defaultProd.precio_lista) : 0,
      },
    ]);
  };

  const removePedidoLine = (idx: number) => {
    setPedidoItems((lines) => (lines.length > 1 ? lines.filter((_, i) => i !== idx) : lines));
  };

  const handleCreatePedido = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return;
    if (!pedidoHeader.id_direccion_entrega) {
      notify("El cliente seleccionado no tiene una dirección de entrega registrada.", "error");
      return;
    }
    if (pedidoItems.some((it) => !it.id_producto || it.cantidad < 1 || it.precio_unitario <= 0)) {
      notify("Verifica producto, cantidad (>=1) y precio unitario (>0) en todas las líneas.", "error");
      return;
    }

    setSaving(true);
    try {
      await apiRequest("/ventas/api/v1/pedidos/", {
        method: "POST",
        body: {
          id_sede: Number(pedidoHeader.id_sede),
          id_relacion: crypto.randomUUID(),
          id_almacen: Number(pedidoHeader.id_almacen || 1),
          id_cliente: Number(pedidoHeader.id_cliente),
          id_direccion_entrega: pedidoHeader.id_direccion_entrega.trim(),
          id_empleado: user.id_empleado,
          items: pedidoItems.map((it) => ({
            id_producto: Number(it.id_producto),
            cantidad: Number(it.cantidad),
            precio_unitario: Number(it.precio_unitario),
          })),
        },
      });
      notify("Pedido de venta creado y stock reservado.", "success");
      setPedidoModal(false);
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error creando pedido.", "error");
    } finally {
      setSaving(false);
    }
  };

  const openPagoModal = () => {
    const firstPending =
      pedidos.find((p) => !p.rechazo && p.estado !== "CONFIRMADO" && p.estado !== "ENTREGADO") ??
      pedidos[0];
    setPagoForm({
      id_pedido: firstPending ? firstPending.id_pedido : "",
      id_sede: firstPending ? String(firstPending.id_sede) : String(user?.id_sede ?? 1),
      valor: firstPending ? String(firstPending.total_pedido) : "",
      medio_pago: "TRANSFERENCIA",
    });
    setPagoModal(true);
  };

  const handleCreatePago = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await apiRequest("/ventas/api/v1/pagos/", {
        method: "POST",
        body: {
          id_pedido: pagoForm.id_pedido.trim(),
          id_sede: Number(pagoForm.id_sede),
          valor: Number(pagoForm.valor),
          medio_pago: pagoForm.medio_pago,
        },
      });
      notify("Pago registrado correctamente.", "success");
      setPagoModal(false);
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error registrando pago.", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleSaveEditPedido = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editPedido) return;
    setSaving(true);
    try {
      await apiRequest(`/ventas/api/v1/pedidos/${editPedido.id_pedido}/`, {
        method: "PATCH",
        body: {
          estado: editPedido.estado,
          total_registrado: Number(editPedido.total_pedido),
        },
      });
      notify("Pedido actualizado.", "success");
      setEditPedido(null);
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error actualizando pedido.", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleSaveEditPago = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editPago) return;
    setSaving(true);
    try {
      await apiRequest(`/ventas/api/v1/pagos/${editPago.id_pago}/`, {
        method: "PATCH",
        body: {
          estado: editPago.estado,
          medio_pago: editPago.medio_pago,
          valor: Number(editPago.valor),
        },
      });
      notify("Pago actualizado.", "success");
      setEditPago(null);
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error actualizando pago.", "error");
    } finally {
      setSaving(false);
    }
  };

  const handleSaveEditDev = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editDev) return;
    setSaving(true);
    try {
      await apiRequest(`/ventas/api/v1/devoluciones/${editDev.id_devolucion}/`, {
        method: "PATCH",
        body: { estado: editDev.estado },
      });
      notify("Devolución actualizada.", "success");
      setEditDev(null);
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error actualizando devolución.", "error");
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
            Ventas y Pedidos
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Pedidos comerciales, recaudo de pagos y gestión de devoluciones.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {tab === "pedidos" && (
            <PermissionGate access={{ esquema: "ventas", tabla: "pedidos_venta", accion: "INSERT" }}>
              <button
                type="button"
                onClick={() => setPedidoModal(true)}
                className="inline-flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 px-3.5 py-2 text-xs font-medium text-white"
              >
                <Plus className="h-4 w-4" />
                Nuevo Pedido
              </button>
            </PermissionGate>
          )}
          {tab === "pagos" && (
            <PermissionGate access={{ esquema: "ventas", tabla: "pagos", accion: "INSERT" }}>
              <button
                type="button"
                onClick={openPagoModal}
                className="inline-flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 px-3.5 py-2 text-xs font-medium text-white"
              >
                <Plus className="h-4 w-4" />
                Registrar Pago
              </button>
            </PermissionGate>
          )}
        </div>
      </div>

      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        <button
          type="button"
          onClick={() => setTab("pedidos")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
            tab === "pedidos"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <ShoppingCart className="h-4 w-4" />
          Pedidos ({pedidos.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("pagos")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
            tab === "pagos"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <CreditCard className="h-4 w-4" />
          Pagos ({pagos.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("devoluciones")}
          className={[
            "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
            tab === "devoluciones"
              ? "bg-blue-600 text-white"
              : "bg-slate-900 text-slate-300 hover:bg-slate-800",
          ].join(" ")}
        >
          <RotateCcw className="h-4 w-4" />
          Devoluciones ({devoluciones.length})
        </button>
      </div>

      {loading ? (
        <div className="py-12 text-center text-slate-400">
          <Loader2 className="h-6 w-6 animate-spin mx-auto mb-2 text-blue-400" />
          Cargando ventas...
        </div>
      ) : tab === "pedidos" ? (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">ID Pedido</th>
                <th className="py-3 px-4">Sede</th>
                <th className="py-3 px-4">Cliente</th>
                <th className="py-3 px-4">Fecha</th>
                <th className="py-3 px-4 text-right">Total</th>
                <th className="py-3 px-4">Estado</th>
                {canActPedidos && <th className="py-3 px-4 text-right">Acciones</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {pedidosPager.pageItems.map((p) => (
                <tr key={p.id_pedido} className="hover:bg-slate-800/30">
                  <td className="py-3 px-4 font-mono text-slate-300">{p.id_pedido}</td>
                  <td className="py-3 px-4 text-slate-300">
                    {sedeMap.get(p.id_sede)?.nombre ?? `Sede #${p.id_sede}`}
                  </td>
                  <td className="py-3 px-4 text-slate-200">
                    {clienteMap.get(p.id_cliente)?.nombre_completo ?? `Cliente #${p.id_cliente}`}
                  </td>
                  <td className="py-3 px-4 text-slate-400">{p.fecha_pedido}</td>
                  <td className="py-3 px-4 text-right font-mono text-white">
                    ${Number(p.total_pedido).toLocaleString()}
                  </td>
                  <td className="py-3 px-4">
                    <span className="inline-flex rounded-md bg-blue-500/10 border border-blue-500/25 px-2 py-0.5 text-[11px] text-blue-300">
                      {p.estado}
                    </span>
                  </td>
                  {canActPedidos && (
                    <RowActions
                      esquema="ventas"
                      tabla="pedidos_venta"
                      onEdit={() => setEditPedido(p)}
                      onDelete={() =>
                        setDeleteTarget({
                          url: `/ventas/api/v1/pedidos/${p.id_pedido}/`,
                          label: `Pedido ${p.id_pedido}`,
                        })
                      }
                    />
                  )}
                </tr>
              ))}
            </tbody>
          </table>
          <Pagination
            page={pedidosPager.page}
            pageSize={pedidosPager.pageSize}
            totalCount={pedidosPager.totalCount}
            onPageChange={pedidosPager.setPage}
          />
        </div>
      ) : tab === "pagos" ? (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">ID Pago</th>
                <th className="py-3 px-4">Pedido</th>
                <th className="py-3 px-4">Medio</th>
                <th className="py-3 px-4 text-right">Valor</th>
                <th className="py-3 px-4">Estado</th>
                {canActPagos && <th className="py-3 px-4 text-right">Acciones</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {pagosPager.pageItems.map((pg) => (
                <tr key={pg.id_pago}>
                  <td className="py-3 px-4 font-mono text-slate-300">{pg.id_pago}</td>
                  <td className="py-3 px-4 font-mono text-slate-400">{pg.id_pedido}</td>
                  <td className="py-3 px-4 text-slate-200">{pg.medio_pago}</td>
                  <td className="py-3 px-4 text-right font-mono text-white">
                    ${Number(pg.valor).toLocaleString()}
                  </td>
                  <td className="py-3 px-4 text-emerald-300">{pg.estado}</td>
                  {canActPagos && (
                    <RowActions
                      esquema="ventas"
                      tabla="pagos"
                      onEdit={() => setEditPago(pg)}
                      onDelete={() =>
                        setDeleteTarget({
                          url: `/ventas/api/v1/pagos/${pg.id_pago}/`,
                          label: `Pago ${pg.id_pago}`,
                        })
                      }
                    />
                  )}
                </tr>
              ))}
            </tbody>
          </table>
          <Pagination
            page={pagosPager.page}
            pageSize={pagosPager.pageSize}
            totalCount={pagosPager.totalCount}
            onPageChange={pagosPager.setPage}
          />
        </div>
      ) : (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">ID Devolución</th>
                <th className="py-3 px-4">Pedido</th>
                <th className="py-3 px-4">Sede</th>
                <th className="py-3 px-4">Fecha</th>
                <th className="py-3 px-4">Estado</th>
                {canActDevs && <th className="py-3 px-4 text-right">Acciones</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {devsPager.pageItems.map((d) => (
                <tr key={d.id_devolucion}>
                  <td className="py-3 px-4 font-mono text-slate-300">{d.id_devolucion}</td>
                  <td className="py-3 px-4 font-mono text-slate-400">{d.id_pedido}</td>
                  <td className="py-3 px-4 text-slate-300">
                    {sedeMap.get(d.id_sede)?.nombre ?? `Sede #${d.id_sede}`}
                  </td>
                  <td className="py-3 px-4 text-slate-400">{d.fecha_devolucion}</td>
                  <td className="py-3 px-4 text-amber-300">{d.estado}</td>
                  {canActDevs && (
                    <RowActions
                      esquema="ventas"
                      tabla="devoluciones"
                      onEdit={() => setEditDev(d)}
                      onDelete={() =>
                        setDeleteTarget({
                          url: `/ventas/api/v1/devoluciones/${d.id_devolucion}/`,
                          label: `Devolución ${d.id_devolucion}`,
                        })
                      }
                    />
                  )}
                </tr>
              ))}
            </tbody>
          </table>
          <Pagination
            page={devsPager.page}
            pageSize={devsPager.pageSize}
            totalCount={devsPager.totalCount}
            onPageChange={devsPager.setPage}
          />
        </div>
      )}

      {/* Modal Nuevo Pedido Intuitivo */}
      <Modal
        open={pedidoModal}
        title="Crear Pedido de Venta"
        subtitle="Selecciona la sede, almacén de despacho, cliente, dirección de entrega y productos."
        maxWidthClass="max-w-2xl"
        onClose={() => setPedidoModal(false)}
      >
        <form onSubmit={handleCreatePedido} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Sede de venta
              </label>
              {sedes.length > 0 ? (
                <select
                  value={pedidoHeader.id_sede}
                  onChange={(e) =>
                    setPedidoHeader((h) => ({ ...h, id_sede: e.target.value, id_almacen: "" }))
                  }
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                  required
                >
                  {sedes.map((s) => (
                    <option key={s.id_sede} value={s.id_sede}>
                      {s.nombre} — {s.ciudad} (#{s.id_sede})
                    </option>
                  ))}
                </select>
              ) : (
                <select
                  value={pedidoHeader.id_sede}
                  onChange={(e) => setPedidoHeader((h) => ({ ...h, id_sede: e.target.value }))}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                >
                  {[1, 2, 3, 4, 5].map((id) => (
                    <option key={id} value={id}>
                      Sede #{id}
                    </option>
                  ))}
                </select>
              )}
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Almacén de despacho
              </label>
              {almacenesDeSede.length > 0 ? (
                <select
                  value={pedidoHeader.id_almacen}
                  onChange={(e) =>
                    setPedidoHeader((h) => ({ ...h, id_almacen: e.target.value }))
                  }
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                  required
                >
                  {almacenesDeSede.map((a) => (
                    <option key={a.id_almacen} value={a.id_almacen}>
                      {a.nombre} ({a.tipo_almacen})
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="number"
                  min={1}
                  value={pedidoHeader.id_almacen || "1"}
                  onChange={(e) =>
                    setPedidoHeader((h) => ({ ...h, id_almacen: e.target.value }))
                  }
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  required
                />
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Cliente</label>
              {clientes.length > 0 ? (
                <select
                  value={pedidoHeader.id_cliente}
                  onChange={(e) =>
                    setPedidoHeader((h) => ({ ...h, id_cliente: e.target.value }))
                  }
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                  required
                >
                  {clientes.map((c) => (
                    <option key={c.id_cliente} value={c.id_cliente}>
                      {c.nombre_completo} ({c.tipo_documento} {c.num_documento})
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="number"
                  min={1}
                  placeholder="ID Cliente"
                  value={pedidoHeader.id_cliente}
                  onChange={(e) =>
                    setPedidoHeader((h) => ({ ...h, id_cliente: e.target.value }))
                  }
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  required
                />
              )}
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Dirección de entrega (del cliente)
              </label>
              {loadingDirs ? (
                <div className="rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-xs text-slate-400">
                  Cargando direcciones del cliente...
                </div>
              ) : direcciones.length > 0 ? (
                <select
                  value={pedidoHeader.id_direccion_entrega}
                  onChange={(e) =>
                    setPedidoHeader((h) => ({ ...h, id_direccion_entrega: e.target.value }))
                  }
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                  required
                >
                  {direcciones.map((d) => (
                    <option key={d.id_direccion} value={d.id_direccion}>
                      {d.nombre_sucursal} — {d.direccion_entrega} ({d.ciudad})
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  type="text"
                  placeholder="Sin direcciones guardadas: pega UUID de dirección"
                  value={pedidoHeader.id_direccion_entrega}
                  onChange={(e) =>
                    setPedidoHeader((h) => ({ ...h, id_direccion_entrega: e.target.value }))
                  }
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white font-mono"
                  required
                />
              )}
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5 space-y-3">
            <div className="flex items-center justify-between">
              <p className="text-xs font-semibold text-slate-200">Productos del pedido</p>
              <button
                type="button"
                onClick={addPedidoLine}
                className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-slate-900 hover:bg-slate-800 px-2.5 py-1 text-[11px] text-slate-200"
              >
                <Plus className="h-3 w-3" />
                Agregar producto
              </button>
            </div>

            {pedidoItems.map((item, idx) => (
              <div
                key={idx}
                className="grid grid-cols-1 sm:grid-cols-12 gap-2 items-end border-b border-slate-800/60 pb-2.5 last:border-b-0 last:pb-0"
              >
                <div className="sm:col-span-6">
                  <label className="block text-[11px] text-slate-400 mb-1">Producto</label>
                  {productos.length > 0 ? (
                    <select
                      value={item.id_producto}
                      onChange={(e) => handleProductChange(idx, e.target.value)}
                      className="w-full rounded-lg bg-slate-900 border border-slate-800 px-2.5 py-1.5 text-xs text-white"
                      required
                    >
                      {productos.map((p) => (
                        <option key={p.id_producto} value={p.id_producto}>
                          {p.sku} — {p.nombre} (${Number(p.precio_lista).toLocaleString()})
                        </option>
                      ))}
                    </select>
                  ) : (
                    <input
                      type="number"
                      min={1}
                      placeholder="ID Producto"
                      value={item.id_producto}
                      onChange={(e) => handleProductChange(idx, e.target.value)}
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
                    value={item.cantidad}
                    onChange={(e) =>
                      setPedidoItems((lines) =>
                        lines.map((ln, i) =>
                          i === idx ? { ...ln, cantidad: Number(e.target.value) } : ln
                        )
                      )
                    }
                    className="w-full rounded-lg bg-slate-900 border border-slate-800 px-2.5 py-1.5 text-xs text-white"
                    required
                  />
                </div>

                <div className="sm:col-span-3">
                  <label className="block text-[11px] text-slate-400 mb-1">Precio unitario</label>
                  <input
                    type="number"
                    step="0.01"
                    min={0.01}
                    value={item.precio_unitario}
                    onChange={(e) =>
                      setPedidoItems((lines) =>
                        lines.map((ln, i) =>
                          i === idx ? { ...ln, precio_unitario: Number(e.target.value) } : ln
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
                    disabled={pedidoItems.length <= 1}
                    onClick={() => removePedidoLine(idx)}
                    aria-label="Quitar línea"
                    className="p-1.5 text-slate-400 hover:text-red-400 disabled:opacity-30"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            ))}

            <div className="pt-1 flex justify-between items-center text-xs">
              <span className="text-slate-400">
                Vendedor responsable: <strong className="text-slate-200">{user?.nombre_completo}</strong>
              </span>
              <span className="font-mono text-sm font-semibold text-emerald-300">
                Total estimado: ${totalPedidoEstimado.toLocaleString()}
              </span>
            </div>
          </div>

          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setPedidoModal(false)}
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
              Crear Pedido
            </button>
          </div>
        </form>
      </Modal>

      {/* Modal Registrar Pago Intuitivo */}
      <Modal
        open={pagoModal}
        title="Registrar Pago"
        subtitle="Selecciona el pedido al que deseas aplicar el abono o pago total."
        onClose={() => setPagoModal(false)}
      >
        <form onSubmit={handleCreatePago} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">Pedido a pagar</label>
            {pedidos.length > 0 ? (
              <select
                value={pagoForm.id_pedido}
                onChange={(e) => {
                  const sel = pedidos.find((p) => p.id_pedido === e.target.value);
                  setPagoForm((f) => ({
                    ...f,
                    id_pedido: e.target.value,
                    id_sede: sel ? String(sel.id_sede) : f.id_sede,
                    valor: sel ? String(sel.total_pedido) : f.valor,
                  }));
                }}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                required
              >
                <option value="">Selecciona un pedido...</option>
                {pedidos.map((p) => (
                  <option key={p.id_pedido} value={p.id_pedido}>
                    #{p.id_pedido.slice(0, 8)} · Sede #{p.id_sede} · ${Number(p.total_pedido).toLocaleString()} ({p.estado})
                  </option>
                ))}
              </select>
            ) : (
              <input
                type="text"
                placeholder="UUID del Pedido"
                value={pagoForm.id_pedido}
                onChange={(e) => setPagoForm((f) => ({ ...f, id_pedido: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white font-mono"
                required
              />
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Sede</label>
              <input
                type="number"
                min={1}
                max={5}
                value={pagoForm.id_sede}
                onChange={(e) => setPagoForm((f) => ({ ...f, id_sede: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Valor pagado
              </label>
              <input
                type="number"
                step="0.01"
                min={0.01}
                placeholder="0.00"
                value={pagoForm.valor}
                onChange={(e) => setPagoForm((f) => ({ ...f, valor: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Medio de pago</label>
              <select
                value={pagoForm.medio_pago}
                onChange={(e) => setPagoForm((f) => ({ ...f, medio_pago: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="TRANSFERENCIA">Transferencia</option>
                <option value="TARJETA_CREDITO">Tarjeta Crédito</option>
                <option value="TARJETA_DEBITO">Tarjeta Débito</option>
                <option value="EFECTIVO">Efectivo</option>
                <option value="CHEQUE">Cheque</option>
                <option value="CREDITO_DIRECTO">Crédito Directo</option>
              </select>
            </div>
          </div>

          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setPagoModal(false)}
              className="rounded-lg border border-slate-700 px-3.5 py-2 text-xs text-slate-300 hover:bg-slate-800"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-blue-600 hover:bg-blue-500 px-4 py-2 text-xs font-medium text-white"
            >
              Registrar Pago
            </button>
          </div>
        </form>
      </Modal>

      <Modal
        open={editPedido !== null}
        title="Editar Pedido de Venta"
        subtitle={editPedido?.id_pedido}
        onClose={() => setEditPedido(null)}
      >
        {editPedido && (
          <form onSubmit={handleSaveEditPedido} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Estado</label>
                <select
                  value={editPedido.estado}
                  onChange={(e) => setEditPedido({ ...editPedido, estado: e.target.value })}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                >
                  <option value="PENDIENTE">PENDIENTE</option>
                  <option value="RESERVADO">RESERVADO</option>
                  <option value="CONFIRMADO">CONFIRMADO</option>
                  <option value="DESPACHADO">DESPACHADO</option>
                  <option value="ENTREGADO">ENTREGADO</option>
                  <option value="CANCELADO">CANCELADO</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Total registrado</label>
                <input
                  type="number"
                  step="0.01"
                  min={0}
                  value={editPedido.total_pedido}
                  onChange={(e) =>
                    setEditPedido({ ...editPedido, total_pedido: Number(e.target.value) })
                  }
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  required
                />
              </div>
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setEditPedido(null)} className="rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300">Cancelar</button>
              <button type="submit" disabled={saving} className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-medium text-white">Guardar</button>
            </div>
          </form>
        )}
      </Modal>

      <Modal
        open={editPago !== null}
        title="Editar Pago"
        subtitle={editPago?.id_pago}
        onClose={() => setEditPago(null)}
      >
        {editPago && (
          <form onSubmit={handleSaveEditPago} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Estado</label>
                <select
                  value={editPago.estado}
                  onChange={(e) => setEditPago({ ...editPago, estado: e.target.value })}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                >
                  <option value="PENDIENTE">PENDIENTE</option>
                  <option value="CONFIRMADO">CONFIRMADO</option>
                  <option value="RECHAZADO">RECHAZADO</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Medio</label>
                <select
                  value={editPago.medio_pago}
                  onChange={(e) => setEditPago({ ...editPago, medio_pago: e.target.value })}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
                >
                  <option value="TRANSFERENCIA">TRANSFERENCIA</option>
                  <option value="TARJETA_CREDITO">TARJETA_CREDITO</option>
                  <option value="TARJETA_DEBITO">TARJETA_DEBITO</option>
                  <option value="EFECTIVO">EFECTIVO</option>
                  <option value="CHEQUE">CHEQUE</option>
                  <option value="CREDITO_DIRECTO">CREDITO_DIRECTO</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1">Valor</label>
                <input
                  type="number"
                  step="0.01"
                  min={0.01}
                  value={editPago.valor}
                  onChange={(e) => setEditPago({ ...editPago, valor: Number(e.target.value) })}
                  className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                  required
                />
              </div>
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setEditPago(null)} className="rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300">Cancelar</button>
              <button type="submit" disabled={saving} className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-medium text-white">Guardar</button>
            </div>
          </form>
        )}
      </Modal>

      <Modal
        open={editDev !== null}
        title="Editar Devolución"
        subtitle={editDev?.id_devolucion}
        onClose={() => setEditDev(null)}
      >
        {editDev && (
          <form onSubmit={handleSaveEditDev} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Estado</label>
              <select
                value={editDev.estado}
                onChange={(e) => setEditDev({ ...editDev, estado: e.target.value })}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="SOLICITADA">SOLICITADA</option>
                <option value="APROBADA">APROBADA</option>
                <option value="RECHAZADA">RECHAZADA</option>
                <option value="PROCESADA">PROCESADA</option>
              </select>
            </div>
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setEditDev(null)} className="rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300">Cancelar</button>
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
