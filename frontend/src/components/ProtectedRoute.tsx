import React from "react";
import { Navigate, useLocation } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { canAccessRule, type AccessRule } from "../lib/rbac";
import { ForbiddenPage } from "../pages/errors/ForbiddenPage";

interface ProtectedRouteProps {
  children: React.ReactNode;
  access?: AccessRule;
  anyOf?: AccessRule[];
}

export function ProtectedRoute({ children, access, anyOf }: ProtectedRouteProps) {
  const { user, isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-950 text-slate-200 flex items-center justify-center">
        <div className="flex flex-col items-center gap-3">
          <Loader2 className="h-7 w-7 animate-spin text-blue-500" />
          <p className="text-sm text-slate-400">Verificando sesión corporativa...</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated || !user) {
    const next = encodeURIComponent(`${location.pathname}${location.search}`);
    return <Navigate to={`/login?next=${next}`} replace />;
  }

  if ((access || (anyOf && anyOf.length > 0)) && !canAccessRule(user, access, anyOf)) {
    return <ForbiddenPage />;
  }

  return <>{children}</>;
}
