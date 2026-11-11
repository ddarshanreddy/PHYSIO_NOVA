"use client";

import React from "react";
import { useAuthStore } from "@/store/use-auth-store";
import { UserRole } from "@/types";
import { DEMO_MODE } from "@/services/api-client";
import { Activity, ShieldCheck, Stethoscope, User, ShieldAlert } from "lucide-react";
import Link from "next/link";

export function DemoBanner() {
  const { currentRole, switchRole } = useAuthStore();

  // Role-switching affordances are preview-only; never expose them in
  // production builds connected to the live backend.
  if (!DEMO_MODE) return null;

  return (
    <aside
      aria-label="Demo environment role preview"
      className="bg-slate-950/90 border-b border-primary/20 px-4 py-2 text-xs text-slate-300 flex flex-wrap items-center justify-between gap-3 sticky top-0 z-40 backdrop-blur-md"
    >
      <div className="flex items-center gap-2">
        <span className="flex h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
        <span className="font-semibold text-slate-100 flex items-center gap-1.5">
          <Activity className="w-3.5 h-3.5 text-primary" />
          PHYSIO_NOVA Frontend Preview Mode
        </span>
        <span className="hidden sm:inline text-slate-400">|</span>
        <span className="hidden sm:inline text-slate-400">
          Independent frontend architecture ready for backend & AI engine integration
        </span>
      </div>

      <div className="flex items-center gap-2">
        <span className="text-slate-400 hidden md:inline">Switch Demo Role:</span>
        <div className="inline-flex rounded-lg bg-slate-900 border border-slate-800 p-0.5">
          <button
            onClick={() => switchRole("doctor")}
            className={`px-2.5 py-1 rounded-md text-xs font-medium flex items-center gap-1 transition-all ${
              currentRole === "doctor"
                ? "bg-primary text-white shadow-sm"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            <Stethoscope className="w-3 h-3" />
            <span>Doctor</span>
          </button>
          <button
            onClick={() => switchRole("patient")}
            className={`px-2.5 py-1 rounded-md text-xs font-medium flex items-center gap-1 transition-all ${
              currentRole === "patient"
                ? "bg-accent text-white shadow-sm"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            <User className="w-3 h-3" />
            <span>Patient</span>
          </button>
          <button
            onClick={() => switchRole("admin")}
            className={`px-2.5 py-1 rounded-md text-xs font-medium flex items-center gap-1 transition-all ${
              currentRole === "admin"
                ? "bg-amber-600 text-white shadow-sm"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            <ShieldAlert className="w-3 h-3" />
            <span>Admin</span>
          </button>
        </div>

        <Link
          href={
            currentRole === "doctor"
              ? "/doctor/dashboard"
              : currentRole === "patient"
              ? "/patient/dashboard"
              : "/admin/dashboard"
          }
          className="text-primary hover:underline text-xs font-medium ml-1"
        >
          Go to Dashboard &rarr;
        </Link>
      </div>
    </aside>
  );
}

