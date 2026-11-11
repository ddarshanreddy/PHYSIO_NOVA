"use client";

import React, { useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import { Progress } from "@/components/ui/progress";
import {
  MOCK_PATIENTS,
  MOCK_PRESCRIPTIONS,
  MOCK_REPORTS,
  MOCK_PATIENT_ANALYTICS,
} from "@/data/mock-data";
import {
  ArrowLeft,
  User,
  Calendar,
  Phone,
  Mail,
  FileCheck2,
  TrendingUp,
  Cpu,
  CheckCircle2,
  Save,
  Clock,
  Dumbbell,
  AlertCircle,
} from "lucide-react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";

export default function PatientDetailPage() {
  const params = useParams();
  const patientId = params.patientId as string;

  const patient = MOCK_PATIENTS.find((p) => p.id === patientId) || MOCK_PATIENTS[0];
  const prescriptions = MOCK_PRESCRIPTIONS.filter((p) => p.patientId === patient.id);
  const reports = MOCK_REPORTS.filter((r) => r.patientId === patient.id);

  const [notes, setNotes] = useState(
    patient.medicalHistoryNotes ||
      "Patient reports consistent 80% improvement in cervical mobility during initial morning hours."
  );
  const [savedSuccess, setSavedSuccess] = useState(false);

  const handleSaveNotes = () => {
    setSavedSuccess(true);
    setTimeout(() => setSavedSuccess(false), 2500);
  };

  return (
    <DashboardLayout>
      <div className="space-y-6">
        {/* Navigation back */}
        <div className="flex items-center justify-between pb-3 border-b border-border/60">
          <Link
            href="/doctor/patients"
            className="inline-flex items-center gap-1.5 text-xs text-muted-foreground hover:text-white transition-colors"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Back to Patient Roster</span>
          </Link>

          <Button asChild variant="outline" size="sm" className="text-xs">
            <Link href="/doctor/prescriptions">Modify Prescription</Link>
          </Button>
        </div>

        {/* Patient Profile Header Card */}
        <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 flex flex-col md:flex-row items-start md:items-center justify-between gap-6 shadow-lg">
          <div className="flex items-center gap-4">
            <div className="w-16 h-16 rounded-2xl bg-gradient-to-tr from-primary to-accent flex items-center justify-center text-2xl font-bold text-white shadow-md">
              {patient.fullName.charAt(0)}
            </div>
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <h1 className="text-xl font-extrabold text-white">{patient.fullName}</h1>
                <Badge variant="default" className="text-[10px]">
                  {patient.id}
                </Badge>
              </div>
              <p className="text-xs text-primary font-medium">{patient.primaryCondition}</p>
              <div className="flex flex-wrap items-center gap-4 text-xs text-muted-foreground pt-1">
                <span className="flex items-center gap-1">
                  <Mail className="w-3 h-3" /> {patient.email}
                </span>
                <span className="flex items-center gap-1">
                  <Phone className="w-3 h-3" /> {patient.emergencyContact}
                </span>
                <span className="flex items-center gap-1">
                  <Calendar className="w-3 h-3" /> Started: {patient.treatmentStartDate}
                </span>
              </div>
            </div>
          </div>

          <div className="p-4 rounded-xl bg-slate-950/60 border border-slate-800 text-right min-w-[160px] self-stretch md:self-auto">
            <span className="text-[10px] text-muted-foreground uppercase font-semibold block">
              Treatment Adherence
            </span>
            <span className="text-2xl font-extrabold text-primary">
              {patient.recoveryMilestonePercent}%
            </span>
            <Progress value={patient.recoveryMilestonePercent || 70} className="h-1.5 mt-2" />
          </div>
        </div>

        {/* 2-Column Clinical Layout */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Column: Progress Telemetry & Session Reports */}
          <div className="lg:col-span-2 space-y-6">
            {/* Range of Motion & Accuracy Chart */}
            <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-sm font-bold text-white flex items-center gap-2">
                    <TrendingUp className="w-4 h-4 text-primary" />
                    <span>Range of Motion (ROM) Progression Curve</span>
                  </h3>
                  <p className="text-[11px] text-muted-foreground mt-0.5">
                    Measured joint angles achieved across consecutive sessions
                  </p>
                </div>
                <Badge variant="success" className="text-[10px]">
                  +4° Gain
                </Badge>
              </div>

              <div className="h-60 w-full pt-2">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={MOCK_PATIENT_ANALYTICS.romHistory}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="date" stroke="#64748b" fontSize={11} />
                    <YAxis stroke="#64748b" fontSize={11} unit="°" />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0f172a",
                        borderColor: "#334155",
                        borderRadius: "8px",
                        fontSize: "12px",
                      }}
                    />
                    <Line
                      type="monotone"
                      dataKey="angleAchieved"
                      stroke="#3b82f6"
                      strokeWidth={3}
                      dot={{ r: 4, fill: "#3b82f6" }}
                      name="Patient ROM Angle"
                    />
                    <Line
                      type="monotone"
                      dataKey="normalRange"
                      stroke="#64748b"
                      strokeDasharray="4 4"
                      strokeWidth={2}
                      name="Standard Target"
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Prescribed Exercise Protocol */}
            <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <Dumbbell className="w-4 h-4 text-accent" />
                <span>Active Prescription Plan</span>
              </h3>

              {prescriptions.length > 0 ? (
                prescriptions.map((p) => (
                  <div
                    key={p.id}
                    className="p-4 rounded-xl bg-slate-950/60 border border-slate-800 space-y-2 text-xs"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-sm text-slate-100">{p.exerciseTitle}</span>
                      <Badge variant="default" className="text-[10px]">
                        {p.status}
                      </Badge>
                    </div>
                    <p className="text-muted-foreground">{p.doctorNotes}</p>
                    <div className="flex items-center gap-4 pt-1 font-semibold text-slate-300">
                      <span>{p.targetReps} reps × {p.targetSets} sets</span>
                      <span>{p.frequencyPerWeek} days/week</span>
                      <span>Duration: {p.durationWeeks} weeks</span>
                    </div>
                  </div>
                ))
              ) : (
                <p className="text-xs text-muted-foreground">No active prescriptions on file.</p>
              )}
            </div>

            {/* Session Reports History */}
            <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold text-white flex items-center gap-2">
                  <FileCheck2 className="w-4 h-4 text-emerald-400" />
                  <span>Telemetry Session Reports</span>
                </h3>
                <span className="text-xs text-muted-foreground">{reports.length} records</span>
              </div>

              <div className="space-y-3">
                {reports.map((r) => (
                  <div
                    key={r.id}
                    className="p-4 rounded-xl bg-slate-950/60 border border-slate-800 space-y-2 text-xs"
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <span className="font-semibold text-slate-100">{r.exerciseTitle}</span>
                        <span className="text-muted-foreground text-[11px] ml-2">• {r.date}</span>
                      </div>
                      <Badge variant={r.therapistSignOff ? "success" : "warning"} className="text-[10px]">
                        {r.therapistSignOff ? "Signed Off" : "Pending Sign-Off"}
                      </Badge>
                    </div>

                    <div className="grid grid-cols-3 gap-2 py-2 text-[11px]">
                      <div>
                        <span className="text-muted-foreground">Accuracy:</span>{" "}
                        <strong className="text-primary">{r.postureAccuracyAvg}%</strong>
                      </div>
                      <div>
                        <span className="text-muted-foreground">Reps:</span>{" "}
                        <strong className="text-slate-200">{r.repsCompleted}</strong>
                      </div>
                      <div>
                        <span className="text-muted-foreground">Duration:</span>{" "}
                        <strong className="text-slate-200">{r.durationMinutes} mins</strong>
                      </div>
                    </div>

                    <p className="text-muted-foreground italic text-[11px] border-t border-slate-800/80 pt-1.5">
                      Doctor note: &ldquo;{r.doctorNotes}&rdquo;
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Right Column: AI Performance Insights & Doctor Notes Editor */}
          <div className="space-y-6">
            {/* AI Performance Summary */}
            <div className="rounded-2xl border border-primary/30 bg-primary/5 p-6 space-y-4">
              <div className="flex items-center gap-2 text-primary font-bold text-xs uppercase tracking-wider">
                <Cpu className="w-4 h-4" />
                <span>AI Biomechanical Summary</span>
              </div>

              <div className="space-y-3 text-xs">
                <div className="p-3 rounded-xl bg-slate-900/90 border border-slate-800 space-y-1">
                  <span className="font-semibold text-slate-200 flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                    Optimal Movement Symmetry
                  </span>
                  <p className="text-[11px] text-muted-foreground leading-relaxed">
                    Shoulder scapular deviation maintained within acceptable 3° margin.
                  </p>
                </div>

                <div className="p-3 rounded-xl bg-slate-900/90 border border-slate-800 space-y-1">
                  <span className="font-semibold text-slate-200 flex items-center gap-1.5">
                    <AlertCircle className="w-3.5 h-3.5 text-amber-400" />
                    Tempo Cadence Observation
                  </span>
                  <p className="text-[11px] text-muted-foreground leading-relaxed">
                    Slight acceleration observed during eccentric phase on repetitions 8 through 10.
                  </p>
                </div>
              </div>
            </div>

            {/* Doctor Clinical Notes Editor */}
            <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-4">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <span>Clinician Session Notes</span>
              </h3>
              <p className="text-xs text-muted-foreground">
                Document observational notes, manual therapy adjustments, and prescription progression.
              </p>

              <Textarea
                rows={5}
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                className="text-xs"
                placeholder="Enter clinician notes for this patient..."
              />

              <div className="flex items-center justify-between pt-1">
                {savedSuccess ? (
                  <span className="text-xs text-emerald-400 flex items-center gap-1">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Notes updated
                  </span>
                ) : (
                  <span className="text-[11px] text-muted-foreground">Autosave ready</span>
                )}

                <Button onClick={handleSaveNotes} size="sm" className="text-xs">
                  <Save className="w-3.5 h-3.5 mr-1.5" />
                  Save Notes
                </Button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}

