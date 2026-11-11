import React from "react";
import Link from "next/link";
import { PatientProfile } from "@/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Activity, Calendar, ArrowRight, User } from "lucide-react";
import { Progress } from "@/components/ui/progress";

interface PatientCardProps {
  patient: PatientProfile;
}

export function PatientCard({ patient }: PatientCardProps) {
  const milestone = patient.recoveryMilestonePercent || 50;

  return (
    <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5 hover:border-primary/40 transition-all hover:shadow-lg hover:shadow-primary/5 flex flex-col justify-between">
      <div>
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center font-bold text-sm text-primary">
              {patient.fullName.charAt(0)}
            </div>
            <div>
              <h4 className="font-semibold text-sm text-slate-100">{patient.fullName}</h4>
              <p className="text-[11px] text-muted-foreground">{patient.email}</p>
            </div>
          </div>
          <Badge variant="default" className="text-[10px]">
            {patient.id}
          </Badge>
        </div>

        <div className="mt-4 space-y-2 text-xs">
          <div className="flex items-center justify-between">
            <span className="text-muted-foreground">Assigned Condition:</span>
            <span className="font-medium text-slate-200">{patient.primaryCondition}</span>
          </div>

          <div className="flex items-center justify-between">
            <span className="text-muted-foreground">Age / Gender:</span>
            <span className="text-slate-300">
              {patient.age} yrs {patient.gender ? `• ${patient.gender}` : ""}
            </span>
          </div>

          <div className="flex items-center justify-between">
            <span className="text-muted-foreground">Treatment Start:</span>
            <span className="text-slate-300 flex items-center gap-1">
              <Calendar className="w-3 h-3 text-muted-foreground" />
              {patient.treatmentStartDate || "Recent"}
            </span>
          </div>
        </div>

        <div className="mt-4 pt-3 border-t border-border/50">
          <div className="flex items-center justify-between text-xs mb-1.5">
            <span className="text-muted-foreground">Treatment Adherence</span>
            <span className="font-semibold text-primary">{milestone}%</span>
          </div>
          <Progress value={milestone} className="h-1.5" />
        </div>
      </div>

      <div className="mt-5 pt-3 border-t border-border/50 flex items-center justify-between">
        <span className="text-[11px] text-muted-foreground flex items-center gap-1">
          <Activity className="w-3 h-3 text-emerald-400" />
          Active Program
        </span>
        <Button asChild variant="outline" size="sm" className="text-xs h-8">
          <Link href={`/doctor/patients/${patient.id}`}>
            <span>View Profile</span>
            <ArrowRight className="w-3 h-3 ml-1" />
          </Link>
        </Button>
      </div>
    </div>
  );
}

