import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import {
  apiRequest,
  refreshAccessToken,
  registerAuthHandlers,
  setAccessToken,
  setTenantId,
} from "../lib/apiClient";
import type { TokenResponse, UserProfile } from "../types/auth";
import { useToast } from "../components/ToastProvider";

interface LoginPayload {
  nombre_usuario: string;
  password: string;
  tenant_id?: string;
}

interface AuthContextValue {
  user: UserProfile | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  sessionExpiredNotice: boolean;
  clearSessionExpiredNotice: () => void;
  login: (payload: LoginPayload) => Promise<void>;
  logout: () => Promise<void>;
  logoutAll: () => Promise<void>;
  refreshProfile: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

const AUTH_CHANNEL = "empresa_auth_channel";
const LOGOUT_STORAGE_KEY = "empresa_logout_sync";

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [sessionExpiredNotice, setSessionExpiredNotice] = useState(false);
  const { notify } = useToast();

  const fetchProfile = useCallback(async () => {
    const profile = await apiRequest<UserProfile>("/identidad/api/v1/auth/me/");
    setUser(profile);
    if (profile.tenant_id) setTenantId(profile.tenant_id);
  }, []);

  const clearLocalSession = useCallback((expired = false) => {
    setAccessToken(null);
    setUser(null);
    if (expired) {
      setSessionExpiredNotice(true);
    }
  }, []);

  useEffect(() => {
    registerAuthHandlers({
      onSessionExpired: () => {
        clearLocalSession(true);
      },
      onForbidden: (msg) => {
        notify(msg || "No tienes permisos para realizar esta acción.", "error");
      },
    });
  }, [clearLocalSession, notify]);

  // Sincronización de cierre de sesión entre pestañas
  useEffect(() => {
    let channel: BroadcastChannel | null = null;
    if (typeof BroadcastChannel !== "undefined") {
      channel = new BroadcastChannel(AUTH_CHANNEL);
      channel.onmessage = (ev) => {
        if (ev.data === "LOGOUT") {
          clearLocalSession(false);
        }
      };
    }

    const onStorage = (ev: StorageEvent) => {
      if (ev.key === LOGOUT_STORAGE_KEY) {
        clearLocalSession(false);
      }
    };
    window.addEventListener("storage", onStorage);

    return () => {
      channel?.close();
      window.removeEventListener("storage", onStorage);
    };
  }, [clearLocalSession]);

  // Hidratación inicial mediante cookie HttpOnly refresh_token
  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const token = await refreshAccessToken();
        if (token && active) {
          await fetchProfile();
        }
      } catch {
        if (active) clearLocalSession(false);
      } finally {
        if (active) setIsLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [clearLocalSession, fetchProfile]);

  const broadcastLogout = () => {
    if (typeof BroadcastChannel !== "undefined") {
      const ch = new BroadcastChannel(AUTH_CHANNEL);
      ch.postMessage("LOGOUT");
      ch.close();
    }
    try {
      localStorage.setItem(LOGOUT_STORAGE_KEY, String(Date.now()));
    } catch {
      // Ignorar si storage no está disponible
    }
  };

  const login = useCallback(
    async (payload: LoginPayload) => {
      const tenant = payload.tenant_id?.trim() || "default-tenant";
      setTenantId(tenant);
      const tokenResp = await apiRequest<TokenResponse>("/identidad/api/v1/auth/login/", {
        method: "POST",
        skipAuthRefresh: true,
        body: {
          nombre_usuario: payload.nombre_usuario.trim(),
          password: payload.password,
          tenant_id: tenant,
        },
      });
      setAccessToken(tokenResp.access_token);
      setTenantId(tokenResp.tenant_id || tenant);
      setSessionExpiredNotice(false);
      await fetchProfile();
    },
    [fetchProfile]
  );

  const logout = useCallback(async () => {
    try {
      await apiRequest("/identidad/api/v1/auth/logout/", {
        method: "POST",
        skipAuthRefresh: true,
        body: {},
      });
    } catch {
      // Limpiar sesión local incluso si falla la red
    } finally {
      clearLocalSession(false);
      broadcastLogout();
    }
  }, [clearLocalSession]);

  const logoutAll = useCallback(async () => {
    try {
      await apiRequest("/identidad/api/v1/auth/logout-all/", {
        method: "POST",
        body: {},
      });
    } finally {
      clearLocalSession(false);
      broadcastLogout();
    }
  }, [clearLocalSession]);

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: Boolean(user),
        isLoading,
        sessionExpiredNotice,
        clearSessionExpiredNotice: () => setSessionExpiredNotice(false),
        login,
        logout,
        logoutAll,
        refreshProfile: fetchProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth debe utilizarse dentro de AuthProvider.");
  }
  return ctx;
}
