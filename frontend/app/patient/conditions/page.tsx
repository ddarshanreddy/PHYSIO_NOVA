"use client";

import React, { useMemo, useState } from "react";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { ConditionCard } from "@/components/patient/condition-card";
import { Input } from "@/components/ui/input";
import { EmptyState } from "@/components/shared/empty-state";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { MOCK_CONDITIONS, MOCK_PATIENTS } from "@/data/mock-data";
import { HeartPulse, Search } from "lucide-react";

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

export default function PatientConditionsPage() {
  const patient = MOCK_PATIENTS[0];
  const [search, setSearch] = useState("");
  const [region, setRegion] = useState("All Regions");

  const conditions = useMemo(() => {
    const query = search.trim().toLowerCase();
    return MOCK_CONDITIONS.filter((cond) => {
      const matchesSearch =
        !query ||
        cond.name.toLowerCase().includes(query) ||
        cond.subCategory.toLowerCase().includes(query) ||
        cond.bodyRegion.toLowerCase().includes(query);
      const matchesRegion = region === "All Regions" || cond.bodyRegion === region;
      return matchesSearch && matchesRegion;
    });
  }, [search, region]);

  return (
    <DashboardLayout>
      {/* Header */}
      <div className="flex items-center gap-3 mb-6">
        <div className="p-2 rounded-lg bg-primary/10 border border-primary/20">
          <HeartPulse className="w-5 h-5 text-primary" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-100">My Conditions</h1>
          <p className="text-sm text-muted-foreground">
            {MOCK_CONDITIONS.length} physiotherapy conditions in the rehabilitation catalog ·
            assigned: {patient.primaryCondition}
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3 mb-6 p-4 rounded-xl border border-border/80 bg-slate-900/40">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-muted-foreground absolute left-3 top-1/2 -translate-y-1/2" />
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search conditions by name, sub-category, or body region..."
            className="pl-9 text-xs"
          />
        </div>

        <div className="w-full sm:w-56">
          <Select value={region} onValueChange={setRegion}>
            <SelectTrigger className="text-xs">
              <SelectValue placeholder="All Regions" />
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
      </div>

      {/* Grid */}
      {conditions.length === 0 ? (
        <EmptyState
          icon={HeartPulse}
          title="No conditions found"
          description="No conditions match your current search and region filters. Try broadening your search to explore the full catalog."
          actionLabel="Clear Filters"
          onAction={() => {
            setSearch("");
            setRegion("All Regions");
          }}
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {conditions.map((condition) => (
            <ConditionCard
              key={condition.id}
              condition={condition}
              isAssigned={condition.id === patient.assignedConditionId}
            />
          ))}
        </div>
      )}
    </DashboardLayout>
  );
}
