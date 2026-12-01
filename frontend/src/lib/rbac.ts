import type { AccionSQL, NivelAcceso, PoliticasRBAC, UserProfile } from "../types/auth";

export interface AccessRule {
  esquema: string;
  tabla?: string;
  accion?: AccionSQL;
}

export interface NavModule {
  id: string;
  label: string;
  path: string;
  group: "General" | "Operación" | "Abastecimiento" | "Analítica" | "Administración";
  icon:
    | "LayoutDashboard"
    | "ShoppingCart"
    | "Users"
    | "Package"
    | "Boxes"
    | "ClipboardList"
    | "Truck"
    | "Building2"
    | "BarChart3"
    | "UserCog"
    | "ShieldCheck"
    | "FileSearch";
  /** Si se omite, cualquier usuario autenticado puede verlo */
  access?: AccessRule;
  /** Permite acceso si el usuario cumple al menos una regla */
  anyOf?: AccessRule[];
}

function levelAllows(nivel: NivelAcceso | undefined, accion: AccionSQL): boolean {
  if (!nivel || nivel === "NINGUNO") return false;
  if (nivel === "TOTAL") return true;
  if (nivel === "LECTURA_ESCRITURA") return accion !== "DELETE";
  if (nivel === "LECTURA") return accion === "SELECT";
  return false;
}

export function canAccess(
  user: Pick<UserProfile, "rol" | "politicas"> | null | undefined,
  esquema: string,
  tabla?: string,
  accion: AccionSQL = "SELECT"
): boolean {
  if (!user) return false;
  if (user.rol === "ADMINISTRADOR") return true;

  const politicas: PoliticasRBAC = user.politicas || { esquemas: {}, tablas: {} };

  if (tabla) {
    const key = `${esquema}.${tabla}`;
    const tablaRule = politicas.tablas?.[key];
    if (tablaRule) {
      const flag = accion.toLowerCase() as keyof typeof tablaRule;
      if (tablaRule[flag] === true) return true;
    }
  }

  const nivel = politicas.esquemas?.[esquema];
  return levelAllows(nivel, accion);
}

export function canAccessRule(
  user: Pick<UserProfile, "rol" | "politicas"> | null | undefined,
  rule?: AccessRule,
  anyOf?: AccessRule[]
): boolean {
  if (!user) return false;
  if (anyOf && anyOf.length > 0) {
    return anyOf.some((r) => canAccess(user, r.esquema, r.tabla, r.accion ?? "SELECT"));
  }
  if (!rule) return true;
  return canAccess(user, rule.esquema, rule.tabla, rule.accion ?? "SELECT");
}

export const NAV_MODULES: NavModule[] = [
  {
    id: "dashboard",
    label: "Dashboard",
    path: "/dashboard",
    group: "General",
    icon: "LayoutDashboard",
  },
  {
    id: "ventas",
    label: "Ventas y Pedidos",
    path: "/ventas",
    group: "Operación",
    icon: "ShoppingCart",
    access: { esquema: "ventas", tabla: "pedidos_venta", accion: "SELECT" },
  },
  {
    id: "terceros",
    label: "Clientes y Terceros",
    path: "/terceros",
    group: "Operación",
    icon: "Users",
    access: { esquema: "terceros", tabla: "clientes", accion: "SELECT" },
  },
  {
    id: "catalogo",
    label: "Catálogo",
    path: "/catalogo",
    group: "Operación",
    icon: "Package",
    access: { esquema: "catalogo", tabla: "productos", accion: "SELECT" },
  },
  {
    id: "inventarios",
    label: "Inventarios",
    path: "/inventarios",
    group: "Abastecimiento",
    icon: "Boxes",
    access: { esquema: "inventarios", tabla: "inventarios", accion: "SELECT" },
  },
  {
    id: "compras",
    label: "Compras",
    path: "/compras",
    group: "Abastecimiento",
    icon: "ClipboardList",
    access: { esquema: "compras", tabla: "ordenes_compra", accion: "SELECT" },
  },
  {
    id: "transporte",
    label: "Logística y Transporte",
    path: "/transporte",
    group: "Abastecimiento",
    icon: "Truck",
    access: { esquema: "transporte", tabla: "despachos_transporte", accion: "SELECT" },
  },
  {
    id: "infraestructura",
    label: "Infraestructura y Sedes",
    path: "/infraestructura",
    group: "Abastecimiento",
    icon: "Building2",
    access: { esquema: "infraestructura", tabla: "sedes", accion: "SELECT" },
  },
  {
    id: "reportes",
    label: "Reportes Corporativos",
    path: "/reportes",
    group: "Analítica",
    icon: "BarChart3",
    anyOf: [
      { esquema: "reportes", tabla: "vw_ventas", accion: "SELECT" },
      { esquema: "reportes", tabla: "vw_inventarios", accion: "SELECT" },
    ],
  },
  {
    id: "admin-usuarios",
    label: "Usuarios y Empleados",
    path: "/admin/usuarios",
    group: "Administración",
    icon: "UserCog",
    access: { esquema: "identidad", tabla: "usuarios", accion: "SELECT" },
  },
  {
    id: "admin-roles",
    label: "Roles y Políticas",
    path: "/admin/roles",
    group: "Administración",
    icon: "ShieldCheck",
    access: { esquema: "identidad", tabla: "roles", accion: "SELECT" },
  },
  {
    id: "admin-auditoria",
    label: "Auditoría Forense",
    path: "/admin/auditoria",
    group: "Administración",
    icon: "FileSearch",
    access: { esquema: "identidad", tabla: "auditoria_accesos", accion: "SELECT" },
  },
];

export function getVisibleNavModules(
  user: Pick<UserProfile, "rol" | "politicas"> | null | undefined
): NavModule[] {
  return NAV_MODULES.filter((mod) => canAccessRule(user, mod.access, mod.anyOf));
}
