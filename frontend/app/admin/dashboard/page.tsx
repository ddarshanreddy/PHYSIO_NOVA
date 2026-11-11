"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { StatCard } from "@/components/shared/stat-card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { adminService, SystemStatus } from "@/services/admin.service";
import { MOCK_APPOINTMENTS } from "@/data/mock-data";
import {
  Users,
  Stethoscope,
  HeartPulse,
  Activity,
  ShieldCheck,
  Server,
  Database,
  Cpu,
  ArrowRight,
  Calendar,
  CheckCircle2,
  AlertTriangle,
} from "lucide-react";

const ACTIVITY_FEED = [
  {
    id: "act-1",
    message: "Dr. Marcus Vance submitted license verification documents",
    time: "12 minutes ago",
    type: "verification",
  },
  {
    id: "act-2",
    message: "184 AI rehab sessions completed in the last 24 hours",
    time: "1 hour ago",
    type: "sessions",
  },
  {
    id: "act-3",
    message: "New exercise \"Wall Angels\" approved into the content catalog",
    time: "3 hours ago",
    type: "content",
  },
  {
    id: "act-4",
    message: "Database backup completed successfully",
    time: "6 hours ago",
    type: "system",
  },
  {
    id: "act-5",
    message: "47 new patient registrations this week",
    time: "1 day ago",
    type: "users",
  },
];

export default function AdminDashboardPage() {
  const [status, setStatus] = useState<SystemStatus | null>(null);

  useEffect(() => {
    let active = true;
    adminService.getSystemStatus().then((result) => {
      if (active) setStatus(result);
    });
    return () => {
      active = false;
    };
  }, []);

  const systemRows = [
    {
      label: "REST API",
      value: status?.apiStatus ?? "…",
      icon: Server,
      ok: status?.apiStatus === "Healthy",
    },
    {
      label: "PostgreSQL Cluster",
      value: status?.databaseStatus ?? "…",
      icon: Database,
      ok: status?.databaseStatus === "Connected",
    },
    {
      label: "AI Inference Engine",
      value: status?.aiInferenceEngine ?? "…",
      icon: Cpu,
      ok: status?.aiInferenceEngine !== "Offline",
    },
  ];

  return (
    <DashboardLayout>
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8 pb-4 border-b border-border/60">
        <div>
          <div className="flex items-center gap-2">
            <Badge variant="warning" className="text-[10px]">
              ADMINISTRATOR
            </Badge>
            <span className="text-xs text-muted-foreground">Platform operations overview</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white mt-1">
            System Dashboard
          </h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            Infrastructure health, verification queue, and platform-wide activity.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <Button asChild variant="outline" size="sm" className="text-xs">
            <Link href="/admin/doctors">
              <ShieldCheck className="w-3.5 h-3.5 mr-1.5" />
              <span>Verification Queue</span>
            </Link>
          </Button>
          <Button asChild size="sm" className="text-xs shadow-md shadow-primary/20">
            <Link href="/admin/users">
              <Users className="w-3.5 h-3.5 mr-1.5" />
              <span>Manage Users</span>
            </Link>
          </Button>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4 mb-8">
        <StatCard
          title="Total Users"
          value={status?.totalUsers ?? "—"}
          subtitle="All platform accounts"
          icon={Users}
          accentColor="blue"
          trend={{ value: "47 this week", isPositive: true }}
        />
        <StatCard
          title="Doctors"
          value={status?.totalDoctors ?? "—"}
          subtitle="Verified clinicians"
          icon={Stethoscope}
          accentColor="violet"
        />
        <StatCard
          title="Patients"
          value={status?.totalPatients ?? "—"}
          subtitle="Active rehabilitation users"
          icon={HeartPulse}
          accentColor="emerald"
        />
        <StatCard
          title="Pending Verifications"
          value={status?.pendingDoctorVerifications ?? "—"}
          subtitle="Awaiting manual review"
          icon={ShieldCheck}
          accentColor="amber"
        />
        <StatCard
          title="Active Sessions Today"
          value={status?.activeSessionsToday ?? "—"}
          subtitle="AI-guided rehab sessions"
          icon={Activity}
          accentColor="emerald"
        />
        <StatCard
          title="Live Appointments"
          value={MOCK_APPOINTMENTS.length}
          subtitle="Scheduled consultations"
          icon={Calendar}
          accentColor="blue"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* System Health */}
        <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-border/50">
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <Server className="w-4 h-4 text-emerald-400" />
              Infrastructure Health
            </h3>
            <span className="flex items-center gap-1.5 text-[10px] text-emerald-400 font-semibold">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
              Live
            </span>
          </div>

          <div className="space-y-3">
            {systemRows.map((row) => {
              const Icon = row.icon;
              return (
                <div
                  key={row.label}
                  className="flex items-center justify-between p-3 rounded-xl bg-slate-950/50 border border-slate-800"
                >
                  <div className="flex items-center gap-3">
                    <div
                      className={`p-2 rounded-lg border ${
                        row.ok
                          ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-400"
                          : "bg-amber-500/10 border-amber-500/20 text-amber-400"
                      }`}
                    >
                      <Icon className="w-4 h-4" />
                    </div>
                    <div>
                      <p className="text-xs font-semibold text-slate-200">{row.label}</p>
                      <p className="text-[10px] text-muted-foreground">
                        {row.ok ? "Operating normally" : "Requires attention"}
                      </p>
                    </div>
                  </div>
                  <Badge variant={row.ok ? "success" : "warning"} className="text-[10px]">
                    {row.value}
                  </Badge>
                </div>
              );
            })}
          </div>

          <Button asChild variant="outline" size="sm" className="w-full text-xs">
            <Link href="/admin/settings">
              System Configuration
              <ArrowRight className="w-3 h-3 ml-1.5" />
            </Link>
          </Button>
        </div>

        {/* Activity Feed */}
        <div className="lg:col-span-2 rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-border/50">
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <Activity className="w-4 h-4 text-primary" />
              Platform Activity Feed
            </h3>
            <Badge variant="secondary" className="text-[10px]">
              Last 24 hours
            </Badge>
          </div>

          <div className="space-y-2.5">
            {ACTIVITY_FEED.map((item) => (
              <div
                key={item.id}
                className="flex items-start gap-3 p-3 rounded-xl bg-slate-950/50 border border-slate-800"
              >
                <div className="mt-0.5 shrink-0">
                  {item.type === "verification" ? (
                    <ShieldCheck className="w-4 h-4 text-amber-400" />
                  ) : item.type === "system" ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                  ) : item.type === "users" ? (
                    <Users className="w-4 h-4 text-blue-400" />
                  ) : item.type === "content" ? (
                    <CheckCircle2 className="w-4 h-4 text-violet-400" />
                  ) : (
                    <Activity className="w-4 h-4 text-primary" />
                  )}
                </div>
                <div className="min-w-0">
                  <p className="text-xs text-slate-200 leading-relaxed">{item.message}</p>
                  <p className="text-[10px] text-muted-foreground mt-0.5">{item.time}</p>
                </div>
              </div>
            ))}
          </div>

          <div className="p-3 rounded-xl bg-amber-950/20 border border-amber-500/20 flex items-start gap-2.5">
            <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0 mt-0.5" />
            <div className="min-w-0">
              <p className="text-xs font-semibold text-amber-300">
                {status?.pendingDoctorVerifications ?? 6} doctor accounts pending verification
              </p>
              <p className="text-[11px] text-muted-foreground mt-0.5 leading-relaxed">
                Manual license review is required before new clinicians can prescribe exercises.
              </p>
              <Button asChild variant="outline" size="sm" className="text-[11px] h-7 mt-2">
                <Link href="/admin/doctors">Review Queue</Link>
              </Button>
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
