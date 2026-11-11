"use client";

import React, { useEffect, useState } from "react";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { adminService, SystemStatus } from "@/services/admin.service";
import {
  Settings,
  Server,
  ShieldCheck,
  Bell,
  Save,
  CheckCircle2,
  Globe,
  Database,
  Cpu,
  AlertTriangle,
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

function StatusPill({
  icon: Icon,
  label,
  value,
  ok,
}: {
  icon: React.ElementType;
  label: string;
  value: string;
  ok: boolean;
}) {
  return (
    <div className="flex items-center justify-between gap-3 p-3 rounded-lg bg-slate-950/50 border border-slate-800">
      <div className="flex items-center gap-2 min-w-0">
        <Icon className={`w-3.5 h-3.5 shrink-0 ${ok ? "text-emerald-400" : "text-amber-400"}`} />
        <span className="text-[11px] text-muted-foreground truncate">{label}</span>
      </div>
      <Badge variant={ok ? "success" : "warning"} className="text-[10px] shrink-0">
        {value}
      </Badge>
    </div>
  );
}

export default function AdminSettingsPage() {
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [savedToast, setSavedToast] = useState(false);
  const [isDirty, setIsDirty] = useState(false);

  const [general, setGeneral] = useState({
    platformName: "PHYSIO_NOVA",
    supportEmail: "support@physionova.health",
    timezone: "America/New_York",
    sessionRetentionDays: "90",
  });

  const [toggles, setToggles] = useState({
    maintenanceMode: false,
    openRegistration: true,
    autoVerifyDoctors: false,
    sessionRecording: true,
    aiInferenceEnabled: true,
    weeklyAdminDigest: true,
    patientDataExport: true,
    anomalyAlerts: true,
  });

  useEffect(() => {
    let active = true;
    adminService.getSystemStatus().then((result) => {
      if (active) setStatus(result);
    });
    return () => {
      active = false;
    };
  }, []);

  const updateGeneral = (patch: Partial<typeof general>) => {
    setGeneral((prev) => ({ ...prev, ...patch }));
    setIsDirty(true);
  };

  const updateToggle = (key: keyof typeof toggles) => (next: boolean) => {
    setToggles((prev) => ({ ...prev, [key]: next }));
    setIsDirty(true);
  };

  const save = () => {
    setIsDirty(false);
    setSavedToast(true);
    setTimeout(() => setSavedToast(false), 3000);
  };

  return (
    <DashboardLayout>
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-primary/10 border border-primary/20">
            <Settings className="w-5 h-5 text-primary" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-100">System Settings</h1>
            <p className="text-sm text-muted-foreground">
              Platform-wide configuration, security, and service health
            </p>
          </div>
        </div>

        <Button
          size="sm"
          className="shadow-md shadow-primary/20 w-full sm:w-auto"
          onClick={save}
          disabled={!isDirty}
        >
          <Save className="w-3.5 h-3.5 mr-1.5" />
          {isDirty ? "Save Changes" : "Saved"}
        </Button>
      </div>

      {savedToast && (
        <div className="mb-5 flex items-center gap-2 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-sm">
          <CheckCircle2 className="w-4 h-4 shrink-0" />
          System settings saved.
        </div>
      )}

      {toggles.maintenanceMode && (
        <div className="mb-5 flex items-center gap-2 p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-400 text-sm">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          Maintenance mode is ON — patients and doctors will see a downtime notice.
        </div>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* LEFT: General + Feature flags */}
        <div className="xl:col-span-2 space-y-6">
          {/* General configuration */}
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-slate-200 flex items-center gap-2 mb-1">
              <Globe className="w-4 h-4 text-primary" />
              General
            </h2>
            <p className="text-[11px] text-muted-foreground mb-4">
              Identity and regional defaults applied across the platform.
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">Platform Name</label>
                <Input
                  value={general.platformName}
                  onChange={(e) => updateGeneral({ platformName: e.target.value })}
                  className="bg-slate-800/60"
                />
              </div>
              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">Support Email</label>
                <Input
                  type="email"
                  value={general.supportEmail}
                  onChange={(e) => updateGeneral({ supportEmail: e.target.value })}
                  className="bg-slate-800/60"
                />
              </div>
              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">Default Timezone</label>
                <Select
                  value={general.timezone}
                  onValueChange={(v) => updateGeneral({ timezone: v })}
                >
                  <SelectTrigger className="bg-slate-800/60">
                    <SelectValue placeholder="Timezone" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="America/New_York">America/New_York (ET)</SelectItem>
                    <SelectItem value="America/Chicago">America/Chicago (CT)</SelectItem>
                    <SelectItem value="America/Denver">America/Denver (MT)</SelectItem>
                    <SelectItem value="America/Los_Angeles">America/Los_Angeles (PT)</SelectItem>
                    <SelectItem value="Europe/London">Europe/London (GMT)</SelectItem>
                    <SelectItem value="Asia/Kolkata">Asia/Kolkata (IST)</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div>
                <label className="text-xs text-muted-foreground mb-1.5 block">
                  Session Data Retention (days)
                </label>
                <Input
                  type="number"
                  min={7}
                  value={general.sessionRetentionDays}
                  onChange={(e) => updateGeneral({ sessionRetentionDays: e.target.value })}
                  className="bg-slate-800/60"
                />
              </div>
            </div>
          </div>

          {/* Platform controls */}
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-slate-200 flex items-center gap-2 mb-1">
              <ShieldCheck className="w-4 h-4 text-emerald-400" />
              Platform Controls
            </h2>
            <p className="text-[11px] text-muted-foreground mb-1">
              Availability, onboarding, and clinical safety switches.
            </p>

            <SettingRow
              label="Maintenance Mode"
              description="Temporarily block patient and doctor access for planned downtime"
              checked={toggles.maintenanceMode}
              onChange={updateToggle("maintenanceMode")}
            />
            <SettingRow
              label="Open Registration"
              description="Allow new patients to self-register without an invite code"
              checked={toggles.openRegistration}
              onChange={updateToggle("openRegistration")}
            />
            <SettingRow
              label="Auto-Verify Doctors"
              description="Automatically approve clinicians whose license passes document checks"
              checked={toggles.autoVerifyDoctors}
              onChange={updateToggle("autoVerifyDoctors")}
            />
            <SettingRow
              label="Session Recording"
              description="Persist camera telemetry streams for posture quality review"
              checked={toggles.sessionRecording}
              onChange={updateToggle("sessionRecording")}
            />
            <SettingRow
              label="AI Inference Engine"
              description="Enable real-time pose estimation during guided sessions"
              checked={toggles.aiInferenceEnabled}
              onChange={updateToggle("aiInferenceEnabled")}
            />
          </div>

          {/* Notifications */}
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-slate-200 flex items-center gap-2 mb-1">
              <Bell className="w-4 h-4 text-amber-400" />
              Admin Notifications
            </h2>
            <p className="text-[11px] text-muted-foreground mb-1">
              What reaches the platform operations inbox.
            </p>

            <SettingRow
              label="Weekly Admin Digest"
              description="Monday summary of growth, sessions, and verification queue"
              checked={toggles.weeklyAdminDigest}
              onChange={updateToggle("weeklyAdminDigest")}
            />
            <SettingRow
              label="Anomaly Alerts"
              description="Immediate alerts for API errors, latency spikes, and failed sessions"
              checked={toggles.anomalyAlerts}
              onChange={updateToggle("anomalyAlerts")}
            />
            <SettingRow
              label="Patient Data Export Requests"
              description="Notify admins when a patient requests a GDPR/CCPA data export"
              checked={toggles.patientDataExport}
              onChange={updateToggle("patientDataExport")}
            />
          </div>
        </div>

        {/* RIGHT: Service health + environment */}
        <div className="space-y-6">
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-slate-200 flex items-center gap-2 mb-3">
              <Server className="w-4 h-4 text-primary" />
              Service Health
            </h2>

            {!status ? (
              <div className="space-y-2.5" aria-busy="true">
                {[0, 1, 2, 3].map((i) => (
                  <div key={i} className="h-11 rounded-lg bg-slate-800/60 animate-pulse" />
                ))}
              </div>
            ) : (
              <div className="space-y-2.5">
                <StatusPill
                  icon={Server}
                  label="REST API"
                  value={status.apiStatus}
                  ok={status.apiStatus === "Healthy"}
                />
                <StatusPill
                  icon={Database}
                  label="Database"
                  value={status.databaseStatus}
                  ok={status.databaseStatus === "Connected"}
                />
                <StatusPill
                  icon={Cpu}
                  label="AI Inference"
                  value={status.aiInferenceEngine}
                  ok={status.aiInferenceEngine !== "Offline"}
                />

                <dl className="space-y-2 pt-3 text-xs border-t border-border/40 mt-1">
                  <div className="flex justify-between gap-3">
                    <dt className="text-muted-foreground">Total users</dt>
                    <dd className="text-slate-300">{status.totalUsers.toLocaleString()}</dd>
                  </div>
                  <div className="flex justify-between gap-3">
                    <dt className="text-muted-foreground">Active sessions today</dt>
                    <dd className="text-slate-300">{status.activeSessionsToday}</dd>
                  </div>
                  <div className="flex justify-between gap-3">
                    <dt className="text-muted-foreground">Pending verifications</dt>
                    <dd className="text-amber-400 font-semibold">
                      {status.pendingDoctorVerifications}
                    </dd>
                  </div>
                </dl>
              </div>
            )}
          </div>

          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-slate-200 flex items-center gap-2 mb-3">
              <Cpu className="w-4 h-4 text-violet-400" />
              Environment
            </h2>

            <dl className="space-y-2.5 text-xs">
              <div className="flex justify-between gap-3">
                <dt className="text-muted-foreground shrink-0">Frontend build</dt>
                <dd className="text-slate-300 font-mono">next-15 / react-19</dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-muted-foreground shrink-0">Backend API</dt>
                <dd className="text-slate-300 font-mono">fastapi (mock mode)</dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-muted-foreground shrink-0">Region</dt>
                <dd className="text-slate-300 font-mono">us-east-1</dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-muted-foreground shrink-0">Version</dt>
                <dd className="text-slate-300 font-mono">v0.4.0-beta</dd>
              </div>
            </dl>

            <div className="mt-4 p-3 rounded-lg bg-primary/5 border border-primary/20">
              <p className="text-[11px] text-slate-300 leading-relaxed">
                All services run against the bundled mock dataset. Connect the FastAPI backend to
                switch these toggles to live infrastructure.
              </p>
            </div>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
