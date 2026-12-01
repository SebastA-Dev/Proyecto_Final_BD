import { Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { ProtectedRoute } from "./components/ProtectedRoute";
import { ForbiddenPage } from "./pages/errors/ForbiddenPage";
import { NotFoundPage } from "./pages/errors/NotFoundPage";
import { AuditLogPage } from "./pages/private/admin/AuditLogPage";
import { RolesAdminPage } from "./pages/private/admin/RolesAdminPage";
import { UsersAdminPage } from "./pages/private/admin/UsersAdminPage";
import { CatalogPage } from "./pages/private/operations/CatalogPage";
import { InfrastructurePage } from "./pages/private/operations/InfrastructurePage";
import { InventoryPage } from "./pages/private/operations/InventoryPage";
import { PurchasesPage } from "./pages/private/operations/PurchasesPage";
import { SalesPage } from "./pages/private/operations/SalesPage";
import { TercerosPage } from "./pages/private/operations/TercerosPage";
import { TransportPage } from "./pages/private/operations/TransportPage";
import { DashboardPage } from "./pages/private/DashboardPage";
import { ProfilePage } from "./pages/private/ProfilePage";
import { ReportsPage } from "./pages/private/ReportsPage";
import { ForgotPasswordPage } from "./pages/public/ForgotPasswordPage";
import { LoginPage } from "./pages/public/LoginPage";
import { ResetPasswordPage } from "./pages/public/ResetPasswordPage";

export function App() {
  return (
    <Routes>
      {/* Rutas públicas */}
      <Route path="/login" element={<LoginPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />
      <Route path="/403" element={<ForbiddenPage />} />
      <Route path="/404" element={<NotFoundPage />} />

      {/* Rutas privadas dentro del AppShell */}
      <Route
        element={
          <ProtectedRoute>
            <AppShell />
          </ProtectedRoute>
        }
      >
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/perfil" element={<ProfilePage />} />

        {/* Administración (Fase 4) */}
        <Route
          path="/admin/usuarios"
          element={
            <ProtectedRoute access={{ esquema: "identidad", tabla: "usuarios", accion: "SELECT" }}>
              <UsersAdminPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/roles"
          element={
            <ProtectedRoute access={{ esquema: "identidad", tabla: "roles", accion: "SELECT" }}>
              <RolesAdminPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/auditoria"
          element={
            <ProtectedRoute
              access={{ esquema: "identidad", tabla: "auditoria_accesos", accion: "SELECT" }}
            >
              <AuditLogPage />
            </ProtectedRoute>
          }
        />

        {/* Módulos operativos (Fase 5) */}
        <Route
          path="/ventas"
          element={
            <ProtectedRoute access={{ esquema: "ventas", tabla: "pedidos_venta", accion: "SELECT" }}>
              <SalesPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/terceros"
          element={
            <ProtectedRoute access={{ esquema: "terceros", tabla: "clientes", accion: "SELECT" }}>
              <TercerosPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/catalogo"
          element={
            <ProtectedRoute access={{ esquema: "catalogo", tabla: "productos", accion: "SELECT" }}>
              <CatalogPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/inventarios"
          element={
            <ProtectedRoute
              access={{ esquema: "inventarios", tabla: "inventarios", accion: "SELECT" }}
            >
              <InventoryPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/compras"
          element={
            <ProtectedRoute
              access={{ esquema: "compras", tabla: "ordenes_compra", accion: "SELECT" }}
            >
              <PurchasesPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/transporte"
          element={
            <ProtectedRoute
              access={{ esquema: "transporte", tabla: "despachos_transporte", accion: "SELECT" }}
            >
              <TransportPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/infraestructura"
          element={
            <ProtectedRoute
              access={{ esquema: "infraestructura", tabla: "sedes", accion: "SELECT" }}
            >
              <InfrastructurePage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/reportes"
          element={
            <ProtectedRoute
              anyOf={[
                { esquema: "reportes", tabla: "vw_ventas", accion: "SELECT" },
                { esquema: "reportes", tabla: "vw_inventarios", accion: "SELECT" },
              ]}
            >
              <ReportsPage />
            </ProtectedRoute>
          }
        />
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}

export default App;
