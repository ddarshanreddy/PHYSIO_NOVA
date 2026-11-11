"use client";

import React, { useMemo, useState } from "react";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/shared/empty-state";
import { ConfirmDialog } from "@/components/shared/confirm-dialog";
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
  DialogClose,
} from "@/components/ui/dialog";
import { MOCK_CONDITIONS, MOCK_EXERCISES } from "@/data/mock-data";
import { Exercise, PhysiotherapyCondition } from "@/types";
import {
  BookOpen,
  Plus,
  Search,
  Pencil,
  Trash2,
  CheckCircle2,
  HeartPulse,
  Dumbbell,
} from "lucide-react";

const BODY_REGIONS = [
  "Cervical Spine",
  "Lumbar Spine",
  "Knee",
  "Shoulder",
  "Ankle & Foot",
  "Elbow & Forearm",
  "Pelvis & Hip",
];

type Tab = "conditions" | "exercises";

interface ConditionDraft {
  id: string;
  name: string;
  subCategory: string;
  bodyRegion: string;
  description: string;
}

interface ExerciseDraft {
  id: string;
  title: string;
  conditionId: string;
  bodyRegion: string;
  difficulty: Exercise["difficulty"];
  description: string;
  targetReps: number;
  targetSets: number;
}

export default function AdminContentPage() {
  const [tab, setTab] = useState<Tab>("conditions");
  const [search, setSearch] = useState("");
  const [conditions, setConditions] = useState<PhysiotherapyCondition[]>(MOCK_CONDITIONS);
  const [exercises, setExercises] = useState<Exercise[]>(MOCK_EXERCISES);

  const [conditionDraft, setConditionDraft] = useState<ConditionDraft | null>(null);
  const [exerciseDraft, setExerciseDraft] = useState<ExerciseDraft | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<
    { kind: Tab; id: string; label: string } | null
  >(null);
  const [toast, setToast] = useState<string | null>(null);

  const notify = (message: string) => {
    setToast(message);
    setTimeout(() => setToast(null), 3500);
  };

  const filteredConditions = useMemo(() => {
    const q = search.trim().toLowerCase();
    return conditions.filter(
      (c) =>
        !q ||
        c.name.toLowerCase().includes(q) ||
        c.subCategory.toLowerCase().includes(q) ||
        c.bodyRegion.toLowerCase().includes(q)
    );
  }, [conditions, search]);

  const filteredExercises = useMemo(() => {
    const q = search.trim().toLowerCase();
    return exercises.filter(
      (e) =>
        !q ||
        e.title.toLowerCase().includes(q) ||
        e.conditionName.toLowerCase().includes(q) ||
        e.bodyRegion.toLowerCase().includes(q)
    );
  }, [exercises, search]);

  const newCondition = () =>
    setConditionDraft({
      id: `cond-${Date.now()}`,
      name: "",
      subCategory: "",
      bodyRegion: BODY_REGIONS[0],
      description: "",
    });

  const newExercise = () =>
    setExerciseDraft({
      id: `ex-${Date.now()}`,
      title: "",
      conditionId: conditions[0]?.id ?? "cond-1",
      bodyRegion: BODY_REGIONS[0],
      difficulty: "Beginner",
      description: "",
      targetReps: 10,
      targetSets: 3,
    });

  const saveCondition = () => {
    if (!conditionDraft || !conditionDraft.name.trim()) return;
    setConditions((prev) => {
      const exists = prev.some((c) => c.id === conditionDraft.id);
      if (exists) {
        return prev.map((c) =>
          c.id === conditionDraft.id
            ? {
                ...c,
                name: conditionDraft.name,
                subCategory: conditionDraft.subCategory,
                bodyRegion: conditionDraft.bodyRegion,
                description: conditionDraft.description,
              }
            : c
        );
      }
      return [
        ...prev,
        {
          ...conditionDraft,
          defaultExerciseId: "ex-1",
          defaultExerciseName: "Chin Tucks",
          exerciseInstructions: ["Follow the prescribed technique guide."],
          safetyPrecautions: ["Stop if sharp pain occurs."],
          contraindications: ["Consult your therapist before starting."],
          rehabGoals: ["Restore function", "Reduce symptoms"],
        },
      ];
    });
    notify(`Condition "${conditionDraft.name}" saved.`);
    setConditionDraft(null);
  };

  const saveExercise = () => {
    if (!exerciseDraft || !exerciseDraft.title.trim()) return;
    const condition = conditions.find((c) => c.id === exerciseDraft.conditionId);
    setExercises((prev) => {
      const exists = prev.some((e) => e.id === exerciseDraft.id);
      if (exists) {
        return prev.map((e) =>
          e.id === exerciseDraft.id
            ? {
                ...e,
                title: exerciseDraft.title,
                bodyRegion: exerciseDraft.bodyRegion,
                difficulty: exerciseDraft.difficulty,
                description: exerciseDraft.description,
                targetReps: exerciseDraft.targetReps,
                targetSets: exerciseDraft.targetSets,
              }
            : e
        );
      }
      return [
        ...prev,
        {
          ...exerciseDraft,
          conditionName: condition?.name ?? "General Rehabilitation",
          targetMuscles: ["General stabilizers"],
          targetDurationSeconds: exerciseDraft.targetReps * exerciseDraft.targetSets * 5,
          postureGuidelines: ["Maintain neutral alignment throughout"],
          commonMistakes: ["Compensating with momentum"],
          correctionPrompts: ["Slow down and control the movement"],
        },
      ];
    });
    notify(`Exercise "${exerciseDraft.title}" saved.`);
    setExerciseDraft(null);
  };

  const confirmDelete = () => {
    if (!deleteTarget) return;
    if (deleteTarget.kind === "conditions") {
      setConditions((prev) => prev.filter((c) => c.id !== deleteTarget.id));
    } else {
      setExercises((prev) => prev.filter((e) => e.id !== deleteTarget.id));
    }
    notify(`Removed "${deleteTarget.label}" from the catalog.`);
    setDeleteTarget(null);
  };

  return (
    <DashboardLayout>
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-primary/10 border border-primary/20">
            <BookOpen className="w-5 h-5 text-primary" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-100">Content Catalog</h1>
            <p className="text-sm text-muted-foreground">
              Curate physiotherapy conditions and the exercise library
            </p>
          </div>
        </div>

        <Button
          onClick={() => (tab === "conditions" ? newCondition() : newExercise())}
          className="shadow-md shadow-primary/20 w-full sm:w-auto"
        >
          <Plus className="w-4 h-4 mr-2" />
          New {tab === "conditions" ? "Condition" : "Exercise"}
        </Button>
      </div>

      {toast && (
        <div className="mb-5 flex items-center gap-2 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-sm">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          {toast}
        </div>
      )}

      {/* Tabs + Search */}
      <div className="flex flex-col sm:flex-row gap-3 mb-6 p-4 rounded-xl border border-border/80 bg-slate-900/40">
        <div className="inline-flex rounded-lg border border-slate-800 bg-slate-950 p-0.5 shrink-0">
          <button
            onClick={() => {
              setTab("conditions");
              setSearch("");
            }}
            className={`px-3.5 py-1.5 rounded text-xs font-medium flex items-center gap-1.5 transition-colors ${
              tab === "conditions"
                ? "bg-primary/15 text-primary border border-primary/25"
                : "text-slate-400 hover:text-white"
            }`}
          >
            <HeartPulse className="w-3.5 h-3.5" />
            Conditions ({conditions.length})
          </button>
          <button
            onClick={() => {
              setTab("exercises");
              setSearch("");
            }}
            className={`px-3.5 py-1.5 rounded text-xs font-medium flex items-center gap-1.5 transition-colors ${
              tab === "exercises"
                ? "bg-primary/15 text-primary border border-primary/25"
                : "text-slate-400 hover:text-white"
            }`}
          >
            <Dumbbell className="w-3.5 h-3.5" />
            Exercises ({exercises.length})
          </button>
        </div>

        <div className="relative flex-1">
          <Search className="w-4 h-4 text-muted-foreground absolute left-3 top-1/2 -translate-y-1/2" />
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder={`Search ${tab}...`}
            className="pl-9 text-xs"
          />
        </div>
      </div>

      {/* Conditions Table */}
      {tab === "conditions" ? (
        filteredConditions.length === 0 ? (
          <EmptyState
            icon={HeartPulse}
            title="No conditions found"
            description="No conditions match your search. Create a new condition or clear the filter."
            actionLabel="Clear Search"
            onAction={() => setSearch("")}
          />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {filteredConditions.map((cond) => (
              <div
                key={cond.id}
                className="rounded-xl border border-border/80 bg-slate-900/60 p-4 flex flex-col"
              >
                <div className="flex items-start justify-between gap-2 mb-2">
                  <div className="min-w-0">
                    <p className="text-sm font-bold text-slate-100 truncate">{cond.name}</p>
                    <p className="text-[11px] text-primary truncate">{cond.subCategory}</p>
                  </div>
                  <Badge variant="secondary" className="text-[10px] shrink-0">
                    {cond.bodyRegion}
                  </Badge>
                </div>

                <p className="text-[11px] text-muted-foreground leading-relaxed line-clamp-3 flex-1">
                  {cond.description}
                </p>

                <div className="flex items-center justify-between mt-3 pt-3 border-t border-border/40">
                  <span className="text-[10px] text-muted-foreground font-mono">{cond.id}</span>
                  <div className="flex items-center gap-1.5">
                    <Button
                      size="sm"
                      variant="ghost"
                      className="h-7 px-2 text-[11px]"
                      onClick={() =>
                        setConditionDraft({
                          id: cond.id,
                          name: cond.name,
                          subCategory: cond.subCategory,
                          bodyRegion: cond.bodyRegion,
                          description: cond.description,
                        })
                      }
                    >
                      <Pencil className="w-3 h-3 mr-1" />
                      Edit
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      className="h-7 px-2 text-[11px] text-red-400 hover:text-red-300"
                      onClick={() =>
                        setDeleteTarget({ kind: "conditions", id: cond.id, label: cond.name })
                      }
                    >
                      <Trash2 className="w-3 h-3" />
                    </Button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )
      ) : filteredExercises.length === 0 ? (
        <EmptyState
          icon={Dumbbell}
          title="No exercises found"
          description="No exercises match your search. Create a new exercise or clear the filter."
          actionLabel="Clear Search"
          onAction={() => setSearch("")}
        />
      ) : (
        <div className="rounded-xl border border-border/80 bg-slate-900/60 overflow-hidden">
          <div className="hidden md:grid grid-cols-12 gap-3 px-4 py-3 bg-slate-950/60 border-b border-border text-[10px] uppercase tracking-wider text-muted-foreground font-semibold">
            <span className="col-span-4">Exercise</span>
            <span className="col-span-3">Condition</span>
            <span className="col-span-2">Level</span>
            <span className="col-span-1">Target</span>
            <span className="col-span-2 text-right">Actions</span>
          </div>

          <div className="divide-y divide-border/50">
            {filteredExercises.map((ex) => (
              <div
                key={ex.id}
                className="grid grid-cols-1 md:grid-cols-12 gap-2 md:gap-3 px-4 py-3 items-center hover:bg-slate-900/40 transition-colors"
              >
                <div className="md:col-span-4 min-w-0">
                  <p className="text-xs font-semibold text-slate-100 truncate">{ex.title}</p>
                  <p className="text-[11px] text-muted-foreground truncate">{ex.bodyRegion}</p>
                </div>
                <div className="md:col-span-3 text-[11px] text-slate-300 truncate">
                  {ex.conditionName}
                </div>
                <div className="md:col-span-2">
                  <Badge
                    variant={
                      ex.difficulty === "Beginner"
                        ? "success"
                        : ex.difficulty === "Intermediate"
                        ? "warning"
                        : "destructive"
                    }
                    className="text-[10px]"
                  >
                    {ex.difficulty}
                  </Badge>
                </div>
                <div className="md:col-span-1 text-[11px] text-slate-300">
                  {ex.targetReps}×{ex.targetSets}
                </div>
                <div className="md:col-span-2 md:text-right flex md:justify-end items-center gap-1.5">
                  <Button
                    size="sm"
                    variant="ghost"
                    className="h-7 px-2 text-[11px]"
                    onClick={() =>
                      setExerciseDraft({
                        id: ex.id,
                        title: ex.title,
                        conditionId: ex.conditionId,
                        bodyRegion: ex.bodyRegion,
                        difficulty: ex.difficulty,
                        description: ex.description,
                        targetReps: ex.targetReps,
                        targetSets: ex.targetSets,
                      })
                    }
                  >
                    <Pencil className="w-3 h-3 mr-1" />
                    Edit
                  </Button>
                  <Button
                    size="sm"
                    variant="ghost"
                    className="h-7 px-2 text-[11px] text-red-400 hover:text-red-300"
                    onClick={() =>
                      setDeleteTarget({ kind: "exercises", id: ex.id, label: ex.title })
                    }
                  >
                    <Trash2 className="w-3 h-3" />
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Condition Editor */}
      <Dialog
        open={conditionDraft !== null}
        onOpenChange={(open) => !open && setConditionDraft(null)}
      >
        <DialogClose onClose={() => setConditionDraft(null)} />
        <DialogHeader>
          <DialogTitle>
            {conditions.some((c) => c.id === conditionDraft?.id)
              ? "Edit Condition"
              : "New Condition"}
          </DialogTitle>
          <DialogDescription>
            Condition entries appear in the rehabilitation catalog for doctors and patients.
          </DialogDescription>
        </DialogHeader>

        {conditionDraft && (
          <div className="space-y-3">
            <div>
              <label className="text-xs text-muted-foreground mb-1.5 block">Name *</label>
              <Input
                value={conditionDraft.name}
                onChange={(e) =>
                  setConditionDraft((d) => (d ? { ...d, name: e.target.value } : d))
                }
                placeholder="e.g. Rotator Cuff Tendinopathy"
                className="bg-slate-800/60"
              />
            </div>
            <div>
              <label className="text-xs text-muted-foreground mb-1.5 block">Sub-Category</label>
              <Input
                value={conditionDraft.subCategory}
                onChange={(e) =>
                  setConditionDraft((d) => (d ? { ...d, subCategory: e.target.value } : d))
                }
                placeholder="e.g. Shoulder Impingement Spectrum"
                className="bg-slate-800/60"
              />
            </div>
            <div>
              <label className="text-xs text-muted-foreground mb-1.5 block">Body Region</label>
              <Select
                value={conditionDraft.bodyRegion}
                onValueChange={(v) =>
                  setConditionDraft((d) => (d ? { ...d, bodyRegion: v } : d))
                }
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
            </div>
            <div>
              <label className="text-xs text-muted-foreground mb-1.5 block">Description</label>
              <Textarea
                value={conditionDraft.description}
                onChange={(e) =>
                  setConditionDraft((d) => (d ? { ...d, description: e.target.value } : d))
                }
                rows={3}
                className="bg-slate-800/60 resize-none"
              />
            </div>
          </div>
        )}

        <DialogFooter>
          <Button variant="outline" size="sm" onClick={() => setConditionDraft(null)}>
            Cancel
          </Button>
          <Button
            size="sm"
            onClick={saveCondition}
            disabled={!conditionDraft?.name.trim()}
            className="shadow-md shadow-primary/20"
          >
            Save Condition
          </Button>
        </DialogFooter>
      </Dialog>

      {/* Exercise Editor */}
      <Dialog open={exerciseDraft !== null} onOpenChange={(open) => !open && setExerciseDraft(null)}>
        <DialogClose onClose={() => setExerciseDraft(null)} />
        <DialogHeader>
          <DialogTitle>
            {exercises.some((e) => e.id === exerciseDraft?.id) ? "Edit Exercise" : "New Exercise"}
          </DialogTitle>
          <DialogDescription>
            Library exercises can be prescribed by verified doctors to their patients.
          </DialogDescription>
        </DialogHeader>

        {exerciseDraft && (
          <div className="space-y-3">
            <div>
              <label className="text-xs text-muted-foreground mb-1.5 block">Title *</label>
              <Input
                value={exerciseDraft.title}
                onChange={(e) =>
                  setExerciseDraft((d) => (d ? { ...d, title: e.target.value } : d))
                }
                placeholder="e.g. Scapular Retraction"
                className="bg-slate-800/60"
              />
            </div>

            <div>
              <label className="text-xs text-muted-foreground mb-1.5 block">Condition</label>
              <Select
                value={exerciseDraft.conditionId}
                onValueChange={(v) =>
                  setExerciseDraft((d) => (d ? { ...d, conditionId: v } : d))
                }
              >
                <SelectTrigger className="bg-slate-800/60">
                  <SelectValue placeholder="Select condition" />
                </SelectTrigger>
                <SelectContent>
                  {conditions.map((c) => (
                    <SelectItem key={c.id} value={c.id}>
                      {c.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">Body Region</label>
                <Select
                  value={exerciseDraft.bodyRegion}
                  onValueChange={(v) =>
                    setExerciseDraft((d) => (d ? { ...d, bodyRegion: v } : d))
                  }
                >
                  <SelectTrigger className="bg-slate-800/60">
                    <SelectValue placeholder="Region" />
                  </SelectTrigger>
                  <SelectContent>
                    {BODY_REGIONS.map((r) => (
                      <SelectItem key={r} value={r}>
                        {r}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">Difficulty</label>
                <Select
                  value={exerciseDraft.difficulty}
                  onValueChange={(v) =>
                    setExerciseDraft((d) =>
                      d ? { ...d, difficulty: v as Exercise["difficulty"] } : d
                    )
                  }
                >
                  <SelectTrigger className="bg-slate-800/60">
                    <SelectValue placeholder="Level" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="Beginner">Beginner</SelectItem>
                    <SelectItem value="Intermediate">Intermediate</SelectItem>
                    <SelectItem value="Advanced">Advanced</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">Target Reps</label>
                <Input
                  type="number"
                  min={1}
                  value={exerciseDraft.targetReps}
                  onChange={(e) =>
                    setExerciseDraft((d) =>
                      d ? { ...d, targetReps: Number(e.target.value) } : d
                    )
                  }
                  className="bg-slate-800/60"
                />
              </div>
              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">Target Sets</label>
                <Input
                  type="number"
                  min={1}
                  value={exerciseDraft.targetSets}
                  onChange={(e) =>
                    setExerciseDraft((d) =>
                      d ? { ...d, targetSets: Number(e.target.value) } : d
                    )
                  }
                  className="bg-slate-800/60"
                />
              </div>
            </div>

            <div>
              <label className="text-xs text-muted-foreground mb-1.5 block">Description</label>
              <Textarea
                value={exerciseDraft.description}
                onChange={(e) =>
                  setExerciseDraft((d) => (d ? { ...d, description: e.target.value } : d))
                }
                rows={3}
                className="bg-slate-800/60 resize-none"
              />
            </div>
          </div>
        )}

        <DialogFooter>
          <Button variant="outline" size="sm" onClick={() => setExerciseDraft(null)}>
            Cancel
          </Button>
          <Button
            size="sm"
            onClick={saveExercise}
            disabled={!exerciseDraft?.title.trim()}
            className="shadow-md shadow-primary/20"
          >
            Save Exercise
          </Button>
        </DialogFooter>
      </Dialog>

      {/* Delete Confirmation */}
      <ConfirmDialog
        open={deleteTarget !== null}
        onOpenChange={(open) => !open && setDeleteTarget(null)}
        title={`Delete ${deleteTarget?.kind === "conditions" ? "condition" : "exercise"}?`}
        description={`"${deleteTarget?.label}" will be removed from the content catalog. Existing prescriptions referencing it are unaffected in this demo.`}
        confirmLabel="Delete"
        isDestructive
        onConfirm={confirmDelete}
      />
    </DashboardLayout>
  );
}
