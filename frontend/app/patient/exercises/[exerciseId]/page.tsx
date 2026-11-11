"use client";

import React, { useMemo } from "react";
import Link from "next/link";
import { useParams, notFound } from "next/navigation";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { useRehabStore } from "@/store/use-rehab-store";
import { MOCK_EXERCISES, MOCK_CONDITIONS } from "@/data/mock-data";
import {
  ArrowLeft,
  Play,
  Clock,
  Repeat,
  Layers,
  Target,
  AlertTriangle,
  CheckCircle2,
  Lightbulb,
  ShieldAlert,
  Activity,
  Stethoscope,
} from "lucide-react";

export default function ExerciseDetailPage() {
  const params = useParams<{ exerciseId: string }>();
  const exerciseId = params.exerciseId;

  const exercise = useMemo(
    () => MOCK_EXERCISES.find((ex) => ex.id === exerciseId),
    [exerciseId]
  );
  const condition = useMemo(
    () => (exercise ? MOCK_CONDITIONS.find((c) => c.id === exercise.conditionId) : undefined),
    [exercise]
  );

  const setExercise = useRehabStore((state) => state.setExercise);

  if (!exercise) {
    notFound();
  }

  const difficultyVariant =
    exercise.difficulty === "Beginner"
      ? "success"
      : exercise.difficulty === "Intermediate"
      ? "warning"
      : "destructive";

  const handleStartAI = () => {
    setExercise(exercise);
  };

  return (
    <DashboardLayout>
      {/* Back */}
      <Link
        href="/patient/exercises"
        className="inline-flex items-center gap-1.5 text-xs text-muted-foreground hover:text-primary transition-colors mb-4"
      >
        <ArrowLeft className="w-3.5 h-3.5" />
        Back to My Exercises
      </Link>

      {/* Hero */}
      <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 mb-6">
        <div className="flex flex-col lg:flex-row lg:items-start justify-between gap-5">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2 mb-2">
              <Badge variant={difficultyVariant as "success" | "warning" | "destructive"} className="text-[10px]">
                {exercise.difficulty}
              </Badge>
              <Badge variant="secondary" className="text-[10px]">
                {exercise.bodyRegion}
              </Badge>
              <Badge variant="default" className="text-[10px]">
                {exercise.conditionName}
              </Badge>
            </div>

            <h1 className="text-2xl sm:text-3xl font-extrabold text-white">{exercise.title}</h1>
            <p className="text-sm text-muted-foreground mt-2 leading-relaxed max-w-2xl">
              {exercise.description}
            </p>

            {exercise.assignedDoctorName && (
              <p className="text-[11px] text-emerald-400 mt-3 flex items-center gap-1.5">
                <Stethoscope className="w-3.5 h-3.5" />
                Program approved by {exercise.assignedDoctorName}
              </p>
            )}
          </div>

          <div className="flex flex-col sm:flex-row lg:flex-col gap-2 shrink-0 w-full lg:w-auto">
            <Button
              asChild
              size="sm"
              className="shadow-md shadow-primary/20 flex-1"
              onClick={handleStartAI}
            >
              <Link href="/patient/ai-rehab">
                <Play className="w-3.5 h-3.5 mr-1.5 fill-current" />
                Start AI Rehab Session
              </Link>
            </Button>
            <Button asChild variant="outline" size="sm" className="flex-1">
              <Link href="/patient/exercises">Browse Other Exercises</Link>
            </Button>
          </div>
        </div>

        {/* Target Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 mt-6 pt-5 border-t border-border/50">
          <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
            <span className="text-[10px] uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
              <Repeat className="w-3 h-3 text-primary" /> Target Reps
            </span>
            <p className="text-xl font-bold text-white mt-1">{exercise.targetReps}</p>
          </div>
          <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
            <span className="text-[10px] uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
              <Layers className="w-3 h-3 text-primary" /> Sets
            </span>
            <p className="text-xl font-bold text-white mt-1">{exercise.targetSets}</p>
          </div>
          <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
            <span className="text-[10px] uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
              <Clock className="w-3 h-3 text-primary" /> Duration
            </span>
            <p className="text-xl font-bold text-white mt-1">
              ~{Math.round(exercise.targetDurationSeconds / 60)}
              <span className="text-xs font-medium text-muted-foreground ml-1">min</span>
            </p>
          </div>
          <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
            <span className="text-[10px] uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
              <Target className="w-3 h-3 text-emerald-400" /> Primary Focus
            </span>
            <p className="text-xs font-bold text-emerald-400 mt-1.5 leading-snug">
              {exercise.targetMuscles[0]}
            </p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* LEFT: Instructions + Posture */}
        <div className="lg:col-span-2 space-y-6">
          {/* Step-by-step instructions (from condition) */}
          {condition && (
            <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
              <h2 className="font-semibold text-slate-200 flex items-center gap-2 mb-4">
                <Activity className="w-4 h-4 text-primary" />
                Step-by-Step Execution
              </h2>
              <ol className="space-y-3">
                {condition.exerciseInstructions.map((step, idx) => (
                  <li key={idx} className="flex gap-3 text-xs text-slate-300 leading-relaxed">
                    <span className="w-6 h-6 shrink-0 rounded-full bg-primary/15 border border-primary/30 text-primary text-[11px] font-bold flex items-center justify-center">
                      {idx + 1}
                    </span>
                    <span className="pt-1">{step}</span>
                  </li>
                ))}
              </ol>
            </div>
          )}

          {/* Posture guidelines */}
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-slate-200 flex items-center gap-2 mb-4">
              <CheckCircle2 className="w-4 h-4 text-emerald-400" />
              Posture Guidelines
            </h2>
            <ul className="space-y-2">
              {exercise.postureGuidelines.map((guideline, idx) => (
                <li
                  key={idx}
                  className="flex gap-2.5 text-xs text-slate-300 leading-relaxed items-start p-2.5 rounded-lg bg-slate-950/40 border border-slate-800/70"
                >
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
                  {guideline}
                </li>
              ))}
            </ul>
          </div>

          {/* Common mistakes vs corrections */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="rounded-xl border border-red-500/20 bg-red-950/10 p-5">
              <h2 className="font-semibold text-red-300 flex items-center gap-2 mb-4">
                <AlertTriangle className="w-4 h-4" />
                Common Mistakes
              </h2>
              <ul className="space-y-2">
                {exercise.commonMistakes.map((mistake, idx) => (
                  <li
                    key={idx}
                    className="flex gap-2.5 text-xs text-slate-300 leading-relaxed items-start"
                  >
                    <span className="text-red-400 font-bold shrink-0">{idx + 1}.</span>
                    {mistake}
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-amber-500/20 bg-amber-950/10 p-5">
              <h2 className="font-semibold text-amber-300 flex items-center gap-2 mb-4">
                <Lightbulb className="w-4 h-4" />
                AI Correction Prompts
              </h2>
              <ul className="space-y-2">
                {exercise.correctionPrompts.map((prompt, idx) => (
                  <li
                    key={idx}
                    className="flex gap-2.5 text-xs text-slate-300 leading-relaxed items-start"
                  >
                    <Lightbulb className="w-3.5 h-3.5 text-amber-400 shrink-0 mt-0.5" />
                    {prompt}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>

        {/* RIGHT: Safety + Muscles + Condition */}
        <div className="space-y-6">
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-slate-200 flex items-center gap-2 mb-3">
              <Target className="w-4 h-4 text-primary" />
              Target Muscles
            </h2>
            <div className="flex flex-wrap gap-2">
              {exercise.targetMuscles.map((muscle, idx) => (
                <Badge key={idx} variant="violet" className="text-[10px]">
                  {muscle}
                </Badge>
              ))}
            </div>
          </div>

          {condition && (
            <>
              <div className="rounded-xl border border-amber-500/20 bg-amber-950/10 p-5">
                <h2 className="font-semibold text-amber-300 flex items-center gap-2 mb-3">
                  <ShieldAlert className="w-4 h-4" />
                  Safety Precautions
                </h2>
                <ul className="space-y-2">
                  {condition.safetyPrecautions.map((item, idx) => (
                    <li
                      key={idx}
                      className="text-[11px] text-slate-300 leading-relaxed flex gap-2 items-start"
                    >
                      <span className="text-amber-400 shrink-0">•</span>
                      {item}
                    </li>
                  ))}
                </ul>
              </div>

              <div className="rounded-xl border border-red-500/20 bg-slate-900/60 p-5">
                <h2 className="font-semibold text-red-300 flex items-center gap-2 mb-3">
                  <AlertTriangle className="w-4 h-4" />
                  Contraindications
                </h2>
                <ul className="space-y-2">
                  {condition.contraindications.map((item, idx) => (
                    <li
                      key={idx}
                      className="text-[11px] text-slate-300 leading-relaxed flex gap-2 items-start"
                    >
                      <span className="text-red-400 shrink-0">•</span>
                      {item}
                    </li>
                  ))}
                </ul>
              </div>

              <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
                <h2 className="font-semibold text-slate-200 mb-2 text-xs uppercase tracking-wider">
                  Condition Context
                </h2>
                <p className="text-xs font-semibold text-primary">{condition.name}</p>
                <p className="text-[11px] text-muted-foreground leading-relaxed mt-1.5">
                  {condition.subCategory}
                </p>
                <Button asChild variant="outline" size="sm" className="w-full text-xs mt-3">
                  <Link href="/patient/conditions">View Condition Catalog</Link>
                </Button>
              </div>
            </>
          )}
        </div>
      </div>
    </DashboardLayout>
  );
}
