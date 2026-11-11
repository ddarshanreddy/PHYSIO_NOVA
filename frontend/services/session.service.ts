import { ExerciseSession } from "@/types";

export const sessionService = {
  async recordSession(session: Omit<ExerciseSession, "id" | "timestamp">): Promise<ExerciseSession> {
    const saved: ExerciseSession = {
      ...session,
      id: `sess-${Date.now()}`,
      timestamp: new Date().toISOString()
    };
    return saved;
  }
};

