import { JointAngleTelemetry } from "@/types";

export interface PoseLandmark {
  index: number;
  name: string;
  x: number;
  y: number;
  z: number;
  visibility: number;
}

export interface AIPoseStreamPayload {
  exerciseId: string;
  videoFrameDataUrl?: string;
  timestamp: number;
}

export interface AIPoseStreamResponse {
  isAIModelConnected: boolean;
  modelConfidence: number;
  landmarks: PoseLandmark[];
  jointAngles: JointAngleTelemetry[];
  repCountIncrement: boolean;
  currentPhase: "eccentric" | "concentric" | "hold" | "neutral";
  postureCorrectionHint: string | null;
}

export const aiService = {
  /**
   * Check whether the backend computer vision / MediaPipe AI engine is reachable.
   */
  async checkEngineHealth(): Promise<{ connected: boolean; engineVersion?: string }> {
    try {
      const res = await fetch("http://localhost:8000/health", { method: "GET" });
      if (res.ok) {
        return { connected: true, engineVersion: "0.1.0-alpha" };
      }
      return { connected: false };
    } catch {
      return { connected: false };
    }
  },

  /**
   * Modular interface contract for streaming video frames to AI inference worker
   */
  async analyzeFrame(payload: AIPoseStreamPayload): Promise<AIPoseStreamResponse> {
    // In this frontend phase, return clearly distinguished contract response
    return {
      isAIModelConnected: false,
      modelConfidence: 0.0,
      landmarks: [],
      jointAngles: [],
      repCountIncrement: false,
      currentPhase: "neutral",
      postureCorrectionHint: null
    };
  }
};

