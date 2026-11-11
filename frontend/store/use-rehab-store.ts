import { create } from "zustand";
import { Exercise, JointAngleTelemetry } from "@/types";
import { MOCK_EXERCISES } from "@/data/mock-data";

export type SessionState = "idle" | "preparing" | "active" | "paused" | "completed";

interface RehabSessionState {
  currentExercise: Exercise;
  sessionState: SessionState;
  repsCompleted: number;
  targetReps: number;
  accuracyScore: number;
  postureStabilityScore: number;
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
  incrementRep: () => void;
  tickSecond: () => void;
  setCameraActive: (active: boolean) => void;
  acceptPrivacyNotice: () => void;
  addFeedbackMessage: (msg: string) => void;
  updateTelemetry: (angles: JointAngleTelemetry[]) => void;
}

export const useRehabStore = create<RehabSessionState>((set, get) => ({
  currentExercise: MOCK_EXERCISES[0],
  sessionState: "idle",
  repsCompleted: 0,
  targetReps: 10,
  accuracyScore: 92,
  postureStabilityScore: 88,
  elapsedSeconds: 0,
  liveFeedback: [
    "Pose landmark calibration locked",
    "Spine alignment optimal",
    "Begin movement with slow, smooth cadence"
  ],
  telemetry: [
    { joint: "Cervical Retraction Angle", currentAngle: 18, targetAngleMin: 15, targetAngleMax: 22, isOptimal: true },
    { joint: "Shoulder Level Symmetry", currentAngle: 1, targetAngleMin: 0, targetAngleMax: 3, isOptimal: true },
    { joint: "Trunk Vertical Tilt", currentAngle: 89, targetAngleMin: 85, targetAngleMax: 90, isOptimal: true }
  ],
  isCameraActive: false,
  privacyNoticeAccepted: false,

  setExercise: (exercise) =>
    set({
      currentExercise: exercise,
      targetReps: exercise.targetReps,
      repsCompleted: 0,
      elapsedSeconds: 0,
      sessionState: "idle"
    }),

  startSession: () => set({ sessionState: "active" }),
  pauseSession: () => set({ sessionState: "paused" }),
  resumeSession: () => set({ sessionState: "active" }),
  endSession: () => set({ sessionState: "completed" }),
  resetSession: () =>
    set({
      sessionState: "idle",
      repsCompleted: 0,
      elapsedSeconds: 0,
      accuracyScore: 92
    }),

  incrementRep: () => {
    const nextReps = get().repsCompleted + 1;
    const isFinished = nextReps >= get().targetReps;
    set({
      repsCompleted: nextReps,
      sessionState: isFinished ? "completed" : "active"
    });
  },

  tickSecond: () => set((state) => ({ elapsedSeconds: state.elapsedSeconds + 1 })),
  setCameraActive: (active) => set({ isCameraActive: active }),
  acceptPrivacyNotice: () => set({ privacyNoticeAccepted: true }),

  addFeedbackMessage: (msg) =>
    set((state) => ({
      liveFeedback: [msg, ...state.liveFeedback.slice(0, 4)]
    })),

  updateTelemetry: (angles) => set({ telemetry: angles })
}));

