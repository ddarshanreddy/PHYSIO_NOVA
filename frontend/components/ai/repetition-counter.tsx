import React from "react";
import { Repeat } from "lucide-react";

interface RepetitionCounterProps {
  completed: number;
  target: number;
}

export function RepetitionCounter({ completed, target }: RepetitionCounterProps) {
  const percent = Math.min(Math.round((completed / target) * 100), 100);

  return (
    <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-xs">
      <Repeat className="w-3.5 h-3.5 text-accent" />
      <span className="text-muted-foreground">Reps:</span>
      <span className="font-bold text-slate-100">
        <span className="text-primary text-sm">{completed}</span> / {target}
      </span>
      <span className="text-[10px] text-muted-foreground font-medium">({percent}%)</span>
    </div>
  );
}

