"use client";

import React, { useEffect, useState } from "react";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { StatCard } from "@/components/shared/stat-card";
import { Badge } from "@/components/ui/badge";
import { MOCK_PATIENT_ANALYTICS, MOCK_PATIENTS } from "@/data/mock-data";
import { sessionService } from "@/services/session.service";
import { ExerciseSession } from "@/types";
import {
  Flame,
  CheckCircle2,
  Timer,
  Crosshair,
  TrendingUp,
  BarChart3,
  Target,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  Area,
  ComposedChart,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Legend,
  ReferenceLine,
} from "recharts";

export default function PatientProgressPage() {
  const analytics = MOCK_PATIENT_ANALYTICS;
  const patient = MOCK_PATIENTS[0];
  const [realSessions, setRealSessions] = useState<ExerciseSession[]>([]);

  useEffect(() => {
    setRealSessions(sessionService.getLocalSessions());
  }, []);

  const totalReps = analytics.weeklyProgress.reduce((sum, d) => sum + d.repsCompleted, 0);
  const targetReps = analytics.weeklyProgress.reduce((sum, d) => sum + d.targetReps, 0);
  const adherenceRate = Math.round((totalReps / targetReps) * 100);

  return (
    <DashboardLayout>
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8 pb-4 border-b border-border/60">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-primary/10 border border-primary/20">
            <BarChart3 className="w-5 h-5 text-primary" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-100">My Progress</h1>
            <p className="text-sm text-muted-foreground mt-0.5">
              Objective recovery metrics from your AI-guided rehabilitation sessions
            </p>
          </div>
        </div>

        <Badge variant="success" className="text-xs w-fit">
          {analytics.recoveryProgressPercent}% Recovery Milestone
        </Badge>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 mb-8">
        <StatCard
          title="Daily Streak"
          value={`${analytics.dailyStreak} days`}
          subtitle="Keep it going"
          icon={Flame}
          accentColor="amber"
        />
        <StatCard
          title="Total Sessions"
          value={analytics.totalSessionsCompleted}
          subtitle="All time"
          icon={CheckCircle2}
          accentColor="emerald"
        />
        <StatCard
          title="Time Invested"
          value={`${Math.floor(analytics.totalTimeMinutes / 60)}h ${analytics.totalTimeMinutes % 60}m`}
          subtitle="Total rehab time"
          icon={Timer}
          accentColor="blue"
        />
        <StatCard
          title="Avg Accuracy"
          value={`${analytics.averageAccuracy}%`}
          subtitle="Posture quality"
          icon={Crosshair}
          accentColor="violet"
        />
        <StatCard
          title="Weekly Adherence"
          value={`${adherenceRate}%`}
          subtitle={`${totalReps}/${targetReps} target reps`}
          icon={Target}
          accentColor="emerald"
          trend={{ value: adherenceRate >= 90 ? "On track" : "Below target", isPositive: adherenceRate >= 90 }}
        />
      </div>

      {/* Weekly Repetitions */}
      <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 mb-6 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-primary" />
              Weekly Repetition Completion
            </h3>
            <p className="text-[11px] text-muted-foreground mt-0.5">
              Daily completed repetitions against your prescribed target
            </p>
          </div>
          <Badge variant={adherenceRate >= 90 ? "success" : "warning"} className="text-[10px]">
            {adherenceRate}% Adherence
          </Badge>
        </div>

        <div className="h-64 w-full pt-2">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={analytics.weeklyProgress}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="day" stroke="#64748b" fontSize={11} />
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
              <Legend wrapperStyle={{ fontSize: "11px" }} />
              <Bar dataKey="targetReps" name="Daily Target" fill="#334155" radius={[4, 4, 0, 0]} barSize={14} />
              <Bar dataKey="repsCompleted" name="Completed" fill="#10b981" radius={[4, 4, 0, 0]} barSize={14} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Accuracy + ROM */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
          <div>
            <h3 className="text-sm font-bold text-white">Posture Accuracy Trend</h3>
            <p className="text-[11px] text-muted-foreground mt-0.5">
              Accuracy score achieved across your last {analytics.accuracyHistory.length} sessions
            </p>
          </div>

          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={analytics.accuracyHistory}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="session" stroke="#64748b" fontSize={10} />
                <YAxis domain={[0, 100]} stroke="#64748b" fontSize={11} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    borderColor: "#334155",
                    borderRadius: "8px",
                    fontSize: "12px",
                  }}
                />
                <ReferenceLine
                  y={85}
                  stroke="#f59e0b"
                  strokeDasharray="5 4"
                  label={{ value: "Target 85%", fill: "#f59e0b", fontSize: 10, position: "insideTopRight" }}
                />
                <Line
                  type="monotone"
                  dataKey="accuracy"
                  stroke="#8b5cf6"
                  strokeWidth={2.5}
                  dot={{ r: 4, fill: "#8b5cf6" }}
                  activeDot={{ r: 6 }}
                  name="Accuracy %"
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
          <div>
            <h3 className="text-sm font-bold text-white">Range of Motion Recovery</h3>
            <p className="text-[11px] text-muted-foreground mt-0.5">
              Angle achieved vs normal physiological range across treatment
            </p>
          </div>

          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={analytics.romHistory}>
                <defs>
                  <linearGradient id="romAchieved" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.45} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="date" stroke="#64748b" fontSize={10} />
                <YAxis stroke="#64748b" fontSize={11} />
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
                  type="monotone"
                  dataKey="angleAchieved"
                  stroke="#3b82f6"
                  strokeWidth={2}
                  fillOpacity={1}
                  fill="url(#romAchieved)"
                  name="Angle Achieved"
                />
                <Line
                  type="monotone"
                  dataKey="normalRange"
                  stroke="#10b981"
                  strokeWidth={2}
                  strokeDasharray="6 4"
                  dot={false}
                  name="Normal Range"
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Recovery milestone summary */}
      <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-white">Recovery Milestone</h3>
            <p className="text-[11px] text-muted-foreground mt-0.5">
              Program started {patient.treatmentStartDate} · under {patient.assignedDoctorName}
            </p>
          </div>
          <span className="text-2xl font-extrabold text-primary">
            {analytics.recoveryProgressPercent}%
          </span>
        </div>

        <div className="w-full bg-slate-800 rounded-full h-3 overflow-hidden">
          <div
            className="h-3 rounded-full bg-gradient-to-r from-primary via-accent to-emerald-400 transition-all duration-700"
            style={{ width: `${analytics.recoveryProgressPercent}%` }}
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
          <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
            <span className="text-muted-foreground">Milestones Cleared</span>
            <p className="text-slate-100 font-bold mt-1">4 of 6</p>
          </div>
          <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
            <span className="text-muted-foreground">Next Review</span>
            <p className="text-slate-100 font-bold mt-1">Nov 14, 2026</p>
          </div>
          <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
            <span className="text-muted-foreground">Projected Completion</span>
            <p className="text-emerald-400 font-bold mt-1">Ahead of schedule</p>
          </div>
        </div>
      </div>

      {/* Recorded Live AI Sessions */}
      <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 mt-6 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-sm font-bold text-white">Recorded Live AI Sessions</h3>
            <p className="text-[11px] text-muted-foreground mt-0.5">
              Actual sessions completed in AI Rehab Live (valid vs. incorrect repetitions)
            </p>
          </div>
          <Badge variant="violet" className="text-[10px]">
            {realSessions.length} Recorded
          </Badge>
        </div>

        {realSessions.length === 0 ? (
          <p className="text-xs text-muted-foreground">
            No live AI sessions recorded yet. Complete a session in AI Rehab Live to see real metrics here.
          </p>
        ) : (
          <div className="space-y-2">
            {realSessions.slice(0, 8).map((s) => (
              <div
                key={s.id}
                className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 flex flex-wrap items-center justify-between gap-3 text-xs"
              >
                <div>
                  <p className="font-semibold text-white">{s.exerciseTitle}</p>
                  <p className="text-[11px] text-muted-foreground">
                    {new Date(s.timestamp).toLocaleString()} · {Math.floor(s.durationSeconds / 60)}m{" "}
                    {s.durationSeconds % 60}s
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-emerald-400 font-semibold">
                    {s.repsCompleted}/{s.repsTarget} valid
                  </span>
                  {typeof s.incorrectRepsCompleted === "number" && (
                    <span className="text-red-400 font-semibold">
                      {s.incorrectRepsCompleted} invalid
                    </span>
                  )}
                  <Badge variant="outline" className="text-[10px]">
                    {s.accuracyScore}% acc
                  </Badge>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
