"use client";

import React, { useMemo } from "react";
import { DetectedDeviation, JointAngleTelemetry, PoseLandmark, PostureStatus } from "@/types";

interface SkeletonOverlayProps {
  isActive: boolean;
  landmarks: PoseLandmark[];
  postureStatus: PostureStatus;
  deviations?: DetectedDeviation[];
  jointAngles?: JointAngleTelemetry[];
  correctionMessage?: string | null;
}

const MIN_VISIBILITY = 0.45;
const VIEW_W = 640;
const VIEW_H = 360;

// Full human skeletal connections using MediaPipe 33-point landmark names
const POSE_CONNECTIONS: Array<[string, string]> = [
  // Face & head
  ["nose", "left_eye"],
  ["nose", "right_eye"],
  ["left_eye", "left_ear"],
  ["right_eye", "right_ear"],
  ["mouth_left", "mouth_right"],
  // Shoulders & torso
  ["left_shoulder", "right_shoulder"],
  ["left_shoulder", "left_hip"],
  ["right_shoulder", "right_hip"],
  ["left_hip", "right_hip"],
  // Left arm & hand
  ["left_shoulder", "left_elbow"],
  ["left_elbow", "left_wrist"],
  ["left_wrist", "left_pinky"],
  ["left_wrist", "left_index"],
  ["left_wrist", "left_thumb"],
  // Right arm & hand
  ["right_shoulder", "right_elbow"],
  ["right_elbow", "right_wrist"],
  ["right_wrist", "right_pinky"],
  ["right_wrist", "right_index"],
  ["right_wrist", "right_thumb"],
  // Left leg & foot
  ["left_hip", "left_knee"],
  ["left_knee", "left_ankle"],
  ["left_ankle", "left_heel"],
  ["left_ankle", "left_foot_index"],
  ["left_heel", "left_foot_index"],
  // Right leg & foot
  ["right_hip", "right_knee"],
  ["right_knee", "right_ankle"],
  ["right_ankle", "right_heel"],
  ["right_ankle", "right_foot_index"],
  ["right_heel", "right_foot_index"],
];

const JOINT_TO_LANDMARK: Record<string, string[]> = {
  cervical: ["left_ear", "right_ear", "nose"],
  neck: ["left_ear", "right_ear", "nose"],
  shoulder: ["left_shoulder", "right_shoulder"],
  elbow: ["left_elbow", "right_elbow"],
  wrist: ["left_wrist", "right_wrist"],
  trunk: ["left_shoulder", "right_shoulder", "left_hip", "right_hip"],
  spine: ["left_shoulder", "right_shoulder", "left_hip", "right_hip"],
  hip: ["left_hip", "right_hip"],
  knee: ["left_knee", "right_knee"],
  ankle: ["left_ankle", "right_ankle"],
};

export function SkeletonOverlay({
  isActive,
  landmarks,
  postureStatus,
  deviations = [],
  jointAngles = [],
  correctionMessage,
}: SkeletonOverlayProps) {
  const landmarkMap = useMemo(() => {
    const map = new Map<string, PoseLandmark>();
    for (const lm of landmarks) {
      const vis = lm.visibility ?? 1.0;
      if (vis >= MIN_VISIBILITY) {
        map.set(lm.name, lm);
      }
    }
    return map;
  }, [landmarks]);

  const problemLandmarks = useMemo(() => {
    const set = new Set<string>();
    for (const dev of deviations) {
      const key = dev.joint.toLowerCase();
      for (const [pattern, names] of Object.entries(JOINT_TO_LANDMARK)) {
        if (key.includes(pattern)) {
          names.forEach((n) => set.add(n));
        }
      }
    }
    return set;
  }, [deviations]);

  if (!isActive) return null;

  const hasPose = landmarkMap.size > 0;

  // Color palette driven strictly by validated posture evaluation.
  // When INCORRECT, failing regions render RED while passing regions stay GREEN.
  const strokeColor =
    postureStatus === "CORRECT" || postureStatus === "INCORRECT"
      ? "#10b981" // Emerald GREEN for passing segments
      : "#94a3b8"; // Neutral slate for UNCERTAIN

  const nodeColor =
    postureStatus === "CORRECT" || postureStatus === "INCORRECT"
      ? "#34d399"
      : "#cbd5e1";

  const statusLabel = !hasPose
    ? "SCANNING FOR POSE..."
    : postureStatus === "CORRECT"
    ? "CORRECT POSTURE"
    : postureStatus === "INCORRECT"
    ? "INCORRECT POSTURE"
    : "CALIBRATING POSE";

  const statusPillClass = !hasPose
    ? "bg-slate-900/85 border-slate-600/60 text-slate-300"
    : postureStatus === "CORRECT"
    ? "bg-emerald-500/20 border-emerald-400/60 text-emerald-300"
    : postureStatus === "INCORRECT"
    ? "bg-red-500/25 border-red-400/70 text-red-200"
    : "bg-amber-500/20 border-amber-400/60 text-amber-200";

  // Mirror X because video preview uses -scale-x-100
  const toPx = (lm: PoseLandmark) => ({
    x: (1 - lm.x) * VIEW_W,
    y: lm.y * VIEW_H,
  });

  // Compute neck-to-mid-hip spine line if shoulders & hips are visible
  const ls = landmarkMap.get("left_shoulder");
  const rs = landmarkMap.get("right_shoulder");
  const lh = landmarkMap.get("left_hip");
  const rh = landmarkMap.get("right_hip");
  const nose = landmarkMap.get("nose");

  const midShoulder =
    ls && rs ? { x: (1 - (ls.x + rs.x) / 2) * VIEW_W, y: ((ls.y + rs.y) / 2) * VIEW_H } : null;
  const midHip =
    lh && rh ? { x: (1 - (lh.x + rh.x) / 2) * VIEW_W, y: ((lh.y + rh.y) / 2) * VIEW_H } : null;

  return (
    <div className="absolute inset-0 pointer-events-none z-20">
      {/* Top-right Posture Verdict Indicator */}
      <div className="absolute top-4 right-4 flex flex-col items-end gap-1.5">
        <span
          className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] font-bold tracking-wide border backdrop-blur-md shadow-lg ${statusPillClass}`}
        >
          <span
            className={`w-2 h-2 rounded-full ${
              !hasPose
                ? "bg-slate-400"
                : postureStatus === "CORRECT"
                ? "bg-emerald-400 animate-pulse"
                : postureStatus === "INCORRECT"
                ? "bg-red-400 animate-ping"
                : "bg-amber-400"
            }`}
          />
          {statusLabel}
        </span>

        {postureStatus === "INCORRECT" && correctionMessage && (
          <div className="max-w-xs px-3 py-1.5 rounded-lg bg-red-950/90 border border-red-500/60 text-red-100 text-xs font-semibold shadow-xl backdrop-blur-md">
            {correctionMessage}
          </div>
        )}
      </div>

      <svg
        viewBox={`0 0 ${VIEW_W} ${VIEW_H}`}
        className="w-full h-full"
        preserveAspectRatio="xMidYMid slice"
      >
        <defs>
          <filter id="skeletonGlowFilter" x="-20%" y="-20%" width="140%" height="140%">
            <feGaussianBlur stdDeviation="2.5" result="blur" />
            <feMerge>
              <feMergeNode in="blur" />
              <feMergeNode in="SourceGraphic" />
            </feMerge>
          </filter>
        </defs>

        {hasPose && (
          <>
            {/* Skeletal Connecting Lines */}
            <g strokeWidth="3.5" strokeLinecap="round" filter="url(#skeletonGlowFilter)">
              {POSE_CONNECTIONS.map(([aName, bName]) => {
                const a = landmarkMap.get(aName);
                const b = landmarkMap.get(bName);
                if (!a || !b) return null;
                const p1 = toPx(a);
                const p2 = toPx(b);
                const isProblemSegment =
                  postureStatus === "INCORRECT" &&
                  (problemLandmarks.has(aName) || problemLandmarks.has(bName));
                return (
                  <line
                    key={`${aName}-${bName}`}
                    x1={p1.x}
                    y1={p1.y}
                    x2={p2.x}
                    y2={p2.y}
                    stroke={isProblemSegment ? "#ef4444" : strokeColor}
                    strokeOpacity={isProblemSegment ? 1 : 0.9}
                    strokeWidth={isProblemSegment ? 4.5 : 3.2}
                  />
                );
              })}

              {/* Spine & neck midline */}
              {midShoulder && midHip && (
                <line
                  x1={midShoulder.x}
                  y1={midShoulder.y}
                  x2={midHip.x}
                  y2={midHip.y}
                  stroke={strokeColor}
                  strokeDasharray="6 4"
                  strokeOpacity={0.75}
                />
              )}
              {nose && midShoulder && (
                <line
                  x1={toPx(nose).x}
                  y1={toPx(nose).y}
                  x2={midShoulder.x}
                  y2={midShoulder.y}
                  stroke={strokeColor}
                  strokeDasharray="4 4"
                  strokeOpacity={0.75}
                />
              )}
            </g>

            {/* Landmark Joint Nodes */}
            <g>
              {Array.from(landmarkMap.values()).map((lm) => {
                const pt = toPx(lm);
                const isProblem =
                  postureStatus === "INCORRECT" && problemLandmarks.has(lm.name);
                return (
                  <g key={lm.name}>
                    {isProblem && (
                      <circle
                        cx={pt.x}
                        cy={pt.y}
                        r="11"
                        fill="#ef4444"
                        fillOpacity="0.25"
                        stroke="#ef4444"
                        strokeWidth="1.5"
                      />
                    )}
                    <circle
                      cx={pt.x}
                      cy={pt.y}
                      r={isProblem ? 6 : 4.5}
                      fill={isProblem ? "#ef4444" : nodeColor}
                      stroke="#0f172a"
                      strokeWidth="1.5"
                    />
                  </g>
                );
              })}
            </g>

            {/* Real-time Joint Angle Callouts */}
            {jointAngles.slice(0, 3).map((ja, idx) => {
              const targetNames =
                Object.entries(JOINT_TO_LANDMARK).find(([k]) =>
                  ja.joint.toLowerCase().includes(k)
                )?.[1] ?? [];
              const anchorLm = targetNames
                .map((n) => landmarkMap.get(n))
                .find((x): x is PoseLandmark => Boolean(x));
              const pos = anchorLm
                ? toPx(anchorLm)
                : { x: 18, y: 72 + idx * 28 };
              const boxColor =
                ja.isOptimal === true
                  ? "#10b981"
                  : ja.isOptimal === false
                  ? "#ef4444"
                  : "#3b82f6";
              return (
                <g
                  key={`${ja.joint}-${idx}`}
                  transform={`translate(${Math.min(Math.max(pos.x + 10, 10), VIEW_W - 120)}, ${Math.min(
                    Math.max(pos.y - 12, 56),
                    VIEW_H - 30
                  )})`}
                >
                  <rect
                    x="0"
                    y="0"
                    width="112"
                    height="22"
                    rx="5"
                    fill="#0b0f19"
                    fillOpacity="0.88"
                    stroke={boxColor}
                    strokeWidth="1.2"
                  />
                  <text
                    x="56"
                    y="14"
                    fill={boxColor}
                    fontSize="10"
                    fontWeight="bold"
                    textAnchor="middle"
                  >
                    {ja.joint}: {Math.round(ja.currentAngle)}°
                  </text>
                </g>
              );
            })}
          </>
        )}
      </svg>
    </div>
  );
}
