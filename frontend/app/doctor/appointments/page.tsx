"use client";

import React, { useEffect, useMemo, useState } from "react";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import { EmptyState } from "@/components/shared/empty-state";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Dialog,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
  DialogClose,
} from "@/components/ui/dialog";
import { MOCK_PATIENTS } from "@/data/mock-data";
import { appointmentService } from "@/services/appointment.service";
import { Appointment } from "@/types";
import {
  Calendar,
  Plus,
  Video,
  MapPin,
  Clock,
  CheckCircle2,
  AlertCircle,
  CalendarDays,
} from "lucide-react";

type StatusFilter = "All" | "Scheduled" | "Completed" | "Cancelled";

const STATUS_VARIANT: Record<Appointment["status"], "success" | "violet" | "secondary" | "destructive"> = {
  Scheduled: "violet",
  "In Progress": "success",
  Completed: "secondary",
  Cancelled: "destructive",
};

export default function DoctorAppointmentsPage() {
  const [appointments, setAppointments] = useState<Appointment[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("All");
  const [isBooking, setIsBooking] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);

  const [patientId, setPatientId] = useState("");
  const [dateTime, setDateTime] = useState("");
  const [type, setType] = useState<Appointment["type"]>("Virtual Telehealth");
  const [notes, setNotes] = useState("");

  useEffect(() => {
    let active = true;
    appointmentService.getAppointments().then((result) => {
      if (active) {
        setAppointments(result);
        setIsLoading(false);
      }
    });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(null), 4000);
    return () => clearTimeout(timer);
  }, [toast]);

  const filtered = useMemo(() => {
    if (statusFilter === "All") return appointments;
    if (statusFilter === "Scheduled")
      return appointments.filter((a) => a.status === "Scheduled" || a.status === "In Progress");
    return appointments.filter((a) => a.status === statusFilter);
  }, [appointments, statusFilter]);

  const sorted = useMemo(
    () =>
      [...filtered].sort(
        (a, b) => new Date(a.dateTime).getTime() - new Date(b.dateTime).getTime()
      ),
    [filtered]
  );

  const resetForm = () => {
    setPatientId("");
    setDateTime("");
    setType("Virtual Telehealth");
    setNotes("");
    setFormError(null);
  };

  const handleBook = async () => {
    setFormError(null);
    const patient = MOCK_PATIENTS.find((p) => p.id === patientId);
    if (!patient) {
      setFormError("Select a patient for this appointment.");
      return;
    }
    if (!dateTime) {
      setFormError("Choose a date and time.");
      return;
    }

    setIsBooking(true);
    try {
      const created = await appointmentService.bookAppointment({
        patientId: patient.id,
        patientName: patient.fullName,
        dateTime: new Date(dateTime).toISOString(),
        type,
        notes: notes.trim() || undefined,
      });
      setAppointments((prev) =>
        [...prev, created].sort(
          (a, b) => new Date(a.dateTime).getTime() - new Date(b.dateTime).getTime()
        )
      );
      setToast(`Appointment booked for ${patient.fullName}.`);
      resetForm();
    } finally {
      setIsBooking(false);
    }
  };

  const formatTime = (iso: string) =>
    new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

  const formatDate = (iso: string) =>
    new Date(iso).toLocaleDateString([], {
      weekday: "short",
      month: "short",
      day: "numeric",
      year: "numeric",
    });

  return (
    <DashboardLayout>
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-primary/10 border border-primary/20">
            <Calendar className="w-5 h-5 text-primary" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-100">Appointments</h1>
            <p className="text-sm text-muted-foreground">
              Manage telehealth and in-clinic consultations
            </p>
          </div>
        </div>

        <Button
          onClick={() => setIsBooking(true)}
          className="shadow-md shadow-primary/20 w-full sm:w-auto"
        >
          <Plus className="w-4 h-4 mr-2" />
          Book Appointment
        </Button>
      </div>

      {toast && (
        <div className="mb-5 flex items-center gap-2 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-sm">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          {toast}
        </div>
      )}

      {/* Status Filter */}
      <div className="flex flex-wrap items-center gap-2 mb-6 p-3 rounded-xl border border-border/80 bg-slate-900/40">
        {(["All", "Scheduled", "Completed", "Cancelled"] as StatusFilter[]).map((status) => (
          <button
            key={status}
            onClick={() => setStatusFilter(status)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
              statusFilter === status
                ? "bg-primary/15 text-primary border border-primary/25"
                : "text-slate-400 hover:text-slate-200 border border-transparent hover:bg-slate-800/60"
            }`}
          >
            {status}
          </button>
        ))}
      </div>

      {/* List */}
      {isLoading ? (
        <div className="space-y-3">
          {[0, 1, 2].map((i) => (
            <div
              key={i}
              className="h-24 rounded-xl border border-border/60 bg-slate-900/50 animate-pulse"
            />
          ))}
        </div>
      ) : sorted.length === 0 ? (
        <EmptyState
          icon={CalendarDays}
          title="No appointments found"
          description="No consultations match this filter. Book a new telehealth or in-clinic appointment to get started."
          actionLabel="Book Appointment"
          onAction={() => setIsBooking(true)}
        />
      ) : (
        <div className="space-y-3">
          {sorted.map((appt) => (
            <div
              key={appt.id}
              className="rounded-xl border border-border/80 bg-slate-900/60 p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
            >
              <div className="flex items-start gap-4 min-w-0">
                <div className="hidden sm:flex flex-col items-center justify-center w-14 shrink-0 p-2 rounded-lg bg-primary/10 border border-primary/20">
                  <span className="text-[10px] uppercase font-bold text-primary leading-none">
                    {new Date(appt.dateTime).toLocaleDateString([], { month: "short" })}
                  </span>
                  <span className="text-xl font-extrabold text-white leading-tight">
                    {new Date(appt.dateTime).getDate()}
                  </span>
                </div>

                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-bold text-slate-100">{appt.patientName}</span>
                    <Badge variant={STATUS_VARIANT[appt.status]} className="text-[10px]">
                      {appt.status}
                    </Badge>
                    <Badge variant="secondary" className="text-[10px]">
                      {appt.type}
                    </Badge>
                  </div>

                  <div className="flex flex-wrap items-center gap-x-4 gap-y-1 mt-1.5 text-[11px] text-muted-foreground">
                    <span className="flex items-center gap-1">
                      <Calendar className="w-3 h-3" />
                      {formatDate(appt.dateTime)}
                    </span>
                    <span className="flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      {formatTime(appt.dateTime)}
                    </span>
                    <span className="flex items-center gap-1">
                      {appt.type === "Virtual Telehealth" ? (
                        <Video className="w-3 h-3 text-primary" />
                      ) : (
                        <MapPin className="w-3 h-3 text-emerald-400" />
                      )}
                      {appt.type === "Virtual Telehealth" ? "Telehealth Room" : "Clinic Room 4"}
                    </span>
                  </div>

                  {appt.notes && (
                    <p className="text-[11px] text-slate-400 mt-1.5 leading-relaxed max-w-xl">
                      {appt.notes}
                    </p>
                  )}
                </div>
              </div>

              <div className="flex items-center gap-2 shrink-0">
                {appt.meetingUrl ? (
                  <Button asChild variant="outline" size="sm" className="text-xs">
                    <a href={appt.meetingUrl} target="_blank" rel="noreferrer">
                      <Video className="w-3.5 h-3.5 mr-1.5 text-primary" />
                      Join Telehealth
                    </a>
                  </Button>
                ) : (
                  <span className="text-[11px] text-slate-400 px-2">In-Clinic Visit</span>
                )}
                <Button asChild variant="ghost" size="sm" className="text-xs">
                  <a href={`/doctor/patients/${appt.patientId}`}>View Patient</a>
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Booking Dialog */}
      <Dialog open={isBooking} onOpenChange={(open) => !open && setIsBooking(false)}>
        <DialogClose onClose={() => setIsBooking(false)} />
        <DialogHeader>
          <DialogTitle>Book Appointment</DialogTitle>
          <DialogDescription>
            Schedule a virtual telehealth session or an in-clinic evaluation.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          {formError && (
            <div className="flex items-center gap-2 p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-400 text-xs">
              <AlertCircle className="w-4 h-4 shrink-0" />
              {formError}
            </div>
          )}

          <div>
            <label className="text-xs text-muted-foreground mb-1.5 block">Patient *</label>
            <Select value={patientId} onValueChange={setPatientId}>
              <SelectTrigger className="bg-slate-800/60">
                <SelectValue placeholder="Select patient" />
              </SelectTrigger>
              <SelectContent>
                {MOCK_PATIENTS.map((p) => (
                  <SelectItem key={p.id} value={p.id}>
                    {p.fullName}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="text-xs text-muted-foreground mb-1.5 block">Date & Time *</label>
              <Input
                type="datetime-local"
                value={dateTime}
                onChange={(e) => setDateTime(e.target.value)}
                className="bg-slate-800/60"
              />
            </div>
            <div>
              <label className="text-xs text-muted-foreground mb-1.5 block">Consultation Type</label>
              <Select
                value={type}
                onValueChange={(v) => setType(v as Appointment["type"])}
              >
                <SelectTrigger className="bg-slate-800/60">
                  <SelectValue placeholder="Select type" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="Virtual Telehealth">Virtual Telehealth</SelectItem>
                  <SelectItem value="In-Clinic Evaluation">In-Clinic Evaluation</SelectItem>
                  <SelectItem value="Follow-up Review">Follow-up Review</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          <div>
            <label className="text-xs text-muted-foreground mb-1.5 block">
              Agenda / Clinical Notes
            </label>
            <Textarea
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="What should this consultation focus on?"
              rows={3}
              className="bg-slate-800/60 resize-none"
            />
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" size="sm" onClick={() => setIsBooking(false)} disabled={isBooking}>
            Cancel
          </Button>
          <Button
            size="sm"
            onClick={handleBook}
            disabled={isBooking}
            className="shadow-md shadow-primary/20"
          >
            {isBooking ? (
              <span className="flex items-center gap-2">
                <span className="w-3.5 h-3.5 border-2 border-current border-t-transparent rounded-full animate-spin" />
                Booking...
              </span>
            ) : (
              <span className="flex items-center gap-2">
                <Calendar className="w-3.5 h-3.5" />
                Book Appointment
              </span>
            )}
          </Button>
        </DialogFooter>
      </Dialog>
    </DashboardLayout>
  );
}
