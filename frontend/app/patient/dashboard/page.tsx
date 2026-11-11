"use client";

import React, { useMemo } from "react";
import Link from "next/link";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { StatCard } from "@/components/shared/stat-card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ExerciseCard } from "@/components/patient/exercise-card";
import {
  MOCK_PATIENTS,
  MOCK_CONDITIONS,
  MOCK_EXERCISES,
  MOCK_PRESCRIPTIONS,
  MOCK_APPOINTMENTS,
  MOCK_PATIENT_ANALYTICS,
} from "@/data/mock-data";
import {
  Flame,
  CheckCircle2,
  Crosshair,
  TrendingUp,
  HeartPulse,
  Dumbbell,
  Calendar,
  Play,
  ArrowRight,
  Video,
  Clock,
  FileText,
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

export default function PatientDashboardPage() {
  const patient = MOCK_PATIENTS[0];
  const analytics = MOCK_PATIENT_ANALYTICS;
  const assignedCondition = MOCK_CONDITIONS.find(
    (c) => c.id === patient.assignedConditionId
  );

  const myPrescriptions = useMemo(
    () => MOCK_PRESCRIPTIONS.filter((p) => p.patientId === patient.id),
    [patient.id]
  );

  const myExercises = useMemo(() => {
    const ids = new Set(myPrescriptions.map((p) => p.exerciseId));
    const prescribed = MOCK_EXERCISES.filter((e) => ids.has(e.id));
    return prescribed.length > 0 ? prescribed : MOCK_EXERCISES.slice(0, 3);
  }, [myPrescriptions]);

  const myAppointments = useMemo(
    () =>
      MOCK_APPOINTMENTS.filter((a) => a.patientId === patient.id).sort(
        (a, b) => new Date(a.dateTime).getTime() - new Date(b.dateTime).getTime()
      ),
    [patient.id]
  );

  const nextAppointment = myAppointments[0];

  return (
    <DashboardLayout>
      <div className="space-y-8">
        {/* Greeting */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-border/60">
          <div>
            <div className="flex items-center gap-2">
              <Badge variant="violet" className="text-[10px]">
                PATIENT PORTAL
              </Badge>
              <span className="text-xs text-muted-foreground">
                Under care of {patient.assignedDoctorName}
              </span>
            </div>
            <h1 className="text-2xl sm:text-3xl font-extrabold text-white mt-1">
              Welcome back, {patient.fullName.split(" ")[0]}
            </h1>
            <p className="text-xs text-muted-foreground mt-0.5">
              {analytics.dailyStreak}-day streak active — keep your rehabilitation momentum going.
            </p>
          </div>

          <div className="flex items-center gap-2.5">
            <Button asChild variant="outline" size="sm" className="text-xs">
              <Link href="/patient/exercises">
                <Dumbbell className="w-3.5 h-3.5 mr-1.5" />
                <span>My Exercises</span>
              </Link>
            </Button>
            <Button
              asChild
              variant="default"
              size="sm"
              className="text-xs shadow-md shadow-primary/20"
            >
              <Link href="/patient/ai-rehab">
                <Play className="w-3.5 h-3.5 mr-1.5 fill-current" />
                <span>Start AI Rehab</span>
              </Link>
            </Button>
          </div>
        </div>

        {/* KPI Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard
            title="Daily Streak"
            value={`${analytics.dailyStreak} days`}
            subtitle="Consecutive activity"
            icon={Flame}
            accentColor="amber"
            trend={{ value: "2 days", isPositive: true }}
          />
          <StatCard
            title="Sessions Completed"
            value={analytics.totalSessionsCompleted}
            subtitle={`${analytics.totalTimeMinutes} minutes total`}
            icon={CheckCircle2}
            accentColor="emerald"
          />
          <StatCard
            title="Average Accuracy"
            value={`${analytics.averageAccuracy}%`}
            subtitle="Posture accuracy score"
            icon={Crosshair}
            accentColor="blue"
            trend={{ value: "3.4%", isPositive: true }}
          />
          <StatCard
            title="Recovery Progress"
            value={`${analytics.recoveryProgressPercent}%`}
            subtitle={`Since ${patient.treatmentStartDate}`}
            icon={TrendingUp}
            accentColor="violet"
          />
        </div>

        {/* Middle: Assigned Condition + Weekly Chart */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Assigned Condition */}
          <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-border/50">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <HeartPulse className="w-4 h-4 text-primary" />
                Assigned Condition
              </h3>
              <Badge variant="success" className="text-[10px]">
                Active Program
              </Badge>
            </div>

            {assignedCondition && (
              <>
                <div>
                  <p className="text-lg font-bold text-white">{assignedCondition.name}</p>
                  <p className="text-xs text-primary font-medium mt-0.5">
                    {assignedCondition.subCategory}
                  </p>
                  <p className="text-[11px] text-muted-foreground leading-relaxed mt-2">
                    {assignedCondition.description}
                  </p>
                </div>

                <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
                  <span className="text-[10px] uppercase tracking-wider text-muted-foreground font-semibold">
                    Today&apos;s Key Exercise
                  </span>
                  <p className="text-sm font-semibold text-slate-100 mt-1">
                    {assignedCondition.defaultExerciseName}
                  </p>
                </div>

                <div className="space-y-1.5">
                  <span className="text-[10px] uppercase tracking-wider text-muted-foreground font-semibold">
                    Rehab Goals
                  </span>
                  <ul className="space-y-1">
                    {assignedCondition.rehabGoals.map((goal, idx) => (
                      <li
                        key={idx}
                        className="text-[11px] text-slate-300 flex gap-2 items-start"
                      >
                        <CheckCircle2 className="w-3 h-3 text-emerald-400 shrink-0 mt-0.5" />
                        {goal}
                      </li>
                    ))}
                  </ul>
                </div>

                <Button asChild variant="outline" size="sm" className="w-full text-xs">
                  <Link href="/patient/conditions">
                    View Condition Details
                    <ArrowRight className="w-3 h-3 ml-1.5" />
                  </Link>
                </Button>
              </>
            )}
          </div>

          {/* Weekly Rep Progress Chart */}
          <div className="lg:col-span-2 rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-bold text-white flex items-center gap-2">
                  <TrendingUp className="w-4 h-4 text-primary" />
                  Weekly Repetition Completion
                </h3>
                <p className="text-[11px] text-muted-foreground mt-0.5">
                  Completed repetitions vs prescribed daily target
                </p>
              </div>
              <Button asChild variant="ghost" size="sm" className="text-xs text-primary">
                <Link href="/patient/progress">
                  Full Progress Report
                  <ArrowRight className="w-3 h-3 ml-1" />
                </Link>
              </Button>
            </div>

            <div className="h-56 w-full pt-2">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={analytics.weeklyProgress}>
                  <defs>
                    <linearGradient id="dashReps" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#10b981" stopOpacity={0.45} />
                      <stop offset="95%" stopColor="#10b981" stopOpacity={0.0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="day" stroke="#64748b" fontSize={11} />
                  <YAxis stroke="#64748b" fontSize={11} />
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
                    dataKey="repsCompleted"
                    stroke="#10b981"
                    strokeWidth={2}
                    fillOpacity={1}
                    fill="url(#dashReps)"
                    name="Reps Completed"
                  />
                  <Area
                    type="monotone"
                    dataKey="targetReps"
                    stroke="#64748b"
                    strokeWidth={1.5}
                    strokeDasharray="5 4"
                    fillOpacity={0}
                    name="Daily Target"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>

        {/* Prescribed Exercises */}
        <div>
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-bold text-white flex items-center gap-2">
              <Dumbbell className="w-4 h-4 text-primary" />
              Your Prescribed Exercises
            </h3>
            <Link
              href="/patient/exercises"
              className="text-xs text-primary hover:underline font-medium"
            >
              View All &rarr;
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {myExercises.slice(0, 3).map((exercise) => (
              <ExerciseCard key={exercise.id} exercise={exercise} />
            ))}
          </div>
        </div>

        {/* Bottom: Reports + Appointments */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-3">
            <div className="flex items-center justify-between pb-3 border-b border-border/50">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <FileText className="w-4 h-4 text-violet-400" />
                Latest Session Report
              </h3>
              <Link
                href="/patient/reports"
                className="text-xs text-primary hover:underline font-medium"
              >
                All Reports &rarr;
              </Link>
            </div>

            <div className="p-4 rounded-xl bg-slate-950/50 border border-slate-800">
              <div className="flex items-center justify-between mb-2">
                <span className="text-xs font-semibold text-slate-100">
                  Chin Tucks · 12 min
                </span>
                <Badge variant="success" className="text-[10px]">
                  91% Accuracy
                </Badge>
              </div>
              <p className="text-[11px] text-muted-foreground leading-relaxed">
                Forward head displacement reduced by 14% compared to baseline. Hold consistency
                sustained above 4.8 seconds per repetition.
              </p>
            </div>

            <p className="text-[11px] text-muted-foreground">
              Your therapist reviews every report to fine-tune your program.
            </p>
          </div>

          <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-3">
            <div className="flex items-center justify-between pb-3 border-b border-border/50">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <Calendar className="w-4 h-4 text-amber-400" />
                Next Appointment
              </h3>
              <Link
                href="/patient/appointments"
                className="text-xs text-primary hover:underline font-medium"
              >
                Calendar &rarr;
              </Link>
            </div>

            {nextAppointment ? (
              <div className="p-4 rounded-xl bg-slate-950/50 border border-slate-800 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-100">
                    {nextAppointment.type}
                  </span>
                  <Badge variant="violet" className="text-[10px]">
                    {nextAppointment.status}
                  </Badge>
                </div>
                <p className="text-[11px] text-muted-foreground flex items-center gap-1.5">
                  <Clock className="w-3 h-3" />
                  {new Date(nextAppointment.dateTime).toLocaleDateString([], {
                    weekday: "long",
                    month: "long",
                    day: "numeric",
                  })}{" "}
                  at{" "}
                  {new Date(nextAppointment.dateTime).toLocaleTimeString([], {
                    hour: "2-digit",
                    minute: "2-digit",
                  })}
                </p>
                {nextAppointment.notes && (
                  <p className="text-[11px] text-slate-400 leading-relaxed">
                    {nextAppointment.notes}
                  </p>
                )}

                {nextAppointment.meetingUrl && (
                  <Button asChild variant="outline" size="sm" className="w-full text-xs mt-1">
                    <a href={nextAppointment.meetingUrl} target="_blank" rel="noreferrer">
                      <Video className="w-3.5 h-3.5 mr-1.5 text-primary" />
                      Join Telehealth Room
                    </a>
                  </Button>
                )}
              </div>
            ) : (
              <p className="text-xs text-muted-foreground p-4 rounded-xl border border-dashed border-border text-center">
                No upcoming appointments scheduled.
              </p>
            )}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
