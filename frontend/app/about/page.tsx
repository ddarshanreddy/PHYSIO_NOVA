"use client";

import React from "react";
import Link from "next/link";
import { PublicNavbar } from "@/components/shared/public-navbar";
import { PublicFooter } from "@/components/shared/public-footer";
import { DemoBanner } from "@/components/shared/demo-banner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Activity,
  HeartPulse,
  ShieldCheck,
  Cpu,
  Users,
  Target,
  ArrowRight,
  Stethoscope,
} from "lucide-react";

export default function AboutPage() {
  return (
    <div className="min-h-screen bg-[#0b0f19] text-slate-100 flex flex-col">
      <DemoBanner />
      <PublicNavbar />

      <main className="flex-1 max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-16 space-y-16">
        {/* Header */}
        <div className="text-center max-w-3xl mx-auto space-y-4">
          <Badge variant="default" className="text-xs px-3 py-1">
            About PHYSIO_NOVA
          </Badge>
          <h1 className="text-3xl sm:text-5xl font-extrabold text-white tracking-tight">
            Bridging Physical Therapy and{" "}
            <span className="ai-gradient-text">Computer Vision</span>
          </h1>
          <p className="text-sm sm:text-base text-slate-300 leading-relaxed">
            PHYSIO_NOVA was designed to solve one of the greatest challenges in modern outpatient
            rehabilitation: maintaining precise movement compliance between clinical appointments.
          </p>
        </div>

        {/* Mission & Principles */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="p-6 rounded-xl border border-border/80 bg-slate-900/60 space-y-3">
            <div className="w-10 h-10 rounded-xl bg-primary/10 border border-primary/25 flex items-center justify-center text-primary">
              <Target className="w-5 h-5" />
            </div>
            <h3 className="font-bold text-base text-white">Our Mission</h3>
            <p className="text-xs text-muted-foreground leading-relaxed">
              To provide every patient with real-time, clinically sound posture guidance at home while
              equipping physiotherapists with objective range of motion telemetry.
            </p>
          </div>

          <div className="p-6 rounded-xl border border-border/80 bg-slate-900/60 space-y-3">
            <div className="w-10 h-10 rounded-xl bg-accent/10 border border-accent/25 flex items-center justify-center text-accent">
              <Stethoscope className="w-5 h-5" />
            </div>
            <h3 className="font-bold text-base text-white">Clinical Oversight</h3>
            <p className="text-xs text-muted-foreground leading-relaxed">
              We never replace the clinician. PHYSIO_NOVA acts as an intelligent amplifier: doctors
              remain the sole authority on prescription, cadence, and progressive load.
            </p>
          </div>

          <div className="p-6 rounded-xl border border-border/80 bg-slate-900/60 space-y-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-500/10 border border-emerald-500/25 flex items-center justify-center text-emerald-400">
              <ShieldCheck className="w-5 h-5" />
            </div>
            <h3 className="font-bold text-base text-white">Ethical AI Standards</h3>
            <p className="text-xs text-muted-foreground leading-relaxed">
              On-device pose estimation ensures no patient video leaves the browser. We deliver
              transparent numerical metrics, not black-box diagnostic claims.
            </p>
          </div>
        </div>

        {/* Technology Architecture Section */}
        <div className="p-8 rounded-2xl border border-border/80 bg-slate-900/40 space-y-6">
          <h2 className="text-xl font-bold text-white">Technical Architecture & Stack</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            <div className="p-4 rounded-xl bg-slate-950/60 border border-slate-800 space-y-2">
              <span className="font-semibold text-primary block">Client Application</span>
              <p className="text-muted-foreground leading-relaxed">
                Next.js 15 App Router, React 19, TypeScript, Tailwind CSS, Shadcn UI, and Zustand.
                Engineered for instantaneous sub-100ms render response.
              </p>
            </div>

            <div className="p-4 rounded-xl bg-slate-950/60 border border-slate-800 space-y-2">
              <span className="font-semibold text-accent block">Computer Vision Pipeline</span>
              <p className="text-muted-foreground leading-relaxed">
                MediaPipe 33-landmark pose detection running via browser MediaDevices API with client-side
                coordinate extraction and geometric joint angle math.
              </p>
            </div>
          </div>
        </div>

        {/* Call to Action */}
        <div className="text-center space-y-4 pt-6">
          <h3 className="text-xl font-bold text-white">Explore the Platform Today</h3>
          <div className="flex justify-center gap-3">
            <Button asChild size="sm">
              <Link href="/register">Create Demo Account</Link>
            </Button>
            <Button asChild variant="outline" size="sm">
              <Link href="/patient/conditions">Browse Condition Catalog</Link>
            </Button>
          </div>
        </div>
      </main>

      <PublicFooter />
    </div>
  );
}

