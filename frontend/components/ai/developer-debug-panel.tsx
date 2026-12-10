"use client";

import React from "react";
import { DebugInfo, PoseLandmark, PostureStatus } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Bug } from "lucide-react";

interface DeveloperDebugPanelProps {
  isCameraActive: boolean;
  landmarks: PoseLandmark[];
  selectedExercise: string;
  predictedExercise: string | null;
  predictionConfidence: number | null;
  postureStatus: PostureStatus;
  movementPhase: string;
  validReps: number;
  incorrectReps: number;
  totalReps: number;
  debugInfo: DebugInfo | null;
}

export function DeveloperDebugPanel({
  isCameraActive,
  landmarks,
  selectedExercise,
  predictedExercise,
  predictionConfidence,
  postureStatus,
  movementPhase,
  validReps,
  incorrectReps,
  totalReps,
  debugInfo,
}: DeveloperDebugPanelProps) {
  const poseDetected = landmarks.length > 0;
  const meanVis = poseDetected
    ? (
        landmarks.reduce((acc, lm) => acc + (lm.visibility ?? 0), 0) /
        landmarks.length
      ).toFixed(2)
    : "0.00";

  const rows: Array<[string, string]> = [
    ["Camera status", isCameraActive ? "Connected" : "Disconnected"],
    ["Pose detection", poseDetected ? `Detected (${landmarks.length} pts)` : "Not detected"],
    ["Landmark confidence", meanVis],
    ["Exercise selected", selectedExercise],
    [
      "Exercise prediction (PKL)",
      predictedExercise
        ? `${predictedExercise} (${
            predictionConfidence !== null ? Math.round(predictionConfidence * 100) : 0
          }%)`
        : "Pending",
    ],
    [
      "Relevant joint angle",
      debugInfo?.signalKey
        ? `${debugInfo.signalKey}: ${
            debugInfo.signalValue !== null ? `${debugInfo.signalValue}°` : "N/A"
          } (anchor: ${debugInfo.anchorValue ?? "N/A"}°)`
        : "N/A",
    ],
    [
      "Travel / Required",
      debugInfo
        ? `${debugInfo.observedTravel}° / ${debugInfo.requiredTravel}°`
        : "0° / 0°",
    ],
    ["Current phase / FSM", `${movementPhase} / ${debugInfo?.fsmState ?? "IDLE"}`],
    ["Posture status", postureStatus],
    [
      "Repetition event",
      debugInfo?.repEventTriggered ? "Triggered" : "Not triggered",
    ],
    [
      "Repetitions (Valid / Invalid / Total)",
      `${validReps} / ${incorrectReps} / ${totalReps}`,
    ],
    [
      "Gate / Not counted reason",
      debugInfo?.notCountedReason ?? "Waiting for active session",
    ],
  ];

  const angles = debugInfo?.allJointAngles;

  return (
    <div className="mb-6 rounded-xl border border-amber-500/40 bg-slate-950/90 p-4 text-xs space-y-3">
      <div className="flex items-center justify-between">
        <span className="font-bold text-amber-300 flex items-center gap-1.5">
          <Bug className="w-4 h-4" />
          Developer Calibration &amp; Repetition FSM Debug Panel
        </span>
        <Badge variant="warning" className="text-[10px]">
          Dev Diagnostics
        </Badge>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <table className="w-full text-left border-collapse">
          <tbody>
            {rows.map(([k, v]) => (
              <tr key={k} className="border-b border-slate-800/70">
                <td className="py-1 pr-3 text-muted-foreground font-medium">{k}</td>
                <td className="py-1 text-slate-100 font-mono">{v}</td>
              </tr>
            ))}
          </tbody>
        </table>

        <div className="space-y-2">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-300">
            All Bilateral Joint Angles (Live Calibration)
          </p>
          <div className="grid grid-cols-2 gap-2 font-mono text-[11px]">
            {[
              ["Left Elbow", angles?.leftElbow],
              ["Right Elbow", angles?.rightElbow],
              ["Left Shoulder", angles?.leftShoulder],
              ["Right Shoulder", angles?.rightShoulder],
              ["Left Hip", angles?.leftHip],
              ["Right Hip", angles?.rightHip],
              ["Left Knee", angles?.leftKnee],
              ["Right Knee", angles?.rightKnee],
            ].map(([label, val]) => (
              <div
                key={String(label)}
                className="p-2 rounded bg-slate-900 border border-slate-800 flex justify-between"
              >
                <span className="text-muted-foreground">{label}</span>
                <span className="text-primary font-bold">
                  {val !== null && val !== undefined ? `${val}°` : "—"}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
