import { create } from "zustand";
import { User, UserRole } from "@/types";
import { authService, getDemoUserForRole, persistDemoSession } from "@/services/auth.service";
import { SESSION_EXPIRED_EVENT } from "@/services/api-client";

/**
 * Global authentication state.
 *
 * SECURITY NOTE:
 * `currentRole` / `isAuthenticated` exist for *navigation UX only* (route
 * guards show loading states and redirect). They are trivially forgeable in
 * the browser and MUST NOT be treated as a security boundary — the FastAPI
 * backend authorizes every protected request independently using its own
 * session (see docs/api/frontend-api-contract.md).
 */

export type AuthStatus = "loading" | "authenticated" | "unauthenticated";

interface AuthState {
  /** Session resolution state: "loading" until initialize() completes. */
  status: AuthStatus;
  currentUser: User | null;
  currentRole: UserRole | null;
  isAuthenticated: boolean;
  /** True when the backend reported the session expired (HTTP 401 mid-use). */
  sessionExpired: boolean;

  /** Resolves the session exactly once (idempotent across concurrent callers). */
  initialize: () => Promise<void>;
  /** Establishes the client session after a successful login/registration. */
  loginWithUser: (user: User) => void;
  /** Demo-only quick login as a preview role. */
  loginAs: (role: UserRole) => void;
  /** Demo-only role preview switch. */
  switchRole: (role: UserRole) => void;
  /** Clears client session state (and invalidates the cookie server-side in live mode). */
  logout: () => Promise<void>;
  /** Invoked by the API client when the backend rejects the session (401). */
  handleSessionExpiry: () => void;
  clearSessionExpired: () => void;
}

/** Ensures initialize() runs only once for the lifetime of the app tab. */
let initializePromise: Promise<void> | null = null;

export const useAuthStore = create<AuthState>((set, get) => {
  const establishSession = (user: User) => {
    persistDemoSession(user);
    set({
      status: "authenticated",
      currentUser: user,
      currentRole: user.role,
      isAuthenticated: true,
      sessionExpired: false,
    });
  };

  const clearSession = (expired = false) => {
    set({
      status: "unauthenticated",
      currentUser: null,
      currentRole: null,
      isAuthenticated: false,
      sessionExpired: expired,
    });
  };

  return {
    status: "loading",
    currentUser: null,
    currentRole: null,
    isAuthenticated: false,
    sessionExpired: false,

    initialize: () => {
      if (!initializePromise) {
        initializePromise = (async () => {
          try {
            const user = await authService.getCurrentUser();
            if (user && user.role !== "guest") {
              establishSession(user);
            } else {
              clearSession();
            }
          } catch {
            // Backend unreachable / unexpected error: treat as signed out.
            clearSession();
          }
        })();
      }
      return initializePromise;
    },

    loginWithUser: (user) => {
      if (user.role === "guest") {
        clearSession();
        return;
      }
      establishSession(user);
    },

    loginAs: (role) => {
      const user = getDemoUserForRole(role);
      if (user) establishSession(user);
      else clearSession();
    },

    switchRole: (role) => {
      const user = getDemoUserForRole(role);
      if (user) establishSession(user);
      else clearSession();
    },

    logout: async () => {
      try {
        await authService.logout();
      } finally {
        clearSession();
      }
    },

    handleSessionExpiry: () => {
      // Only meaningful for a session that was actually active.
      if (get().status !== "authenticated") return;
      clearSession(true);
    },

    clearSessionExpired: () => set({ sessionExpired: false }),
  };
});

// Wire the API client's 401 broadcast into the store (browser only).
if (typeof window !== "undefined") {
  window.addEventListener(SESSION_EXPIRED_EVENT, () => {
    useAuthStore.getState().handleSessionExpiry();
  });
}
