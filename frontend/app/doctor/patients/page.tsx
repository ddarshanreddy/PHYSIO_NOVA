"use client";

import React, { useState } from "react";
import Link from "next/link";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { PatientCard } from "@/components/doctor/patient-card";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { MOCK_PATIENTS, MOCK_CONDITIONS } from "@/data/mock-data";
import { Users, Search, Filter, Plus, ArrowUpDown, FileText } from "lucide-react";

export default function DoctorPatientsPage() {
  const [search, setSearch] = useState("");
  const [conditionFilter, setConditionFilter] = useState("");
  const [viewMode, setViewMode] = useState<"grid" | "table">("grid");

  const filteredPatients = MOCK_PATIENTS.filter((patient) => {
    const matchesSearch =
      patient.fullName.toLowerCase().includes(search.toLowerCase()) ||
      patient.id.toLowerCase().includes(search.toLowerCase()) ||
      patient.email.toLowerCase().includes(search.toLowerCase());
    const matchesCondition =
      !conditionFilter || patient.primaryCondition?.includes(conditionFilter);
    return matchesSearch && matchesCondition;
  });

  return (
    <DashboardLayout>
      <div className="space-y-6">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-border/60">
          <div>
            <h1 className="text-2xl font-bold text-white flex items-center gap-2">
              <Users className="w-6 h-6 text-primary" />
              <span>Patient Management</span>
            </h1>
            <p className="text-xs text-muted-foreground mt-0.5">
              Review assigned patient profiles, recovery milestones, and active rehabilitation plans.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <Button asChild variant="default" size="sm" className="text-xs">
              <Link href="/doctor/prescriptions">
                <Plus className="w-3.5 h-3.5 mr-1.5" />
                <span>Prescribe Rehabilitation</span>
              </Link>
            </Button>
          </div>
        </div>

        {/* Filter Controls Bar */}
        <div className="p-4 rounded-xl border border-border/80 bg-slate-900/60 flex flex-col md:flex-row items-center justify-between gap-3 text-xs">
          <div className="flex flex-1 items-center gap-3 w-full md:w-auto">
            <div className="relative flex-1 max-w-sm">
              <Search className="w-4 h-4 text-muted-foreground absolute left-3 top-1/2 -translate-y-1/2" />
              <Input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search by patient name, ID, or email..."
                className="pl-9 h-9 text-xs"
              />
            </div>

            <div className="w-48 hidden sm:block">
              <Select value={conditionFilter} onValueChange={setConditionFilter}>
                <SelectTrigger className="h-9 text-xs">
                  <SelectValue placeholder="All Conditions" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="">All Conditions</SelectItem>
                  {MOCK_CONDITIONS.map((c) => (
                    <SelectItem key={c.id} value={c.name}>
                      {c.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>

          <div className="flex items-center gap-2 self-end md:self-auto">
            <span className="text-muted-foreground text-[11px]">
              Showing {filteredPatients.length} of {MOCK_PATIENTS.length} patients
            </span>
            <div className="inline-flex rounded-lg border border-slate-800 bg-slate-950 p-0.5">
              <button
                onClick={() => setViewMode("grid")}
                className={`px-2.5 py-1 rounded text-xs font-medium ${
                  viewMode === "grid" ? "bg-slate-800 text-white" : "text-slate-400 hover:text-white"
                }`}
              >
                Grid
              </button>
              <button
                onClick={() => setViewMode("table")}
                className={`px-2.5 py-1 rounded text-xs font-medium ${
                  viewMode === "table" ? "bg-slate-800 text-white" : "text-slate-400 hover:text-white"
                }`}
              >
                Table
              </button>
            </div>
          </div>
        </div>

        {/* Content */}
        {viewMode === "grid" ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {filteredPatients.map((patient) => (
              <PatientCard key={patient.id} patient={patient} />
            ))}
          </div>
        ) : (
          <div className="rounded-xl border border-border/80 bg-slate-900/60 overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="bg-slate-950 text-slate-400 uppercase text-[10px] tracking-wider border-b border-border">
                  <tr>
                    <th className="py-3 px-4">Patient</th>
                    <th className="py-3 px-4">Condition</th>
                    <th className="py-3 px-4">Start Date</th>
                    <th className="py-3 px-4">Adherence</th>
                    <th className="py-3 px-4 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/60">
                  {filteredPatients.map((p) => (
                    <tr key={p.id} className="hover:bg-slate-800/40 transition-colors">
                      <td className="py-3 px-4">
                        <div className="font-semibold text-white">{p.fullName}</div>
                        <div className="text-[10px] text-muted-foreground">{p.id} • {p.email}</div>
                      </td>
                      <td className="py-3 px-4">{p.primaryCondition}</td>
                      <td className="py-3 px-4">{p.treatmentStartDate}</td>
                      <td className="py-3 px-4">
                        <span className="font-bold text-primary">{p.recoveryMilestonePercent}%</span>
                      </td>
                      <td className="py-3 px-4 text-right">
                        <Button asChild variant="outline" size="sm" className="text-xs h-7">
                          <Link href={`/doctor/patients/${p.id}`}>Profile &rarr;</Link>
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}

