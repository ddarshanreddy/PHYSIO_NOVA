"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/shared/empty-state";
import { reportsService } from "@/services/reports.service";
import { MOCK_PATIENTS } from "@/data/mock-data";
import { SessionReport } from "@/types";
import {
  FileText,
  Clock,
  Repeat,
  Target,
  Activity,
  Sparkles,
  Stethoscope,
  CheckCircle2,
  Hourglass,
} from "lucide-react";

export default function PatientReportsPage() {
  const router = useRouter();
  const patient = MOCK_PATIENTS[0];
  const [reports, setReports] = useState<SessionReport[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [expandedId, setExpandedId] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    reportsService.getReports(patient.id).then((result) => {
      if (active) {
        setReports(result);
        setIsLoading(false);
      }
    });
    return () => {
      active = false;
    };
  }, [patient.id]);

  const stats = useMemo(() => {
    if (reports.length === 0) return null;
    const avgAccuracy =
      reports.reduce((sum, r) => sum + r.postureAccuracyAvg, 0) / reports.length;
    const avgRom =
      reports.reduce((sum, r) => sum + r.romAchievementPercent, 0) / reports.length;
    const totalMinutes = reports.reduce((sum, r) => sum + r.durationMinutes, 0);
    const signed = reports.filter((r) => r.therapistSignOff).length;
    return { avgAccuracy, avgRom, totalMinutes, signed };
  }, [reports]);

  return (
    <DashboardLayout>
      {/* Header */}
      <div className="flex items-center gap-3 mb-6">
        <div className="p-2 rounded-lg bg-primary/10 border border-primary/20">
          <FileText className="w-5 h-5 text-primary" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Session Reports</h1>
          <p className="text-sm text-muted-foreground">
            AI-generated summaries of your rehabilitation sessions, reviewed by your therapist
          </p>
        </div>
      </div>

      {/* Summary Strip */}
      {stats && (
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mb-6">
          <div className="p-4 rounded-xl border border-border/80 bg-slate-900/60">
            <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
              Reports Generated
            </span>
            <p className="text-xl font-bold text-white mt-1">{reports.length}</p>
          </div>
          <div className="p-4 rounded-xl border border-border/80 bg-slate-900/60">
            <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
              Avg Posture Accuracy
            </span>
            <p className="text-xl font-bold text-emerald-400 mt-1">
              {stats.avgAccuracy.toFixed(1)}%
            </p>
          </div>
          <div className="p-4 rounded-xl border border-border/80 bg-slate-900/60">
            <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
              Avg ROM Achievement
            </span>
            <p className="text-xl font-bold text-primary mt-1">{stats.avgRom.toFixed(1)}%</p>
          </div>
          <div className="p-4 rounded-xl border border-border/80 bg-slate-900/60">
            <span className="text-[10px] uppercase tracking-wider text-muted-foreground">
              Reviewed by Therapist
            </span>
            <p className="text-xl font-bold text-violet-300 mt-1">
              {stats.signed}/{reports.length}
            </p>
          </div>
        </div>
      )}

      {/* Reports */}
      {isLoading ? (
        <div className="space-y-3">
          {[0, 1].map((i) => (
            <div
              key={i}
              className="h-40 rounded-xl border border-border/60 bg-slate-900/50 animate-pulse"
            />
          ))}
        </div>
      ) : reports.length === 0 ? (
        <EmptyState
          icon={FileText}
          title="No session reports yet"
          description="Complete your first AI-guided rehabilitation session and your report will appear here for therapist review."
          actionLabel="Start a Session"
          onAction={() => router.push("/patient/ai-rehab")}
        />
      ) : (
        <div className="space-y-4">
          {reports.map((report) => {
            const isExpanded = expandedId === report.id;

            return (
              <div
                key={report.id}
                className="rounded-xl border border-border/80 bg-slate-900/60 p-5"
              >
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-bold text-slate-100">
                        {report.exerciseTitle}
                      </span>
                      <Badge variant="secondary" className="text-[10px]">
                        {report.date}
                      </Badge>
                      <Badge variant="default" className="text-[10px]">
                        {report.sessionId}
                      </Badge>
                    </div>
                    <p className="text-[11px] text-muted-foreground mt-1 flex items-center gap-1.5">
                      <Stethoscope className="w-3 h-3" />
                      Reviewed by {report.doctorName}
                    </p>
                  </div>

                  {report.therapistSignOff ? (
                    <Badge variant="success" className="text-[10px] flex items-center gap-1 shrink-0">
                      <CheckCircle2 className="w-3 h-3" />
                      Therapist Approved
                    </Badge>
                  ) : (
                    <Badge variant="warning" className="text-[10px] flex items-center gap-1 shrink-0">
                      <Hourglass className="w-3 h-3" />
                      Awaiting Review
                    </Badge>
                  )}
                </div>

                {/* Metrics */}
                <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mt-4">
                  <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
                    <span className="text-[10px] uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
                      <Clock className="w-3 h-3 text-primary" /> Duration
                    </span>
                    <p className="text-lg font-bold text-white mt-1">
                      {report.durationMinutes}
                      <span className="text-xs text-muted-foreground font-medium ml-1">min</span>
                    </p>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
                    <span className="text-[10px] uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
                      <Repeat className="w-3 h-3 text-primary" /> Repetitions
                    </span>
                    <p className="text-lg font-bold text-white mt-1">{report.repsCompleted}</p>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
                    <span className="text-[10px] uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
                      <Target className="w-3 h-3 text-primary" /> Accuracy
                    </span>
                    <p
                      className={`text-lg font-bold mt-1 ${
                        report.postureAccuracyAvg >= 90
                          ? "text-emerald-400"
                          : report.postureAccuracyAvg >= 80
                          ? "text-amber-400"
                          : "text-red-400"
                      }`}
                    >
                      {report.postureAccuracyAvg}%
                    </p>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
                    <span className="text-[10px] uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
                      <Activity className="w-3 h-3 text-primary" /> ROM
                    </span>
                    <p className="text-lg font-bold text-primary mt-1">
                      {report.romAchievementPercent}%
                    </p>
                  </div>
                </div>

                {/* Expand */}
                <button
                  onClick={() => setExpandedId(isExpanded ? null : report.id)}
                  className="mt-4 flex items-center gap-1.5 text-xs text-primary hover:underline font-medium"
                >
                  <Sparkles className="w-3.5 h-3.5" />
                  {isExpanded ? "Hide details" : "Show AI insights & therapist notes"}
                </button>

                {isExpanded && (
                  <div className="mt-3 grid grid-cols-1 md:grid-cols-2 gap-4 animate-in fade-in duration-200">
                    <div className="p-3 rounded-lg bg-violet-500/5 border border-violet-500/20">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-violet-300 mb-2 flex items-center gap-1.5">
                        <Sparkles className="w-3 h-3" />
                        AI Insights
                      </p>
                      <ul className="space-y-1.5">
                        {report.aiInsights.map((insight, idx) => (
                          <li
                            key={idx}
                            className="text-[11px] text-slate-300 leading-relaxed flex gap-2"
                          >
                            <span className="text-violet-400 font-bold shrink-0">{idx + 1}.</span>
                            {insight}
                          </li>
                        ))}
                      </ul>
                    </div>

                    <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
                      <p className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground mb-2">
                        Therapist Notes
                      </p>
                      <p className="text-[11px] text-slate-300 leading-relaxed">
                        {report.doctorNotes || "No notes recorded yet."}
                      </p>
                    </div>
                  </div>
                )}
              </div>
            );
          })}

          <div className="flex justify-center pt-2">
            <Button asChild variant="outline" size="sm" className="text-xs">
              <Link href="/patient/progress">View Full Progress Analytics</Link>
            </Button>
          </div>
        </div>
      )}
    </DashboardLayout>
  );
}
