import React from "react";
import Link from "next/link";
import { PhysiotherapyCondition } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { HeartPulse, Dumbbell, ShieldAlert, CheckCircle2, ArrowRight } from "lucide-react";

interface ConditionCardProps {
  condition: PhysiotherapyCondition;
  isAssigned?: boolean;
}

export function ConditionCard({ condition, isAssigned = false }: ConditionCardProps) {
  return (
    <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5 flex flex-col justify-between hover:border-primary/40 transition-all hover:shadow-lg hover:shadow-primary/5">
      <div>
        <div className="flex items-start justify-between gap-2 mb-3">
          <Badge variant={isAssigned ? "success" : "default"} className="text-[10px]">
            {isAssigned ? (
              <span className="flex items-center gap-1">
                <CheckCircle2 className="w-3 h-3" /> Assigned to You
              </span>
            ) : (
              condition.bodyRegion
            )}
          </Badge>
          <span className="text-[10px] text-muted-foreground font-mono">
            ID: {condition.id}
          </span>
        </div>

        <div className="flex items-center gap-2 mb-1">
          <HeartPulse className="w-4 h-4 text-primary shrink-0" />
          <h3 className="font-semibold text-base text-slate-100">{condition.name}</h3>
        </div>
        <p className="text-xs text-accent font-medium mb-2">{condition.subCategory}</p>
        <p className="text-xs text-muted-foreground leading-relaxed line-clamp-3 mb-4">
          {condition.description}
        </p>

        {/* Associated Exercise Badge */}
        <div className="p-3 rounded-lg bg-slate-800/60 border border-slate-700/60 mb-3 space-y-1.5">
          <span className="text-[10px] font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-1.5">
            <Dumbbell className="w-3 h-3 text-primary" /> Key Associated Exercise
          </span>
          <p className="text-xs font-bold text-white">{condition.defaultExerciseName}</p>
        </div>

        {/* Safety Note */}
        <div className="text-[11px] text-amber-400/90 flex items-start gap-1.5 mb-2">
          <ShieldAlert className="w-3.5 h-3.5 shrink-0 mt-0.5" />
          <span className="line-clamp-2">{condition.safetyPrecautions[0]}</span>
        </div>
      </div>

      <div className="mt-4 pt-3 border-t border-border/50 flex items-center justify-between">
        <span className="text-[10px] text-muted-foreground">
          {condition.exerciseInstructions.length} instruction steps
        </span>
        <Button asChild variant="outline" size="sm" className="text-xs">
          <Link href={`/patient/exercises/${condition.defaultExerciseId}`}>
            <span>View Exercise</span>
            <ArrowRight className="w-3 h-3 ml-1" />
          </Link>
        </Button>
      </div>
    </div>
  );
}

