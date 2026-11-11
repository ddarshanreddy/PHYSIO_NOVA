"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { CameraPreview } from "@/components/ai/camera-preview";
import { PostureFeedbackPanel } from "@/components/ai/posture-feedback-panel";
import { RepetitionCounter } from "@/components/ai/repetition-counter";
import { ExerciseTimer } from "@/components/ai/exercise-timer";
import { PrivacyNoticeModal } from "@/components/ai/privacy-notice-modal";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Dialog,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from "@/components/ui/dialog";
import { useRehabStore } from "@/store/use-rehab-store";
import { aiService } from "@/services/ai.service";
import { sessionService } from "@/services/session.service";
import { MOCK_EXERCISES, MOCK_PATIENTS } from "@/data/mock-data";
import { ExerciseSession } from "@/types";
import {
  Cpu,
  Play,
  Pause,
  Square,
  RotateCcw,
  Repeat,
  CheckCircle2,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  Video,
} from "lucide-react";

export default function AiRehabPage() {
  const router = useRouter();
  const patient = MOCK_PATIENTS[0];

  const {
    currentExercise,
    sessionState,
    repsCompleted,
    targetReps,
    accuracyScore,
    postureStabilityScore,
    elapsedSeconds,
    liveFeedback,
    telemetry,
    isCameraActive,
    privacyNoticeAccepted,
    setExercise,
    startSession,
    pauseSession,
    resumeSession,
    endSession,
    resetSession,
    incrementRep,
    tickSecond,
    setCameraActive,
    acceptPrivacyNotice,
  } = useRehabStore();

  const [consentOpen, setConsentOpen] = useState(() => !privacyNoticeAccepted);
  const [engineConnected, setEngineConnected] = useState<boolean | null>(null);
  const [savedSession, setSavedSession] = useState<ExerciseSession | null>(null);
  const [summaryOpen, setSummaryOpen] = useState(false);
  const recordingRef = useRef(false);

  // AI engine reachability check
  useEffect(() => {
    let active = true;
    aiService.checkEngineHealth().then((result) => {
      if (active) setEngineConnected(result.connected);
    });
    return () => {
      active = false;
    };
  }, []);

  // Session clock
  useEffect(() => {
    if (sessionState !== "active") return;
    const timer = setInterval(() => tickSecond(), 1000);
    return () => clearInterval(timer);
  }, [sessionState, tickSecond]);

  // Persist the session once when it completes
  useEffect(() => {
    if (sessionState !== "completed" || recordingRef.current) return;
    recordingRef.current = true;

    const optimalAngles = telemetry.filter((t) => t.isOptimal).length;
    const rangeMin = telemetry.length > 0 ? Math.min(...telemetry.map((t) => t.currentAngle)) : 0;
    const rangeMax = telemetry.length > 0 ? Math.max(...telemetry.map((t) => t.currentAngle)) : 0;

    sessionService
      .recordSession({
        userId: patient.id,
        patientName: patient.fullName,
        exerciseId: currentExercise.id,
        exerciseTitle: currentExercise.title,
        repsCompleted,
        repsTarget: targetReps,
        accuracyScore,
        durationSeconds: elapsedSeconds,
        postureStabilityScore:
          telemetry.length > 0
            ? Math.round((optimalAngles / telemetry.length) * 100)
            : postureStabilityScore,
        rangeOfMotionMin: rangeMin,
        rangeOfMotionMax: rangeMax,
        feedbackEvents: liveFeedback.slice(0, 5),
        status: "completed",
      })
      .then((saved) => {
        setSavedSession(saved);
        setSummaryOpen(true);
      });
  }, [
    sessionState,
    telemetry,
    patient.id,
    patient.fullName,
    currentExercise.id,
    currentExercise.title,
    repsCompleted,
    targetReps,
    accuracyScore,
    elapsedSeconds,
    postureStabilityScore,
    liveFeedback,
  ]);

  const handleConsentAccept = () => {
    acceptPrivacyNotice();
    setConsentOpen(false);
  };

  const handleConsentDecline = () => {
    setConsentOpen(false);
    router.push("/patient/exercises");
  };

  const handleReset = () => {
    recordingRef.current = false;
    setSavedSession(null);
    setSummaryOpen(false);
    resetSession();
  };

  const handleSelectExercise = (exerciseId: string) => {
    const next = MOCK_EXERCISES.find((ex) => ex.id === exerciseId);
    if (!next) return;
    recordingRef.current = false;
    setSavedSession(null);
    setSummaryOpen(false);
    setExercise(next);
  };

  const progressPercent = useMemo(
    () => Math.min(Math.round((repsCompleted / targetReps) * 100), 100),
    [repsCompleted, targetReps]
  );

  const statusBadge =
    sessionState === "active" ? (
      <Badge variant="success" className="text-[10px] flex items-center gap-1">
        <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
        Session Active
      </Badge>
    ) : sessionState === "paused" ? (
      <Badge variant="warning" className="text-[10px]">
        Paused
      </Badge>
    ) : sessionState === "completed" ? (
      <Badge variant="violet" className="text-[10px]">
        Completed
      </Badge>
    ) : (
      <Badge variant="secondary" className="text-[10px]">
        Idle
      </Badge>
    );

  return (
    <DashboardLayout>
      <PrivacyNoticeModal
        open={consentOpen}
        onAccept={handleConsentAccept}
        onDecline={handleConsentDecline}
      />

      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 mb-6 pb-4 border-b border-border/60">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-primary/10 border border-primary/20">
            <Cpu className="w-5 h-5 text-primary" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-bold text-slate-100">AI Rehab Live</h1>
              {statusBadge}
            </div>
            <p className="text-sm text-muted-foreground mt-0.5">
              Real-time biomechanical telemetry powered by on-device pose estimation
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Badge
            variant={engineConnected === null ? "secondary" : engineConnected ? "success" : "warning"}
            className="text-[10px]"
          >
            {engineConnected === null
              ? "Checking AI Engine..."
              : engineConnected
              ? "AI Engine Connected"
              : "AI Engine Offline · Demo Telemetry"}
          </Badge>
          <Badge variant="violet" className="text-[10px] flex items-center gap-1">
            <ShieldCheck className="w-3 h-3" />
            On-Device Processing
          </Badge>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* LEFT: Camera + Controls */}
        <div className="xl:col-span-2 space-y-4">
          {/* Exercise Selector */}
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-4 flex flex-col sm:flex-row sm:items-center gap-3">
            <div className="flex-1 min-w-0">
              <span className="text-[10px] uppercase tracking-wider text-muted-foreground font-semibold">
                Active Exercise
              </span>
              <p className="text-sm font-bold text-white truncate">
                {currentExercise.title} · {currentExercise.conditionName}
              </p>
            </div>

            <div className="w-full sm:w-64">
              <Select
                value={currentExercise.id}
                onValueChange={handleSelectExercise}
                disabled={sessionState === "active"}
              >
                <SelectTrigger className="text-xs h-9">
                  <SelectValue placeholder="Select exercise" />
                </SelectTrigger>
                <SelectContent>
                  {MOCK_EXERCISES.map((ex) => (
                    <SelectItem key={ex.id} value={ex.id}>
                      {ex.title}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          {/* Camera */}
          <CameraPreview
            isStreaming={isCameraActive}
            accuracy={accuracyScore}
            onStreamToggle={setCameraActive}
          />

          {/* Live pills */}
          <div className="flex flex-wrap items-center gap-2">
            <ExerciseTimer elapsedSeconds={elapsedSeconds} />
            <RepetitionCounter completed={repsCompleted} target={targetReps} />
            <span className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-xs">
              <TrendingUp className="w-3.5 h-3.5 text-emerald-400" />
              <span className="text-muted-foreground">Accuracy:</span>
              <span className="font-bold text-emerald-400">{accuracyScore}%</span>
            </span>
          </div>

          {/* Progress */}
          <div>
            <div className="flex items-center justify-between text-[11px] mb-1.5">
              <span className="text-muted-foreground">Repetition Progress</span>
              <span className="text-slate-300 font-semibold">
                {repsCompleted} / {targetReps} ({progressPercent}%)
              </span>
            </div>
            <div className="w-full bg-slate-800 rounded-full h-2.5 overflow-hidden">
              <div
                className="h-2.5 rounded-full bg-gradient-to-r from-primary to-accent transition-all duration-300"
                style={{ width: `${progressPercent}%` }}
              />
            </div>
          </div>

          {/* Controls */}
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-4">
            <div className="flex flex-wrap items-center gap-2">
              {sessionState === "idle" || sessionState === "completed" ? (
                <Button
                  onClick={startSession}
                  size="sm"
                  className="shadow-md shadow-primary/20"
                >
                  <Play className="w-3.5 h-3.5 mr-1.5 fill-current" />
                  {sessionState === "completed" ? "New Session" : "Start Session"}
                </Button>
              ) : sessionState === "active" ? (
                <Button onClick={pauseSession} size="sm" variant="outline">
                  <Pause className="w-3.5 h-3.5 mr-1.5" />
                  Pause
                </Button>
              ) : (
                <Button onClick={resumeSession} size="sm" variant="outline">
                  <Play className="w-3.5 h-3.5 mr-1.5 fill-current" />
                  Resume
                </Button>
              )}

              {(sessionState === "active" || sessionState === "paused") && (
                <>
                  <Button onClick={endSession} size="sm" variant="destructive">
                    <Square className="w-3.5 h-3.5 mr-1.5" />
                    End Session
                  </Button>
                  <Button
                    onClick={incrementRep}
                    size="sm"
                    variant="secondary"
                    disabled={sessionState !== "active"}
                    title="Demo control — increments the repetition counter"
                  >
                    <Repeat className="w-3.5 h-3.5 mr-1.5" />
                    Log Repetition
                  </Button>
                </>
              )}

              <Button onClick={handleReset} size="sm" variant="ghost">
                <RotateCcw className="w-3.5 h-3.5 mr-1.5" />
                Reset
              </Button>

              <span className="text-[10px] text-muted-foreground ml-auto flex items-center gap-1.5">
                <Video className="w-3 h-3" />
                {isCameraActive ? "Camera streaming locally" : "Camera off"}
              </span>
            </div>

            <p className="text-[10px] text-muted-foreground mt-3 leading-relaxed">
              Repetition counting runs on simulated pose telemetry while the AI inference worker is
              offline — enable the camera to preview the skeletal landmark overlay.
            </p>
          </div>
        </div>

        {/* RIGHT: Feedback Panel */}
        <div className="space-y-4">
          <PostureFeedbackPanel
            accuracy={accuracyScore}
            stability={postureStabilityScore}
            messages={liveFeedback}
            telemetry={telemetry}
          />

          <div className="rounded-xl border border-border/80 bg-slate-900/70 p-5 space-y-3">
            <h3 className="text-xs font-semibold text-slate-200 uppercase tracking-wider flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-primary" />
              Session Prescription
            </h3>

            <dl className="space-y-2 text-xs">
              <div className="flex justify-between">
                <dt className="text-muted-foreground">Reps Target</dt>
                <dd className="text-slate-200 font-semibold">
                  {currentExercise.targetReps} reps × {currentExercise.targetSets} sets
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted-foreground">Difficulty</dt>
                <dd className="text-slate-200 font-semibold">{currentExercise.difficulty}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted-foreground">Body Region</dt>
                <dd className="text-slate-200 font-semibold">{currentExercise.bodyRegion}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted-foreground">Therapist</dt>
                <dd className="text-slate-200 font-semibold text-right truncate max-w-[60%]">
                  {currentExercise.assignedDoctorName ?? "Standard protocol"}
                </dd>
              </div>
            </dl>

            <Button asChild variant="outline" size="sm" className="w-full text-xs">
              <Link href={`/patient/exercises/${currentExercise.id}`}>
                Review Exercise Technique Guide
              </Link>
            </Button>
          </div>
        </div>
      </div>

      {/* Session Summary Dialog */}
      <Dialog open={summaryOpen} onOpenChange={(open) => !open && setSummaryOpen(false)}>
        <DialogHeader>
          <div className="flex items-center gap-2 text-emerald-400 mb-1">
            <CheckCircle2 className="w-5 h-5" />
            <DialogTitle>Session Completed</DialogTitle>
          </div>
          <DialogDescription>
            Your telemetry has been recorded and queued for therapist review.
          </DialogDescription>
        </DialogHeader>

        <div className="grid grid-cols-2 gap-3 text-xs">
          <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
            <span className="text-muted-foreground">Repetitions</span>
            <p className="text-lg font-bold text-white mt-0.5">
              {savedSession?.repsCompleted ?? repsCompleted}
              <span className="text-xs text-muted-foreground font-medium">
                /{savedSession?.repsTarget ?? targetReps}
              </span>
            </p>
          </div>
          <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
            <span className="text-muted-foreground">Duration</span>
            <p className="text-lg font-bold text-white mt-0.5">
              {Math.floor((savedSession?.durationSeconds ?? elapsedSeconds) / 60)}m{" "}
              {(savedSession?.durationSeconds ?? elapsedSeconds) % 60}s
            </p>
          </div>
          <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
            <span className="text-muted-foreground">Posture Accuracy</span>
            <p className="text-lg font-bold text-emerald-400 mt-0.5">
              {savedSession?.accuracyScore ?? accuracyScore}%
            </p>
          </div>
          <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
            <span className="text-muted-foreground">Session ID</span>
            <p className="text-xs font-mono text-primary mt-1.5">
              {savedSession?.id ?? "pending"}
            </p>
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" size="sm" onClick={() => setSummaryOpen(false)}>
            Stay Here
          </Button>
          <Button
            size="sm"
            className="shadow-md shadow-primary/20"
            onClick={() => {
              setSummaryOpen(false);
              router.push("/patient/progress");
            }}
          >
            <TrendingUp className="w-3.5 h-3.5 mr-1.5" />
            View Progress
          </Button>
        </DialogFooter>
      </Dialog>
    </DashboardLayout>
  );
}
