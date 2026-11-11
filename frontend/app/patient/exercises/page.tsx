"use client";

import React, { useMemo, useState } from "react";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { ExerciseCard } from "@/components/patient/exercise-card";
import { Input } from "@/components/ui/input";
import { EmptyState } from "@/components/shared/empty-state";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { MOCK_EXERCISES, MOCK_PRESCRIPTIONS, MOCK_PATIENTS } from "@/data/mock-data";
import { Dumbbell, Search } from "lucide-react";

const DIFFICULTIES = ["All Levels", "Beginner", "Intermediate", "Advanced"];

export default function PatientExercisesPage() {
  const patient = MOCK_PATIENTS[0];
  const [search, setSearch] = useState("");
  const [difficulty, setDifficulty] = useState("All Levels");
  const [scope, setScope] = useState<"prescribed" | "all">("prescribed");

  const prescribedIds = useMemo(
    () =>
      new Set(
        MOCK_PRESCRIPTIONS.filter((p) => p.patientId === patient.id).map((p) => p.exerciseId)
      ),
    [patient.id]
  );

  const exercises = useMemo(() => {
    const query = search.trim().toLowerCase();
    return MOCK_EXERCISES.filter((ex) => {
      const matchesScope = scope === "all" || prescribedIds.has(ex.id) || ex.conditionId === patient.assignedConditionId;
      const matchesSearch =
        !query ||
        ex.title.toLowerCase().includes(query) ||
        ex.conditionName.toLowerCase().includes(query) ||
        ex.bodyRegion.toLowerCase().includes(query);
      const matchesDifficulty = difficulty === "All Levels" || ex.difficulty === difficulty;
      return matchesScope && matchesSearch && matchesDifficulty;
    });
  }, [search, difficulty, scope, prescribedIds, patient.assignedConditionId]);

  return (
    <DashboardLayout>
      {/* Header */}
      <div className="flex items-center gap-3 mb-6">
        <div className="p-2 rounded-lg bg-primary/10 border border-primary/20">
          <Dumbbell className="w-5 h-5 text-primary" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-100">My Exercises</h1>
          <p className="text-sm text-muted-foreground">
            Guided rehabilitation exercises with AI posture monitoring
          </p>
        </div>
      </div>

      {/* Scope Tabs + Filters */}
      <div className="space-y-3 mb-6 p-4 rounded-xl border border-border/80 bg-slate-900/40">
        <div className="flex items-center gap-2">
          <div className="inline-flex rounded-lg border border-slate-800 bg-slate-950 p-0.5">
            <button
              onClick={() => setScope("prescribed")}
              className={`px-3 py-1.5 rounded text-xs font-medium transition-colors ${
                scope === "prescribed"
                  ? "bg-primary/15 text-primary border border-primary/25"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Assigned to Me
            </button>
            <button
              onClick={() => setScope("all")}
              className={`px-3 py-1.5 rounded text-xs font-medium transition-colors ${
                scope === "all"
                  ? "bg-primary/15 text-primary border border-primary/25"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Full Library
            </button>
          </div>

          <span className="text-[11px] text-muted-foreground ml-auto">
            {exercises.length} exercise{exercises.length === 1 ? "" : "s"}
          </span>
        </div>

        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-muted-foreground absolute left-3 top-1/2 -translate-y-1/2" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search exercises, conditions, or body regions..."
              className="pl-9 text-xs"
            />
          </div>

          <div className="w-full sm:w-48">
            <Select value={difficulty} onValueChange={setDifficulty}>
              <SelectTrigger className="text-xs">
                <SelectValue placeholder="All Levels" />
              </SelectTrigger>
              <SelectContent>
                {DIFFICULTIES.map((d) => (
                  <SelectItem key={d} value={d}>
                    {d}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </div>
      </div>

      {/* Grid */}
      {exercises.length === 0 ? (
        <EmptyState
          icon={Dumbbell}
          title="No exercises found"
          description="No exercises match your current filters. Switch to the full library to browse every available movement."
          actionLabel="Browse Full Library"
          onAction={() => {
            setScope("all");
            setSearch("");
            setDifficulty("All Levels");
          }}
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {exercises.map((exercise) => (
            <ExerciseCard key={exercise.id} exercise={exercise} />
          ))}
        </div>
      )}
    </DashboardLayout>
  );
}
