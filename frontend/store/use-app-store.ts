import { create } from "zustand";

interface AppState {
  isCameraActive: boolean;
  setCameraActive: (active: boolean) => void;
  selectedExerciseId: string | null;
  setSelectedExerciseId: (id: string | null) => void;
}

export const useAppStore = create<AppState>((set) => ({
  isCameraActive: false,
  setCameraActive: (active) => set({ isCameraActive: active }),
  selectedExerciseId: null,
  setSelectedExerciseId: (id) => set({ selectedExerciseId: id }),
}));

