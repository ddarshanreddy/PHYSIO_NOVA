import { User, UserRole } from "@/types";
import { MOCK_DOCTOR, MOCK_PATIENTS } from "@/data/mock-data";
import { apiClient, ApiError, DEMO_MODE } from "./api-client";

/**
 * Modular authentication service.
 *
 * Two interchangeable modes:
 *  - DEMO_MODE=true  (default): bundled mock identities, no network calls.
 *  - DEMO_MODE=false: real HTTP calls to the FastAPI backend using the
 *    contract documented in docs/api/frontend-api-contract.md.
 *
 * Session strategy (live mode): the backend issues short-lived JWTs as
 * httpOnly, SameSite cookies. Tokens are never readable from JavaScript and
 * are never persisted in localStorage. The client only keeps a non-sensitive
 * demo-session hint (role + user id + expiry) while running in demo mode.
 */

// ---------------------------------------------------------------------------
// Request / response contracts (mirrors docs/api/frontend-api-contract.md)
// ---------------------------------------------------------------------------

export interface LoginOptions {
  /** Demo-only role hint; live mode derives the role from backend credentials. */
  demoRole?: Exclude<UserRole, "guest">;
  rememberMe?: boolean;
}

export interface LoginResponse {
  user: User;
  /** Seconds until session expiry (informational; cookie is authoritative). */
  expiresIn?: number;
}

export interface RegisterPatientRequest {
  fullName: string;
  email: string;
  password: string;
  phone: string;
  age: number;
  gender?: string;
  emergencyContact: string;
  medicalHistoryNotes?: string;
  disclaimerAccepted: boolean;
}

export interface RegisterDoctorRequest {
  fullName: string;
  email: string;
  password: string;
  phone: string;
  qualification: string;
  registrationNumber: string;
  specialization: string;
  experienceYears: number;
  clinicName: string;
  disclaimerAccepted: boolean;
}

export interface RegistrationResponse {
  /** Returned when the backend establishes a session immediately. */
  user: User | null;
  message: string;
}

export interface PasswordResetRequest {
  email: string;
}

export interface ResetPasswordRequest {
  token: string;
  newPassword: string;
}

export interface PasswordResetResponse {
  success: boolean;
  message: string;
}

export interface AuthUserResponse {
  user: User;
  expiresIn?: number;
}

/**
 * Non-sensitive demo session hint persisted in localStorage so a page reload
 * restores the preview session. Contains NO tokens, passwords or PII beyond
 * an opaque id/role — and is ignored entirely when DEMO_MODE=false.
 */
export interface SessionMeta {
  userId: string;
  role: Exclude<UserRole, "guest">;
  expiresAt: string;
}

// ---------------------------------------------------------------------------
// Demo helpers
// ---------------------------------------------------------------------------

const SESSION_STORAGE_KEY = "physionova.session";
const DEMO_TTL_DEFAULT_MS = 12 * 60 * 60 * 1000; // 12h
const DEMO_TTL_REMEMBER_MS = 7 * 24 * 60 * 60 * 1000; // 7d

const DEMO_ADMIN_USER: User = {
  id: "admin-1",
  email: "admin@physionova.health",
  fullName: "Platform Administrator",
  role: "admin",
  createdAt: "2023-01-01T00:00:00Z",
};

/** Resolves the bundled demo identity for a role (demo mode only). */
export function getDemoUserForRole(role: UserRole): User | null {
  if (role === "doctor") return MOCK_DOCTOR;
  if (role === "patient") return MOCK_PATIENTS[0];
  if (role === "admin") return DEMO_ADMIN_USER;
  return null;
}

function delay(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function readSessionMeta(): SessionMeta | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(SESSION_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as SessionMeta;
    if (!parsed?.userId || !parsed?.role || !parsed?.expiresAt) return null;
    if (new Date(parsed.expiresAt).getTime() <= Date.now()) {
      window.localStorage.removeItem(SESSION_STORAGE_KEY);
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}

function writeSessionMeta(meta: SessionMeta): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(SESSION_STORAGE_KEY, JSON.stringify(meta));
  } catch {
    // Storage unavailable (private mode) — session simply won't survive reloads.
  }
}

function clearSessionMeta(): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.removeItem(SESSION_STORAGE_KEY);
  } catch {
    // Ignore.
  }
}

/**
 * Persists the demo session hint after a demo-mode login/role switch.
 * No-op when DEMO_MODE=false (live sessions live in httpOnly cookies).
 */
export function persistDemoSession(user: User): void {
  if (!DEMO_MODE || user.role === "guest") return;
  writeSessionMeta({
    userId: user.id,
    role: user.role,
    expiresAt: new Date(Date.now() + DEMO_TTL_DEFAULT_MS).toISOString(),
  });
}

// ---------------------------------------------------------------------------
// Service
// ---------------------------------------------------------------------------

export const authService = {
  /**
   * Authenticates a user.
   * Live: POST /auth/login — backend sets httpOnly JWT cookies and returns the user.
   * Demo: resolves the selected preview identity and persists a session hint.
   */
  async login(email: string, password: string, options: LoginOptions = {}): Promise<LoginResponse> {
    if (DEMO_MODE) {
      await delay(600);
      const requestedRole = options.demoRole ?? "doctor";
      const user = getDemoUserForRole(requestedRole);
      if (!user || user.role === "guest") throw new ApiError("Unknown demo role", 400);
      const ttl = options.rememberMe ? DEMO_TTL_REMEMBER_MS : DEMO_TTL_DEFAULT_MS;
      writeSessionMeta({
        userId: user.id,
        role: user.role,
        expiresAt: new Date(Date.now() + ttl).toISOString(),
      });
      return { user, expiresIn: Math.round(ttl / 1000) };
    }

    const response = await apiClient<AuthUserResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
      skipAuthExpiry: true,
    });
    const user = response.data?.user;
    if (!user) throw new ApiError("Malformed login response from server", 500);
    return { user, expiresIn: response.data.expiresIn };
  },

  /** Registers a patient. Live: POST /auth/register/patient. */
  async registerPatient(payload: RegisterPatientRequest): Promise<RegistrationResponse> {
    if (!payload.disclaimerAccepted) {
      throw new ApiError("Medical disclaimer must be accepted", 400);
    }

    if (DEMO_MODE) {
      await delay(700);
      return {
        user: {
          id: `pat-${Date.now()}`,
          email: payload.email,
          fullName: payload.fullName,
          role: "patient",
          phone: payload.phone,
          createdAt: new Date().toISOString(),
        },
        message: "Patient account created successfully (Frontend Demo Mode)",
      };
    }

    const response = await apiClient<AuthUserResponse>("/auth/register/patient", {
      method: "POST",
      body: JSON.stringify(payload),
      skipAuthExpiry: true,
    });
    return {
      user: response.data?.user ?? null,
      message: response.message ?? "Patient account registered",
    };
  },

  /** Registers a doctor. Live: POST /auth/register/doctor (admin verification required). */
  async registerDoctor(payload: RegisterDoctorRequest): Promise<RegistrationResponse> {
    if (!payload.disclaimerAccepted) {
      throw new ApiError("Medical disclaimer must be accepted", 400);
    }

    if (DEMO_MODE) {
      await delay(700);
      return {
        user: {
          id: `doc-${Date.now()}`,
          email: payload.email,
          fullName: payload.fullName,
          role: "doctor",
          phone: payload.phone,
          createdAt: new Date().toISOString(),
        },
        message: "Doctor registration submitted for verification (Frontend Demo Mode)",
      };
    }

    const response = await apiClient<AuthUserResponse>("/auth/register/doctor", {
      method: "POST",
      body: JSON.stringify(payload),
      skipAuthExpiry: true,
    });
    return {
      user: response.data?.user ?? null,
      message: response.message ?? "Doctor registration submitted for verification",
    };
  },

  /**
   * Ends the current session.
   * Live: POST /auth/logout invalidates the cookie server-side; local state is
   * always cleared regardless of the API result.
   */
  async logout(): Promise<void> {
    if (DEMO_MODE) {
      clearSessionMeta();
      return;
    }
    try {
      await apiClient<void>("/auth/logout", {
        method: "POST",
        skipAuthExpiry: true,
      });
    } catch {
      // Best-effort: clear local session even if the network call fails.
    } finally {
      clearSessionMeta();
    }
  },

  /**
   * Resolves the currently authenticated user.
   * Demo: restores from the persisted session hint (validated for expiry).
   * Live: GET /auth/me using the httpOnly cookie; returns null when unauthenticated.
   */
  async getCurrentUser(): Promise<User | null> {
    if (DEMO_MODE) {
      const meta = readSessionMeta();
      if (!meta) return null;
      return getDemoUserForRole(meta.role);
    }

    try {
      const response = await apiClient<AuthUserResponse>("/auth/me", {
        skipAuthExpiry: true,
      });
      return response.data?.user ?? null;
    } catch (error) {
      if (error instanceof ApiError && (error.statusCode === 401 || error.statusCode === 403)) {
        return null;
      }
      throw error;
    }
  },

  /**
   * Extends the current session.
   * Live: POST /auth/refresh rotates the cookie; returns the refreshed user.
   */
  async refreshSession(): Promise<User | null> {
    if (DEMO_MODE) {
      const meta = readSessionMeta();
      if (!meta) return null;
      writeSessionMeta({ ...meta, expiresAt: new Date(Date.now() + DEMO_TTL_DEFAULT_MS).toISOString() });
      return getDemoUserForRole(meta.role);
    }

    try {
      const response = await apiClient<AuthUserResponse>("/auth/refresh", {
        method: "POST",
        skipAuthExpiry: true,
      });
      return response.data?.user ?? null;
    } catch (error) {
      if (error instanceof ApiError && (error.statusCode === 401 || error.statusCode === 403)) {
        return null;
      }
      throw error;
    }
  },

  /** Requests a password reset email. Live: POST /auth/forgot-password. */
  async requestPasswordReset(email: string): Promise<PasswordResetResponse> {
    if (DEMO_MODE) {
      await delay(600);
      return {
        success: true,
        message: `Password reset instructions have been dispatched to ${email}`,
      };
    }

    const response = await apiClient<void>("/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email } satisfies PasswordResetRequest),
      skipAuthExpiry: true,
    });
    return {
      success: response.success,
      message: response.message ?? "Password reset instructions have been dispatched",
    };
  },

  /** Completes a password reset with a one-time token. Live: POST /auth/reset-password. */
  async resetPassword(payload: ResetPasswordRequest): Promise<PasswordResetResponse> {
    if (DEMO_MODE) {
      await delay(600);
      return { success: true, message: "Password updated successfully (Frontend Demo Mode)" };
    }

    const response = await apiClient<void>("/auth/reset-password", {
      method: "POST",
      body: JSON.stringify(payload),
      skipAuthExpiry: true,
    });
    return {
      success: response.success,
      message: response.message ?? "Password updated successfully",
    };
  },

  /** Backwards-compatible alias used by the forgot-password page. */
  async forgotPassword(email: string): Promise<PasswordResetResponse> {
    return authService.requestPasswordReset(email);
  },
};
