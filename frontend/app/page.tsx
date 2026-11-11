"use client";

import React from "react";
import Link from "next/link";
import { PublicNavbar } from "@/components/shared/public-navbar";
import { PublicFooter } from "@/components/shared/public-footer";
import { DemoBanner } from "@/components/shared/demo-banner";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { MOCK_CONDITIONS } from "@/data/mock-data";
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Cpu,
  Eye,
  HeartPulse,
  Lock,
  Play,
  RotateCcw,
  ShieldCheck,
  Stethoscope,
  TrendingUp,
  User,
  Video,
  Zap,
} from "lucide-react";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-[#0b0f19] text-slate-100 flex flex-col selection:bg-primary/20 selection:text-primary">
      <DemoBanner />
      <PublicNavbar />

      {/* HERO SECTION */}
      <section className="relative overflow-hidden pt-16 pb-24 lg:pt-24 lg:pb-32 border-b border-border/50">
        {/* Futuristic background glow */}
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[350px] bg-gradient-to-tr from-primary/15 via-accent/10 to-transparent blur-[120px] pointer-events-none rounded-full" />

        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
          <div className="text-center max-w-3xl mx-auto space-y-6">
            <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full text-xs font-semibold bg-primary/10 text-primary border border-primary/25 shadow-sm shadow-primary/10">
              <span className="w-2 h-2 rounded-full bg-primary animate-pulse" />
              <span>Next-Gen Rehabilitation Intelligence</span>
            </div>

            <h1 className="text-4xl sm:text-6xl lg:text-7xl font-extrabold tracking-tight text-white leading-[1.1]">
              Rehabilitation, Reimagined with{" "}
              <span className="ai-gradient-text">Intelligence.</span>
            </h1>

            <p className="text-base sm:text-xl text-slate-300 leading-relaxed max-w-2xl mx-auto font-normal">
              Connect with physiotherapists, perform guided rehabilitation from home, and understand
              every movement with AI-powered posture intelligence.
            </p>

            <div className="flex flex-col sm:flex-row items-center justify-center gap-3 pt-2">
              <Button asChild size="lg" className="w-full sm:w-auto text-sm px-8 shadow-xl shadow-primary/25">
                <Link href="/register">
                  <span>Get Started</span>
                  <ArrowRight className="w-4 h-4 ml-2" />
                </Link>
              </Button>
              <Button asChild variant="outline" size="lg" className="w-full sm:w-auto text-sm px-8 border-slate-700 hover:bg-slate-900">
                <Link href="/patient/conditions">
                  <span>Explore Platform</span>
                </Link>
              </Button>
            </div>

            {/* Quick Proof Badges */}
            <div className="flex flex-wrap items-center justify-center gap-6 pt-6 text-xs text-slate-400">
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                Real-Time 33-Joint Pose Detection
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                Therapist-Prescribed Programs
              </span>
              <span className="flex items-center gap-1.5">
                <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                On-Device Privacy First
              </span>
            </div>
          </div>

          {/* Hero Visual: Interactive UI Preview Mockup */}
          <div className="mt-14 max-w-5xl mx-auto rounded-2xl border border-slate-800 bg-slate-950/80 p-2 sm:p-4 shadow-2xl ai-glow">
            <div className="rounded-xl overflow-hidden border border-slate-800/80 bg-slate-900/60 p-4 sm:p-6 grid grid-cols-1 md:grid-cols-3 gap-4 items-center">
              <div className="space-y-4 md:col-span-2">
                <div className="flex items-center justify-between pb-3 border-b border-border/60">
                  <div className="flex items-center gap-2">
                    <span className="w-3 h-3 rounded-full bg-red-500/80 inline-block" />
                    <span className="w-3 h-3 rounded-full bg-amber-500/80 inline-block" />
                    <span className="w-3 h-3 rounded-full bg-emerald-500/80 inline-block" />
                    <span className="text-xs font-mono text-muted-foreground ml-2">
                      physionova-telemetry://cervical-retraction
                    </span>
                  </div>
                  <Badge variant="success" className="text-[10px]">
                    LIVE TRACKING
                  </Badge>
                </div>

                <div className="relative aspect-video rounded-xl bg-slate-950 border border-slate-800 overflow-hidden flex items-center justify-center">
                  <div className="absolute inset-0 bg-[radial-gradient(#1e293b_1px,transparent_1px)] [background-size:16px_16px] opacity-40" />
                  
                  {/* Visual Skeleton Nodes in Hero */}
                  <div className="relative z-10 text-center space-y-2">
                    <div className="w-16 h-16 mx-auto rounded-full bg-primary/20 border border-primary/40 flex items-center justify-center text-primary animate-pulse">
                      <Cpu className="w-8 h-8" />
                    </div>
                    <p className="text-xs font-semibold text-slate-200">
                      Biomechanical Pose Overlay Active
                    </p>
                    <p className="text-[11px] text-muted-foreground">
                      Tracking neck glide angle: <span className="text-primary font-bold">18°</span> (Optimal: 15°-22°)
                    </p>
                  </div>

                  <div className="absolute bottom-3 left-3 bg-slate-900/90 border border-slate-700/60 rounded-lg px-3 py-1.5 text-[11px] flex items-center gap-2">
                    <span className="w-2 h-2 rounded-full bg-emerald-400" />
                    <span>Accuracy: 92%</span>
                  </div>

                  <div className="absolute bottom-3 right-3 bg-slate-900/90 border border-slate-700/60 rounded-lg px-3 py-1.5 text-[11px] font-mono">
                    Reps: 8 / 10
                  </div>
                </div>
              </div>

              {/* Real-time telemetry feed mockup on right */}
              <div className="space-y-3">
                <h4 className="text-xs font-semibold text-slate-200 uppercase tracking-wider flex items-center gap-1.5">
                  <Activity className="w-3.5 h-3.5 text-primary" /> Joint Feedback
                </h4>

                <div className="p-3 rounded-lg bg-slate-950/70 border border-slate-800 text-xs space-y-1">
                  <div className="flex justify-between font-medium">
                    <span className="text-slate-300">Cervical Spine</span>
                    <span className="text-primary font-bold">92%</span>
                  </div>
                  <p className="text-[10px] text-emerald-400">Smooth retraction alignment</p>
                </div>

                <div className="p-3 rounded-lg bg-slate-950/70 border border-slate-800 text-xs space-y-1">
                  <div className="flex justify-between font-medium">
                    <span className="text-slate-300">Shoulder Symmetry</span>
                    <span className="text-accent font-bold">96%</span>
                  </div>
                  <p className="text-[10px] text-emerald-400">Scapular elevation neutral</p>
                </div>

                <div className="p-3 rounded-lg bg-slate-950/70 border border-slate-800 text-xs space-y-1">
                  <div className="flex justify-between font-medium">
                    <span className="text-slate-300">Prescribed By</span>
                    <span className="text-slate-200 font-medium">Dr. Sarah Jenkins</span>
                  </div>
                  <p className="text-[10px] text-muted-foreground">Ortho Rehab Specialist</p>
                </div>

                <Button asChild variant="default" size="sm" className="w-full text-xs">
                  <Link href="/patient/ai-rehab">
                    <Play className="w-3.5 h-3.5 mr-1.5 fill-current" />
                    <span>Launch AI Rehab Demo</span>
                  </Link>
                </Button>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* PLATFORM OVERVIEW & ARCHITECTURE */}
      <section className="py-20 border-b border-border/50 bg-slate-950/40">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-16 space-y-3">
            <h2 className="text-xs font-bold uppercase tracking-widest text-primary">
              Intelligent Care Model
            </h2>
            <h3 className="text-3xl font-extrabold text-white">
              Built for Clinical Precision & Patient Autonomy
            </h3>
            <p className="text-sm text-slate-400 leading-relaxed">
              PHYSIO_NOVA unites physiotherapists and patients on a unified digital platform.
              Doctors create evidence-based plans; patients rehabilitate with immediate feedback.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="p-6 rounded-2xl border border-border/80 bg-slate-900/50 hover:border-primary/40 transition-colors space-y-3">
              <div className="w-10 h-10 rounded-xl bg-primary/10 border border-primary/25 flex items-center justify-center text-primary">
                <Stethoscope className="w-5 h-5" />
              </div>
              <h4 className="text-base font-bold text-white">Physiotherapist Authority</h4>
              <p className="text-xs text-muted-foreground leading-relaxed">
                Doctors curate exercise prescriptions, monitor patient compliance, inspect joint
                telemetry curves, and sign off on progression reports.
              </p>
            </div>

            <div className="p-6 rounded-2xl border border-border/80 bg-slate-900/50 hover:border-accent/40 transition-colors space-y-3">
              <div className="w-10 h-10 rounded-xl bg-accent/10 border border-accent/25 flex items-center justify-center text-accent">
                <Cpu className="w-5 h-5" />
              </div>
              <h4 className="text-base font-bold text-white">Real-Time Computer Vision</h4>
              <p className="text-xs text-muted-foreground leading-relaxed">
                Sub-millimeter landmark tracking via browser MediaDevices measures joint angles,
                counts valid repetitions, and flags postural deviations instantly.
              </p>
            </div>

            <div className="p-6 rounded-2xl border border-border/80 bg-slate-900/50 hover:border-emerald-500/40 transition-colors space-y-3">
              <div className="w-10 h-10 rounded-xl bg-emerald-500/10 border border-emerald-500/25 flex items-center justify-center text-emerald-400">
                <TrendingUp className="w-5 h-5" />
              </div>
              <h4 className="text-base font-bold text-white">Objective Progress Metrics</h4>
              <p className="text-xs text-muted-foreground leading-relaxed">
                Transform subjective rehabilitation into verifiable recovery milestones with range
                of motion (ROM) tracking and longitudinal compliance analytics.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section className="py-20 border-b border-border/50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-16 space-y-3">
            <h2 className="text-xs font-bold uppercase tracking-widest text-primary">
              Step-by-Step Workflow
            </h2>
            <h3 className="text-3xl font-extrabold text-white">How PHYSIO_NOVA Works</h3>
            <p className="text-sm text-slate-400">
              Four streamlined steps bridging clinical evaluation with daily guided exercise.
            </p>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            <div className="p-5 rounded-xl border border-slate-800 bg-slate-900/40 space-y-3 relative">
              <span className="text-3xl font-black text-slate-800 absolute top-4 right-4">01</span>
              <div className="w-9 h-9 rounded-lg bg-primary/20 text-primary flex items-center justify-center font-bold text-sm">
                1
              </div>
              <h4 className="font-bold text-sm text-slate-100">Clinical Consultation</h4>
              <p className="text-xs text-muted-foreground leading-relaxed">
                Your physiotherapist evaluates condition etiology and assigns a tailored exercise
                prescription.
              </p>
            </div>

            <div className="p-5 rounded-xl border border-slate-800 bg-slate-900/40 space-y-3 relative">
              <span className="text-3xl font-black text-slate-800 absolute top-4 right-4">02</span>
              <div className="w-9 h-9 rounded-lg bg-accent/20 text-accent flex items-center justify-center font-bold text-sm">
                2
              </div>
              <h4 className="font-bold text-sm text-slate-100">Camera Setup</h4>
              <p className="text-xs text-muted-foreground leading-relaxed">
                Open the AI Rehab interface on any computer, tablet, or phone. On-device tracking
                locks 33 skeletal joints.
              </p>
            </div>

            <div className="p-5 rounded-xl border border-slate-800 bg-slate-900/40 space-y-3 relative">
              <span className="text-3xl font-black text-slate-800 absolute top-4 right-4">03</span>
              <div className="w-9 h-9 rounded-lg bg-blue-500/20 text-blue-400 flex items-center justify-center font-bold text-sm">
                3
              </div>
              <h4 className="font-bold text-sm text-slate-100">Guided Movement</h4>
              <p className="text-xs text-muted-foreground leading-relaxed">
                Perform repetitions with instant audio/visual corrective cues for range of motion,
                tempo, and alignment.
              </p>
            </div>

            <div className="p-5 rounded-xl border border-slate-800 bg-slate-900/40 space-y-3 relative">
              <span className="text-3xl font-black text-slate-800 absolute top-4 right-4">04</span>
              <div className="w-9 h-9 rounded-lg bg-emerald-500/20 text-emerald-400 flex items-center justify-center font-bold text-sm">
                4
              </div>
              <h4 className="font-bold text-sm text-slate-100">Therapist Sign-Off</h4>
              <p className="text-xs text-muted-foreground leading-relaxed">
                Session telemetry synchronizes to your doctor&apos;s portal to adjust prescription
                difficulty over time.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* 10 SUPPORTED CONDITIONS SHOWCASE */}
      <section className="py-20 border-b border-border/50 bg-slate-950/60">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col md:flex-row md:items-end justify-between mb-12 gap-4">
            <div className="space-y-2">
              <h2 className="text-xs font-bold uppercase tracking-widest text-primary">
                Evidence-Based Protocols
              </h2>
              <h3 className="text-3xl font-extrabold text-white">
                10 Core Physiotherapy Categories
              </h3>
              <p className="text-sm text-slate-400 max-w-xl">
                Each condition features medically approved initial exercises, safety contraindications,
                and posture guidelines.
              </p>
            </div>

            <Button asChild variant="outline" size="sm" className="text-xs self-start md:self-auto">
              <Link href="/patient/conditions">
                <span>View Full Catalog</span>
                <ArrowRight className="w-3.5 h-3.5 ml-1.5" />
              </Link>
            </Button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            {MOCK_CONDITIONS.map((cond) => (
              <div
                key={cond.id}
                className="p-4 rounded-xl border border-border/70 bg-slate-900/50 hover:border-primary/40 transition-colors flex flex-col justify-between"
              >
                <div>
                  <span className="text-[10px] text-primary font-bold uppercase tracking-wider block mb-1">
                    {cond.bodyRegion}
                  </span>
                  <h4 className="font-bold text-sm text-white mb-1">{cond.name}</h4>
                  <p className="text-[11px] text-muted-foreground line-clamp-2 leading-relaxed mb-3">
                    {cond.subCategory}
                  </p>
                </div>

                <div className="pt-3 border-t border-border/50 flex items-center justify-between text-[11px]">
                  <span className="text-slate-300 font-medium truncate">{cond.defaultExerciseName}</span>
                  <Link
                    href={`/patient/exercises/${cond.defaultExerciseId}`}
                    className="text-primary hover:underline font-bold text-xs"
                  >
                    &rarr;
                  </Link>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ACCESSIBILITY & SECURITY HIGHLIGHTS */}
      <section className="py-20 border-b border-border/50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 md:grid-cols-2 gap-12 items-center">
          <div className="space-y-6">
            <Badge variant="violet" className="text-xs font-semibold">
              Universal Healthcare Design
            </Badge>

            <h3 className="text-3xl font-extrabold text-white">
              Accessible for Blind, Low-Vision & Hard-of-Hearing Patients
            </h3>

            <p className="text-sm text-slate-300 leading-relaxed">
              Rehabilitation belongs to everyone. PHYSIO_NOVA includes an Accessibility Center with
              real-time voice guidance, high contrast color palettes, text-based subtitles, audio-independent
              haptics, and reduced-motion controls.
            </p>

            <div className="space-y-3 text-xs text-slate-300">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-primary shrink-0" />
                <span>Screen-reader semantic ARIA compliance & keyboard navigable flow</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-primary shrink-0" />
                <span>Adjustable typography with dynamic contrast ratio modes</span>
              </div>
              <div className="flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 text-primary shrink-0" />
                <span>Subtitle-independent posture alerts and visual color flash cues</span>
              </div>
            </div>

            <Button asChild variant="outline" size="sm" className="text-xs">
              <Link href="/accessibility">
                <Eye className="w-3.5 h-3.5 mr-2" />
                <span>Open Accessibility Center</span>
              </Link>
            </Button>
          </div>

          <div className="p-8 rounded-2xl border border-border/80 bg-slate-900/60 space-y-6">
            <div className="flex items-center gap-3">
              <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/25 text-emerald-400">
                <Lock className="w-6 h-6" />
              </div>
              <div>
                <h4 className="font-bold text-base text-white">HIPAA & Privacy Architecture</h4>
                <p className="text-xs text-muted-foreground">Privacy designed into every pixel</p>
              </div>
            </div>

            <div className="space-y-3 text-xs text-slate-300 leading-relaxed">
              <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800">
                <span className="font-semibold text-slate-200 block mb-0.5">On-Device Edge Processing</span>
                Camera frames never leave your local device. The pose model extracts numerical coordinates
                without storing images.
              </div>

              <div className="p-3 rounded-lg bg-slate-950/60 border border-slate-800">
                <span className="font-semibold text-slate-200 block mb-0.5">Role-Isolated Access</span>
                Only your assigned, verified physiotherapist can inspect session reports and historical
                range of motion metrics.
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* CTA SECTION */}
      <section className="py-24 relative overflow-hidden bg-gradient-to-b from-slate-950 to-[#0b0f19]">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 text-center space-y-6">
          <Badge variant="default" className="text-xs px-3 py-1">
            Ready to Experience PHYSIO_NOVA?
          </Badge>

          <h2 className="text-3xl sm:text-5xl font-extrabold text-white tracking-tight">
            Start Your Intelligent Rehabilitation Journey Today.
          </h2>

          <p className="text-sm sm:text-base text-slate-300 max-w-xl mx-auto leading-relaxed">
            Whether you are a physiotherapist expanding your digital clinic or a patient seeking guided
            recovery from home, PHYSIO_NOVA empowers every movement.
          </p>

          <div className="flex flex-col sm:flex-row items-center justify-center gap-3 pt-4">
            <Button asChild size="lg" className="w-full sm:w-auto text-sm px-8 shadow-xl shadow-primary/25">
              <Link href="/register">
                <span>Create Account</span>
                <ArrowRight className="w-4 h-4 ml-2" />
              </Link>
            </Button>
            <Button asChild variant="outline" size="lg" className="w-full sm:w-auto text-sm px-8">
              <Link href="/doctor/dashboard">
                <span>Explore Doctor Portal</span>
              </Link>
            </Button>
          </div>
        </div>
      </section>

      <PublicFooter />
    </div>
  );
}
