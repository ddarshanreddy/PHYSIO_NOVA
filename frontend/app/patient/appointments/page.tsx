"use client";

import React, { useMemo, useState } from "react";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/shared/empty-state";
import { MOCK_APPOINTMENTS, MOCK_PATIENTS } from "@/data/mock-data";
import { Appointment } from "@/types";
import {
  Calendar,
  CalendarDays,
  Clock,
  Video,
  MapPin,
  User,
  Plus,
} from "lucide-react";

type RangeFilter = "upcoming" | "past" | "all";

const STATUS_VARIANT: Record<Appointment["status"], "success" | "violet" | "secondary" | "destructive"> = {
  Scheduled: "violet",
  "In Progress": "success",
  Completed: "secondary",
  Cancelled: "destructive",
};

export default function PatientAppointmentsPage() {
  const patient = MOCK_PATIENTS[0];
  const [range, setRange] = useState<RangeFilter>("upcoming");

  const myAppointments = useMemo(
    () =>
      MOCK_APPOINTMENTS.filter((a) => a.patientId === patient.id).sort(
        (a, b) => new Date(a.dateTime).getTime() - new Date(b.dateTime).getTime()
      ),
    [patient.id]
  );

  const now = Date.now();
  const visible = useMemo(() => {
    if (range === "upcoming")
      return myAppointments.filter(
        (a) => new Date(a.dateTime).getTime() >= now && a.status !== "Cancelled"
      );
    if (range === "past")
      return myAppointments.filter(
        (a) => new Date(a.dateTime).getTime() < now || a.status === "Completed"
      );
    return myAppointments;
  }, [myAppointments, range, now]);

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
              Telehealth and in-clinic consultations with {patient.assignedDoctorName}
            </p>
          </div>
        </div>

        <Button asChild variant="outline" size="sm" className="w-fit text-xs">
          <a href={`mailto:${patient.assignedDoctorName?.includes("Sarah") ? "sarah.jenkins@physionova.health" : "clinic@physionova.health"}`}>
            <Plus className="w-3.5 h-3.5 mr-1.5" />
            Request an Appointment
          </a>
        </Button>
      </div>

      {/* Range Tabs */}
      <div className="flex items-center gap-2 mb-6 p-3 rounded-xl border border-border/80 bg-slate-900/40">
        {(["upcoming", "past", "all"] as RangeFilter[]).map((option) => (
          <button
            key={option}
            onClick={() => setRange(option)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium capitalize transition-colors ${
              range === option
                ? "bg-primary/15 text-primary border border-primary/25"
                : "text-slate-400 hover:text-slate-200 border border-transparent hover:bg-slate-800/60"
            }`}
          >
            {option}
          </button>
        ))}

        <span className="text-[11px] text-muted-foreground ml-auto">
          {visible.length} appointment{visible.length === 1 ? "" : "s"}
        </span>
      </div>

      {/* List */}
      {visible.length === 0 ? (
        <EmptyState
          icon={CalendarDays}
          title={`No ${range} appointments`}
          description={
            range === "upcoming"
              ? "You have no upcoming consultations. Request one with your therapist or wait for your next scheduled review."
              : "No past consultations to display yet."
          }
          actionLabel="Show All"
          onAction={() => setRange("all")}
        />
      ) : (
        <div className="space-y-3">
          {visible.map((appt) => {
            const isPast = new Date(appt.dateTime).getTime() < now;

            return (
              <div
                key={appt.id}
                className="rounded-xl border border-border/80 bg-slate-900/60 p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
              >
                <div className="flex items-start gap-4 min-w-0">
                  <div
                    className={`hidden sm:flex flex-col items-center justify-center w-14 shrink-0 p-2 rounded-lg border ${
                      isPast
                        ? "bg-slate-800/60 border-slate-700"
                        : "bg-primary/10 border-primary/20"
                    }`}
                  >
                    <span
                      className={`text-[10px] uppercase font-bold leading-none ${
                        isPast ? "text-slate-400" : "text-primary"
                      }`}
                    >
                      {new Date(appt.dateTime).toLocaleDateString([], { month: "short" })}
                    </span>
                    <span
                      className={`text-xl font-extrabold leading-tight ${
                        isPast ? "text-slate-300" : "text-white"
                      }`}
                    >
                      {new Date(appt.dateTime).getDate()}
                    </span>
                  </div>

                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-bold text-slate-100">{appt.type}</span>
                      <Badge variant={STATUS_VARIANT[appt.status]} className="text-[10px]">
                        {appt.status}
                      </Badge>
                    </div>

                    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 mt-1.5 text-[11px] text-muted-foreground">
                      <span className="flex items-center gap-1">
                        <Calendar className="w-3 h-3" />
                        {new Date(appt.dateTime).toLocaleDateString([], {
                          weekday: "short",
                          month: "long",
                          day: "numeric",
                          year: "numeric",
                        })}
                      </span>
                      <span className="flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        {new Date(appt.dateTime).toLocaleTimeString([], {
                          hour: "2-digit",
                          minute: "2-digit",
                        })}
                      </span>
                      <span className="flex items-center gap-1">
                        {appt.type === "Virtual Telehealth" ? (
                          <Video className="w-3 h-3 text-primary" />
                        ) : (
                          <MapPin className="w-3 h-3 text-emerald-400" />
                        )}
                        {appt.type === "Virtual Telehealth" ? "Video consultation" : "Clinic visit"}
                      </span>
                      <span className="flex items-center gap-1">
                        <User className="w-3 h-3" />
                        {appt.doctorName}
                      </span>
                    </div>

                    {appt.notes && (
                      <p className="text-[11px] text-slate-400 mt-1.5 leading-relaxed max-w-2xl">
                        {appt.notes}
                      </p>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  {appt.meetingUrl && appt.status === "Scheduled" ? (
                    <Button asChild size="sm" className="text-xs shadow-md shadow-primary/20">
                      <a href={appt.meetingUrl} target="_blank" rel="noreferrer">
                        <Video className="w-3.5 h-3.5 mr-1.5" />
                        Join Telehealth
                      </a>
                    </Button>
                  ) : (
                    <span className="text-[11px] text-muted-foreground px-2">
                      {isPast ? "Completed" : "In-clinic"}
                    </span>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </DashboardLayout>
  );
}
