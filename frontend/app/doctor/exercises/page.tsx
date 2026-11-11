"use client";

import React, { useState, useMemo } from "react";
import Link from "next/link";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { ExerciseCard } from "@/components/patient/exercise-card";
import { EmptyState } from "@/components/shared/empty-state";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { MOCK_EXERCISES } from "@/data/mock-data";
import { Dumbbell, Filter, Plus } from "lucide-react";

const BODY_REGIONS = [
  "All Regions",
  "Cervical Spine",
  "Lumbar Spine",
  "Knee",
  "Shoulder",
  "Ankle & Foot",
  "Elbow & Forearm",
  "Pelvis & Hip",
];

const DIFFICULTIES = ["All Levels", "Beginner", "Intermediate", "Advanced"];

export default function DoctorExercisesPage() {
  const [regionFilter, setRegionFilter] = useState("All Regions");
  const [difficultyFilter, setDifficultyFilter] = useState("All Levels");

  const filteredExercises = useMemo(() => {
    return MOCK_EXERCISES.filter((ex) => {
      const regionOk =
        regionFilter === "All Regions" || ex.bodyRegion === regionFilter;
      const diffOk =
        difficultyFilter === "All Levels" ||
        ex.difficulty === difficultyFilter;
      return regionOk && diffOk;
    });
  }, [regionFilter, difficultyFilter]);

  return (
    <DashboardLayout>
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-8">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-primary/10 border border-primary/20">
            <Dumbbell className="w-5 h-5 text-primary" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-100">
              Exercise Library
            </h1>
            <p className="text-sm text-muted-foreground mt-0.5">
              {MOCK_EXERCISES.length} exercises across all conditions
            </p>
          </div>
        </div>

        <Button asChild className="shadow-md shadow-primary/20 w-full sm:w-auto">
          <Link href="/doctor/exercises/upload">
            <Plus className="w-4 h-4 mr-2" />
            Upload New Exercise
          </Link>
        </Button>
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3 mb-6 p-4 rounded-xl border border-border/80 bg-slate-900/40">
        <div className="flex items-center gap-2 text-sm text-muted-foreground shrink-0">
          <Filter className="w-4 h-4" />
          <span className="font-medium">Filter by:</span>
        </div>
        <div className="flex flex-col sm:flex-row gap-3 flex-1">
          <Select value={regionFilter} onValueChange={setRegionFilter}>
            <SelectTrigger className="w-full sm:w-52">
              <SelectValue placeholder="Body Region" />
            </SelectTrigger>
            <SelectContent>
              {BODY_REGIONS.map((r) => (
                <SelectItem key={r} value={r}>
                  {r}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Select value={difficultyFilter} onValueChange={setDifficultyFilter}>
            <SelectTrigger className="w-full sm:w-44">
              <SelectValue placeholder="Difficulty" />
            </SelectTrigger>
            <SelectContent>
              {DIFFICULTIES.map((d) => (
                <SelectItem key={d} value={d}>
                  {d}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          {(regionFilter !== "All Regions" ||
            difficultyFilter !== "All Levels") && (
            <Button
              variant="ghost"
              size="sm"
              className="text-muted-foreground hover:text-slate-100 w-fit"
              onClick={() => {
                setRegionFilter("All Regions");
                setDifficultyFilter("All Levels");
              }}
            >
              Clear filters
            </Button>
          )}
        </div>

        <div className="shrink-0">
          <Badge variant="secondary" className="text-xs">
            {filteredExercises.length} result
            {filteredExercises.length !== 1 ? "s" : ""}
          </Badge>
        </div>
      </div>

      {/* Grid */}
      {filteredExercises.length > 0 ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-5">
          {filteredExercises.map((exercise) => (
            <ExerciseCard key={exercise.id} exercise={exercise} />
          ))}
        </div>
      ) : (
        <EmptyState
          icon={Dumbbell}
          title="No exercises found"
          description="No exercises match the selected filters. Try adjusting your body region or difficulty selection."
          actionLabel="Clear Filters"
          onAction={() => {
            setRegionFilter("All Regions");
            setDifficultyFilter("All Levels");
          }}
        />
      )}
    </DashboardLayout>
  );
}
