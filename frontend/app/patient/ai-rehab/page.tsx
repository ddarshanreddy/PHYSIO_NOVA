"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { CameraPreview } from "@/components/ai/camera-preview";
import { PostureFeedbackPanel } from "@/components/ai/posture-feedback-panel";
import { RepetitionCounter } from "@/components/ai/repetition-counter";
import { ExerciseTimer } from "@/components/ai/exercise-timer";
import { PrivacyNoticeModal } from "@/components/ai/privacy-notice-modal";
import { DeveloperDebugPanel } from "@/components/ai/developer-debug-panel";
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
import { AIModelInfo, ExerciseSession } from "@/types";
import {
  Activity,
  AlertTriangle,
  Brain,
  Bug,
  CheckCircle2,
  Cpu,
  Pause,
  Play,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  Square,
  TrendingUp,
  Video,
  XCircle,
} from "lucide-react";

export default function AiRehabPage() {
  const router = useRouter();
  const patient = MOCK_PATIENTS[0];

  const {
    currentExercise,
    aiSessionId,
    sessionState,
    repsCompleted,
    incorrectReps,
    totalReps,
    targetReps,
    accuracyScore,
    postureStabilityScore,
    postureStatus,
    movementPhase,
    landmarks,
    deviations,
    correctionMessage,
    pklPredictedExercise,
    pklConfidence,
    lastLatencyMs,
    debugInfo,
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
    tickSecond,
    setCameraActive,
    acceptPrivacyNotice,
    applyAnalysisResult,
  } = useRehabStore();

  const [consentOpen, setConsentOpen] = useState(() => !privacyNoticeAccepted);
  const [engineConnected, setEngineConnected] = useState<boolean | null>(null);
  const [modelInfo, setModelInfo] = useState<AIModelInfo | null>(null);
  const [showModelInfo, setShowModelInfo] = useState(false);
  const [showDebugPanel, setShowDebugPanel] = useState(false);
  const [frameError, setFrameError] = useState<string | null>(null);
  const [savedSession, setSavedSession] = useState<ExerciseSession | null>(null);
  const [summaryOpen, setSummaryOpen] = useState(false);
  const recordingRef = useRef(false);

  // AI engine + PHYSIONOVA_Model.pkl reachability check
  useEffect(() => {
    let active = true;
    aiService.checkEngineHealth().then((result) => {
      if (!active) return;
      setEngineConnected(result.connected);
      if (result.connected) {
        aiService.getModelInfo().then((info) => {
          if (active && info) setModelInfo(info);
        });
      }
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

    const optimalAngles = telemetry.filter((t) => t.isOptimal === true).length;
    const rangeMin =
      telemetry.length > 0 ? Math.min(...telemetry.map((t) => t.currentAngle)) : 0;
    const rangeMax =
      telemetry.length > 0 ? Math.max(...telemetry.map((t) => t.currentAngle)) : 0;

    sessionService
      .recordSession({
        userId: patient.id,
        patientName: patient.fullName,
        exerciseId: currentExercise.id,
        exerciseTitle: currentExercise.title,
        repsCompleted,
        incorrectRepsCompleted: incorrectReps,
        totalRepsAttempted: totalReps,
        repsTarget: targetReps,
        accuracyScore,
        durationSeconds: elapsedSeconds,
        postureStabilityScore:
          telemetry.length > 0
            ? Math.round((optimalAngles / telemetry.length) * 100)
            : postureStabilityScore,
        rangeOfMotionMin: Math.round(rangeMin),
        rangeOfMotionMax: Math.round(rangeMax),
        feedbackEvents: [
          ...deviations.map((d) => d.message),
          ...liveFeedback,
        ].slice(0, 6),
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
    incorrectReps,
    totalReps,
    targetReps,
    accuracyScore,
    elapsedSeconds,
    postureStabilityScore,
    deviations,
    liveFeedback,
  ]);

  const handleFrameCapture = useCallback(
    async (dataUrl: string) => {
      try {
        const result = await aiService.analyzeFrame({
          exerciseId: currentExercise.id,
          sessionId: sessionState === "active" ? aiSessionId : undefined,
          videoFrameDataUrl: dataUrl,
          timestamp: Date.now(),
        });
        setFrameError(null);
        setEngineConnected(true);
        applyAnalysisResult(result);
      } catch (err: unknown) {
        const msg = err instanceof Error ? err.message : "AI engine unreachable";
        setFrameError(msg);
        setEngineConnected(false);
      }
    },
    [aiSessionId, applyAnalysisResult, currentExercise.id, sessionState]
  );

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
              Real-time MediaPipe pose detection, green/red posture feedback &amp; ML exercise recognition
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Badge
            variant={engineConnected === null ? "secondary" : engineConnected ? "success" : "destructive"}
            className="text-[10px]"
          >
            {engineConnected === null
              ? "Checking AI Engine..."
              : engineConnected
                ? `AI Engine Connected${lastLatencyMs ? ` · ${Math.round(lastLatencyMs)}ms` : ""}`
                : "AI Engine Offline (Port 8010)"}
          </Badge>
          {modelInfo?.loaded && (
            <Button
              variant="outline"
              size="sm"
              className="h-6 text-[10px] px-2.5"
              onClick={() => setShowModelInfo((v) => !v)}
            >
              <Brain className="w-3 h-3 mr-1 text-violet-400" />
              PKL Model: {modelInfo.classCount} Classes
            </Button>
          )}
          <Button
            variant={showDebugPanel ? "default" : "outline"}
            size="sm"
            className="h-6 text-[10px] px-2.5"
            onClick={() => setShowDebugPanel((v) => !v)}
          >
            <Bug className="w-3 h-3 mr-1" />
            Debug Panel
          </Button>
          <Badge variant="violet" className="text-[10px] flex items-center gap-1">
            <ShieldCheck className="w-3 h-3" />
            Live Webcam
          </Badge>
        </div>
      </div>

      {/* Developer Calibration & FSM Debug Panel */}
      {showDebugPanel && (
        <DeveloperDebugPanel
          isCameraActive={isCameraActive}
          landmarks={landmarks}
          selectedExercise={currentExercise.title}
          predictedExercise={pklPredictedExercise}
          predictionConfidence={pklConfidence}
          postureStatus={postureStatus}
          movementPhase={movementPhase}
          validReps={repsCompleted}
          incorrectReps={incorrectReps}
          totalReps={totalReps}
          debugInfo={debugInfo}
        />
      )}

      {/* Collapsible PKL Model Info Card */}
      {showModelInfo && modelInfo && (
        <div className="mb-6 rounded-xl border border-violet-500/30 bg-slate-900/80 p-4 text-xs space-y-2">
          <div className="flex items-center justify-between">
            <span className="font-bold text-slate-100 flex items-center gap-1.5">
              <Brain className="w-4 h-4 text-violet-400" />
              Loaded Artifact: PHYSIONOVA_Model.pkl ({modelInfo.estimatorType})
            </span>
            <Badge variant="success" className="text-[10px]">
              Loaded · {modelInfo.featureCount} Features
            </Badge>
          </div>
          <p className="text-muted-foreground">{modelInfo.note}</p>
          <div className="flex flex-wrap gap-1.5 pt-1">
            {modelInfo.classes.map((cls) => (
              <span
                key={cls}
                className="px-2 py-0.5 rounded bg-slate-800 border border-slate-700 text-[10px] text-slate-200"
              >
                {cls}
              </span>
            ))}
          </div>
        </div>
      )}

      {engineConnected === false && (
        <div className="mb-4 p-3 rounded-xl bg-amber-950/40 border border-amber-500/40 text-amber-200 text-xs flex items-center gap-2">
          <AlertTriangle className="w-4 h-4 text-amber-400 shrink-0" />
          <span>
            AI Engine on port 8010 is unreachable ({frameError ?? "offline"}). Start{" "}
            <code className="px-1 py-0.5 rounded bg-slate-900">uvicorn api.app:app --port 8010</code>{" "}
            inside <code className="px-1 py-0.5 rounded bg-slate-900">ai-engine/</code> for live
            MediaPipe &amp; PKL inference.
          </span>
        </div>
      )}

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

          {/* Camera with Live GREEN/RED Skeleton Overlay */}
          <CameraPreview
            isStreaming={isCameraActive}
            onStreamToggle={setCameraActive}
            captureActive={
              isCameraActive && (sessionState === "active" || sessionState === "idle")
            }
            onFrameCapture={handleFrameCapture}
            landmarks={landmarks}
            postureStatus={postureStatus}
            deviations={deviations}
            jointAngles={telemetry}
            correctionMessage={correctionMessage}
            fps={5}
          />

          {/* Live Telemetry Pills */}
          <div className="flex flex-wrap items-center gap-2">
            <ExerciseTimer elapsedSeconds={elapsedSeconds} />
            <RepetitionCounter completed={repsCompleted} target={targetReps} />
            <span className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-xs">
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
              <span className="text-muted-foreground">Valid:</span>
              <span className="font-bold text-emerald-400">{repsCompleted}</span>
            </span>
            <span className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-xs">
              <XCircle className="w-3.5 h-3.5 text-red-400" />
              <span className="text-muted-foreground">Invalid:</span>
              <span className="font-bold text-red-400">{incorrectReps}</span>
            </span>
            <span className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-xs">
              <Activity className="w-3.5 h-3.5 text-primary" />
              <span className="text-muted-foreground">Phase:</span>
              <span className="font-bold text-slate-100 capitalize">{movementPhase}</span>
            </span>
          </div>

          {/* Progress */}
          <div>
            <div className="flex items-center justify-between text-[11px] mb-1.5">
              <span className="text-muted-foreground">Valid Repetition Progress</span>
              <span className="text-slate-300 font-semibold">
                {repsCompleted} / {targetReps} ({progressPercent}%)
              </span>
            </div>
            <div className="w-full bg-slate-800 rounded-full h-2.5 overflow-hidden">
              <div
                className="h-2.5 rounded-full bg-gradient-to-r from-emerald-500 to-primary transition-all duration-300"
                style={{ width: `${progressPercent}%` }}
              />
            </div>
          </div>

          {/* Controls */}
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-4">
            <div className="flex flex-wrap items-center gap-2">
              {sessionState === "idle" || sessionState === "completed" ? (
                <Button
                  onClick={() => {
                    recordingRef.current = false;
                    startSession();
                  }}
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
                <Button
                  onClick={() => {
                    endSession();
                    setCameraActive(false);
                  }}
                  size="sm"
                  variant="destructive"
                >
                  <Square className="w-3.5 h-3.5 mr-1.5" />
                  End Session
                </Button>
              )}

              <Button onClick={handleReset} size="sm" variant="ghost">
                <RotateCcw className="w-3.5 h-3.5 mr-1.5" />
                Reset
              </Button>

              <span className="text-[10px] text-muted-foreground ml-auto flex items-center gap-1.5">
                <Video className="w-3 h-3" />
                {isCameraActive ? "Webcam active" : "Camera off"}
              </span>
            </div>

            <p className="text-[10px] text-muted-foreground mt-3 leading-relaxed">
              Repetitions are counted automatically only when full movement range is completed with
              valid posture (GREEN skeleton). Deviations highlight in RED and are excluded from valid reps.
            </p>
          </div>
        </div>

        {/* RIGHT: Feedback Panel */}
        <div className="space-y-4">
          <PostureFeedbackPanel
            accuracy={accuracyScore}
            stability={postureStabilityScore}
            postureStatus={postureStatus}
            messages={liveFeedback}
            telemetry={telemetry}
            deviations={deviations}
            pklPredictedExercise={pklPredictedExercise}
            pklConfidence={pklConfidence}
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
            Your real-time session performance report has been saved.
          </DialogDescription>
        </DialogHeader>

        <div className="grid grid-cols-2 gap-3 text-xs">
          <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
            <span className="text-muted-foreground">Valid Repetitions</span>
            <p className="text-lg font-bold text-emerald-400 mt-0.5">
              {savedSession?.repsCompleted ?? repsCompleted}
              <span className="text-xs text-muted-foreground font-medium">
                /{savedSession?.repsTarget ?? targetReps}
              </span>
            </p>
          </div>
          <div className="p-3 rounded-lg bg-slate-950/50 border border-slate-800">
            <span className="text-muted-foreground">Incorrect Repetitions</span>
            <p className="text-lg font-bold text-red-400 mt-0.5">
              {savedSession?.incorrectRepsCompleted ?? incorrectReps}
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
            <span className="text-muted-foreground">Correct Rep %</span>
            <p className="text-lg font-bold text-primary mt-0.5">
              {(savedSession?.totalRepsAttempted ?? totalReps) > 0
                ? `${Math.round(
                    ((savedSession?.repsCompleted ?? repsCompleted) /
                      (savedSession?.totalRepsAttempted ?? totalReps)) *
                      100
                  )}%`
                : "N/A"}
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
