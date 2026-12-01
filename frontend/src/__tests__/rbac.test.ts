import { describe, expect, it, vi, beforeEach } from "vitest";
import { canAccess, getVisibleNavModules } from "../lib/rbac";
import { apiRequest, setAccessToken } from "../lib/apiClient";
import type { PoliticasRBAC } from "../types/auth";

describe("RBAC Matrix (Doc.tex Section 11 / Idea 2)", () => {
  it("ADMINISTRADOR tiene acceso total a todos los módulos", () => {
    const admin = {
      rol: "ADMINISTRADOR",
      politicas: { esquemas: {}, tablas: {} } as PoliticasRBAC,
    };
    expect(canAccess(admin, "identidad", "usuarios", "DELETE")).toBe(true);
    expect(canAccess(admin, "ventas", "pedidos_venta", "INSERT")).toBe(true);
    const modules = getVisibleNavModules(admin).map((m) => m.id);
    expect(modules).toContain("admin-usuarios");
    expect(modules).toContain("admin-roles");
    expect(modules).toContain("admin-auditoria");
    expect(modules).toContain("ventas");
    expect(modules).toContain("reportes");
  });

  it("VENDEDOR ve ventas, terceros, catalogo y dashboard, pero no admin ni compras", () => {
    const vendedor = {
      rol: "VENDEDOR",
      politicas: {
        esquemas: {
          ventas: "LECTURA_ESCRITURA",
          terceros: "LECTURA_ESCRITURA",
          catalogo: "LECTURA",
          inventarios: "LECTURA",
        },
        tablas: {
          "terceros.proveedores": { select: false, insert: false, update: false, delete: false },
        },
      } as PoliticasRBAC,
    };

    expect(canAccess(vendedor, "ventas", "pedidos_venta", "INSERT")).toBe(true);
    expect(canAccess(vendedor, "ventas", "pedidos_venta", "DELETE")).toBe(false);
    expect(canAccess(vendedor, "catalogo", "productos", "INSERT")).toBe(false);
    expect(canAccess(vendedor, "identidad", "usuarios", "SELECT")).toBe(false);

    const modules = getVisibleNavModules(vendedor).map((m) => m.id);
    expect(modules).toEqual(
      expect.arrayContaining(["dashboard", "ventas", "terceros", "catalogo", "inventarios"])
    );
    expect(modules).not.toContain("compras");
    expect(modules).not.toContain("admin-usuarios");
    expect(modules).not.toContain("admin-roles");
  });

  it("AUDITOR ve auditoría y reportes en solo lectura", () => {
    const auditor = {
      rol: "AUDITOR",
      politicas: {
        esquemas: {
          reportes: "LECTURA",
          ventas: "LECTURA",
          inventarios: "LECTURA",
          compras: "LECTURA",
        },
        tablas: {
          "identidad.auditoria_accesos": {
            select: true,
            insert: false,
            update: false,
            delete: false,
          },
        },
      } as PoliticasRBAC,
    };

    expect(canAccess(auditor, "identidad", "auditoria_accesos", "SELECT")).toBe(true);
    expect(canAccess(auditor, "identidad", "auditoria_accesos", "DELETE")).toBe(false);
    expect(canAccess(auditor, "identidad", "usuarios", "SELECT")).toBe(false);

    const modules = getVisibleNavModules(auditor).map((m) => m.id);
    expect(modules).toContain("admin-auditoria");
    expect(modules).toContain("reportes");
    expect(modules).not.toContain("admin-usuarios");
  });

  it("RESPONSABLE_INVENTARIO, RESPONSABLE_COMPRAS, COORDINADOR_TRANSPORTE y GERENCIA filtran módulos correctamente", () => {
    const respInv = {
      rol: "RESPONSABLE_INVENTARIO",
      politicas: {
        esquemas: { inventarios: "LECTURA_ESCRITURA", catalogo: "LECTURA", infraestructura: "LECTURA" },
        tablas: {},
      } as PoliticasRBAC,
    };
    expect(getVisibleNavModules(respInv).map((m) => m.id)).toEqual([
      "dashboard",
      "catalogo",
      "inventarios",
      "infraestructura",
    ]);

    const respCompras = {
      rol: "RESPONSABLE_COMPRAS",
      politicas: {
        esquemas: { compras: "LECTURA_ESCRITURA", catalogo: "LECTURA", terceros: "LECTURA" },
        tablas: {},
      } as PoliticasRBAC,
    };
    expect(getVisibleNavModules(respCompras).map((m) => m.id)).toEqual([
      "dashboard",
      "terceros",
      "catalogo",
      "compras",
    ]);

    const transporte = {
      rol: "COORDINADOR_TRANSPORTE",
      politicas: {
        esquemas: { transporte: "LECTURA_ESCRITURA", infraestructura: "LECTURA", ventas: "LECTURA" },
        tablas: {},
      } as PoliticasRBAC,
    };
    expect(getVisibleNavModules(transporte).map((m) => m.id)).toEqual([
      "dashboard",
      "ventas",
      "transporte",
      "infraestructura",
    ]);

    const gerencia = {
      rol: "GERENCIA",
      politicas: {
        esquemas: { reportes: "LECTURA", ventas: "LECTURA", inventarios: "LECTURA", compras: "LECTURA" },
        tablas: {},
      } as PoliticasRBAC,
    };
    expect(getVisibleNavModules(gerencia).map((m) => m.id)).toContain("reportes");
    expect(getVisibleNavModules(gerencia).map((m) => m.id)).not.toContain("admin-roles");
  });
});

describe("apiClient single-flight refresh mutex", () => {
  beforeEach(() => {
    setAccessToken("expired-token");
    vi.restoreAllMocks();
  });

  it("ejecuta un solo refresh ante múltiples 401 concurrentes y reintenta todas las peticiones", async () => {
    let refreshCalls = 0;

    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.endsWith("/identidad/api/v1/auth/refresh/")) {
        refreshCalls += 1;
        await new Promise((r) => setTimeout(r, 15));
        return new Response(
          JSON.stringify({
            access_token: "fresh-token",
            token_type: "Bearer",
            expires_in_hours: 1,
            tenant_id: "default-tenant",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }

      const authHeader = (init?.headers as Record<string, string>)?.Authorization;
      if (authHeader === "Bearer fresh-token") {
        return new Response(JSON.stringify({ ok: true, url }), { status: 200 });
      }
      return new Response(JSON.stringify({ detail: "Expired" }), { status: 401 });
    });

    vi.stubGlobal("fetch", fetchMock);

    const [r1, r2, r3] = await Promise.all([
      apiRequest<{ ok: boolean }>("/ventas/api/v1/pedidos/"),
      apiRequest<{ ok: boolean }>("/catalogo/api/v1/productos/"),
      apiRequest<{ ok: boolean }>("/inventarios/api/v1/stock/"),
    ]);

    expect(refreshCalls).toBe(1);
    expect(r1.ok).toBe(true);
    expect(r2.ok).toBe(true);
    expect(r3.ok).toBe(true);
  });
});
