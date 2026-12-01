import React, { useCallback, useEffect, useMemo, useState } from "react";
import { Globe, Loader2, Package, Plus, Search, Tags } from "lucide-react";
import { Modal } from "../../../components/Modal";
import { Pagination } from "../../../components/Pagination";
import { PermissionGate } from "../../../components/PermissionGate";
import { useToast } from "../../../components/ToastProvider";
import { usePagination } from "../../../hooks/usePagination";
import { apiRequest, HttpError } from "../../../lib/apiClient";
import type { CategoriaRecord, PaisRecord, ProductoRecord } from "../../../types/operations";

type CatTab = "productos" | "categorias" | "paises";

export function CatalogPage() {
  const { notify } = useToast();
  const [tab, setTab] = useState<CatTab>("productos");
  const [productos, setProductos] = useState<ProductoRecord[]>([]);
  const [categorias, setCategorias] = useState<CategoriaRecord[]>([]);
  const [paises, setPaises] = useState<PaisRecord[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);

  const [prodModal, setProdModal] = useState(false);
  const [saving, setSaving] = useState(false);
  const [prodForm, setProdForm] = useState({
    sku: "",
    nombre: "",
    id_categoria: "1",
    unidad_medida: "UNIDAD",
    precio_lista: "",
    origen_comercial: "NACIONAL",
  });

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [prods, cats, p] = await Promise.all([
        apiRequest<ProductoRecord[]>("/catalogo/api/v1/productos/"),
        apiRequest<CategoriaRecord[]>("/catalogo/api/v1/categorias/"),
        apiRequest<PaisRecord[]>("/catalogo/api/v1/paises/"),
      ]);
      setProductos(Array.isArray(prods) ? prods : []);
      setCategorias(Array.isArray(cats) ? cats : []);
      setPaises(Array.isArray(p) ? p : []);
      if (Array.isArray(cats) && cats.length > 0) {
        setProdForm((f) => ({ ...f, id_categoria: String(cats[0].id_categoria) }));
      }
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "Error cargando catálogo.", "error");
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const catMap = useMemo(() => {
    const m = new Map<number, CategoriaRecord>();
    categorias.forEach((c) => m.set(c.id_categoria, c));
    return m;
  }, [categorias]);

  const filteredProductos = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return productos;
    return productos.filter(
      (p) => p.sku.toLowerCase().includes(q) || p.nombre.toLowerCase().includes(q)
    );
  }, [productos, search]);

  const prodPager = usePagination(filteredProductos, 15);
  const catPager = usePagination(categorias, 15);
  const paisPager = usePagination(paises, 15);

  const handleCreateProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await apiRequest("/catalogo/api/v1/productos/", {
        method: "POST",
        body: {
          sku: prodForm.sku.trim(),
          nombre: prodForm.nombre.trim(),
          id_categoria: Number(prodForm.id_categoria),
          unidad_medida: prodForm.unidad_medida,
          precio_lista: Number(prodForm.precio_lista),
          origen_comercial: prodForm.origen_comercial,
        },
      });
      notify("Producto creado en catálogo.", "success");
      setProdModal(false);
      setProdForm((f) => ({ ...f, sku: "", nombre: "", precio_lista: "" }));
      loadData();
    } catch (err) {
      notify(err instanceof HttpError ? err.message : "No se pudo crear el producto.", "error");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white tracking-tight">
            Catálogo de Productos
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Maestro de SKUs, precios de lista, aranceles de importación, categorías y países.
          </p>
        </div>

        {tab === "productos" && (
          <PermissionGate access={{ esquema: "catalogo", tabla: "productos", accion: "INSERT" }}>
            <button
              type="button"
              onClick={() => setProdModal(true)}
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 hover:bg-blue-500 px-3.5 py-2 text-xs font-medium text-white"
            >
              <Plus className="h-4 w-4" />
              Nuevo Producto
            </button>
          </PermissionGate>
        )}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-3">
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setTab("productos")}
            className={[
              "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
              tab === "productos"
                ? "bg-blue-600 text-white"
                : "bg-slate-900 text-slate-300 hover:bg-slate-800",
            ].join(" ")}
          >
            <Package className="h-4 w-4" />
            Productos ({productos.length})
          </button>
          <button
            type="button"
            onClick={() => setTab("categorias")}
            className={[
              "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
              tab === "categorias"
                ? "bg-blue-600 text-white"
                : "bg-slate-900 text-slate-300 hover:bg-slate-800",
            ].join(" ")}
          >
            <Tags className="h-4 w-4" />
            Categorías ({categorias.length})
          </button>
          <button
            type="button"
            onClick={() => setTab("paises")}
            className={[
              "inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-medium",
              tab === "paises"
                ? "bg-blue-600 text-white"
                : "bg-slate-900 text-slate-300 hover:bg-slate-800",
            ].join(" ")}
          >
            <Globe className="h-4 w-4" />
            Países ({paises.length})
          </button>
        </div>

        {tab === "productos" && (
          <div className="relative w-full sm:w-64">
            <Search className="h-4 w-4 text-slate-500 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filtrar SKU o nombre..."
              className="w-full rounded-lg bg-slate-900 border border-slate-800 pl-9 pr-3 py-2 text-xs text-slate-100"
            />
          </div>
        )}
      </div>

      {loading ? (
        <div className="py-12 text-center text-slate-400">
          <Loader2 className="h-6 w-6 animate-spin mx-auto mb-2 text-blue-400" />
          Cargando catálogo...
        </div>
      ) : tab === "productos" ? (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">SKU</th>
                <th className="py-3 px-4">Producto</th>
                <th className="py-3 px-4">Categoría</th>
                <th className="py-3 px-4">Unidad</th>
                <th className="py-3 px-4">Origen</th>
                <th className="py-3 px-4 text-right">Precio Lista</th>
                <th className="py-3 px-4">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {prodPager.pageItems.map((p) => (
                <tr key={p.id_producto} className="hover:bg-slate-800/30">
                  <td className="py-3 px-4 font-mono text-blue-300">{p.sku}</td>
                  <td className="py-3 px-4 font-medium text-white">{p.nombre}</td>
                  <td className="py-3 px-4 text-slate-300">
                    {catMap.get(p.id_categoria)?.nombre ?? `#${p.id_categoria}`}
                  </td>
                  <td className="py-3 px-4 text-slate-400">{p.unidad_medida}</td>
                  <td className="py-3 px-4 text-slate-300">{p.origen_comercial}</td>
                  <td className="py-3 px-4 text-right font-mono text-slate-100">
                    ${Number(p.precio_lista).toLocaleString()}
                  </td>
                  <td className="py-3 px-4 text-emerald-300">{p.estado}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <Pagination
            page={prodPager.page}
            pageSize={prodPager.pageSize}
            totalCount={prodPager.totalCount}
            onPageChange={prodPager.setPage}
          />
        </div>
      ) : tab === "categorias" ? (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">ID</th>
                <th className="py-3 px-4">Categoría</th>
                <th className="py-3 px-4">Descripción</th>
                <th className="py-3 px-4">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {catPager.pageItems.map((c) => (
                <tr key={c.id_categoria}>
                  <td className="py-3 px-4 font-mono text-slate-400">#{c.id_categoria}</td>
                  <td className="py-3 px-4 font-medium text-white">{c.nombre}</td>
                  <td className="py-3 px-4 text-slate-400">{c.descripcion}</td>
                  <td className="py-3 px-4 text-emerald-300">{c.estado}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <Pagination
            page={catPager.page}
            pageSize={catPager.pageSize}
            totalCount={catPager.totalCount}
            onPageChange={catPager.setPage}
          />
        </div>
      ) : (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-3 px-4">ISO</th>
                <th className="py-3 px-4">País</th>
                <th className="py-3 px-4">Moneda</th>
                <th className="py-3 px-4">Estado</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {paisPager.pageItems.map((pa) => (
                <tr key={pa.id_pais}>
                  <td className="py-3 px-4 font-mono text-blue-300">{pa.codigo_iso}</td>
                  <td className="py-3 px-4 font-medium text-white">{pa.nombre}</td>
                  <td className="py-3 px-4 font-mono text-slate-300">{pa.moneda_oficial}</td>
                  <td className="py-3 px-4 text-emerald-300">{pa.estado}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <Pagination
            page={paisPager.page}
            pageSize={paisPager.pageSize}
            totalCount={paisPager.totalCount}
            onPageChange={paisPager.setPage}
          />
        </div>
      )}

      <Modal
        open={prodModal}
        title="Nuevo Producto"
        subtitle="Registra un SKU en el catálogo maestro con su categoría, unidad y precio base."
        onClose={() => setProdModal(false)}
      >
        <form onSubmit={handleCreateProduct} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Código SKU único
              </label>
              <input
                type="text"
                placeholder="Ej. SKU-ELEC-099"
                value={prodForm.sku}
                onChange={(e) => setProdForm((f) => ({ ...f, sku: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white font-mono"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Categoría</label>
              <select
                value={prodForm.id_categoria}
                onChange={(e) => setProdForm((f) => ({ ...f, id_categoria: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                {categorias.map((c) => (
                  <option key={c.id_categoria} value={c.id_categoria}>
                    {c.nombre}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1">
              Nombre comercial del producto
            </label>
            <input
              type="text"
              placeholder="Ej. Monitor LED 27 pulgadas"
              value={prodForm.nombre}
              onChange={(e) => setProdForm((f) => ({ ...f, nombre: e.target.value }))}
              className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
              required
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Unidad de medida
              </label>
              <select
                value={prodForm.unidad_medida}
                onChange={(e) => setProdForm((f) => ({ ...f, unidad_medida: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="UNIDAD">Unidad</option>
                <option value="CAJA">Caja</option>
                <option value="KG">Kilogramo (KG)</option>
                <option value="LITRO">Litro</option>
                <option value="PALLET">Pallet</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Precio de lista
              </label>
              <input
                type="number"
                step="0.01"
                min={0.01}
                placeholder="0.00"
                value={prodForm.precio_lista}
                onChange={(e) => setProdForm((f) => ({ ...f, precio_lista: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-white"
                required
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">
                Origen comercial
              </label>
              <select
                value={prodForm.origen_comercial}
                onChange={(e) => setProdForm((f) => ({ ...f, origen_comercial: e.target.value }))}
                className="w-full rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 text-xs text-white"
              >
                <option value="NACIONAL">Nacional</option>
                <option value="IMPORTADO">Importado</option>
              </select>
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setProdModal(false)}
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
