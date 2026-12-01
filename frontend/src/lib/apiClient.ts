import type { TokenResponse } from "../types/auth";

export class HttpError extends Error {
  status: number;
  details: unknown;

  constructor(status: number, message: string, details?: unknown) {
    super(message);
    this.name = "HttpError";
    this.status = status;
    this.details = details;
  }
}

let inMemoryAccessToken: string | null = null;
let currentTenantId = "default-tenant";
let refreshPromise: Promise<string | null> | null = null;
let onSessionExpiredCallback: (() => void) | null = null;
let onForbiddenCallback: ((message: string) => void) | null = null;

export function setAccessToken(token: string | null): void {
  inMemoryAccessToken = token;
}

export function getAccessToken(): string | null {
  return inMemoryAccessToken;
}

export function setTenantId(tenantId: string): void {
  currentTenantId = tenantId || "default-tenant";
}

export function getTenantId(): string {
  return currentTenantId;
}

export function registerAuthHandlers(handlers: {
  onSessionExpired?: () => void;
  onForbidden?: (message: string) => void;
}): void {
  onSessionExpiredCallback = handlers.onSessionExpired ?? null;
  onForbiddenCallback = handlers.onForbidden ?? null;
}

function extractErrorMessage(payload: unknown, fallbackStatus: number): string {
  if (payload && typeof payload === "object") {
    const record = payload as Record<string, unknown>;
    if (typeof record.error === "string") return record.error;
    if (typeof record.detail === "string") return record.detail;
    const firstKey = Object.keys(record)[0];
    if (firstKey && Array.isArray(record[firstKey]) && record[firstKey].length > 0) {
      return `${firstKey}: ${String(record[firstKey][0])}`;
    }
  }
  if (typeof payload === "string" && payload.trim()) return payload;
  return `Error HTTP ${fallbackStatus}`;
}

export async function refreshAccessToken(): Promise<string | null> {
  if (refreshPromise) return refreshPromise;

  refreshPromise = (async () => {
    try {
      const resp = await fetch("/identidad/api/v1/auth/refresh/", {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
          "X-Tenant-ID": currentTenantId,
        },
        body: JSON.stringify({}),
      });
      if (!resp.ok) {
        inMemoryAccessToken = null;
        return null;
      }
      const data = (await resp.json()) as TokenResponse;
      inMemoryAccessToken = data.access_token;
      if (data.tenant_id) currentTenantId = data.tenant_id;
      return data.access_token;
    } catch {
      inMemoryAccessToken = null;
      return null;
    } finally {
      refreshPromise = null;
    }
  })();

  return refreshPromise;
}

export interface ApiRequestOptions extends Omit<RequestInit, "body"> {
  body?: unknown;
  skipAuthRefresh?: boolean;
}

export async function apiRequest<T = unknown>(
  url: string,
  options: ApiRequestOptions = {}
): Promise<T> {
  const { body, headers: customHeaders, skipAuthRefresh = false, ...rest } = options;

  const makeHeaders = (token: string | null): Record<string, string> => {
    const hdrs: Record<string, string> = {
      Accept: "application/json",
      "X-Tenant-ID": currentTenantId,
      ...(customHeaders as Record<string, string> | undefined),
    };
    if (body !== undefined) {
      hdrs["Content-Type"] = "application/json";
    }
    if (token) {
      hdrs["Authorization"] = `Bearer ${token}`;
    }
    return hdrs;
  };

  const execute = (token: string | null) =>
    fetch(url, {
      ...rest,
      credentials: "include",
      headers: makeHeaders(token),
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });

  let resp = await execute(inMemoryAccessToken);

  if (resp.status === 401 && !skipAuthRefresh) {
    const newToken = await refreshAccessToken();
    if (newToken) {
      resp = await execute(newToken);
    } else {
      onSessionExpiredCallback?.();
    }
  }

  const text = await resp.text();
  let parsed: unknown = null;
  try {
    parsed = text ? JSON.parse(text) : null;
  } catch {
    parsed = text;
  }

  if (!resp.ok) {
    const message = extractErrorMessage(parsed, resp.status);
    if (resp.status === 403) {
      onForbiddenCallback?.(message);
    }
    throw new HttpError(resp.status, message, parsed);
  }

  return parsed as T;
}
