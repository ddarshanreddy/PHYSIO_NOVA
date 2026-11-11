"use client";

import React, { useEffect, useState } from "react";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { StatCard } from "@/components/shared/stat-card";
import { Badge } from "@/components/ui/badge";
import { adminService, SystemStatus } from "@/services/admin.service";
import {
  Stethoscope,
  HeartPulse,
  Activity,
  BarChart3,
  TrendingUp,
  Cpu,
} from "lucide-react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from "recharts";

const USER_GROWTH = [
  { month: "Jun", patients: 812, doctors: 51, sessions: 3120 },
  { month: "Jul", patients: 901, doctors: 57, sessions: 3580 },
  { month: "Aug", patients: 998, doctors: 63, sessions: 4020 },
  { month: "Sep", patients: 1104, doctors: 70, sessions: 4610 },
  { month: "Oct", patients: 1242, doctors: 78, sessions: 5240 },
  { month: "Nov", patients: 1336, doctors: 84, sessions: 5880 },
];

const CONDITION_SHARE = [
  { name: "Lower Back Pain", value: 318 },
  { name: "Neck Pain", value: 264 },
  { name: "Knee Pain", value: 231 },
  { name: "Posture Correction", value: 186 },
  { name: "Frozen Shoulder", value: 142 },
  { name: "Other", value: 195 },
];

const PIE_COLORS = ["#3b82f6", "#8b5cf6", "#10b981", "#f59e0b", "#ec4899", "#64748b"];

export default function AdminAnalyticsPage() {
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

  const latest = USER_GROWTH[USER_GROWTH.length - 1];
  const patientGrowth = Math.round(
    ((latest.patients - USER_GROWTH[0].patients) / USER_GROWTH[0].patients) * 100
  );
  const sessionGrowth = Math.round(
    ((latest.sessions - USER_GROWTH[0].sessions) / USER_GROWTH[0].sessions) * 100
  );

  return (
    <DashboardLayout>
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8 pb-4 border-b border-border/60">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-primary/10 border border-primary/20">
            <BarChart3 className="w-5 h-5 text-primary" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-100">Platform Analytics</h1>
            <p className="text-sm text-muted-foreground mt-0.5">
              Adoption, engagement, and clinical content utilization across PHYSIO_NOVA
            </p>
          </div>
        </div>

        <Badge variant="violet" className="text-xs w-fit">
          Nov 2026 Reporting Period
        </Badge>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard
          title="Registered Patients"
          value={status?.totalPatients ?? "—"}
          subtitle="Lifetime accounts"
          icon={HeartPulse}
          accentColor="emerald"
          trend={{ value: `${patientGrowth}%`, isPositive: true }}
        />
        <StatCard
          title="Verified Doctors"
          value={status?.totalDoctors ?? "—"}
          subtitle="Active clinicians"
          icon={Stethoscope}
          accentColor="violet"
          trend={{ value: "+7", isPositive: true }}
        />
        <StatCard
          title="Sessions This Month"
          value={latest.sessions.toLocaleString()}
          subtitle="AI-guided rehab sessions"
          icon={Activity}
          accentColor="blue"
          trend={{ value: `${sessionGrowth}%`, isPositive: true }}
        />
        <StatCard
          title="Live Sessions Today"
          value={status?.activeSessionsToday ?? "—"}
          subtitle="Concurrent telemetry streams"
          icon={Cpu}
          accentColor="amber"
        />
      </div>

      {/* Growth Chart */}
      <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 mb-6 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-primary" />
              Six-Month Platform Growth
            </h3>
            <p className="text-[11px] text-muted-foreground mt-0.5">
              Patient registrations and AI session volume over time
            </p>
          </div>
          <Badge variant="success" className="text-[10px]">
            +{patientGrowth}% Patient Growth
          </Badge>
        </div>

        <div className="h-72 w-full pt-2">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={USER_GROWTH}>
              <defs>
                <linearGradient id="adminPatients" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10b981" stopOpacity={0.45} />
                  <stop offset="95%" stopColor="#10b981" stopOpacity={0.0} />
                </linearGradient>
                <linearGradient id="adminSessions" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="month" stroke="#64748b" fontSize={11} />
              <YAxis yAxisId="left" stroke="#64748b" fontSize={11} />
              <YAxis yAxisId="right" orientation="right" stroke="#64748b" fontSize={11} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#0f172a",
                  borderColor: "#334155",
                  borderRadius: "8px",
                  fontSize: "12px",
                }}
              />
              <Legend wrapperStyle={{ fontSize: "11px" }} />
              <Area
                yAxisId="left"
                type="monotone"
                dataKey="patients"
                stroke="#10b981"
                strokeWidth={2}
                fillOpacity={1}
                fill="url(#adminPatients)"
                name="Patients"
              />
              <Area
                yAxisId="right"
                type="monotone"
                dataKey="sessions"
                stroke="#3b82f6"
                strokeWidth={2}
                fillOpacity={1}
                fill="url(#adminSessions)"
                name="Sessions"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Doctors Bar + Condition Pie */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
          <div>
            <h3 className="text-sm font-bold text-white">Verified Clinician Onboarding</h3>
            <p className="text-[11px] text-muted-foreground mt-0.5">
              Cumulative verified doctors per month
            </p>
          </div>

          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={USER_GROWTH}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="month" stroke="#64748b" fontSize={11} />
                <YAxis stroke="#64748b" fontSize={11} />
                <Tooltip
                  cursor={{ fill: "rgba(148,163,184,0.06)" }}
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    borderColor: "#334155",
                    borderRadius: "8px",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="doctors" name="Doctors" fill="#8b5cf6" radius={[6, 6, 0, 0]} barSize={26} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
          <div>
            <h3 className="text-sm font-bold text-white">Condition Distribution</h3>
            <p className="text-[11px] text-muted-foreground mt-0.5">
              Most prescribed conditions across all patients
            </p>
          </div>

          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={CONDITION_SHARE}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={55}
                  outerRadius={85}
                  paddingAngle={3}
                  stroke="#0f172a"
                >
                  {CONDITION_SHARE.map((_, index) => (
                    <Cell key={index} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    borderColor: "#334155",
                    borderRadius: "8px",
                    fontSize: "12px",
                  }}
                />
                <Legend wrapperStyle={{ fontSize: "10px" }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Summary strip */}
      <div className="mt-6 p-4 rounded-xl border border-primary/20 bg-primary/5">
        <p className="text-xs text-slate-300 leading-relaxed">
          <span className="text-primary font-semibold">Platform insight:</span> Session volume has
          grown {sessionGrowth}% over six months while posture accuracy averages 89.4% across all
          completed sessions. {status?.pendingDoctorVerifications ?? 6} clinicians await
          verification — clearing the queue would expand prescribing capacity by an estimated 7%.
        </p>
      </div>
    </DashboardLayout>
  );
}
