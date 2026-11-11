"use client";

import React, { useEffect, useState } from "react";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useAccessibilityStore } from "@/store/use-accessibility-store";
import { MOCK_PATIENTS } from "@/data/mock-data";
import {
  Settings,
  Eye,
  Type,
  Volume2,
  Bell,
  User,
  CheckCircle2,
  RotateCcw,
} from "lucide-react";

function Toggle({
  checked,
  onChange,
  label,
}: {
  checked: boolean;
  onChange: (next: boolean) => void;
  label: string;
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      onClick={() => onChange(!checked)}
      className={`relative w-11 h-6 shrink-0 rounded-full transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-slate-900 ${
        checked ? "bg-primary" : "bg-slate-700"
      }`}
    >
      <span
        className={`absolute top-0.5 left-0.5 w-5 h-5 rounded-full bg-white transition-transform ${
          checked ? "translate-x-5" : "translate-x-0"
        }`}
      />
    </button>
  );
}

interface RowProps {
  label: string;
  description: string;
  checked: boolean;
  onChange: (next: boolean) => void;
}

function SettingRow({ label, description, checked, onChange }: RowProps) {
  return (
    <div className="flex items-start justify-between gap-3 py-3 border-b border-border/40 last:border-0 last:pb-0">
      <div className="min-w-0">
        <p className="text-xs font-medium text-slate-200">{label}</p>
        <p className="text-[11px] text-muted-foreground leading-relaxed mt-0.5">{description}</p>
      </div>
      <Toggle label={label} checked={checked} onChange={onChange} />
    </div>
  );
}

export default function PatientSettingsPage() {
  const patient = MOCK_PATIENTS[0];
  const a11y = useAccessibilityStore();
  const [savedToast, setSavedToast] = useState(false);
  const [notifPrefs, setNotifPrefs] = useState({
    sessionReminders: true,
    appointmentAlerts: true,
    therapistMessages: true,
    weeklySummary: false,
  });

  // Reflect persisted accessibility preferences into the document on first mount
  useEffect(() => {
    if (typeof document === "undefined") return;
    document.documentElement.setAttribute("data-contrast", a11y.highContrast ? "high" : "normal");
    document.documentElement.setAttribute("data-font-size", a11y.fontSize);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const notifySaved = () => {
    setSavedToast(true);
    setTimeout(() => setSavedToast(false), 3000);
  };

  return (
    <DashboardLayout>
      {/* Header */}
      <div className="flex items-center gap-3 mb-8">
        <div className="p-2 rounded-lg bg-primary/10 border border-primary/20">
          <Settings className="w-5 h-5 text-primary" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Settings</h1>
          <p className="text-sm text-muted-foreground">
            Profile, accessibility, and notification preferences
          </p>
        </div>
      </div>

      {savedToast && (
        <div className="mb-5 flex items-center gap-2 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-sm">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          Preferences saved.
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* LEFT: Accessibility */}
        <div className="xl:col-span-2 space-y-6">
          {/* Visual accessibility */}
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-slate-200 flex items-center gap-2 mb-1">
              <Eye className="w-4 h-4 text-primary" />
              Visual Accessibility
            </h2>
            <p className="text-[11px] text-muted-foreground mb-3">
              Tune contrast, motion, and text sizing across the entire platform.
            </p>

            <div className="pb-3 mb-1 border-b border-border/40">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <p className="text-xs font-medium text-slate-200">Text Size</p>
                  <p className="text-[11px] text-muted-foreground mt-0.5">
                    Scale interface typography for readability
                  </p>
                </div>
                <div className="w-40">
                  <Select
                    value={a11y.fontSize}
                    onValueChange={(v) =>
                      a11y.setFontSize(v as "normal" | "lg" | "xl")
                    }
                  >
                    <SelectTrigger className="text-xs h-9">
                      <SelectValue placeholder="Normal" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="normal">Normal</SelectItem>
                      <SelectItem value="lg">Large</SelectItem>
                      <SelectItem value="xl">Extra Large</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </div>

            <SettingRow
              label="High Contrast Mode"
              description="Increase color contrast for low-vision readability"
              checked={a11y.highContrast}
              onChange={a11y.toggleHighContrast}
            />
            <SettingRow
              label="Reduced Motion"
              description="Minimize animations and transitions across the interface"
              checked={a11y.reducedMotion}
              onChange={a11y.toggleReducedMotion}
            />
          </div>

          {/* Voice guidance */}
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-slate-200 flex items-center gap-2 mb-1">
              <Volume2 className="w-4 h-4 text-accent" />
              Voice Guidance
            </h2>
            <p className="text-[11px] text-muted-foreground mb-3">
              Spoken cues during AI-guided exercise sessions.
            </p>

            <SettingRow
              label="Voice Guidance"
              description="Read posture corrections and rep counts aloud"
              checked={a11y.voiceGuidance}
              onChange={a11y.toggleVoiceGuidance}
            />

            <div className={`space-y-4 pt-3 ${a11y.voiceGuidance ? "" : "opacity-50 pointer-events-none"}`}>
              <div>
                <label className="text-xs text-muted-foreground flex items-center justify-between mb-1.5">
                  <span>Voice Volume</span>
                  <span className="text-primary font-semibold">{a11y.voiceGuidanceVolume}%</span>
                </label>
                <input
                  type="range"
                  min={0}
                  max={100}
                  value={a11y.voiceGuidanceVolume}
                  onChange={(e) => a11y.setVoiceVolume(Number(e.target.value))}
                  className="w-full h-2 bg-slate-700 rounded-full appearance-none cursor-pointer accent-primary"
                />
              </div>

              <div>
                <label className="text-xs text-muted-foreground flex items-center justify-between mb-1.5">
                  <span>Speech Rate</span>
                  <span className="text-primary font-semibold">{a11y.speechRate.toFixed(1)}×</span>
                </label>
                <input
                  type="range"
                  min={0.5}
                  max={2}
                  step={0.1}
                  value={a11y.speechRate}
                  onChange={(e) => a11y.setSpeechRate(Number(e.target.value))}
                  className="w-full h-2 bg-slate-700 rounded-full appearance-none cursor-pointer accent-primary"
                />
                <div className="flex justify-between text-[10px] text-muted-foreground mt-1">
                  <span>0.5× Slower</span>
                  <span>2× Faster</span>
                </div>
              </div>
            </div>
          </div>

          {/* Session feedback */}
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-slate-200 flex items-center gap-2 mb-1">
              <Type className="w-4 h-4 text-amber-400" />
              Session Feedback
            </h2>
            <p className="text-[11px] text-muted-foreground mb-1">
              How feedback is delivered while you exercise.
            </p>

            <SettingRow
              label="Subtitles / Captions"
              description="Display voice guidance as on-screen text"
              checked={a11y.subtitlesEnabled}
              onChange={a11y.toggleSubtitles}
            />
            <SettingRow
              label="Visual Alerts"
              description="Show color-coded alerts for posture deviations"
              checked={a11y.visualAlerts}
              onChange={a11y.toggleVisualAlerts}
            />
            <SettingRow
              label="Audio-Independent Feedback"
              description="Ensure all cues are understandable without sound"
              checked={a11y.audioIndependentFeedback}
              onChange={a11y.toggleAudioIndependentFeedback}
            />

            <div className="pt-4 flex items-center gap-2">
              <Button variant="outline" size="sm" className="text-xs" onClick={() => { a11y.resetDefaults(); notifySaved(); }}>
                <RotateCcw className="w-3.5 h-3.5 mr-1.5" />
                Reset to Defaults
              </Button>
              <Button size="sm" className="text-xs shadow-md shadow-primary/20" onClick={notifySaved}>
                <CheckCircle2 className="w-3.5 h-3.5 mr-1.5" />
                Save Preferences
              </Button>
            </div>
          </div>
        </div>

        {/* RIGHT: Profile + Notifications */}
        <div className="space-y-6">
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-slate-200 flex items-center gap-2 mb-3">
              <User className="w-4 h-4 text-primary" />
              Profile
            </h2>

            <div className="flex items-center gap-3 pb-3 mb-3 border-b border-border/40">
              <div className="w-11 h-11 rounded-full bg-gradient-to-tr from-primary to-accent flex items-center justify-center text-white font-bold text-sm shrink-0">
                {patient.fullName
                  .split(" ")
                  .map((n) => n[0])
                  .slice(0, 2)
                  .join("")}
              </div>
              <div className="min-w-0">
                <p className="text-sm font-bold text-slate-100 truncate">{patient.fullName}</p>
                <p className="text-[11px] text-muted-foreground truncate">{patient.email}</p>
              </div>
            </div>

            <dl className="space-y-2.5 text-xs">
              <div className="flex justify-between gap-3">
                <dt className="text-muted-foreground shrink-0">Age / Gender</dt>
                <dd className="text-slate-300 text-right">
                  {patient.age} · {patient.gender}
                </dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-muted-foreground shrink-0">Primary Condition</dt>
                <dd className="text-slate-300 text-right">{patient.primaryCondition}</dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-muted-foreground shrink-0">Therapist</dt>
                <dd className="text-slate-300 text-right">{patient.assignedDoctorName}</dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-muted-foreground shrink-0">Treatment Start</dt>
                <dd className="text-slate-300 text-right">{patient.treatmentStartDate}</dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-muted-foreground shrink-0">Emergency Contact</dt>
                <dd className="text-slate-300 text-right leading-relaxed">
                  {patient.emergencyContact}
                </dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-muted-foreground shrink-0">Status</dt>
                <dd>
                  <Badge variant="success" className="text-[10px]">
                    Active Program
                  </Badge>
                </dd>
              </div>
            </dl>
          </div>

          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-slate-200 flex items-center gap-2 mb-1">
              <Bell className="w-4 h-4 text-amber-400" />
              Notifications
            </h2>
            <p className="text-[11px] text-muted-foreground mb-1">
              Choose what reaches your inbox and device.
            </p>

            <SettingRow
              label="Session Reminders"
              description="Nudge me to complete prescribed daily exercises"
              checked={notifPrefs.sessionReminders}
              onChange={(next) => setNotifPrefs((p) => ({ ...p, sessionReminders: next }))}
            />
            <SettingRow
              label="Appointment Alerts"
              description="Reminders before scheduled consultations"
              checked={notifPrefs.appointmentAlerts}
              onChange={(next) => setNotifPrefs((p) => ({ ...p, appointmentAlerts: next }))}
            />
            <SettingRow
              label="Therapist Messages"
              description="Notify me when my therapist reviews a report"
              checked={notifPrefs.therapistMessages}
              onChange={(next) => setNotifPrefs((p) => ({ ...p, therapistMessages: next }))}
            />
            <SettingRow
              label="Weekly Progress Summary"
              description="A recap of accuracy, adherence, and milestones"
              checked={notifPrefs.weeklySummary}
              onChange={(next) => setNotifPrefs((p) => ({ ...p, weeklySummary: next }))}
            />
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
