"use client";

import React from "react";
import Link from "next/link";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { StatCard } from "@/components/shared/stat-card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  MOCK_DOCTOR,
  MOCK_PATIENTS,
  MOCK_REPORTS,
  MOCK_APPOINTMENTS,
  MOCK_DOCTOR_ANALYTICS,
} from "@/data/mock-data";
import {
  Users,
  Activity,
  FileCheck2,
  Calendar,
  TrendingUp,
  Plus,
  ArrowRight,
  Video,
  Clock,
  Sparkles,
  Stethoscope,
} from "lucide-react";
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";

export default function DoctorDashboardPage() {
  return (
    <DashboardLayout>
      <div className="space-y-8">
        {/* Top Clinical Greeting & Fast Actions */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-border/60">
          <div>
            <div className="flex items-center gap-2">
              <Badge variant="default" className="text-[10px]">
                CLINICAL PORTAL
              </Badge>
              <span className="text-xs text-muted-foreground">
                {MOCK_DOCTOR.clinicName}
              </span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-white mt-1">
              Welcome back, {MOCK_DOCTOR.fullName}
            </h1>
            <p className="text-xs text-muted-foreground mt-0.5">
              You have 3 patients actively exercising now and 5 session reports pending clinical review.
            </p>
          </div>

          <div className="flex items-center gap-2.5">
            <Button asChild variant="outline" size="sm" className="text-xs">
              <Link href="/doctor/exercises/upload">
                <Plus className="w-3.5 h-3.5 mr-1.5" />
                <span>Upload Exercise</span>
              </Link>
            </Button>
            <Button asChild variant="default" size="sm" className="text-xs shadow-md shadow-primary/20">
              <Link href="/doctor/prescriptions">
                <Plus className="w-3.5 h-3.5 mr-1.5" />
                <span>New Prescription</span>
              </Link>
            </Button>
          </div>
        </div>

        {/* Clinical Metric Overview Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            title="Total Active Patients"
            value={MOCK_DOCTOR_ANALYTICS.totalPatients}
            subtitle="24 adherent this week"
            icon={Users}
            trend={{ value: "12%", isPositive: true }}
            accentColor="blue"
          />
          <StatCard
            title="Currently Exercising"
            value={MOCK_DOCTOR_ANALYTICS.patientsExercisingNow}
            subtitle="Real-time telemetry stream"
            icon={Activity}
            accentColor="emerald"
          />
          <StatCard
            title="Pending Reports"
            value={MOCK_DOCTOR_ANALYTICS.pendingReports}
            subtitle="Requires therapist sign-off"
            icon={FileCheck2}
            accentColor="amber"
          />
          <StatCard
            title="Today's Appointments"
            value={MOCK_APPOINTMENTS.length}
            subtitle="Next at 2:00 PM EST"
            icon={Calendar}
            accentColor="violet"
          />
        </div>

        {/* Middle Section: Chart & Live Telemetry Feed */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Adherence & Accuracy Chart */}
          <div className="lg:col-span-2 rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-bold text-white flex items-center gap-2">
                  <TrendingUp className="w-4 h-4 text-primary" />
                  <span>Weekly Patient Exercise Completion Trend</span>
                </h3>
                <p className="text-[11px] text-muted-foreground mt-0.5">
                  Completed sessions vs average posture accuracy score (%)
                </p>
              </div>
              <Badge variant="success" className="text-[10px]">
                89.4% Avg Accuracy
              </Badge>
            </div>

            <div className="h-64 w-full pt-2">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={MOCK_DOCTOR_ANALYTICS.completionTrend}>
                  <defs>
                    <linearGradient id="colorSessions" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.4} />
                      <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.0} />
                    </linearGradient>
                    <linearGradient id="colorAccuracy" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.4} />
                      <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0.0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="day" stroke="#64748b" fontSize={11} />
                  <YAxis stroke="#64748b" fontSize={11} domain={[0, 100]} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0f172a",
                      borderColor: "#334155",
                      borderRadius: "8px",
                      fontSize: "12px",
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="avgAccuracy"
                    stroke="#8b5cf6"
                    strokeWidth={2}
                    fillOpacity={1}
                    fill="url(#colorAccuracy)"
                    name="Accuracy %"
                  />
                  <Area
                    type="monotone"
                    dataKey="sessions"
                    stroke="#3b82f6"
                    strokeWidth={2}
                    fillOpacity={1}
                    fill="url(#colorSessions)"
                    name="Completed Sessions"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Real-time Exercising Patients stream */}
          <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4 flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between pb-3 border-b border-border/50">
                <span className="text-xs font-bold text-white uppercase tracking-wider flex items-center gap-1.5">
                  <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                  Live Patient Sessions
                </span>
                <span className="text-[10px] text-muted-foreground">3 Active</span>
              </div>

              <div className="space-y-3 pt-3">
                <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-slate-100">Eleanor Vance</span>
                    <Badge variant="success" className="text-[10px]">
                      92% Acc
                    </Badge>
                  </div>
                  <p className="text-[11px] text-muted-foreground">
                    Chin Tucks • Rep 8 of 10
                  </p>
                  <div className="w-full bg-slate-800 rounded-full h-1.5 overflow-hidden">
                    <div className="bg-primary h-1.5 rounded-full w-[80%]" />
                  </div>
                </div>

                <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-slate-100">James Wilson</span>
                    <Badge variant="warning" className="text-[10px]">
                      84% Acc
                    </Badge>
                  </div>
                  <p className="text-[11px] text-muted-foreground">
                    Pelvic Tilts • Rep 5 of 12
                  </p>
                  <div className="w-full bg-slate-800 rounded-full h-1.5 overflow-hidden">
                    <div className="bg-amber-400 h-1.5 rounded-full w-[42%]" />
                  </div>
                </div>

                <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold text-slate-100">Maria Chen</span>
                    <Badge variant="success" className="text-[10px]">
                      96% Acc
                    </Badge>
                  </div>
                  <p className="text-[11px] text-muted-foreground">
                    Straight Leg Raises • Set 2
                  </p>
                  <div className="w-full bg-slate-800 rounded-full h-1.5 overflow-hidden">
                    <div className="bg-primary h-1.5 rounded-full w-[60%]" />
                  </div>
                </div>
              </div>
            </div>

            <Button asChild variant="outline" size="sm" className="w-full text-xs mt-3">
              <Link href="/doctor/patients">View All Patient Records &rarr;</Link>
            </Button>
          </div>
        </div>

        {/* Lower Row: Pending Reports & Upcoming Visits */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Pending Session Reports */}
          <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-border/50">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <FileCheck2 className="w-4 h-4 text-amber-400" />
                <span>Pending Session Reports</span>
              </h3>
              <Link href="/doctor/reports" className="text-xs text-primary hover:underline font-medium">
                View All &rarr;
              </Link>
            </div>

            <div className="space-y-2.5">
              {MOCK_REPORTS.map((rep) => (
                <div
                  key={rep.id}
                  className="p-3 rounded-xl bg-slate-950/50 border border-slate-800 flex items-center justify-between gap-3 text-xs"
                >
                  <div>
                    <p className="font-semibold text-slate-100">{rep.patientName}</p>
                    <p className="text-[11px] text-muted-foreground">
                      {rep.exerciseTitle} • {rep.date} • {rep.repsCompleted} reps
                    </p>
                  </div>
                  <div className="text-right">
                    <span className="font-bold text-primary block">{rep.postureAccuracyAvg}% Acc</span>
                    <span className="text-[10px] text-emerald-400">
                      {rep.therapistSignOff ? "Signed Off" : "Needs Review"}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Upcoming Telehealth & Clinic Appointments */}
          <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-border/50">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <Calendar className="w-4 h-4 text-violet-400" />
                <span>Upcoming Consultations</span>
              </h3>
              <Link href="/doctor/appointments" className="text-xs text-primary hover:underline font-medium">
                Calendar &rarr;
              </Link>
            </div>

            <div className="space-y-2.5">
              {MOCK_APPOINTMENTS.map((app) => (
                <div
                  key={app.id}
                  className="p-3 rounded-xl bg-slate-950/50 border border-slate-800 flex items-center justify-between gap-3 text-xs"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="font-semibold text-slate-100">{app.patientName}</p>
                      <Badge variant="violet" className="text-[9px]">
                        {app.type}
                      </Badge>
                    </div>
                    <p className="text-[11px] text-muted-foreground mt-0.5 flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      {new Date(app.dateTime).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                    </p>
                  </div>

                  {app.meetingUrl ? (
                    <Button asChild variant="outline" size="sm" className="text-[11px] h-7">
                      <a href={app.meetingUrl} target="_blank" rel="noreferrer">
                        <Video className="w-3 h-3 mr-1 text-primary" />
                        Join Telehealth
                      </a>
                    </Button>
                  ) : (
                    <span className="text-[10px] text-slate-400">In Clinic</span>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}

