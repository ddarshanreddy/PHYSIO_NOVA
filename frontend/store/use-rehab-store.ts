import { create } from "zustand";
import {
  DebugInfo,
  DetectedDeviation,
  Exercise,
  JointAngleTelemetry,
  PoseLandmark,
  PostureStatus,
} from "@/types";
import { MOCK_EXERCISES } from "@/data/mock-data";
import { AIPoseStreamResponse } from "@/services/ai.service";

export type SessionState = "idle" | "preparing" | "active" | "paused" | "completed";

interface RehabSessionState {
  currentExercise: Exercise;
  aiSessionId: string;
  sessionState: SessionState;
  repsCompleted: number;
  incorrectReps: number;
  totalReps: number;
  targetReps: number;
  accuracyScore: number;
  postureStabilityScore: number;
  postureStatus: PostureStatus;
  movementPhase: string;
  landmarks: PoseLandmark[];
  deviations: DetectedDeviation[];
  correctionMessage: string | null;
  pklPredictedExercise: string | null;
  pklConfidence: number | null;
  pklTopPredictions: { exercise: string; confidence: number }[];
  lastLatencyMs: number | null;
  lastResultTimestamp: number;
  debugInfo: DebugInfo | null;
  elapsedSeconds: number;
  liveFeedback: string[];
  telemetry: JointAngleTelemetry[];
  isCameraActive: boolean;
  privacyNoticeAccepted: boolean;

  setExercise: (exercise: Exercise) => void;
  startSession: () => void;
  pauseSession: () => void;
  resumeSession: () => void;
  endSession: () => void;
  resetSession: () => void;
  tickSecond: () => void;
  setCameraActive: (active: boolean) => void;
  acceptPrivacyNotice: () => void;
  applyAnalysisResult: (result: AIPoseStreamResponse) => void;
}

const makeSessionId = () => `live-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;

export const useRehabStore = create<RehabSessionState>((set, get) => ({
  currentExercise: MOCK_EXERCISES[0],
  aiSessionId: makeSessionId(),
  sessionState: "idle",
  repsCompleted: 0,
  incorrectReps: 0,
  totalReps: 0,
  targetReps: MOCK_EXERCISES[0].targetReps,
  accuracyScore: 0,
  postureStabilityScore: 0,
  postureStatus: "UNCERTAIN",
  movementPhase: "neutral",
  landmarks: [],
  deviations: [],
  correctionMessage: null,
  pklPredictedExercise: null,
  pklConfidence: null,
  pklTopPredictions: [],
  lastLatencyMs: null,
  lastResultTimestamp: 0,
  debugInfo: null,
  elapsedSeconds: 0,
  liveFeedback: ["Enable camera and press Start Session to begin live posture analysis."],
  telemetry: [],
  isCameraActive: false,
  privacyNoticeAccepted: false,

  setExercise: (exercise) =>
    set({
      currentExercise: exercise,
      aiSessionId: makeSessionId(),
      targetReps: exercise.targetReps,
      repsCompleted: 0,
      incorrectReps: 0,
      totalReps: 0,
      accuracyScore: 0,
      postureStabilityScore: 0,
      postureStatus: "UNCERTAIN",
      movementPhase: "neutral",
      landmarks: [],
      deviations: [],
      correctionMessage: null,
      pklPredictedExercise: null,
      pklConfidence: null,
      pklTopPredictions: [],
      elapsedSeconds: 0,
      sessionState: "idle",
      liveFeedback: [`Selected ${exercise.title}. Ready for live camera tracking.`],
      telemetry: [],
    }),

  startSession: () =>
    set({
      aiSessionId: makeSessionId(),
      sessionState: "active",
      repsCompleted: 0,
      incorrectReps: 0,
      totalReps: 0,
      elapsedSeconds: 0,
      postureStatus: "UNCERTAIN",
      deviations: [],
      correctionMessage: null,
      liveFeedback: ["Session started — position yourself in frame for MediaPipe detection."],
    }),

  pauseSession: () => set({ sessionState: "paused" }),
  resumeSession: () => set({ sessionState: "active" }),
  endSession: () => set({ sessionState: "completed" }),
  resetSession: () =>
    set({
      aiSessionId: makeSessionId(),
      sessionState: "idle",
      repsCompleted: 0,
      incorrectReps: 0,
      totalReps: 0,
      elapsedSeconds: 0,
      accuracyScore: 0,
      postureStabilityScore: 0,
      postureStatus: "UNCERTAIN",
      movementPhase: "neutral",
      landmarks: [],
      deviations: [],
      correctionMessage: null,
      pklPredictedExercise: null,
      pklConfidence: null,
      pklTopPredictions: [],
      telemetry: [],
      liveFeedback: ["Session reset. Ready when you are."],
    }),

  tickSecond: () => set((state) => ({ elapsedSeconds: state.elapsedSeconds + 1 })),
  setCameraActive: (active) =>
    set((state) => ({
      isCameraActive: active,
      landmarks: active ? state.landmarks : [],
      postureStatus: active ? state.postureStatus : "UNCERTAIN",
    })),
  acceptPrivacyNotice: () => set({ privacyNoticeAccepted: true }),

  applyAnalysisResult: (result) => {
    const state = get();
    if (result.requestTimestamp < state.lastResultTimestamp) {
      return; // Drop stale out-of-order response
    }
    const nextAccuracy =
      result.overallAccuracy !== null ? Math.round(result.overallAccuracy) : state.accuracyScore;
    const optimalCount = result.jointAngles.filter((a) => a.isOptimal === true).length;
    const stability =
      result.jointAngles.length > 0
        ? Math.round((optimalCount / result.jointAngles.length) * 100)
        : state.postureStabilityScore;

    const isCompleted =
      state.sessionState === "active" &&
      state.targetReps > 0 &&
      result.repetitionCount >= state.targetReps;

    set({
      landmarks: result.landmarks,
      telemetry: result.jointAngles,
      postureStatus: result.postureStatus,
      deviations: result.deviations,
      correctionMessage: result.correctionMessage,
      movementPhase: result.currentPhase,
      repsCompleted: result.repetitionCount,
      incorrectReps: result.incorrectRepetitionCount,
      totalReps: result.totalRepetitionCount,
      accuracyScore: nextAccuracy,
      postureStabilityScore: stability,
      pklPredictedExercise: result.pklPredictedExercise,
      pklConfidence: result.pklConfidence,
      pklTopPredictions: result.pklTopPredictions,
      lastLatencyMs: result.processingLatencyMs,
      lastResultTimestamp: result.requestTimestamp,
      debugInfo: result.debugInfo,
      liveFeedback:
        result.feedback.length > 0 ? result.feedback : state.liveFeedback,
      sessionState: isCompleted ? "completed" : state.sessionState,
    });
  },
}));
