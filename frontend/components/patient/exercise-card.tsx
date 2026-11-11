import React from "react";
import Link from "next/link";
import { Exercise } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Play, Clock, Repeat, ArrowRight, ShieldCheck } from "lucide-react";

interface ExerciseCardProps {
  exercise: Exercise;
  onSelectForAI?: (exercise: Exercise) => void;
}

export function ExerciseCard({ exercise, onSelectForAI }: ExerciseCardProps) {
  return (
    <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5 flex flex-col justify-between hover:border-primary/40 transition-all hover:shadow-lg hover:shadow-primary/5">
      <div>
        <div className="flex items-start justify-between gap-2 mb-3">
          <Badge
            variant={
              exercise.difficulty === "Beginner"
                ? "success"
                : exercise.difficulty === "Intermediate"
                ? "warning"
                : "destructive"
            }
            className="text-[10px]"
          >
            {exercise.difficulty}
          </Badge>
          <span className="text-[10px] text-muted-foreground uppercase tracking-wider font-semibold">
            {exercise.bodyRegion}
          </span>
        </div>

        <h3 className="font-semibold text-base text-slate-100 mb-1">{exercise.title}</h3>
        <p className="text-xs text-primary font-medium mb-3">{exercise.conditionName}</p>
        <p className="text-xs text-muted-foreground line-clamp-2 leading-relaxed mb-4">
          {exercise.description}
        </p>

        <div className="grid grid-cols-3 gap-2 py-3 border-y border-border/50 text-xs">
          <div>
            <span className="text-[10px] text-muted-foreground flex items-center gap-1">
              <Repeat className="w-3 h-3 text-primary" /> Target
            </span>
            <p className="font-semibold text-slate-200 mt-0.5">
              {exercise.targetReps} reps × {exercise.targetSets}
            </p>
          </div>

          <div>
            <span className="text-[10px] text-muted-foreground flex items-center gap-1">
              <Clock className="w-3 h-3 text-primary" /> Duration
            </span>
            <p className="font-semibold text-slate-200 mt-0.5">
              ~{Math.round(exercise.targetDurationSeconds / 60)} mins
            </p>
          </div>

          <div>
            <span className="text-[10px] text-muted-foreground flex items-center gap-1">
              <ShieldCheck className="w-3 h-3 text-emerald-400" /> Prescribed
            </span>
            <p className="font-semibold text-emerald-400 mt-0.5 text-[11px] truncate">
              {exercise.assignedDoctorName ? "Approved" : "Standard"}
            </p>
          </div>
        </div>
      </div>

      <div className="mt-5 flex items-center gap-2">
        <Button asChild variant="outline" size="sm" className="flex-1 text-xs">
          <Link href={`/patient/exercises/${exercise.id}`}>
            <span>View Guide</span>
            <ArrowRight className="w-3 h-3 ml-1.5" />
          </Link>
        </Button>

        <Button asChild variant="default" size="sm" className="flex-1 text-xs shadow-md shadow-primary/20">
          <Link href="/patient/ai-rehab">
            <Play className="w-3 h-3 mr-1.5 fill-current" />
            <span>Start AI Rehab</span>
          </Link>
        </Button>
      </div>
    </div>
  );
}

