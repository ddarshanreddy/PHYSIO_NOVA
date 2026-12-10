import { ExerciseSession } from "@/types";

const STORAGE_KEY = "physionova_real_sessions";

export const sessionService = {
  async recordSession(
    session: Omit<ExerciseSession, "id" | "timestamp">
  ): Promise<ExerciseSession> {
    const saved: ExerciseSession = {
      ...session,
      id: `sess-${Date.now()}`,
      timestamp: new Date().toISOString(),
    };
    if (typeof window !== "undefined") {
      try {
        const existing = sessionService.getLocalSessions();
        const updated = [saved, ...existing].slice(0, 50);
        window.localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
      } catch {
        // Ignore storage quota errors
      }
    }
    return saved;
  },

  getLocalSessions(): ExerciseSession[] {
    if (typeof window === "undefined") return [];
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) return [];
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  },
};
