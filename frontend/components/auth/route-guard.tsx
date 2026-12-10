"use client";

import React, { useEffect, useState } from "react";
import { useRouter, usePathname } from "next/navigation";
import { useAuthStore } from "@/store/use-auth-store";
import { AuthLoading } from "./auth-loading";
import {
  buildLoginUrl,
  dashboardPathForRole,
  PortalRole,
} from "@/lib/route-config";

interface RouteGuardProps {
  /** Portal role required to view this route segment. */
  role: PortalRole;
  children: React.ReactNode;
}

/**
 * Centralized role-based route guard.
 *
 * Applied once per portal via app/{doctor,patient,admin}/layout.tsx so every
 * page (present and future) in the segment is covered, including direct URL
 * navigation and hard refreshes.
 *
 * Behavior:
 *  1. Session still resolving        → branded loading state.
 *  2. Unauthenticated                → redirect to /login?next=<path>
 *                                      (appends reason=session-expired when
 *                                      the backend invalidated the session).
 *  3. Authenticated, wrong role      → redirect to the user's own dashboard.
 *  4. Authenticated, correct role    → render the page.
 *
 * NOTE: This is navigation UX, not security. The backend must independently
 * authorize every API request regardless of what this guard allows through.
 */
export function RouteGuard({ role, children }: RouteGuardProps) {
  const router = useRouter();
  const pathname = usePathname();
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  const status = useAuthStore((s) => s.status);
  const currentRole = useAuthStore((s) => s.currentRole);
  const sessionExpired = useAuthStore((s) => s.sessionExpired);
  const initialize = useAuthStore((s) => s.initialize);
  const clearSessionExpired = useAuthStore((s) => s.clearSessionExpired);

  // Defensive: ensure the session has been resolved even if the guard is the
  // first auth-aware component to mount (initialize is idempotent).
  useEffect(() => {
    void initialize();
  }, [initialize]);

  const authorized = status === "authenticated" && currentRole === role;

  useEffect(() => {
    if (authorized) return;
    if (status === "loading") return;

    if (status === "unauthenticated" || !currentRole || currentRole === "guest") {
      const params =
        typeof window !== "undefined"
          ? new URLSearchParams(window.location.search)
          : new URLSearchParams();
      const search = params.toString();
      const currentUrl = search ? `${pathname}?${search}` : pathname;
      router.replace(buildLoginUrl(currentUrl, sessionExpired ? "session-expired" : null));
      return;
    }

    // Authenticated but viewing another portal → own dashboard.
    clearSessionExpired();
    router.replace(dashboardPathForRole(currentRole));
  }, [
    authorized,
    status,
    currentRole,
    sessionExpired,
    pathname,
    router,
    clearSessionExpired,
  ]);

  if (!mounted) {
    return <div className="min-h-screen bg-[#0b0f19]" />;
  }

  if (!authorized) {
    return (
      <AuthLoading
        message={
          status === "loading"
            ? "Verifying your session…"
            : "Checking portal access…"
        }
      />
    );
  }

  return <>{children}</>;
}
