import { Exercise, PhysiotherapyCondition } from "@/types";
import { MOCK_EXERCISES, MOCK_CONDITIONS } from "@/data/mock-data";

export interface ExerciseUploadPayload {
  title: string;
  conditionId: string;
  bodyRegion: string;
  description: string;
  targetMuscles: string[];
  targetReps: number;
  targetSets: number;
  targetDurationSeconds: number;
  difficulty: "Beginner" | "Intermediate" | "Advanced";
  postureGuidelines: string[];
  commonMistakes: string[];
  correctionPrompts: string[];
  videoFile?: File;
}

export const exerciseService = {
  async getConditions(): Promise<PhysiotherapyCondition[]> {
    return MOCK_CONDITIONS;
  },

  async getConditionById(id: string): Promise<PhysiotherapyCondition | null> {
    return MOCK_CONDITIONS.find((c) => c.id === id) || null;
  },

  async getExercises(bodyRegion = "", difficulty = ""): Promise<Exercise[]> {
    return MOCK_EXERCISES.filter((ex) => {
      const matchRegion = !bodyRegion || ex.bodyRegion.toLowerCase().includes(bodyRegion.toLowerCase());
      const matchDiff = !difficulty || ex.difficulty.toLowerCase() === difficulty.toLowerCase();
      return matchRegion && matchDiff;
    });
  },

  async getExerciseById(id: string): Promise<Exercise | null> {
    return MOCK_EXERCISES.find((ex) => ex.id === id) || null;
  },

  async uploadExercise(payload: ExerciseUploadPayload): Promise<{ exercise: Exercise; message: string }> {
    const condition = MOCK_CONDITIONS.find((c) => c.id === payload.conditionId);
    const newExercise: Exercise = {
      id: `ex-${Date.now()}`,
      title: payload.title,
      conditionId: payload.conditionId,
      conditionName: condition ? condition.name : "General Rehabilitation",
      bodyRegion: payload.bodyRegion,
      description: payload.description,
      targetMuscles: payload.targetMuscles,
      targetReps: payload.targetReps,
      targetSets: payload.targetSets,
      targetDurationSeconds: payload.targetDurationSeconds,
      difficulty: payload.difficulty,
      postureGuidelines: payload.postureGuidelines,
      commonMistakes: payload.commonMistakes,
      correctionPrompts: payload.correctionPrompts,
      assignedDoctorName: "Dr. Sarah Jenkins, PT, DPT"
    };

    return {
      exercise: newExercise,
      message: "Exercise and posture guidelines successfully registered"
    };
  }
};

