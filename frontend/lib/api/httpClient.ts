export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

const TOKEN_STORAGE_KEY = "prism_auth_token";
const USER_STORAGE_KEY = "prism_user";
const SESSION_HINT_COOKIE = "prism_has_session";

export class ApiError extends Error {
  status: number;
  detail: unknown;

  constructor(message: string, status: number, detail: unknown = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

/**
 * Encapsulated HTTP client handling JWT injection, HttpOnly cookie credentials,
 * single-flight 401 token refresh, authenticated SSE streams, and binary blobs.
 */
class ApiClient {
  private refreshPromise: Promise<string | null> | null = null;

  private setSessionHintCookie(active: boolean): void {
    if (typeof document === "undefined") return;
    if (active) {
      document.cookie = `${SESSION_HINT_COOKIE}=1; Path=/; Max-Age=1209600; SameSite=Lax`;
    } else {
      document.cookie = `${SESSION_HINT_COOKIE}=; Path=/; Max-Age=0; SameSite=Lax`;
    }
  }

  getToken(): string | null {
    if (typeof window === "undefined") return null;
    return localStorage.getItem(TOKEN_STORAGE_KEY);
  }

  setSession(accessToken: string, user?: unknown): void {
    if (typeof window === "undefined") return;
    localStorage.setItem(TOKEN_STORAGE_KEY, accessToken);
    if (user !== undefined) {
      localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
    }
    this.setSessionHintCookie(true);
  }

  clearSession(): void {
    if (typeof window === "undefined") return;
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    localStorage.removeItem(USER_STORAGE_KEY);
    this.setSessionHintCookie(false);
  }

  getStoredUser<T>(): T | null {
    if (typeof window === "undefined") return null;
    const raw = localStorage.getItem(USER_STORAGE_KEY);
    if (!raw) return null;
    try {
      return JSON.parse(raw) as T;
    } catch {
      return null;
    }
  }

  private async tryRefreshToken(): Promise<string | null> {
    if (this.refreshPromise) return this.refreshPromise;

    this.refreshPromise = (async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/auth/refresh`, {
          method: "POST",
          credentials: "include",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({}),
        });
        if (!res.ok) {
          this.clearSession();
          return null;
        }
        const data = await res.json();
        if (data?.access_token) {
          this.setSession(data.access_token, data.user);
          return data.access_token as string;
        }
        return null;
      } catch {
        return null;
      } finally {
        this.refreshPromise = null;
      }
    })();

    return this.refreshPromise;
  }

  private async executeFetch(path: string, init: RequestInit, retryAuth = true): Promise<Response> {
    const headers = new Headers(init.headers || {});
    const token = this.getToken();
    if (token && !headers.has("Authorization")) {
      headers.set("Authorization", `Bearer ${token}`);
    }
    if (
      init.body !== undefined &&
      !(init.body instanceof FormData) &&
      !headers.has("Content-Type")
    ) {
      headers.set("Content-Type", "application/json");
    }

    const method = (init.method || "GET").toUpperCase();
    const allowColdStartRetry = method === "GET" && !path.endsWith("/events");
    let res = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers,
      credentials: "include",
    });

    // Smooth over Render Free 30-60s cold-start wake-up responses on idempotent GETs
    if (allowColdStartRetry) {
      for (let attempt = 0; attempt < 2 && (res.status === 502 || res.status === 503 || res.status === 504); attempt++) {
        if (init.signal?.aborted) break;
        await new Promise((resolve) => setTimeout(resolve, 1500 * (attempt + 1)));
        if (init.signal?.aborted) break;
        res = await fetch(`${API_BASE_URL}${path}`, {
          ...init,
          headers,
          credentials: "include",
        });
      }
    }

    if (res.status === 401 && retryAuth && !path.startsWith("/auth/")) {
      const nextToken = await this.tryRefreshToken();
      if (nextToken) {
        headers.set("Authorization", `Bearer ${nextToken}`);
        return fetch(`${API_BASE_URL}${path}`, {
          ...init,
          headers,
          credentials: "include",
        });
      }
    }

    return res;
  }

  private async parseError(res: Response): Promise<ApiError> {
    const body = await res.json().catch(() => ({}));
    const detail = body?.detail;
    const message =
      typeof detail === "string"
        ? detail
        : detail?.message || `Request failed with status ${res.status}`;
    return new ApiError(message, res.status, detail);
  }

  async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const res = await this.executeFetch(path, init);
    if (!res.ok) {
      throw await this.parseError(res);
    }
    if (res.status === 204) {
      return undefined as T;
    }
    return (await res.json()) as T;
  }

  async openStream(path: string, signal?: AbortSignal): Promise<Response> {
    const res = await this.executeFetch(path, {
      method: "GET",
      headers: { Accept: "text/event-stream" },
      signal,
    });
    if (!res.ok || !res.body) {
      throw await this.parseError(res);
    }
    return res;
  }

  async fetchBlob(path: string, signal?: AbortSignal): Promise<Blob> {
    const res = await this.executeFetch(path, { method: "GET", signal });
    if (!res.ok) {
      throw await this.parseError(res);
    }
    return res.blob();
  }

  async downloadBlob(path: string): Promise<{ blob: Blob; filename: string }> {
    const res = await this.executeFetch(path, { method: "GET" });
    if (!res.ok) {
      throw await this.parseError(res);
    }
    const disposition = res.headers.get("Content-Disposition") || "";
    const match = disposition.match(/filename="([^"]+)"/);
    const filename = match ? match[1] : "download";
    return { blob: await res.blob(), filename };
  }
}

export const apiClient = new ApiClient();