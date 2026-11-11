"use client";

import React from "react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Compass, ArrowLeft } from "lucide-react";

export default function NotFound() {
  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-[#0b0f19] px-6 text-center">
      <div className="p-3 rounded-xl bg-primary/10 border border-primary/20 mb-6">
        <Compass className="w-8 h-8 text-primary" />
      </div>

      <p className="text-6xl font-extrabold text-white mb-2">404</p>
      <h1 className="text-xl font-bold text-slate-200 mb-2">Page not found</h1>
      <p className="text-sm text-muted-foreground max-w-md mb-8 leading-relaxed">
        The page you are looking for doesn&apos;t exist or has been moved. Head back to your
        dashboard to continue your session.
      </p>

      <div className="flex flex-wrap items-center justify-center gap-3">
        <Button
          variant="outline"
          size="sm"
          className="text-xs"
          onClick={() => {
            if (typeof window !== "undefined") window.history.back();
          }}
        >
          <ArrowLeft className="w-3.5 h-3.5 mr-1.5" />
          Go Back
        </Button>
        <Button size="sm" className="text-xs shadow-md shadow-primary/20" asChild>
          <Link href="/login">Back to Sign In</Link>
        </Button>
      </div>
    </div>
  );
}
