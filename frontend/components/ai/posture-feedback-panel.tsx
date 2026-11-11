"use client";

import React from "react";
import { JointAngleTelemetry } from "@/types";
import { Activity, AlertTriangle, CheckCircle, ShieldCheck } from "lucide-react";

interface PostureFeedbackPanelProps {
  accuracy: number;
  stability: number;
  messages: string[];
  telemetry: JointAngleTelemetry[];
}

export function PostureFeedbackPanel({
  accuracy,
  stability,
  messages,
  telemetry,
}: PostureFeedbackPanelProps) {
  return (
    <div className="rounded-xl border border-border/80 bg-slate-900/70 p-5 space-y-4">
      {/* Accuracy & Stability Gauges */}
      <div className="grid grid-cols-2 gap-3 pb-3 border-b border-border/50">
        <div className="p-3 rounded-lg bg-slate-800/60 border border-slate-700/50">
          <span className="text-[11px] text-muted-foreground block font-medium">
            Posture Accuracy
          </span>
          <div className="flex items-baseline gap-2 mt-1">
            <span className="text-2xl font-extrabold text-primary">{accuracy}%</span>
            <span className="text-[10px] text-emerald-400 font-semibold flex items-center">
              <CheckCircle className="w-3 h-3 mr-0.5 inline" /> Optimal
            </span>
          </div>
        </div>

        <div className="p-3 rounded-lg bg-slate-800/60 border border-slate-700/50">
          <span className="text-[11px] text-muted-foreground block font-medium">
            Skeletal Stability
          </span>
          <div className="flex items-baseline gap-2 mt-1">
            <span className="text-2xl font-extrabold text-accent">{stability}%</span>
            <span className="text-[10px] text-slate-300 font-semibold">In Tolerance</span>
          </div>
        </div>
      </div>

      {/* Joint Angle Telemetry Bars */}
      <div className="space-y-2">
        <h4 className="text-xs font-semibold text-slate-200 uppercase tracking-wider flex items-center gap-1.5">
          <Activity className="w-3.5 h-3.5 text-primary" /> Live Joint Telemetry
        </h4>

        {telemetry.map((item, index) => (
          <div key={index} className="p-2.5 rounded-lg bg-slate-950/50 border border-slate-800/70 text-xs">
            <div className="flex items-center justify-between mb-1">
              <span className="text-slate-300 font-medium">{item.joint}</span>
              <span className="font-bold text-primary">{item.currentAngle}°</span>
            </div>
            <div className="flex items-center justify-between text-[10px] text-muted-foreground">
              <span>Target: {item.targetAngleMin}° - {item.targetAngleMax}°</span>
              <span className={item.isOptimal ? "text-emerald-400 font-medium" : "text-amber-400 font-medium"}>
                {item.isOptimal ? "Optimal Arc" : "Adjusting"}
              </span>
            </div>
          </div>
        ))}
      </div>

      {/* Real-time Guidance Prompts */}
      <div className="space-y-2 pt-2 border-t border-border/50">
        <h4 className="text-xs font-semibold text-slate-200 uppercase tracking-wider flex items-center gap-1.5">
          <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" /> Biomechanical Feedback
        </h4>

        <div className="space-y-1.5">
          {messages.map((msg, index) => (
            <div
              key={index}
              className={`p-2 rounded-md text-xs flex items-start gap-2 ${
                index === 0
                  ? "bg-primary/10 border border-primary/20 text-slate-100 font-medium"
                  : "bg-slate-800/40 text-muted-foreground"
              }`}
            >
              {index === 0 ? (
                <Activity className="w-3.5 h-3.5 text-primary shrink-0 mt-0.5" />
              ) : (
                <CheckCircle className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
              )}
              <span>{msg}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

