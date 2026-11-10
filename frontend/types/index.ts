export interface User {
  id: string;
  email: string;
  fullName: string;
  role: "patient" | "therapist" | "admin";
  createdAt: string;
}

export interface ExerciseSession {
  id: string;
  userId: string;
  exerciseType: string;
  repsCompleted: number;
  accuracyScore: number;
  durationSeconds: number;
  timestamp: string;
}

export interface ApiResponse<T> {
  data: T;
  message?: string;
  success: boolean;
}
