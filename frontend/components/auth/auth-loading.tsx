"use client";

import React from "react";
import { Activity } from "lucide-react";

interface AuthLoadingProps {
  message?: string;
}

/**
 * Full-screen loading state shown while the authentication session is being
 * resolved or while an access redirect is in flight.
 */
export function AuthLoading({ message = "Verifying your session…" }: AuthLoadingProps) {
  return (
    <div
      role="status"
      aria-live="polite"
      aria-busy="true"
      className="min-h-screen bg-[#0b0f19] flex flex-col items-center justify-center gap-5 px-6"
    >
      <div className="w-11 h-11 rounded-xl bg-gradient-to-tr from-primary to-accent flex items-center justify-center shadow-lg shadow-primary/20" suppressHydrationWarning>
        <Activity className="w-5 h-5 text-white animate-pulse" aria-hidden="true" suppressHydrationWarning />
      </div>

      <div className="text-center space-y-1.5">
        <p className="text-sm font-medium text-slate-200">{message}</p>
        <p className="text-[11px] text-muted-foreground">PHYSIO_NOVA secure portal</p>
      </div>

      <div
        className="w-40 h-1 rounded-full bg-slate-800 overflow-hidden"
        aria-hidden="true"
      >
        <div className="h-full w-1/3 rounded-full bg-primary animate-pulse" />
      </div>
    </div>
  );
}
