import { create } from "zustand";
import { AccessibilitySettings } from "@/types";

interface AccessibilityState extends AccessibilitySettings {
  toggleHighContrast: () => void;
  setFontSize: (size: "normal" | "lg" | "xl") => void;
  toggleReducedMotion: () => void;
  toggleVoiceGuidance: () => void;
  setVoiceVolume: (volume: number) => void;
  setSpeechRate: (rate: number) => void;
  toggleSubtitles: () => void;
  toggleVisualAlerts: () => void;
  toggleAudioIndependentFeedback: () => void;
  resetDefaults: () => void;
}

const DEFAULT_SETTINGS: AccessibilitySettings = {
  highContrast: false,
  fontSize: "normal",
  reducedMotion: false,
  screenReaderOptimized: true,
  voiceGuidance: true,
  voiceGuidanceVolume: 80,
  speechRate: 1.0,
  subtitlesEnabled: true,
  visualAlerts: true,
  audioIndependentFeedback: true,
};

export const useAccessibilityStore = create<AccessibilityState>((set, get) => ({
  ...DEFAULT_SETTINGS,

  toggleHighContrast: () => {
    const next = !get().highContrast;
    set({ highContrast: next });
    if (typeof document !== "undefined") {
      document.documentElement.setAttribute("data-contrast", next ? "high" : "normal");
    }
  },

  setFontSize: (size) => {
    set({ fontSize: size });
    if (typeof document !== "undefined") {
      document.documentElement.setAttribute("data-font-size", size);
    }
  },

  toggleReducedMotion: () => set((state) => ({ reducedMotion: !state.reducedMotion })),
  toggleVoiceGuidance: () => set((state) => ({ voiceGuidance: !state.voiceGuidance })),
  setVoiceVolume: (volume) => set({ voiceGuidanceVolume: volume }),
  setSpeechRate: (rate) => set({ speechRate: rate }),
  toggleSubtitles: () => set((state) => ({ subtitlesEnabled: !state.subtitlesEnabled })),
  toggleVisualAlerts: () => set((state) => ({ visualAlerts: !state.visualAlerts })),
  toggleAudioIndependentFeedback: () => set((state) => ({ audioIndependentFeedback: !state.audioIndependentFeedback })),

  resetDefaults: () => {
    set(DEFAULT_SETTINGS);
    if (typeof document !== "undefined") {
      document.documentElement.setAttribute("data-contrast", "normal");
      document.documentElement.setAttribute("data-font-size", "normal");
    }
  }
}));

