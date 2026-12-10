"use client";

import React from "react";
import { DetectedDeviation, JointAngleTelemetry, PostureStatus } from "@/types";
import { Activity, AlertTriangle, CheckCircle, HelpCircle, ShieldCheck } from "lucide-react";

interface PostureFeedbackPanelProps {
  accuracy: number;
  stability: number;
  postureStatus: PostureStatus;
  messages: string[];
  telemetry: JointAngleTelemetry[];
  deviations?: DetectedDeviation[];
  pklPredictedExercise?: string | null;
  pklConfidence?: number | null;
}

export function PostureFeedbackPanel({
  accuracy,
  stability,
  postureStatus,
  messages,
  telemetry,
  deviations = [],
  pklPredictedExercise,
  pklConfidence,
}: PostureFeedbackPanelProps) {
  const isCorrect = postureStatus === "CORRECT";
  const isIncorrect = postureStatus === "INCORRECT";

  return (
    <div className="rounded-xl border border-border/80 bg-slate-900/70 p-5 space-y-4">
      {/* Signature GREEN / RED Posture Status Banner */}
      <div
        className={`p-3.5 rounded-xl border flex items-center gap-3 transition-colors ${
          isCorrect
            ? "bg-emerald-500/15 border-emerald-500/40 text-emerald-200"
            : isIncorrect
            ? "bg-red-500/15 border-red-500/40 text-red-200"
            : "bg-slate-800/70 border-slate-700/60 text-slate-300"
        }`}
      >
        {isCorrect ? (
          <CheckCircle className="w-5 h-5 text-emerald-400 shrink-0" />
        ) : isIncorrect ? (
          <AlertTriangle className="w-5 h-5 text-red-400 shrink-0" />
        ) : (
          <HelpCircle className="w-5 h-5 text-amber-400 shrink-0" />
        )}
        <div className="min-w-0">
          <p className="text-xs font-bold uppercase tracking-wider">
            {isCorrect
              ? "Correct Posture"
              : isIncorrect
              ? "Posture Correction Needed"
              : "Awaiting Clear Pose"}
          </p>
          <p className="text-[11px] opacity-90 truncate">
            {messages[0] ?? "Position yourself clearly in the camera frame."}
          </p>
        </div>
      </div>

      {/* Accuracy & Stability Gauges */}
      <div className="grid grid-cols-2 gap-3 pb-3 border-b border-border/50">
        <div className="p-3 rounded-lg bg-slate-800/60 border border-slate-700/50">
          <span className="text-[11px] text-muted-foreground block font-medium">
            Posture Accuracy
          </span>
          <div className="flex items-baseline gap-2 mt-1">
            <span
              className={`text-2xl font-extrabold ${
                isCorrect ? "text-emerald-400" : isIncorrect ? "text-red-400" : "text-primary"
              }`}
            >
              {accuracy}%
            </span>
            <span className="text-[10px] text-muted-foreground font-semibold">
              {isCorrect ? "Optimal" : isIncorrect ? "Adjust" : "Live"}
            </span>
          </div>
        </div>

        <div className="p-3 rounded-lg bg-slate-800/60 border border-slate-700/50">
          <span className="text-[11px] text-muted-foreground block font-medium">
            Joints in Range
          </span>
          <div className="flex items-baseline gap-2 mt-1">
            <span className="text-2xl font-extrabold text-accent">{stability}%</span>
            <span className="text-[10px] text-slate-300 font-semibold">Biomechanical</span>
          </div>
        </div>
      </div>

      {/* PKL Model Exercise Classification */}
      {pklPredictedExercise && (
        <div className="p-3 rounded-lg bg-slate-950/60 border border-primary/25 text-xs flex items-center justify-between">
          <div>
            <span className="text-[10px] uppercase tracking-wider text-muted-foreground block">
              ML Exercise Classifier (PKL)
            </span>
            <span className="font-semibold text-slate-100">{pklPredictedExercise}</span>
          </div>
          {pklConfidence !== null && pklConfidence !== undefined && (
            <span className="text-xs font-bold text-primary">
              {Math.round(pklConfidence * 100)}% conf
            </span>
          )}
        </div>
      )}

      {/* Joint Angle Telemetry Bars */}
      <div className="space-y-2">
        <h4 className="text-xs font-semibold text-slate-200 uppercase tracking-wider flex items-center gap-1.5">
          <Activity className="w-3.5 h-3.5 text-primary" /> Live Joint Telemetry
        </h4>

        {telemetry.length === 0 ? (
          <p className="text-xs text-muted-foreground py-2">
            Joint angle measurements will appear once MediaPipe detects your body.
          </p>
        ) : (
          telemetry.map((item, index) => (
            <div
              key={`${item.joint}-${index}`}
              className={`p-2.5 rounded-lg border text-xs ${
                item.isOptimal === false
                  ? "bg-red-950/30 border-red-500/40"
                  : "bg-slate-950/50 border-slate-800/70"
              }`}
            >
              <div className="flex items-center justify-between mb-1">
                <span className="text-slate-300 font-medium">{item.joint}</span>
                <span
                  className={`font-bold ${
                    item.isOptimal === false ? "text-red-400" : "text-emerald-400"
                  }`}
                >
                  {Math.round(item.currentAngle)}°
                </span>
              </div>
              {item.targetAngleMin != null && item.targetAngleMax != null && (
                <div className="flex items-center justify-between text-[10px] text-muted-foreground">
                  <span>
                    Target: {item.targetAngleMin}° - {item.targetAngleMax}°
                  </span>
                  <span
                    className={
                      item.isOptimal ? "text-emerald-400 font-medium" : "text-red-400 font-medium"
                    }
                  >
                    {item.isOptimal ? "Optimal Arc" : "Out of Range"}
                  </span>
                </div>
              )}
            </div>
          ))
        )}
      </div>

      {/* Real-time Guidance Prompts / Deviations */}
      <div className="space-y-2 pt-2 border-t border-border/50">
        <h4 className="text-xs font-semibold text-slate-200 uppercase tracking-wider flex items-center gap-1.5">
          <ShieldCheck className="w-3.5 h-3.5 text-emerald-400" /> Biomechanical Feedback
        </h4>

        <div className="space-y-1.5">
          {deviations.map((dev, idx) => (
            <div
              key={`${dev.ruleId}-${idx}`}
              className="p-2 rounded-md text-xs flex items-start gap-2 bg-red-500/15 border border-red-500/35 text-red-200 font-medium"
            >
              <AlertTriangle className="w-3.5 h-3.5 text-red-400 shrink-0 mt-0.5" />
              <span>{dev.message}</span>
            </div>
          ))}
          {messages.map((msg, index) => (
            <div
              key={index}
              className={`p-2 rounded-md text-xs flex items-start gap-2 ${
                index === 0 && !isIncorrect
                  ? "bg-primary/10 border border-primary/20 text-slate-100 font-medium"
                  : "bg-slate-800/40 text-muted-foreground"
              }`}
            >
              {isIncorrect ? (
                <AlertTriangle className="w-3.5 h-3.5 text-red-400 shrink-0 mt-0.5" />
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
