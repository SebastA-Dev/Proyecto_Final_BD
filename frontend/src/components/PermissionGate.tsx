import React from "react";
import { useAuth } from "../context/AuthContext";
import { canAccessRule, type AccessRule } from "../lib/rbac";

interface PermissionGateProps {
  access?: AccessRule;
  anyOf?: AccessRule[];
  fallback?: React.ReactNode;
  children: React.ReactNode;
}

export function PermissionGate({
  access,
  anyOf,
  fallback = null,
  children,
}: PermissionGateProps) {
  const { user } = useAuth();

  if (!canAccessRule(user, access, anyOf)) {
    return <>{fallback}</>;
  }

  return <>{children}</>;
}
