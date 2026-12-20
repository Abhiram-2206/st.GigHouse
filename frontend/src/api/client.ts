const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";
export const TOKEN_STORAGE_KEY = "stgighouse_access_token_v1";

export interface AuthTokenHeader {
  token?: string | null;
}

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

export function getStoredToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  _legacyActor?: unknown
): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };

  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), 45000);

  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
      signal: options.signal ?? controller.signal,
    });
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiError(
        504,
        "REQUEST_TIMEOUT",
        `Request timed out waiting for ${API_BASE}. Please try again.`
      );
    }
    throw new ApiError(
      0,
      "NETWORK_ERROR",
      `Cannot connect to backend API at ${API_BASE}. Make sure FastAPI is running on port 8000.`
    );
  } finally {
    window.clearTimeout(timeoutId);
  }

  if (!res.ok) {
    let code = "HTTP_ERROR";
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.error) {
        code = data.error.code || code;
        message = data.error.message || message;
      }
    } catch {
      // keep fallback message
    }
    throw new ApiError(res.status, code, message);
  }

  return res.json() as Promise<T>;
}
