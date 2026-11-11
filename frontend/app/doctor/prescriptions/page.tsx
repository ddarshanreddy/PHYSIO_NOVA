"use client";

import React, { useState, useMemo } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  MOCK_CONDITIONS,
  MOCK_EXERCISES,
  MOCK_PATIENTS,
  MOCK_PRESCRIPTIONS,
} from "@/data/mock-data";
import { prescriptionService } from "@/services/prescription.service";
import {
  ClipboardList,
  CheckCircle2,
  User,
  Dumbbell,
  AlertCircle,
  Calendar,
} from "lucide-react";

const prescriptionSchema = z.object({
  patientId: z.string().min(1, "Select a patient"),
  conditionId: z.string().min(1, "Select a condition"),
  exerciseId: z.string().min(1, "Select an exercise"),
  targetReps: z.coerce.number().int().min(1).max(100),
  targetSets: z.coerce.number().int().min(1).max(20),
  frequencyPerWeek: z.coerce.number().int().min(1).max(7),
  durationWeeks: z.coerce.number().int().min(1).max(52),
  doctorNotes: z.string().optional(),
});

type PrescriptionForm = z.infer<typeof prescriptionSchema>;

function statusColor(status: string) {
  if (status === "Active") return "success";
  if (status === "Completed") return "secondary";
  if (status === "Paused") return "warning";
  return "secondary";
}

export default function PrescriptionsPage() {
  const [submitted, setSubmitted] = useState(false);
  const [localPrescriptions, setLocalPrescriptions] = useState(
    MOCK_PRESCRIPTIONS
  );

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<PrescriptionForm>({
    resolver: zodResolver(prescriptionSchema),
    defaultValues: {
      targetReps: 10,
      targetSets: 3,
      frequencyPerWeek: 5,
      durationWeeks: 6,
    },
  });

  const watchedConditionId = watch("conditionId");
  const watchedPatientId = watch("patientId");

  const selectedPatient = MOCK_PATIENTS.find((p) => p.id === watchedPatientId);
  const availableExercises = useMemo(
    () =>
      watchedConditionId
        ? MOCK_EXERCISES.filter((e) => e.conditionId === watchedConditionId)
        : MOCK_EXERCISES,
    [watchedConditionId]
  );

  const onSubmit = async (data: PrescriptionForm) => {
    const patient = MOCK_PATIENTS.find((p) => p.id === data.patientId);
    const condition = MOCK_CONDITIONS.find((c) => c.id === data.conditionId);
    const exercise = MOCK_EXERCISES.find((e) => e.id === data.exerciseId);
    if (!patient || !condition || !exercise) return;

    const result = await prescriptionService.createPrescription({
      patientId: data.patientId,
      patientName: patient.fullName,
      conditionId: data.conditionId,
      conditionName: condition.name,
      exerciseId: data.exerciseId,
      exerciseTitle: exercise.title,
      targetReps: data.targetReps,
      targetSets: data.targetSets,
      frequencyPerWeek: data.frequencyPerWeek,
      durationWeeks: data.durationWeeks,
      doctorNotes: data.doctorNotes ?? "",
    });

    setLocalPrescriptions((prev) => [result, ...prev]);
    setSubmitted(true);
    reset();
    setTimeout(() => setSubmitted(false), 4000);
  };

  return (
    <DashboardLayout>
      {/* Header */}
      <div className="flex items-center gap-3 mb-8">
        <div className="p-2 rounded-lg bg-primary/10 border border-primary/20">
          <ClipboardList className="w-5 h-5 text-primary" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Prescriptions</h1>
          <p className="text-sm text-muted-foreground">
            Create and manage patient exercise prescriptions
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-5 gap-6">
        {/* LEFT: Create Prescription Form */}
        <div className="xl:col-span-2">
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-slate-200 mb-4 flex items-center gap-2">
              <Dumbbell className="w-4 h-4 text-primary" />
              Create New Prescription
            </h2>

            {submitted && (
              <div className="mb-4 flex items-center gap-2 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-sm">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                Prescription created successfully!
              </div>
            )}

            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
              {/* Patient */}
              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">
                  Patient *
                </label>
                <Select
                  value={watch("patientId")}
                  onValueChange={(v) => setValue("patientId", v)}
                >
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
                {errors.patientId && (
                  <p className="text-xs text-red-400 mt-1 flex items-center gap-1">
                    <AlertCircle className="w-3 h-3" />
                    {errors.patientId.message}
                  </p>
                )}
                {selectedPatient && (
                  <p className="text-[11px] text-muted-foreground mt-1">
                    {selectedPatient.primaryCondition} · Age{" "}
                    {selectedPatient.age}
                  </p>
                )}
              </div>

              {/* Condition */}
              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">
                  Condition *
                </label>
                <Select
                  value={watch("conditionId")}
                  onValueChange={(v) => {
                    setValue("conditionId", v);
                    setValue("exerciseId", "");
                  }}
                >
                  <SelectTrigger className="bg-slate-800/60">
                    <SelectValue placeholder="Select condition" />
                  </SelectTrigger>
                  <SelectContent>
                    {MOCK_CONDITIONS.map((c) => (
                      <SelectItem key={c.id} value={c.id}>
                        {c.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                {errors.conditionId && (
                  <p className="text-xs text-red-400 mt-1">
                    {errors.conditionId.message}
                  </p>
                )}
              </div>

              {/* Exercise */}
              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">
                  Exercise *
                </label>
                <Select
                  value={watch("exerciseId")}
                  onValueChange={(v) => setValue("exerciseId", v)}
                >
                  <SelectTrigger className="bg-slate-800/60">
                    <SelectValue placeholder="Select exercise" />
                  </SelectTrigger>
                  <SelectContent>
                    {availableExercises.map((e) => (
                      <SelectItem key={e.id} value={e.id}>
                        {e.title}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                {errors.exerciseId && (
                  <p className="text-xs text-red-400 mt-1">
                    {errors.exerciseId.message}
                  </p>
                )}
              </div>

              {/* Reps & Sets */}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs text-muted-foreground mb-1.5 block">
                    Target Reps
                  </label>
                  <Input
                    {...register("targetReps")}
                    type="number"
                    min={1}
                    className="bg-slate-800/60"
                  />
                </div>
                <div>
                  <label className="text-xs text-muted-foreground mb-1.5 block">
                    Target Sets
                  </label>
                  <Input
                    {...register("targetSets")}
                    type="number"
                    min={1}
                    className="bg-slate-800/60"
                  />
                </div>
              </div>

              {/* Frequency Slider */}
              <div>
                <label className="text-xs text-muted-foreground mb-1.5 flex justify-between">
                  <span>Frequency per Week *</span>
                  <span className="text-primary font-semibold">
                    {watch("frequencyPerWeek")} days/week
                  </span>
                </label>
                <input
                  {...register("frequencyPerWeek")}
                  type="range"
                  min={1}
                  max={7}
                  className="w-full h-2 bg-slate-700 rounded-full appearance-none cursor-pointer accent-primary"
                />
                <div className="flex justify-between text-[10px] text-muted-foreground mt-1">
                  <span>1</span>
                  <span>7</span>
                </div>
              </div>

              {/* Duration */}
              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">
                  Duration (weeks)
                </label>
                <Input
                  {...register("durationWeeks")}
                  type="number"
                  min={1}
                  max={52}
                  className="bg-slate-800/60"
                />
              </div>

              {/* Doctor Notes */}
              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">
                  Doctor Notes
                </label>
                <Textarea
                  {...register("doctorNotes")}
                  placeholder="Clinical notes for this prescription..."
                  rows={3}
                  className="bg-slate-800/60 resize-none"
                />
              </div>

              <Button
                type="submit"
                className="w-full shadow-md shadow-primary/20"
                disabled={isSubmitting}
              >
                {isSubmitting ? (
                  <span className="flex items-center gap-2">
                    <span className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
                    Creating...
                  </span>
                ) : (
                  <span className="flex items-center gap-2">
                    <ClipboardList className="w-4 h-4" />
                    Create Prescription
                  </span>
                )}
              </Button>
            </form>
          </div>
        </div>

        {/* RIGHT: Active Prescriptions */}
        <div className="xl:col-span-3">
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-slate-200 mb-4 flex items-center gap-2">
              <Calendar className="w-4 h-4 text-primary" />
              Active Prescriptions
              <Badge variant="secondary" className="ml-auto text-xs">
                {localPrescriptions.length}
              </Badge>
            </h2>

            <div className="space-y-3">
              {localPrescriptions.map((presc) => (
                <div
                  key={presc.id}
                  className="p-4 rounded-xl border border-border/60 bg-slate-800/40 hover:border-border transition-colors"
                >
                  <div className="flex items-start justify-between gap-2 mb-3">
                    <div>
                      <div className="flex items-center gap-2 mb-0.5">
                        <User className="w-3.5 h-3.5 text-muted-foreground" />
                        <span className="text-sm font-semibold text-slate-200">
                          {presc.patientName}
                        </span>
                      </div>
                      <p className="text-xs text-primary font-medium">
                        {presc.exerciseTitle}
                      </p>
                    </div>
                    <Badge
                      variant={statusColor(presc.status) as "success" | "warning" | "secondary"}
                      className="shrink-0"
                    >
                      {presc.status}
                    </Badge>
                  </div>

                  <div className="grid grid-cols-3 gap-3 text-xs">
                    <div>
                      <span className="text-muted-foreground">Target</span>
                      <p className="text-slate-300 font-medium mt-0.5">
                        {presc.targetReps} reps × {presc.targetSets}
                      </p>
                    </div>
                    <div>
                      <span className="text-muted-foreground">Frequency</span>
                      <p className="text-slate-300 font-medium mt-0.5">
                        {presc.frequencyPerWeek}×/week
                      </p>
                    </div>
                    <div>
                      <span className="text-muted-foreground">Duration</span>
                      <p className="text-slate-300 font-medium mt-0.5">
                        {presc.durationWeeks} wks
                      </p>
                    </div>
                  </div>

                  {presc.doctorNotes && (
                    <p className="mt-3 text-[11px] text-muted-foreground leading-relaxed border-t border-border/40 pt-2 line-clamp-2">
                      {presc.doctorNotes}
                    </p>
                  )}

                  <p className="text-[10px] text-muted-foreground/60 mt-2">
                    {presc.conditionName} ·{" "}
                    {new Date(presc.createdAt).toLocaleDateString()}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
