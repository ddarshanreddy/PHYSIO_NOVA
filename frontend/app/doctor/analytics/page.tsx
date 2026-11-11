"use client";

import React from "react";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { StatCard } from "@/components/shared/stat-card";
import { Badge } from "@/components/ui/badge";
import { MOCK_DOCTOR_ANALYTICS, MOCK_REPORTS } from "@/data/mock-data";
import {
  Users,
  Activity,
  FileCheck2,
  Calendar,
  Percent,
  Crosshair,
  BarChart3,
  TrendingUp,
} from "lucide-react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
} from "recharts";

const DISTRIBUTION_COLORS = ["#3b82f6", "#8b5cf6", "#10b981", "#f59e0b", "#ec4899"];

export default function DoctorAnalyticsPage() {
  const analytics = MOCK_DOCTOR_ANALYTICS;
  const signedOff = MOCK_REPORTS.filter((r) => r.therapistSignOff).length;
  const avgAccuracy =
    MOCK_REPORTS.reduce((sum, r) => sum + r.postureAccuracyAvg, 0) / MOCK_REPORTS.length;

  return (
    <DashboardLayout>
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8 pb-4 border-b border-border/60">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-primary/10 border border-primary/20">
            <BarChart3 className="w-5 h-5 text-primary" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-100">Clinical Analytics</h1>
            <p className="text-sm text-muted-foreground mt-0.5">
              Aggregated adherence, posture accuracy, and case-mix insights across your caseload
            </p>
          </div>
        </div>
        <Badge variant="success" className="text-xs w-fit">
          {analytics.weeklyAdherenceRate}% Weekly Adherence
        </Badge>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4 mb-8">
        <StatCard
          title="Total Patients"
          value={analytics.totalPatients}
          subtitle={`${analytics.activePatients} active programs`}
          icon={Users}
          accentColor="blue"
          trend={{ value: "12%", isPositive: true }}
        />
        <StatCard
          title="Exercising Now"
          value={analytics.patientsExercisingNow}
          subtitle="Live telemetry streams"
          icon={Activity}
          accentColor="emerald"
        />
        <StatCard
          title="Pending Reports"
          value={analytics.pendingReports}
          subtitle="Awaiting sign-off"
          icon={FileCheck2}
          accentColor="amber"
        />
        <StatCard
          title="Upcoming Visits"
          value={analytics.upcomingAppointmentsCount}
          subtitle="Next 7 days"
          icon={Calendar}
          accentColor="violet"
        />
        <StatCard
          title="Avg Posture Accuracy"
          value={`${analytics.averagePostureAccuracy}%`}
          subtitle="Across all sessions"
          icon={Crosshair}
          accentColor="emerald"
        />
        <StatCard
          title="Reports Signed Off"
          value={`${signedOff}/${MOCK_REPORTS.length}`}
          subtitle={`${avgAccuracy.toFixed(0)}% avg session accuracy`}
          icon={Percent}
          accentColor="blue"
        />
      </div>

      {/* Charts Row 1: Completion Trend */}
      <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 mb-6 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-primary" />
              Weekly Completion & Accuracy Trend
            </h3>
            <p className="text-[11px] text-muted-foreground mt-0.5">
              Completed sessions per day overlaid with average posture accuracy (%)
            </p>
          </div>
          <Badge variant="violet" className="text-[10px]">
            Last 7 Days
          </Badge>
        </div>

        <div className="h-72 w-full pt-2">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={analytics.completionTrend}>
              <defs>
                <linearGradient id="analyticsSessions" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.45} />
                  <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.0} />
                </linearGradient>
                <linearGradient id="analyticsAccuracy" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0.0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="day" stroke="#64748b" fontSize={11} />
              <YAxis yAxisId="left" stroke="#64748b" fontSize={11} />
              <YAxis
                yAxisId="right"
                orientation="right"
                domain={[0, 100]}
                stroke="#64748b"
                fontSize={11}
              />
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
                dataKey="sessions"
                stroke="#3b82f6"
                strokeWidth={2}
                fillOpacity={1}
                fill="url(#analyticsSessions)"
                name="Completed Sessions"
              />
              <Area
                yAxisId="right"
                type="monotone"
                dataKey="avgAccuracy"
                stroke="#8b5cf6"
                strokeWidth={2}
                strokeDasharray="5 3"
                fillOpacity={0}
                name="Avg Accuracy %"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Charts Row 2: Case Mix + Review Pipeline */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
          <div>
            <h3 className="text-sm font-bold text-white">Case Mix by Body Region</h3>
            <p className="text-[11px] text-muted-foreground mt-0.5">
              Distribution of active patients across treated conditions
            </p>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={analytics.conditionDistribution}
                layout="vertical"
                margin={{ top: 4, right: 16, left: 8, bottom: 4 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" horizontal={false} />
                <XAxis type="number" stroke="#64748b" fontSize={11} allowDecimals={false} />
                <YAxis
                  type="category"
                  dataKey="name"
                  stroke="#64748b"
                  fontSize={10}
                  width={130}
                />
                <Tooltip
                  cursor={{ fill: "rgba(148,163,184,0.06)" }}
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    borderColor: "#334155",
                    borderRadius: "8px",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="count" name="Patients" radius={[0, 6, 6, 0]} barSize={18}>
                  {analytics.conditionDistribution.map((_, index) => (
                    <Cell key={index} fill={DISTRIBUTION_COLORS[index % DISTRIBUTION_COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
          <div>
            <h3 className="text-sm font-bold text-white">Review Pipeline & Benchmarks</h3>
            <p className="text-[11px] text-muted-foreground mt-0.5">
              Clinical throughput against platform quality thresholds
            </p>
          </div>

          <div className="space-y-4 pt-1">
            {[
              {
                label: "Weekly Adherence Rate",
                value: analytics.weeklyAdherenceRate,
                target: 85,
                color: "bg-emerald-400",
              },
              {
                label: "Average Posture Accuracy",
                value: analytics.averagePostureAccuracy,
                target: 88,
                color: "bg-primary",
              },
              {
                label: "Reports Signed Off",
                value: Math.round((signedOff / MOCK_REPORTS.length) * 100),
                target: 100,
                color: "bg-violet-400",
              },
              {
                label: "Active Program Rate",
                value: Math.round((analytics.activePatients / analytics.totalPatients) * 100),
                target: 80,
                color: "bg-amber-400",
              },
            ].map((metric) => (
              <div key={metric.label}>
                <div className="flex items-center justify-between text-xs mb-1.5">
                  <span className="text-slate-300 font-medium">{metric.label}</span>
                  <span className="text-slate-400">
                    <span className="text-white font-bold">{metric.value}%</span>
                    <span className="text-muted-foreground"> / target {metric.target}%</span>
                  </span>
                </div>
                <div className="w-full bg-slate-800 rounded-full h-2 overflow-hidden">
                  <div
                    className={`h-2 rounded-full ${metric.color} transition-all duration-500`}
                    style={{ width: `${Math.min(metric.value, 100)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>

          <div className="mt-2 p-3 rounded-lg bg-primary/5 border border-primary/20">
            <p className="text-[11px] text-slate-300 leading-relaxed">
              <span className="text-primary font-semibold">Insight:</span> Lumbar and cervical
              programs account for 61% of your caseload. Posture accuracy is trending upward for
              the fourth consecutive week — consider progressing {analytics.pendingReports} pending
              reports to advanced exercise protocols after sign-off.
            </p>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
