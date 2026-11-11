"use client";

import React, { useEffect, useMemo, useState } from "react";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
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
import { adminService } from "@/services/admin.service";
import {
  ShieldCheck,
  CheckCircle2,
  XCircle,
  GraduationCap,
  Building2,
  BadgeCheck,
  FileText,
} from "lucide-react";

interface PendingDoctor {
  id: string;
  fullName: string;
  email: string;
  qualification: string;
  registrationNumber: string;
  specialization: string;
  clinicName: string;
  submittedAt: string;
}

const INITIAL_QUEUE: PendingDoctor[] = [
  {
    id: "doc-pending-1",
    fullName: "Dr. Marcus Vance, PT, OCS",
    email: "marcus.vance@physionova.health",
    qualification: "Master of Physical Therapy, Orthopedic Clinical Specialist",
    registrationNumber: "PT-NY-771203",
    specialization: "Orthopedic & Sports Rehabilitation",
    clinicName: "Brooklyn Sports Physiotherapy Center",
    submittedAt: "2026-11-08T09:30:00Z",
  },
  {
    id: "doc-pending-2",
    fullName: "Dr. Aisha Rahman, PT, DPT",
    email: "aisha.rahman@physionova.health",
    qualification: "Doctor of Physical Therapy (DPT)",
    registrationNumber: "PT-CA-554981",
    specialization: "Neurological Rehabilitation",
    clinicName: "Bay Area Neuro Physiotherapy",
    submittedAt: "2026-11-08T14:10:00Z",
  },
  {
    id: "doc-pending-3",
    fullName: "Dr. Tomasz Kowalski, PT, MSc",
    email: "tomasz.kowalski@physionova.health",
    qualification: "MSc Physiotherapy, Manual Therapy Certificate",
    registrationNumber: "PT-IL-330872",
    specialization: "Spinal & Manual Therapy",
    clinicName: "Lakeshore Spine & Joint Clinic",
    submittedAt: "2026-11-09T08:05:00Z",
  },
  {
    id: "doc-pending-4",
    fullName: "Dr. Emily Carter, PT, DPT",
    email: "emily.carter@physionova.health",
    qualification: "Doctor of Physical Therapy (DPT), Cert. SCS",
    registrationNumber: "PT-TX-992014",
    specialization: "Sports Physical Therapy",
    clinicName: "Austin Performance Rehab",
    submittedAt: "2026-11-09T11:45:00Z",
  },
  {
    id: "doc-pending-5",
    fullName: "Dr. Priya Nair, PT, MPT",
    email: "priya.nair@physionova.health",
    qualification: "Master of Physiotherapy (MPT)",
    registrationNumber: "PT-FL-448190",
    specialization: "Geriatric & Balance Rehabilitation",
    clinicName: "Sunrise Geriatric Physiotherapy",
    submittedAt: "2026-11-10T07:20:00Z",
  },
  {
    id: "doc-pending-6",
    fullName: "Dr. Daniel Okafor, PT, DPT",
    email: "daniel.okafor@physionova.health",
    qualification: "Doctor of Physical Therapy (DPT)",
    registrationNumber: "PT-WA-610447",
    specialization: "Post-Operative Orthopedics",
    clinicName: "Puget Sound Surgical Rehab",
    submittedAt: "2026-11-10T09:55:00Z",
  },
];

interface DecisionLog {
  id: string;
  doctorName: string;
  approved: boolean;
  at: string;
}

export default function AdminDoctorsPage() {
  const [queue, setQueue] = useState<PendingDoctor[]>(INITIAL_QUEUE);
  const [log, setLog] = useState<DecisionLog[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [toast, setToast] = useState<string | null>(null);
  const [reviewTarget, setReviewTarget] = useState<PendingDoctor | null>(null);
  const [reviewNotes, setReviewNotes] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setIsLoading(false), 350);
    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(null), 4000);
    return () => clearTimeout(timer);
  }, [toast]);

  const openReview = (doctor: PendingDoctor) => {
    setReviewTarget(doctor);
    setReviewNotes("");
  };

  const decide = async (approved: boolean) => {
    if (!reviewTarget) return;
    setIsSubmitting(true);
    try {
      const result = await adminService.verifyDoctor(reviewTarget.id, approved);
      setQueue((prev) => prev.filter((d) => d.id !== reviewTarget.id));
      setLog((prev) => [
        {
          id: `${reviewTarget.id}-${Date.now()}`,
          doctorName: reviewTarget.fullName,
          approved,
          at: new Date().toISOString(),
        },
        ...prev,
      ]);
      setToast(result.message);
      setReviewTarget(null);
      setReviewNotes("");
    } finally {
      setIsSubmitting(false);
    }
  };

  const stats = useMemo(
    () => ({
      pending: queue.length,
      approved: log.filter((l) => l.approved).length,
      rejected: log.filter((l) => !l.approved).length,
    }),
    [queue, log]
  );

  return (
    <DashboardLayout>
      {/* Header */}
      <div className="flex items-center gap-3 mb-6">
        <div className="p-2 rounded-lg bg-primary/10 border border-primary/20">
          <ShieldCheck className="w-5 h-5 text-primary" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Doctor Verification</h1>
          <p className="text-sm text-muted-foreground">
            Review clinician licenses before granting prescribing privileges
          </p>
        </div>
      </div>

      {toast && (
        <div className="mb-5 flex items-center gap-2 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-sm">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          {toast}
        </div>
      )}

      {/* Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
        <div className="p-4 rounded-xl border border-amber-500/20 bg-amber-500/5">
          <span className="text-[10px] uppercase tracking-wider text-amber-300 font-semibold">
            Pending Review
          </span>
          <p className="text-2xl font-extrabold text-white mt-1">{stats.pending}</p>
        </div>
        <div className="p-4 rounded-xl border border-emerald-500/20 bg-emerald-500/5">
          <span className="text-[10px] uppercase tracking-wider text-emerald-300 font-semibold">
            Approved This Session
          </span>
          <p className="text-2xl font-extrabold text-white mt-1">{stats.approved}</p>
        </div>
        <div className="p-4 rounded-xl border border-red-500/20 bg-red-500/5">
          <span className="text-[10px] uppercase tracking-wider text-red-300 font-semibold">
            Rejected This Session
          </span>
          <p className="text-2xl font-extrabold text-white mt-1">{stats.rejected}</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Queue */}
        <div className="lg:col-span-2 space-y-3">
          <h2 className="text-sm font-bold text-white flex items-center gap-2">
            <FileText className="w-4 h-4 text-primary" />
            Verification Queue
          </h2>

          {isLoading ? (
            <div className="space-y-3">
              {[0, 1, 2].map((i) => (
                <div
                  key={i}
                  className="h-32 rounded-xl border border-border/60 bg-slate-900/50 animate-pulse"
                />
              ))}
            </div>
          ) : queue.length === 0 ? (
            <EmptyState
              icon={CheckCircle2}
              title="Queue cleared"
              description="All submitted clinician applications have been reviewed. New license submissions will appear here."
            />
          ) : (
            queue.map((doctor) => (
              <div
                key={doctor.id}
                className="rounded-xl border border-border/80 bg-slate-900/60 p-5"
              >
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-bold text-slate-100">{doctor.fullName}</span>
                      <Badge variant="warning" className="text-[10px]">
                        Pending
                      </Badge>
                    </div>
                    <p className="text-[11px] text-muted-foreground mt-0.5 flex items-center gap-1.5">
                      <BadgeCheck className="w-3.5 h-3.5 text-primary" />
                      {doctor.email}
                    </p>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    <Button
                      size="sm"
                      variant="outline"
                      className="text-xs text-red-400 border-red-500/30 hover:bg-red-500/10"
                      onClick={() => openReview(doctor)}
                    >
                      <XCircle className="w-3.5 h-3.5 mr-1.5" />
                      Reject
                    </Button>
                    <Button
                      size="sm"
                      className="text-xs shadow-md shadow-emerald-500/20 bg-emerald-600 hover:bg-emerald-600/90"
                      onClick={() => openReview(doctor)}
                    >
                      <CheckCircle2 className="w-3.5 h-3.5 mr-1.5" />
                      Approve
                    </Button>
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mt-4 text-xs">
                  <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
                    <span className="text-[10px] uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
                      <GraduationCap className="w-3 h-3 text-primary" /> Qualification
                    </span>
                    <p className="text-slate-300 mt-1 leading-relaxed">{doctor.qualification}</p>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
                    <span className="text-[10px] uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
                      <BadgeCheck className="w-3 h-3 text-emerald-400" /> License No.
                    </span>
                    <p className="text-slate-300 font-mono mt-1">{doctor.registrationNumber}</p>
                  </div>
                  <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
                    <span className="text-[10px] uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
                      <Building2 className="w-3 h-3 text-violet-400" /> Clinic
                    </span>
                    <p className="text-slate-300 mt-1 leading-relaxed">{doctor.clinicName}</p>
                  </div>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-2 mt-3 text-[10px] text-muted-foreground">
                  <span>Specialization: {doctor.specialization}</span>
                  <span>
                    Submitted{" "}
                    {new Date(doctor.submittedAt).toLocaleString([], {
                      month: "short",
                      day: "numeric",
                      hour: "2-digit",
                      minute: "2-digit",
                    })}
                  </span>
                </div>
              </div>
            ))
          )}
        </div>

        {/* Decision Log */}
        <div>
          <h2 className="text-sm font-bold text-white flex items-center gap-2 mb-3">
            <FileText className="w-4 h-4 text-violet-400" />
            Decision Log
          </h2>

          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-4">
            {log.length === 0 ? (
              <p className="text-[11px] text-muted-foreground text-center py-6 leading-relaxed">
                Decisions made during this session will be recorded here with an audit trail.
              </p>
            ) : (
              <div className="space-y-2.5">
                {log.map((entry) => (
                  <div
                    key={entry.id}
                    className="p-3 rounded-lg bg-slate-950/50 border border-slate-800 flex items-start justify-between gap-2"
                  >
                    <div className="min-w-0">
                      <p className="text-xs font-semibold text-slate-200 truncate">
                        {entry.doctorName}
                      </p>
                      <p className="text-[10px] text-muted-foreground mt-0.5">
                        {new Date(entry.at).toLocaleTimeString([], {
                          hour: "2-digit",
                          minute: "2-digit",
                        })}
                      </p>
                    </div>
                    <Badge variant={entry.approved ? "success" : "destructive"} className="text-[10px] shrink-0">
                      {entry.approved ? "Approved" : "Rejected"}
                    </Badge>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Review Dialog */}
      <Dialog open={reviewTarget !== null} onOpenChange={(open) => !open && setReviewTarget(null)}>
        <DialogClose onClose={() => setReviewTarget(null)} />
        <DialogHeader>
          <DialogTitle>Review Application</DialogTitle>
          <DialogDescription>
            Confirm the credentials for {reviewTarget?.fullName} ({reviewTarget?.registrationNumber}).
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-3 text-xs">
          <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800 space-y-1.5">
            <div className="flex justify-between gap-3">
              <span className="text-muted-foreground">Qualification</span>
              <span className="text-slate-300 text-right">{reviewTarget?.qualification}</span>
            </div>
            <div className="flex justify-between gap-3">
              <span className="text-muted-foreground">Specialization</span>
              <span className="text-slate-300 text-right">{reviewTarget?.specialization}</span>
            </div>
            <div className="flex justify-between gap-3">
              <span className="text-muted-foreground">Clinic</span>
              <span className="text-slate-300 text-right">{reviewTarget?.clinicName}</span>
            </div>
          </div>

          <div>
            <label className="text-xs text-muted-foreground mb-1.5 block">
              Reviewer Notes (optional)
            </label>
            <Textarea
              value={reviewNotes}
              onChange={(e) => setReviewNotes(e.target.value)}
              placeholder="Audit notes for this decision..."
              rows={3}
              className="bg-slate-800/60 resize-none"
            />
          </div>
        </div>

        <DialogFooter className="flex-wrap gap-2">
          <Button variant="outline" size="sm" onClick={() => setReviewTarget(null)} disabled={isSubmitting}>
            Cancel
          </Button>
          <Button
            variant="destructive"
            size="sm"
            onClick={() => decide(false)}
            disabled={isSubmitting}
          >
            <XCircle className="w-3.5 h-3.5 mr-1.5" />
            Reject
          </Button>
          <Button
            size="sm"
            onClick={() => decide(true)}
            disabled={isSubmitting}
            className="bg-emerald-600 hover:bg-emerald-600/90"
          >
            {isSubmitting ? (
              <span className="flex items-center gap-2">
                <span className="w-3.5 h-3.5 border-2 border-current border-t-transparent rounded-full animate-spin" />
                Processing...
              </span>
            ) : (
              <>
                <CheckCircle2 className="w-3.5 h-3.5 mr-1.5" />
                Approve
              </>
            )}
          </Button>
        </DialogFooter>
      </Dialog>
    </DashboardLayout>
  );
}
