"use client";

import React from "react";
import { Button } from "@/components/ui/button";
import { AlertTriangle, RotateCcw } from "lucide-react";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-[#0b0f19] px-6 text-center">
      <div className="p-3 rounded-xl bg-red-500/10 border border-red-500/20 mb-6">
        <AlertTriangle className="w-8 h-8 text-red-400" />
      </div>

      <h1 className="text-xl font-bold text-slate-200 mb-2">Something went wrong</h1>
      <p className="text-sm text-muted-foreground max-w-md mb-4 leading-relaxed">
        An unexpected error occurred while loading this page. Your data is safe — try again, and
        if the problem persists contact support.
      </p>

      {error?.digest && (
        <p className="text-[11px] font-mono text-muted-foreground mb-6">
          Reference: {error.digest}
        </p>
      )}

      <Button size="sm" className="text-xs shadow-md shadow-primary/20" onClick={reset}>
        <RotateCcw className="w-3.5 h-3.5 mr-1.5" />
        Try Again
      </Button>
    </div>
  );
}
