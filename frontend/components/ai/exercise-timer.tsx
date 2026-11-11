import React from "react";
import { Clock } from "lucide-react";

interface ExerciseTimerProps {
  elapsedSeconds: number;
}

export function ExerciseTimer({ elapsedSeconds }: ExerciseTimerProps) {
  const minutes = Math.floor(elapsedSeconds / 60);
  const seconds = elapsedSeconds % 60;

  const formattedTime = `${String(minutes).padStart(2, "0")}:${String(seconds).padStart(2, "0")}`;

  return (
    <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-xs">
      <Clock className="w-3.5 h-3.5 text-primary" />
      <span className="text-muted-foreground">Elapsed:</span>
      <span className="font-mono font-bold text-slate-100">{formattedTime}</span>
    </div>
  );
}

