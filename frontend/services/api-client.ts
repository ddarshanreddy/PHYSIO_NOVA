import { ApiResponse } from "@/types";

/**
 * Centralized API client for the PHYSIO_NOVA frontend.
 *
 * - Base URLs come exclusively from environment variables (never hardcoded
 *   in components).
 * - Cookie-based sessions: `credentials: "include"` so the FastAPI backend
 *   can issue/refresh httpOnly JWT cookies. No tokens are ever stored in
 *   JS-accessible storage by this client.
 * - Global timeout, structured error parsing, and a session-expiry broadcast
 *   consumed by the auth store (see store/use-auth-store.ts).
 */

/** REST base URL, e.g. http://localhost:8000/api/v1 */
export const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1"
).replace(/\/+$/, "");

/** WebSocket base URL, e.g. ws://localhost:8000/ws */
export const WS_BASE_URL = (
  process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000/ws"
).replace(/\/+$/, "");

/**
 * Demo mode keeps the frontend on bundled mock data so the UI can run
 * without the backend. Set NEXT_PUBLIC_DEMO_MODE=false once the FastAPI
 * backend is available to switch every service to live HTTP calls.
 */
export const DEMO_MODE = process.env.NEXT_PUBLIC_DEMO_MODE !== "false";

/** Browser event fired when the API reports an invalid/expired session (HTTP 401). */
export const SESSION_EXPIRED_EVENT = "physionova:session-expired";

const DEFAULT_TIMEOUT_MS = 15_000;

export class ApiError extends Error {
  statusCode: number;
  data?: unknown;

  constructor(message: string, statusCode: number, data?: unknown) {
    super(message);
    this.name = "ApiError";
    this.statusCode = statusCode;
    this.data = data;
  }
}

export interface ApiClientOptions extends RequestInit {
  /** Per-request timeout in milliseconds (default 15s). */
  timeoutMs?: number;
  /**
   * Suppress the global session-expiry broadcast. Used by authentication
   * endpoints where a 401 means "bad credentials", not "expired session".
   */
  skipAuthExpiry?: boolean;
}

function extractErrorMessage(payload: unknown, fallback: string): string {
  if (payload && typeof payload === "object") {
    const record = payload as Record<string, unknown>;
    if (typeof record.detail === "string") return record.detail;
    if (Array.isArray(record.detail)) {
      // FastAPI validation error list
      return record.detail
        .map((item) =>
          item && typeof item === "object" && "msg" in item
            ? String((item as Record<string, unknown>).msg)
            : String(item)
        )
        .join("; ");
    }
    if (typeof record.message === "string") return record.message;
    if (typeof record.error === "string") return record.error;
  }
  return fallback;
}

function broadcastSessionExpired(): void {
  if (typeof window === "undefined") return;
  window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
}

/**
 * Performs an authenticated JSON request against the backend.
 *
 * @param endpoint Path relative to API_BASE_URL (e.g. "/auth/login").
 * @returns The unwrapped `ApiResponse<T>` envelope on success.
 * @throws {ApiError} with a human-readable message, HTTP status and raw payload.
 */
export async function apiClient<T>(
  endpoint: string,
  options: ApiClientOptions = {}
): Promise<ApiResponse<T>> {
  const { timeoutMs = DEFAULT_TIMEOUT_MS, skipAuthExpiry = false, headers, ...rest } = options;
  const path = endpoint.startsWith("/") ? endpoint : `/${endpoint}`;
  const url = `${API_BASE_URL}${path}`;

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(url, {
      ...rest,
      credentials: "include",
      signal: controller.signal,
      headers: {
        "Content-Type": "application/json",
        ...headers,
      },
    });

    // Session invalid/expired: notify the auth store so guards can redirect.
    if (response.status === 401 && !skipAuthExpiry && !path.startsWith("/auth/login")) {
      broadcastSessionExpired();
    }

    if (!response.ok) {
      let payload: unknown;
      try {
        payload = await response.json();
      } catch {
        payload = undefined;
      }
      const message = extractErrorMessage(
        payload,
        `Request failed (${response.status} ${response.statusText})`
      );
      throw new ApiError(message, response.status, payload);
    }

    if (response.status === 204) {
      return {
        data: undefined as T,
        success: true,
        timestamp: new Date().toISOString(),
      };
    }

    try {
      return (await response.json()) as ApiResponse<T>;
    } catch {
      throw new ApiError("Malformed server response (invalid JSON)", 500);
    }
  } catch (error: unknown) {
    if (error instanceof ApiError) throw error;
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new ApiError(`Request timed out after ${timeoutMs}ms`, 408);
    }
    const message = error instanceof Error ? error.message : "Network error occurred";
    throw new ApiError(message, 0);
  } finally {
    clearTimeout(timer);
  }
}
