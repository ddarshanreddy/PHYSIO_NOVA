"use client";

import React, { useEffect, useMemo, useState } from "react";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import { EmptyState } from "@/components/shared/empty-state";
import {
  Dialog,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
  DialogClose,
} from "@/components/ui/dialog";
import { MOCK_REPORTS, MOCK_PATIENTS } from "@/data/mock-data";
import { reportsService } from "@/services/reports.service";
import { SessionReport } from "@/types";
import {
  FileText,
  CheckCircle2,
  Sparkles,
  Clock,
  Repeat,
  Target,
  Activity,
  PenLine,
  Filter,
} from "lucide-react";

type ReportFilter = "all" | "pending" | "signed";

export default function DoctorReportsPage() {
  const [reports, setReports] = useState<SessionReport[]>(MOCK_REPORTS);
  const [filter, setFilter] = useState<ReportFilter>("all");
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [signOffTarget, setSignOffTarget] = useState<SessionReport | null>(null);
  const [signOffNotes, setSignOffNotes] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(null), 4000);
    return () => clearTimeout(timer);
  }, [toast]);

  const filteredReports = useMemo(() => {
    if (filter === "pending") return reports.filter((r) => !r.therapistSignOff);
    if (filter === "signed") return reports.filter((r) => r.therapistSignOff);
    return reports;
  }, [reports, filter]);

  const pendingCount = reports.filter((r) => !r.therapistSignOff).length;

  const handleSignOff = async () => {
    if (!signOffTarget) return;
    setIsSubmitting(true);
    try {
      const updated = await reportsService.signOffReport(
        signOffTarget.id,
        signOffNotes.trim() || signOffTarget.doctorNotes || ""
      );
      setReports((prev) => prev.map((r) => (r.id === updated.id ? updated : r)));
      setToast(`Report for ${updated.patientName} signed off successfully.`);
      setSignOffTarget(null);
      setSignOffNotes("");
    } finally {
      setIsSubmitting(false);
    }
  };

  const openSignOff = (report: SessionReport) => {
    setSignOffTarget(report);
    setSignOffNotes(report.doctorNotes ?? "");
  };

  const filters: { key: ReportFilter; label: string; count: number }[] = [
    { key: "all", label: "All Reports", count: reports.length },
    { key: "pending", label: "Pending Sign-off", count: pendingCount },
    {
      key: "signed",
      label: "Signed Off",
      count: reports.length - pendingCount,
    },
  ];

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
            Review AI-generated session telemetry and apply therapist sign-off
          </p>
        </div>
      </div>

      {toast && (
        <div className="mb-5 flex items-center gap-2 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-sm">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          {toast}
        </div>
      )}

      {/* Filter Tabs */}
      <div className="flex flex-wrap items-center gap-2 mb-6 p-3 rounded-xl border border-border/80 bg-slate-900/40">
        <Filter className="w-4 h-4 text-muted-foreground mr-1" />
        {filters.map((f) => (
          <button
            key={f.key}
            onClick={() => setFilter(f.key)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors flex items-center gap-2 ${
              filter === f.key
                ? "bg-primary/15 text-primary border border-primary/25"
                : "text-slate-400 hover:text-slate-200 border border-transparent hover:bg-slate-800/60"
            }`}
          >
            {f.label}
            <span
              className={`text-[10px] font-bold px-1.5 py-0.5 rounded-full ${
                filter === f.key
                  ? "bg-primary/25 text-primary"
                  : "bg-slate-800 text-slate-300"
              }`}
            >
              {f.count}
            </span>
          </button>
        ))}
      </div>

      {/* Reports List */}
      {filteredReports.length === 0 ? (
        <EmptyState
          icon={FileText}
          title="No session reports"
          description="No reports match the selected filter. Completed rehabilitation sessions will appear here for clinical review."
          actionLabel="Show All Reports"
          onAction={() => setFilter("all")}
        />
      ) : (
        <div className="space-y-4">
          {filteredReports.map((report) => {
            const isExpanded = expandedId === report.id;
            const patient = MOCK_PATIENTS.find((p) => p.id === report.patientId);

            return (
              <div
                key={report.id}
                className="rounded-xl border border-border/80 bg-slate-900/60 p-5"
              >
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-bold text-slate-100">
                        {report.patientName}
                      </span>
                      <Badge variant="default" className="text-[10px]">
                        {report.exerciseTitle}
                      </Badge>
                      <Badge variant="secondary" className="text-[10px]">
                        {report.date}
                      </Badge>
                      {patient?.primaryCondition && (
                        <span className="text-[11px] text-muted-foreground">
                          {patient.primaryCondition}
                        </span>
                      )}
                    </div>
                    <p className="text-[11px] text-muted-foreground mt-1">
                      Session {report.sessionId} · Reported by {report.doctorName}
                    </p>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    {report.therapistSignOff ? (
                      <Badge variant="success" className="text-[10px] flex items-center gap-1">
                        <CheckCircle2 className="w-3 h-3" />
                        Signed Off
                      </Badge>
                    ) : (
                      <>
                        <Badge variant="warning" className="text-[10px]">
                          Pending Review
                        </Badge>
                        <Button
                          size="sm"
                          variant="default"
                          className="text-[11px] h-7 shadow-md shadow-primary/20"
                          onClick={() => openSignOff(report)}
                        >
                          <PenLine className="w-3 h-3 mr-1" />
                          Sign Off
                        </Button>
                      </>
                    )}
                  </div>
                </div>

                {/* Metrics */}
                <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mt-4">
                  <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
                    <div className="flex items-center gap-1.5 text-muted-foreground text-[10px] uppercase tracking-wider">
                      <Clock className="w-3 h-3" />
                      Duration
                    </div>
                    <p className="text-lg font-bold text-white mt-1">
                      {report.durationMinutes}
                      <span className="text-xs font-medium text-muted-foreground ml-1">min</span>
                    </p>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
                    <div className="flex items-center gap-1.5 text-muted-foreground text-[10px] uppercase tracking-wider">
                      <Repeat className="w-3 h-3" />
                      Repetitions
                    </div>
                    <p className="text-lg font-bold text-white mt-1">{report.repsCompleted}</p>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
                    <div className="flex items-center gap-1.5 text-muted-foreground text-[10px] uppercase tracking-wider">
                      <Target className="w-3 h-3" />
                      Posture Accuracy
                    </div>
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
                    <div className="flex items-center gap-1.5 text-muted-foreground text-[10px] uppercase tracking-wider">
                      <Activity className="w-3 h-3" />
                      ROM Achievement
                    </div>
                    <p className="text-lg font-bold text-primary mt-1">
                      {report.romAchievementPercent}%
                    </p>
                  </div>
                </div>

                {/* AI Insights + Notes */}
                <div className="mt-4">
                  <button
                    onClick={() => setExpandedId(isExpanded ? null : report.id)}
                    className="flex items-center gap-1.5 text-xs text-primary hover:underline font-medium"
                  >
                    <Sparkles className="w-3.5 h-3.5" />
                    {isExpanded ? "Hide AI insights & clinical notes" : "Show AI insights & clinical notes"}
                  </button>

                  {isExpanded && (
                    <div className="mt-3 grid grid-cols-1 md:grid-cols-2 gap-4 animate-in fade-in duration-200">
                      <div className="p-3 rounded-lg bg-violet-500/5 border border-violet-500/20">
                        <p className="text-[10px] font-bold uppercase tracking-wider text-violet-300 mb-2 flex items-center gap-1.5">
                          <Sparkles className="w-3 h-3" />
                          AI Biomechanical Insights
                        </p>
                        <ul className="space-y-1.5">
                          {report.aiInsights.map((insight, idx) => (
                            <li
                              key={idx}
                              className="text-[11px] text-slate-300 leading-relaxed flex gap-2"
                            >
                              <span className="text-violet-400 font-bold shrink-0">
                                {idx + 1}.
                              </span>
                              {insight}
                            </li>
                          ))}
                        </ul>
                      </div>

                      <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
                        <p className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground mb-2">
                          Therapist Clinical Notes
                        </p>
                        <p className="text-[11px] text-slate-300 leading-relaxed">
                          {report.doctorNotes || "No clinical notes recorded for this session."}
                        </p>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Sign-off Dialog */}
      <Dialog open={signOffTarget !== null} onOpenChange={(open) => !open && setSignOffTarget(null)}>
        <DialogClose onClose={() => setSignOffTarget(null)} />
        <DialogHeader>
          <DialogTitle>Therapist Sign-off</DialogTitle>
          <DialogDescription>
            Confirm clinical review for {signOffTarget?.patientName}&apos;s session on{" "}
            {signOffTarget?.date} ({signOffTarget?.exerciseTitle}).
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-3">
          <div className="grid grid-cols-3 gap-3 text-xs">
            <div className="p-2.5 rounded-lg bg-slate-950/50 border border-slate-800">
              <span className="text-muted-foreground">Duration</span>
              <p className="text-slate-200 font-semibold mt-0.5">
                {signOffTarget?.durationMinutes} min
              </p>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-950/50 border border-slate-800">
              <span className="text-muted-foreground">Accuracy</span>
              <p className="text-emerald-400 font-semibold mt-0.5">
                {signOffTarget?.postureAccuracyAvg}%
              </p>
            </div>
            <div className="p-2.5 rounded-lg bg-slate-950/50 border border-slate-800">
              <span className="text-muted-foreground">ROM</span>
              <p className="text-primary font-semibold mt-0.5">
                {signOffTarget?.romAchievementPercent}%
              </p>
            </div>
          </div>

          <div>
            <label className="text-xs text-muted-foreground mb-1.5 block">
              Sign-off Notes
            </label>
            <Textarea
              value={signOffNotes}
              onChange={(e) => setSignOffNotes(e.target.value)}
              placeholder="Add or amend clinical observations before signing off..."
              rows={4}
              className="bg-slate-800/60 resize-none"
            />
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" size="sm" onClick={() => setSignOffTarget(null)} disabled={isSubmitting}>
            Cancel
          </Button>
          <Button
            size="sm"
            onClick={handleSignOff}
            disabled={isSubmitting}
            className="shadow-md shadow-primary/20"
          >
            {isSubmitting ? (
              <span className="flex items-center gap-2">
                <span className="w-3.5 h-3.5 border-2 border-current border-t-transparent rounded-full animate-spin" />
                Signing...
              </span>
            ) : (
              <span className="flex items-center gap-2">
                <CheckCircle2 className="w-3.5 h-3.5" />
                Confirm Sign-off
              </span>
            )}
          </Button>
        </DialogFooter>
      </Dialog>
    </DashboardLayout>
  );
}
