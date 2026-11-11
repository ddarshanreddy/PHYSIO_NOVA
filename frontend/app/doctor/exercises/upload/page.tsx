"use client";

import React, { useState, useRef } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Progress } from "@/components/ui/progress";
import { Badge } from "@/components/ui/badge";
import { MOCK_CONDITIONS } from "@/data/mock-data";
import {
  UploadCloud,
  ArrowLeft,
  CheckCircle2,
  Dumbbell,
  FileVideo,
  AlertCircle,
} from "lucide-react";
import Link from "next/link";
import { exerciseService } from "@/services/exercise.service";

const BODY_REGIONS = [
  "Cervical Spine",
  "Lumbar Spine",
  "Knee",
  "Shoulder",
  "Ankle & Foot",
  "Elbow & Forearm",
  "Pelvis & Hip",
];

const uploadSchema = z.object({
  title: z.string().min(3, "Title must be at least 3 characters"),
  conditionId: z.string().min(1, "Please select a condition"),
  bodyRegion: z.string().min(1, "Please select a body region"),
  description: z.string().min(10, "Description must be at least 10 characters"),
  targetMuscles: z.string().min(2, "Enter at least one target muscle"),
  targetReps: z.coerce.number().int().min(1).max(100),
  targetSets: z.coerce.number().int().min(1).max(20),
  durationSeconds: z.coerce.number().int().min(10).max(3600),
  difficulty: z.enum(["Beginner", "Intermediate", "Advanced"]),
  postureGuidelines: z
    .string()
    .min(5, "Enter posture guidelines (one per line)"),
  commonMistakes: z.string().min(5, "Enter common mistakes (one per line)"),
  correctionPrompts: z
    .string()
    .min(5, "Enter correction prompts (one per line)"),
});

const MAX_VIDEO_BYTES = 500 * 1024 * 1024; // 500MB

type UploadFormData = z.infer<typeof uploadSchema>;

export default function UploadExercisePage() {
  const [videoFile, setVideoFile] = useState<File | null>(null);
  const [fileError, setFileError] = useState<string | null>(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isDragOver, setIsDragOver] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<UploadFormData>({
    resolver: zodResolver(uploadSchema),
    defaultValues: {
      targetReps: 10,
      targetSets: 3,
      durationSeconds: 180,
      difficulty: "Beginner",
    },
  });

  const watchedValues = watch();

  const selectedCondition = MOCK_CONDITIONS.find(
    (c) => c.id === watchedValues.conditionId
  );

  const handleFileChange = (file: File | null) => {
    if (!file) return;

    // Client-side validation (server must re-validate independently).
    if (!file.type.startsWith("video/")) {
      setFileError("Only video files are accepted (MP4, MOV or AVI).");
      setVideoFile(null);
      setUploadProgress(0);
      return;
    }
    if (file.size > MAX_VIDEO_BYTES) {
      setFileError(`File is too large (${(file.size / 1024 / 1024).toFixed(0)} MB). Maximum size is 500 MB.`);
      setVideoFile(null);
      setUploadProgress(0);
      return;
    }

    setFileError(null);
    setVideoFile(file);
    // Simulate upload progress
    setUploadProgress(0);
    const interval = setInterval(() => {
      setUploadProgress((prev) => {
        if (prev >= 100) {
          clearInterval(interval);
          return 100;
        }
        return prev + 10;
      });
    }, 200);
  };

  const onSubmit = async (data: UploadFormData) => {
    try {
      await exerciseService.uploadExercise({
        title: data.title,
        conditionId: data.conditionId,
        bodyRegion: data.bodyRegion,
        description: data.description,
        targetMuscles: data.targetMuscles.split(",").map((m) => m.trim()),
        postureGuidelines: data.postureGuidelines
          .split("\n")
          .map((l) => l.trim())
          .filter(Boolean),
        commonMistakes: data.commonMistakes
          .split("\n")
          .map((l) => l.trim())
          .filter(Boolean),
        correctionPrompts: data.correctionPrompts
          .split("\n")
          .map((l) => l.trim())
          .filter(Boolean),
        targetDurationSeconds: data.durationSeconds,
        difficulty: data.difficulty,
        targetReps: data.targetReps,
        targetSets: data.targetSets,
        videoFile: videoFile ?? undefined,
      });
    } catch {
      // simulated – ignore error
    }
    setSubmitted(true);
  };

  if (submitted) {
    return (
      <DashboardLayout>
        <div className="max-w-lg mx-auto mt-20 text-center">
          <div className="w-16 h-16 rounded-full bg-emerald-500/10 border border-emerald-500/30 flex items-center justify-center mx-auto mb-4">
            <CheckCircle2 className="w-8 h-8 text-emerald-400" />
          </div>
          <h2 className="text-xl font-bold text-slate-100 mb-2">
            Exercise Uploaded!
          </h2>
          <p className="text-sm text-muted-foreground mb-6">
            &ldquo;{watchedValues.title}&rdquo; has been added to the exercise
            library and is ready to prescribe.
          </p>
          <div className="flex gap-3 justify-center">
            <Button asChild variant="outline">
              <Link href="/doctor/exercises">View Library</Link>
            </Button>
            <Button onClick={() => setSubmitted(false)}>Upload Another</Button>
          </div>
        </div>
      </DashboardLayout>
    );
  }

  return (
    <DashboardLayout>
      {/* Header */}
      <div className="flex items-center gap-4 mb-8">
        <Button asChild variant="ghost" size="sm">
          <Link href="/doctor/exercises">
            <ArrowLeft className="w-4 h-4 mr-1" />
            Back
          </Link>
        </Button>
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-primary/10 border border-primary/20">
            <Dumbbell className="w-5 h-5 text-primary" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-100">Upload Exercise</h1>
            <p className="text-sm text-muted-foreground">
              Add a new exercise to the physiotherapy library
            </p>
          </div>
        </div>
      </div>

      <form onSubmit={handleSubmit(onSubmit)}>
        <div className="grid grid-cols-1 xl:grid-cols-5 gap-6">
          {/* LEFT: Form Fields */}
          <div className="xl:col-span-3 space-y-5">
            {/* Basic Info */}
            <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5 space-y-4">
              <h2 className="text-sm font-semibold text-slate-200 uppercase tracking-wider">
                Basic Information
              </h2>

              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">
                  Exercise Title *
                </label>
                <Input
                  {...register("title")}
                  placeholder="e.g. Chin Tucks"
                  className="bg-slate-800/60"
                />
                {errors.title && (
                  <p className="text-xs text-red-400 mt-1 flex items-center gap-1">
                    <AlertCircle className="w-3 h-3" />
                    {errors.title.message}
                  </p>
                )}
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-muted-foreground mb-1.5 block">
                    Condition *
                  </label>
                  <Select
                    value={watchedValues.conditionId}
                    onValueChange={(v) => setValue("conditionId", v)}
                  >
                    <SelectTrigger className="bg-slate-800/60">
                      <SelectValue placeholder="Select condition" />
                    </SelectTrigger>
                    <SelectContent>
                      {MOCK_CONDITIONS.map((c) => (
                        <SelectItem key={c.id} value={c.id}>
                          {c.name}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {errors.conditionId && (
                    <p className="text-xs text-red-400 mt-1">
                      {errors.conditionId.message}
                    </p>
                  )}
                </div>

                <div>
                  <label className="text-xs text-muted-foreground mb-1.5 block">
                    Body Region *
                  </label>
                  <Select
                    value={watchedValues.bodyRegion}
                    onValueChange={(v) => setValue("bodyRegion", v)}
                  >
                    <SelectTrigger className="bg-slate-800/60">
                      <SelectValue placeholder="Select region" />
                    </SelectTrigger>
                    <SelectContent>
                      {BODY_REGIONS.map((r) => (
                        <SelectItem key={r} value={r}>
                          {r}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {errors.bodyRegion && (
                    <p className="text-xs text-red-400 mt-1">
                      {errors.bodyRegion.message}
                    </p>
                  )}
                </div>
              </div>

              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">
                  Description *
                </label>
                <Textarea
                  {...register("description")}
                  placeholder="Describe the exercise, its purpose and therapeutic benefits..."
                  rows={3}
                  className="bg-slate-800/60 resize-none"
                />
                {errors.description && (
                  <p className="text-xs text-red-400 mt-1">
                    {errors.description.message}
                  </p>
                )}
              </div>

              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">
                  Target Muscles{" "}
                  <span className="text-muted-foreground/60">
                    (comma-separated)
                  </span>
                </label>
                <Input
                  {...register("targetMuscles")}
                  placeholder="e.g. Quadriceps, VMO, Rectus Femoris"
                  className="bg-slate-800/60"
                />
                {errors.targetMuscles && (
                  <p className="text-xs text-red-400 mt-1">
                    {errors.targetMuscles.message}
                  </p>
                )}
              </div>
            </div>

            {/* Parameters */}
            <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5 space-y-4">
              <h2 className="text-sm font-semibold text-slate-200 uppercase tracking-wider">
                Exercise Parameters
              </h2>

              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <div>
                  <label className="text-xs text-muted-foreground mb-1.5 block">
                    Target Reps
                  </label>
                  <Input
                    {...register("targetReps")}
                    type="number"
                    min={1}
                    className="bg-slate-800/60"
                  />
                </div>
                <div>
                  <label className="text-xs text-muted-foreground mb-1.5 block">
                    Target Sets
                  </label>
                  <Input
                    {...register("targetSets")}
                    type="number"
                    min={1}
                    className="bg-slate-800/60"
                  />
                </div>
                <div>
                  <label className="text-xs text-muted-foreground mb-1.5 block">
                    Duration (sec)
                  </label>
                  <Input
                    {...register("durationSeconds")}
                    type="number"
                    min={10}
                    className="bg-slate-800/60"
                  />
                </div>
                <div>
                  <label className="text-xs text-muted-foreground mb-1.5 block">
                    Difficulty
                  </label>
                  <Select
                    value={watchedValues.difficulty}
                    onValueChange={(v) =>
                      setValue(
                        "difficulty",
                        v as "Beginner" | "Intermediate" | "Advanced"
                      )
                    }
                  >
                    <SelectTrigger className="bg-slate-800/60">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {["Beginner", "Intermediate", "Advanced"].map((d) => (
                        <SelectItem key={d} value={d}>
                          {d}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </div>

            {/* Clinical Notes */}
            <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5 space-y-4">
              <h2 className="text-sm font-semibold text-slate-200 uppercase tracking-wider">
                Clinical Guidance
              </h2>

              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">
                  Posture Guidelines{" "}
                  <span className="text-muted-foreground/60">
                    (one per line)
                  </span>
                </label>
                <Textarea
                  {...register("postureGuidelines")}
                  placeholder={"Keep spine neutral\nRelax shoulders\n..."}
                  rows={3}
                  className="bg-slate-800/60 resize-none font-mono text-xs"
                />
                {errors.postureGuidelines && (
                  <p className="text-xs text-red-400 mt-1">
                    {errors.postureGuidelines.message}
                  </p>
                )}
              </div>

              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">
                  Common Mistakes{" "}
                  <span className="text-muted-foreground/60">
                    (one per line)
                  </span>
                </label>
                <Textarea
                  {...register("commonMistakes")}
                  placeholder={"Arching the lower back\nHolding breath\n..."}
                  rows={3}
                  className="bg-slate-800/60 resize-none font-mono text-xs"
                />
                {errors.commonMistakes && (
                  <p className="text-xs text-red-400 mt-1">
                    {errors.commonMistakes.message}
                  </p>
                )}
              </div>

              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">
                  Correction Prompts{" "}
                  <span className="text-muted-foreground/60">
                    (one per line)
                  </span>
                </label>
                <Textarea
                  {...register("correctionPrompts")}
                  placeholder={
                    "Engage your core before moving\nBreathe out during effort\n..."
                  }
                  rows={3}
                  className="bg-slate-800/60 resize-none font-mono text-xs"
                />
                {errors.correctionPrompts && (
                  <p className="text-xs text-red-400 mt-1">
                    {errors.correctionPrompts.message}
                  </p>
                )}
              </div>
            </div>

            {/* Video Upload */}
            <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5 space-y-4">
              <h2 className="text-sm font-semibold text-slate-200 uppercase tracking-wider">
                Video Demonstration
              </h2>

              <div
                className={`relative border-2 border-dashed rounded-xl p-8 text-center transition-colors cursor-pointer ${
                  isDragOver
                    ? "border-primary/70 bg-primary/5"
                    : "border-border/60 hover:border-border hover:bg-slate-800/30"
                }`}
                onDragOver={(e) => {
                  e.preventDefault();
                  setIsDragOver(true);
                }}
                onDragLeave={() => setIsDragOver(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setIsDragOver(false);
                  const file = e.dataTransfer.files[0];
                  handleFileChange(file ?? null);
                }}
                onClick={() => fileInputRef.current?.click()}
              >
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="video/*"
                  className="sr-only"
                  onChange={(e) =>
                    handleFileChange(e.target.files?.[0] ?? null)
                  }
                />
                {videoFile ? (
                  <div className="flex flex-col items-center gap-2">
                    <FileVideo className="w-10 h-10 text-primary mb-1" />
                    <p className="text-sm font-medium text-slate-200">
                      {videoFile.name}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {(videoFile.size / 1024 / 1024).toFixed(1)} MB
                    </p>
                  </div>
                ) : (
                  <div className="flex flex-col items-center gap-2">
                    <UploadCloud className="w-10 h-10 text-muted-foreground mb-1" />
                    <p className="text-sm font-medium text-slate-300">
                      Drag & drop exercise demonstration video
                    </p>
                    <p className="text-xs text-muted-foreground">
                      MP4, MOV, AVI up to 500MB
                    </p>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      className="mt-2"
                      onClick={(e) => {
                        e.stopPropagation();
                        fileInputRef.current?.click();
                      }}
                    >
                      Browse Files
                    </Button>
                  </div>
                )}
              </div>

              {fileError && (
                <p role="alert" className="text-[11px] text-red-400">
                  {fileError}
                </p>
              )}

              <div className="space-y-1">
                <div className="flex items-center justify-between text-xs text-muted-foreground">
                  <span>Upload progress</span>
                  <span>{videoFile ? uploadProgress : 0}%</span>
                </div>
                <Progress value={videoFile ? uploadProgress : 0} />
              </div>
            </div>

            <Button
              type="submit"
              className="w-full shadow-lg shadow-primary/20"
              disabled={isSubmitting}
            >
              {isSubmitting ? (
                <span className="flex items-center gap-2">
                  <span className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
                  Uploading...
                </span>
              ) : (
                <span className="flex items-center gap-2">
                  <UploadCloud className="w-4 h-4" />
                  Upload Exercise
                </span>
              )}
            </Button>
          </div>

          {/* RIGHT: Preview Card */}
          <div className="xl:col-span-2">
            <div className="sticky top-6">
              <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-3">
                Preview
              </p>
              <div className="rounded-xl border border-primary/20 bg-slate-900/70 p-5 space-y-4">
                <div className="flex items-start justify-between gap-2">
                  <Badge
                    variant={
                      watchedValues.difficulty === "Beginner"
                        ? "success"
                        : watchedValues.difficulty === "Intermediate"
                        ? "warning"
                        : "destructive"
                    }
                    className="text-[10px]"
                  >
                    {watchedValues.difficulty || "Beginner"}
                  </Badge>
                  <span className="text-[10px] text-muted-foreground uppercase tracking-wider font-semibold">
                    {watchedValues.bodyRegion || "Body Region"}
                  </span>
                </div>

                <div>
                  <h3 className="font-semibold text-base text-slate-100">
                    {watchedValues.title || "Exercise Title"}
                  </h3>
                  <p className="text-xs text-primary font-medium mt-0.5">
                    {selectedCondition?.name || "Condition"}
                  </p>
                  <p className="text-xs text-muted-foreground mt-2 line-clamp-3 leading-relaxed">
                    {watchedValues.description || "Exercise description will appear here..."}
                  </p>
                </div>

                <div className="grid grid-cols-3 gap-2 py-3 border-y border-border/50 text-xs">
                  <div>
                    <span className="text-[10px] text-muted-foreground">
                      Target
                    </span>
                    <p className="font-semibold text-slate-200 mt-0.5">
                      {watchedValues.targetReps || 10} ×{" "}
                      {watchedValues.targetSets || 3}
                    </p>
                  </div>
                  <div>
                    <span className="text-[10px] text-muted-foreground">
                      Duration
                    </span>
                    <p className="font-semibold text-slate-200 mt-0.5">
                      ~
                      {Math.round(
                        (watchedValues.durationSeconds || 180) / 60
                      )}{" "}
                      mins
                    </p>
                  </div>
                  <div>
                    <span className="text-[10px] text-muted-foreground">
                      Muscles
                    </span>
                    <p className="font-semibold text-slate-200 mt-0.5 text-[10px] truncate">
                      {watchedValues.targetMuscles?.split(",")[0] || "—"}
                    </p>
                  </div>
                </div>

                {watchedValues.postureGuidelines && (
                  <div>
                    <p className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider mb-2">
                      Posture Guidelines
                    </p>
                    <ul className="space-y-1">
                      {watchedValues.postureGuidelines
                        .split("\n")
                        .slice(0, 3)
                        .map((g, i) => (
                          <li
                            key={i}
                            className="text-[11px] text-slate-300 flex items-start gap-1.5"
                          >
                            <span className="text-primary mt-0.5">•</span>
                            {g}
                          </li>
                        ))}
                    </ul>
                  </div>
                )}

                {videoFile && (
                  <div className="flex items-center gap-2 p-2 rounded-lg bg-primary/5 border border-primary/20">
                    <FileVideo className="w-4 h-4 text-primary shrink-0" />
                    <div className="min-w-0">
                      <p className="text-xs font-medium text-slate-200 truncate">
                        {videoFile.name}
                      </p>
                      <p className="text-[10px] text-muted-foreground">
                        Video attached
                      </p>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      </form>
    </DashboardLayout>
  );
}
