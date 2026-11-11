import { UserRole } from "@/types";

/**
 * Centralized route configuration for role-based access control (RBAC).
 *
 * SECURITY NOTE:
 * These rules drive *client-side navigation UX only* (loading states and
 * redirects). They are NOT a security boundary — every protected API request
 * must be independently authorized by the FastAPI backend (see
 * docs/api/frontend-api-contract.md).
 */

/** Portal roles that own a route segment. */
export type PortalRole = "doctor" | "patient" | "admin";

/** Pages reachable without an authenticated session. */
export const PUBLIC_PATHS = [
  "/",
  "/about",
  "/accessibility",
  "/login",
  "/register",
  "/forgot-password",
] as const;

/** Protected route segments and the role required to view them. */
const PROTECTED_SEGMENTS: { prefix: string; role: PortalRole }[] = [
  { prefix: "/doctor", role: "doctor" },
  { prefix: "/patient", role: "patient" },
  { prefix: "/admin", role: "admin" },
];

/** Returns the portal role required for a pathname, or null for public routes. */
export function getRequiredRole(pathname: string): PortalRole | null {
  for (const { prefix, role } of PROTECTED_SEGMENTS) {
    if (pathname === prefix || pathname.startsWith(`${prefix}/`)) {
      return role;
    }
  }
  return null;
}

/** Canonical landing dashboard for each authenticated role. */
export function dashboardPathForRole(role: UserRole | null | undefined): string {
  switch (role) {
    case "doctor":
      return "/doctor/dashboard";
    case "patient":
      return "/patient/dashboard";
    case "admin":
      return "/admin/dashboard";
    default:
      return "/login";
  }
}

/**
 * Guards against open-redirect attacks: only same-origin relative paths
 * (e.g. "/patient/progress") are accepted as post-login destinations.
 * Rejects protocol-relative ("//evil.com"), backslash and absolute URLs.
 */
export function sanitizeNextPath(raw: string | null | undefined): string | null {
  if (!raw) return null;
  const value = raw.trim();
  if (!value.startsWith("/")) return null;
  if (value.startsWith("//") || value.startsWith("/\\")) return null;
  if (value.includes("\\")) return null;
  return value;
}

/** Reads and sanitizes the `next` query parameter from the current URL. */
export function readNextFromLocation(): string | null {
  if (typeof window === "undefined") return null;
  return sanitizeNextPath(new URLSearchParams(window.location.search).get("next"));
}

/** Reads the `reason` query parameter (e.g. "session-expired") from the current URL. */
export function readReasonFromLocation(): string | null {
  if (typeof window === "undefined") return null;
  return new URLSearchParams(window.location.search).get("reason");
}

/** Builds the login URL for a given destination, preserving `next` safely. */
export function buildLoginUrl(nextPath?: string | null, reason?: string | null): string {
  const params = new URLSearchParams();
  const safeNext = sanitizeNextPath(nextPath);
  if (safeNext) params.set("next", safeNext);
  if (reason) params.set("reason", reason);
  const query = params.toString();
  return query ? `/login?${query}` : "/login";
}
