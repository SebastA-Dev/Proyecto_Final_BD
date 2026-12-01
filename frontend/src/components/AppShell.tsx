import React, { useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  BarChart3,
  Boxes,
  Building2,
  ChevronLeft,
  ChevronRight,
  ClipboardList,
  FileSearch,
  LayoutDashboard,
  LogOut,
  Menu,
  Package,
  ShieldCheck,
  ShoppingCart,
  Truck,
  UserCircle,
  UserCog,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { getVisibleNavModules, type NavModule } from "../lib/rbac";

const ICON_MAP: Record<NavModule["icon"], React.ComponentType<{ className?: string }>> = {
  LayoutDashboard,
  ShoppingCart,
  Users,
  Package,
  Boxes,
  ClipboardList,
  Truck,
  Building2,
  BarChart3,
  UserCog,
  ShieldCheck,
  FileSearch,
};

const GROUP_ORDER: NavModule["group"][] = [
  "General",
  "Operación",
  "Abastecimiento",
  "Analítica",
  "Administración",
];

export function AppShell() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  const visibleModules = getVisibleNavModules(user);

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  const renderNavContent = (isCompact: boolean) => (
    <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
      {GROUP_ORDER.map((group) => {
        const items = visibleModules.filter((m) => m.group === group);
        if (items.length === 0) return null;

        return (
          <div key={group}>
            {!isCompact && (
              <p className="px-3 mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                {group}
              </p>
            )}
            <ul className="space-y-1">
              {items.map((item) => {
                const Icon = ICON_MAP[item.icon];
                return (
                  <li key={item.id}>
                    <NavLink
                      to={item.path}
                      onClick={() => setMobileOpen(false)}
                      title={isCompact ? item.label : undefined}
                      className={({ isActive }) =>
                        [
                          "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                          isActive
                            ? "bg-blue-600/15 text-blue-400 border border-blue-500/30"
                            : "text-slate-300 hover:bg-slate-800/80 hover:text-white border border-transparent",
                          isCompact ? "justify-center px-2" : "",
                        ].join(" ")
                      }
                    >
                      <Icon className="h-4 w-4 shrink-0" />
                      {!isCompact && <span className="truncate">{item.label}</span>}
                    </NavLink>
                  </li>
                );
              })}
            </ul>
          </div>
        );
      })}
    </nav>
  );

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex">
      {/* Sidebar Desktop */}
      <aside
        className={[
          "hidden md:flex flex-col border-r border-slate-800/90 bg-slate-900/95 transition-all duration-200 shrink-0",
          collapsed ? "w-16" : "w-64",
        ].join(" ")}
      >
        <div className="h-16 px-3 flex items-center justify-between border-b border-slate-800/80">
          <Link to="/dashboard" className="flex items-center gap-2.5 overflow-hidden">
            <div className="h-8 w-8 rounded-lg bg-blue-600/20 border border-blue-500/30 flex items-center justify-center text-blue-400 shrink-0">
              <Building2 className="h-4 w-4" />
            </div>
            {!collapsed && (
              <div className="min-w-0">
                <p className="text-sm font-semibold text-white truncate">DistriCore</p>
                <p className="text-[11px] text-slate-400 truncate">Portal Empresarial</p>
              </div>
            )}
          </Link>
          <button
            type="button"
            onClick={() => setCollapsed((v) => !v)}
            aria-label={collapsed ? "Expandir barra lateral" : "Colapsar barra lateral"}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        {renderNavContent(collapsed)}

        <div className="p-3 border-t border-slate-800/80">
          <Link
            to="/perfil"
            className={[
              "flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-xs text-slate-300 hover:bg-slate-800 hover:text-white transition-colors",
              collapsed ? "justify-center" : "",
            ].join(" ")}
          >
            <UserCircle className="h-4 w-4 text-blue-400 shrink-0" />
            {!collapsed && (
              <div className="min-w-0">
                <p className="font-medium text-slate-200 truncate">
                  {user?.nombre_completo || user?.username}
                </p>
                <p className="text-[11px] text-slate-400 truncate">{user?.rol}</p>
              </div>
            )}
          </Link>
        </div>
      </aside>

      {/* Sidebar Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 md:hidden flex">
          <div
            className="fixed inset-0 bg-black/60 backdrop-blur-xs"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative w-72 max-w-[85vw] bg-slate-900 border-r border-slate-800 flex flex-col z-10">
            <div className="h-16 px-4 flex items-center justify-between border-b border-slate-800">
              <div className="flex items-center gap-2.5">
                <Building2 className="h-5 w-5 text-blue-400" />
                <span className="font-semibold text-white">DistriCore</span>
              </div>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                aria-label="Cerrar menú"
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            {renderNavContent(false)}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0 overflow-x-hidden">
        <header className="h-16 border-b border-slate-800/80 bg-slate-900/60 backdrop-blur px-3 sm:px-6 flex items-center justify-between gap-3 sticky top-0 z-30">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Abrir menú"
              className="md:hidden p-2 rounded-lg text-slate-300 hover:bg-slate-800"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="inline-flex items-center rounded-md bg-blue-500/10 border border-blue-500/25 px-2.5 py-1 font-medium text-blue-300">
                Rol: {user?.rol}
              </span>
              <span className="hidden sm:inline-flex items-center rounded-md bg-slate-800 border border-slate-700 px-2.5 py-1 text-slate-300">
                Sede #{user?.id_sede}
              </span>
              <span className="hidden lg:inline-flex items-center rounded-md bg-slate-800 border border-slate-700 px-2.5 py-1 text-slate-400">
                Tenant: {user?.tenant_id}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            <Link
              to="/perfil"
              className="inline-flex items-center gap-2 rounded-lg border border-slate-800 bg-slate-900 hover:bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 transition-colors"
            >
              <UserCircle className="h-4 w-4 text-blue-400" />
              <span className="hidden sm:inline">{user?.username}</span>
            </Link>
            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900 hover:bg-red-500/10 hover:border-red-500/30 hover:text-red-300 px-3 py-1.5 text-xs font-medium text-slate-300 transition-colors"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Salir</span>
            </button>
          </div>
        </header>

        <main className="flex-1 px-3 py-4 sm:px-6 sm:py-6 lg:px-8 max-w-[1440px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
