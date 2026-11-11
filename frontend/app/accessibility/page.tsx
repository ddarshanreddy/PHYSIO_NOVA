"use client";

import React from "react";
import { PublicNavbar } from "@/components/shared/public-navbar";
import { PublicFooter } from "@/components/shared/public-footer";
import { DemoBanner } from "@/components/shared/demo-banner";
import { useAccessibilityStore } from "@/store/use-accessibility-store";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Eye,
  Volume2,
  Subtitles,
  Activity,
  Sliders,
  RotateCcw,
  CheckCircle2,
  Bell,
  Sparkles,
} from "lucide-react";

export default function AccessibilityCenterPage() {
  const {
    highContrast,
    toggleHighContrast,
    fontSize,
    setFontSize,
    reducedMotion,
    toggleReducedMotion,
    voiceGuidance,
    toggleVoiceGuidance,
    voiceGuidanceVolume,
    setVoiceVolume,
    speechRate,
    setSpeechRate,
    subtitlesEnabled,
    toggleSubtitles,
    visualAlerts,
    toggleVisualAlerts,
    audioIndependentFeedback,
    toggleAudioIndependentFeedback,
    resetDefaults,
  } = useAccessibilityStore();

  return (
    <div className="min-h-screen bg-[#0b0f19] text-slate-100 flex flex-col">
      <DemoBanner />
      <PublicNavbar />

      <main className="flex-1 max-w-5xl mx-auto w-full px-4 sm:px-6 lg:px-8 py-12 space-y-10">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-6 border-b border-border">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <Eye className="w-5 h-5 text-primary" />
              <h1 className="text-2xl sm:text-3xl font-extrabold text-white">
                Universal Accessibility Center
              </h1>
            </div>
            <p className="text-xs text-muted-foreground">
              Configure adaptive sensory preferences for posture guidance and interface interaction.
            </p>
          </div>

          <Button
            onClick={resetDefaults}
            variant="outline"
            size="sm"
            className="text-xs border-slate-700 hover:bg-slate-900"
          >
            <RotateCcw className="w-3.5 h-3.5 mr-1.5" />
            Reset All Defaults
          </Button>
        </div>

        {/* Live Preview Box */}
        <div className="p-5 rounded-2xl border border-primary/30 bg-primary/5 space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-primary flex items-center gap-1.5">
              <Sparkles className="w-4 h-4" /> Live Adaptive Setting Preview
            </span>
            <Badge variant="default" className="text-[10px]">
              Active Simulation
            </Badge>
          </div>
          <p className="text-sm text-slate-200 leading-relaxed font-medium">
            &ldquo;Chin Tucks: Gently glide chin backward. Hold steady for 5 seconds. Current neck
            glide angle is 18 degrees.&rdquo;
          </p>
          {subtitlesEnabled && (
            <div className="p-2.5 rounded-lg bg-black/80 border border-slate-700 text-xs text-emerald-300 font-mono">
              [Visual Subtitle]: Target reached. Hold 5s. (Knee aligned).
            </div>
          )}
        </div>

        {/* Setting Groups */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* 1. Blind & Low-Vision Section */}
          <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-5">
            <div className="flex items-center gap-2.5 pb-3 border-b border-border/50">
              <Eye className="w-5 h-5 text-primary" />
              <div>
                <h3 className="font-bold text-sm text-white">Vision & Contrast Support</h3>
                <p className="text-[11px] text-muted-foreground">
                  Support for low-vision and screen reader navigation
                </p>
              </div>
            </div>

            <div className="space-y-4 text-xs">
              {/* High Contrast Mode */}
              <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950/50 border border-slate-800">
                <div>
                  <p className="font-semibold text-slate-200">High Contrast Mode</p>
                  <p className="text-[11px] text-muted-foreground">
                    Enforces stark monochrome contrast and sharp borders
                  </p>
                </div>
                <Button
                  onClick={toggleHighContrast}
                  variant={highContrast ? "default" : "outline"}
                  size="sm"
                  className="text-xs h-8"
                >
                  {highContrast ? "Enabled" : "Disabled"}
                </Button>
              </div>

              {/* Adjustable Font Size */}
              <div className="p-3 rounded-xl bg-slate-950/50 border border-slate-800 space-y-2">
                <div className="flex justify-between items-center">
                  <p className="font-semibold text-slate-200">Interface Typography Scaling</p>
                  <span className="text-[10px] text-primary font-bold uppercase">{fontSize}</span>
                </div>
                <div className="grid grid-cols-3 gap-2 pt-1">
                  <button
                    onClick={() => setFontSize("normal")}
                    className={`py-1.5 rounded-md text-xs font-semibold border transition-all ${
                      fontSize === "normal"
                        ? "bg-primary text-white border-primary"
                        : "bg-slate-900 text-slate-400 border-slate-800 hover:text-white"
                    }`}
                  >
                    Standard
                  </button>
                  <button
                    onClick={() => setFontSize("lg")}
                    className={`py-1.5 rounded-md text-xs font-semibold border transition-all ${
                      fontSize === "lg"
                        ? "bg-primary text-white border-primary"
                        : "bg-slate-900 text-slate-400 border-slate-800 hover:text-white"
                    }`}
                  >
                    Large (110%)
                  </button>
                  <button
                    onClick={() => setFontSize("xl")}
                    className={`py-1.5 rounded-md text-xs font-semibold border transition-all ${
                      fontSize === "xl"
                        ? "bg-primary text-white border-primary"
                        : "bg-slate-900 text-slate-400 border-slate-800 hover:text-white"
                    }`}
                  >
                    Extra Large (125%)
                  </button>
                </div>
              </div>

              {/* Reduced Motion */}
              <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950/50 border border-slate-800">
                <div>
                  <p className="font-semibold text-slate-200">Reduced Motion & Transitions</p>
                  <p className="text-[11px] text-muted-foreground">
                    Minimizes kinetic screen animations for vestibular sensitivity
                  </p>
                </div>
                <Button
                  onClick={toggleReducedMotion}
                  variant={reducedMotion ? "default" : "outline"}
                  size="sm"
                  className="text-xs h-8"
                >
                  {reducedMotion ? "Active" : "Standard"}
                </Button>
              </div>
            </div>
          </div>

          {/* 2. Hearing & Auditory Section */}
          <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-5">
            <div className="flex items-center gap-2.5 pb-3 border-b border-border/50">
              <Subtitles className="w-5 h-5 text-accent" />
              <div>
                <h3 className="font-bold text-sm text-white">Deaf & Hard-of-Hearing Support</h3>
                <p className="text-[11px] text-muted-foreground">
                  Text-based instructions and visual alerting
                </p>
              </div>
            </div>

            <div className="space-y-4 text-xs">
              {/* Subtitles */}
              <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950/50 border border-slate-800">
                <div>
                  <p className="font-semibold text-slate-200">Closed Subtitles for AI Rehab</p>
                  <p className="text-[11px] text-muted-foreground">
                    Transcribes posture corrections and countdowns into high-visibility text
                  </p>
                </div>
                <Button
                  onClick={toggleSubtitles}
                  variant={subtitlesEnabled ? "default" : "outline"}
                  size="sm"
                  className="text-xs h-8"
                >
                  {subtitlesEnabled ? "Enabled" : "Disabled"}
                </Button>
              </div>

              {/* Visual Flash Alerts */}
              <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950/50 border border-slate-800">
                <div>
                  <p className="font-semibold text-slate-200">Visual Screen Flash Alerts</p>
                  <p className="text-[11px] text-muted-foreground">
                    Subtle green/amber border pulse upon repetition completion
                  </p>
                </div>
                <Button
                  onClick={toggleVisualAlerts}
                  variant={visualAlerts ? "default" : "outline"}
                  size="sm"
                  className="text-xs h-8"
                >
                  {visualAlerts ? "Enabled" : "Disabled"}
                </Button>
              </div>

              {/* Audio-Independent Feedback */}
              <div className="flex items-center justify-between p-3 rounded-xl bg-slate-950/50 border border-slate-800">
                <div>
                  <p className="font-semibold text-slate-200">Audio-Independent Feedback</p>
                  <p className="text-[11px] text-muted-foreground">
                    Ensure 100% of rehabilitation cues function without requiring speaker sound
                  </p>
                </div>
                <Button
                  onClick={toggleAudioIndependentFeedback}
                  variant={audioIndependentFeedback ? "default" : "outline"}
                  size="sm"
                  className="text-xs h-8"
                >
                  {audioIndependentFeedback ? "Enabled" : "Disabled"}
                </Button>
              </div>
            </div>
          </div>

          {/* 3. Text-to-Speech & Voice Guidance Section */}
          <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 space-y-5 md:col-span-2">
            <div className="flex items-center gap-2.5 pb-3 border-b border-border/50">
              <Volume2 className="w-5 h-5 text-emerald-400" />
              <div>
                <h3 className="font-bold text-sm text-white">Voice Guidance & Pacing Synthesizer</h3>
                <p className="text-[11px] text-muted-foreground">
                  Auditory coaching for exercise tempo, repetitions, and angle holds
                </p>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
              <div className="p-3 rounded-xl bg-slate-950/50 border border-slate-800 flex items-center justify-between">
                <div>
                  <p className="font-semibold text-slate-200">Spoken Cue Prompts</p>
                  <p className="text-[11px] text-muted-foreground">Verbal coach prompts</p>
                </div>
                <Button
                  onClick={toggleVoiceGuidance}
                  variant={voiceGuidance ? "default" : "outline"}
                  size="sm"
                  className="text-xs h-8"
                >
                  {voiceGuidance ? "Active" : "Muted"}
                </Button>
              </div>

              <div className="p-3 rounded-xl bg-slate-950/50 border border-slate-800 space-y-1.5">
                <div className="flex justify-between">
                  <span className="font-semibold text-slate-200">Voice Volume</span>
                  <span className="font-mono text-primary">{voiceGuidanceVolume}%</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="100"
                  value={voiceGuidanceVolume}
                  onChange={(e) => setVoiceVolume(Number(e.target.value))}
                  className="w-full accent-primary h-1.5 bg-slate-800 rounded-lg cursor-pointer"
                />
              </div>

              <div className="p-3 rounded-xl bg-slate-950/50 border border-slate-800 space-y-1.5">
                <div className="flex justify-between">
                  <span className="font-semibold text-slate-200">Speech Cadence Rate</span>
                  <span className="font-mono text-accent">{speechRate.toFixed(1)}x</span>
                </div>
                <input
                  type="range"
                  min="0.8"
                  max="1.4"
                  step="0.1"
                  value={speechRate}
                  onChange={(e) => setSpeechRate(Number(e.target.value))}
                  className="w-full accent-accent h-1.5 bg-slate-800 rounded-lg cursor-pointer"
                />
              </div>
            </div>
          </div>
        </div>
      </main>

      <PublicFooter />
    </div>
  );
}

