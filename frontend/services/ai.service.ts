import {
  AIModelInfo,
  DebugInfo,
  DetectedDeviation,
  JointAngleTelemetry,
  PoseLandmark,
  PostureStatus,
} from "@/types";

const AI_ENGINE_URL =
  process.env.NEXT_PUBLIC_AI_ENGINE_URL || "http://127.0.0.1:8010";
const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

export type { PoseLandmark };

export interface AIPoseStreamPayload {
  exerciseId: string;
  exerciseKey?: string;
  sessionId?: string;
  videoFrameDataUrl: string;
  timestamp: number;
}

export interface AIPoseStreamResponse {
  isAIModelConnected: boolean;
  exerciseRecognized: boolean;
  detectedExercise: string | null;
  pklPredictedExercise: string | null;
  pklConfidence: number | null;
  pklTopPredictions: { exercise: string; confidence: number }[];
  modelConfidence: number;
  landmarks: PoseLandmark[];
  jointAngles: JointAngleTelemetry[];
  repetitionCount: number;
  incorrectRepetitionCount: number;
  totalRepetitionCount: number;
  postureStatus: PostureStatus;
  deviations: DetectedDeviation[];
  correctionMessage: string | null;
  feedback: string[];
  overallAccuracy: number | null;
  overallConfidence: number | null;
  currentPhase: string;
  processingLatencyMs: number;
  thresholdsValidated: boolean;
  warnings: string[];
  debugInfo: DebugInfo | null;
  requestTimestamp: number;
}

export const aiService = {
  /**
   * Check whether the AI engine (:8010) or backend AI bridge (:8000) is reachable.
   */
  async checkEngineHealth(): Promise<{
    connected: boolean;
    engineVersion?: string;
    modelVersion?: string;
    poseModelLoaded?: boolean;
  }> {
    try {
      const res = await fetch(`${AI_ENGINE_URL}/health`, {
        method: "GET",
        signal: AbortSignal.timeout(2500),
      });
      if (res.ok) {
        const data = await res.json();
        return {
          connected: data?.status === "ready" || data?.status === "degraded",
          engineVersion: data?.engineVersion,
          modelVersion: data?.modelVersion,
          poseModelLoaded: data?.poseModelLoaded,
        };
      }
    } catch {
      // Fallback to backend health probe
      try {
        const backendRes = await fetch(`${API_BASE_URL}/ai/health`, {
          method: "GET",
          credentials: "include",
          signal: AbortSignal.timeout(2500),
        });
        if (backendRes.ok) {
          const body = await backendRes.json();
          const st = body?.data?.status;
          return {
            connected: st === "ready" || st === "degraded",
            modelVersion: body?.data?.modelVersion,
          };
        }
      } catch {
        // Offline
      }
    }
    return { connected: false };
  },

  /**
   * Fetch metadata for the loaded PHYSIONOVA_Model.pkl artifact.
   */
  async getModelInfo(): Promise<AIModelInfo | null> {
    try {
      const res = await fetch(`${AI_ENGINE_URL}/api/v1/ai/model-info`, {
        method: "GET",
        signal: AbortSignal.timeout(3000),
      });
      if (!res.ok) return null;
      return (await res.json()) as AIModelInfo;
    } catch {
      return null;
    }
  },

  /**
   * Send a captured webcam frame (base64 JPEG) to the AI inference engine
   * for MediaPipe pose detection, PHYSIONOVA_Model.pkl classification,
   * biomechanical posture evaluation, and state-machine rep counting.
   */
  async analyzeFrame(
    payload: AIPoseStreamPayload
  ): Promise<AIPoseStreamResponse> {
    const response = await fetch(`${AI_ENGINE_URL}/api/v1/ai/analyze-frame`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        imageBase64: payload.videoFrameDataUrl,
        exerciseId: payload.exerciseId,
        exerciseKey: payload.exerciseKey,
        sessionId: payload.sessionId,
        timestampMs: payload.timestamp,
      }),
      signal: AbortSignal.timeout(8000),
    });

    if (!response.ok) {
      throw new Error(`AI engine error (${response.status})`);
    }

    const data = await response.json();
    return {
      isAIModelConnected: true,
      exerciseRecognized: Boolean(data.exerciseRecognized),
      detectedExercise: data.detectedExercise ?? null,
      pklPredictedExercise: data.pklPredictedExercise ?? null,
      pklConfidence: data.pklConfidence ?? null,
      pklTopPredictions: Array.isArray(data.pklTopPredictions)
        ? data.pklTopPredictions
        : [],
      modelConfidence: data.overallConfidence ?? 0,
      landmarks: Array.isArray(data.landmarks) ? data.landmarks : [],
      jointAngles: Array.isArray(data.jointAngles) ? data.jointAngles : [],
      repetitionCount: data.repetitionCount ?? 0,
      incorrectRepetitionCount: data.incorrectRepetitionCount ?? 0,
      totalRepetitionCount: data.totalRepetitionCount ?? 0,
      postureStatus: data.postureStatus ?? "UNCERTAIN",
      deviations: Array.isArray(data.deviations) ? data.deviations : [],
      correctionMessage: data.correctionMessage ?? null,
      feedback: Array.isArray(data.feedback) ? data.feedback : [],
      overallAccuracy:
        typeof data.overallAccuracy === "number" ? data.overallAccuracy : null,
      overallConfidence:
        typeof data.overallConfidence === "number"
          ? data.overallConfidence
          : null,
      currentPhase: data.movementPhase?.phase ?? "unknown",
      processingLatencyMs: data.processingLatencyMs ?? 0,
      thresholdsValidated: Boolean(data.thresholdsValidated),
      warnings: Array.isArray(data.warnings) ? data.warnings : [],
      debugInfo: data.debugInfo ?? null,
      requestTimestamp: payload.timestamp,
    };
  },
};
