"use client";

import React, { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { MOCK_DOCTOR } from "@/data/mock-data";
import {
  Settings,
  UserRound,
  Bell,
  ShieldCheck,
  CheckCircle2,
  AlertCircle,
  Save,
  Lock,
} from "lucide-react";

const profileSchema = z.object({
  fullName: z.string().min(2, "Full name is required"),
  email: z.string().email("Enter a valid email address"),
  qualification: z.string().min(2, "Qualification is required"),
  registrationNumber: z.string().min(3, "Registration number is required"),
  specialization: z.string().min(3, "Specialization is required"),
  experienceYears: z.coerce.number().int().min(0).max(60),
  clinicName: z.string().min(2, "Clinic name is required"),
});

type ProfileForm = z.infer<typeof profileSchema>;

const passwordSchema = z
  .object({
    currentPassword: z.string().min(6, "Current password is required"),
    newPassword: z.string().min(8, "New password must be at least 8 characters"),
    confirmPassword: z.string().min(8, "Confirm your new password"),
  })
  .refine((data) => data.newPassword === data.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  });

type PasswordForm = z.infer<typeof passwordSchema>;

interface NotificationPrefs {
  sessionAlerts: boolean;
  reportSignOff: boolean;
  appointmentReminders: boolean;
  weeklyDigest: boolean;
  productUpdates: boolean;
}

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
      className={`relative w-11 h-6 rounded-full transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary focus-visible:ring-offset-2 focus-visible:ring-offset-slate-900 ${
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

export default function DoctorSettingsPage() {
  const [profileSaved, setProfileSaved] = useState(false);
  const [passwordSaved, setPasswordSaved] = useState(false);
  const [passwordError, setPasswordError] = useState<string | null>(null);
  const [prefs, setPrefs] = useState<NotificationPrefs>({
    sessionAlerts: true,
    reportSignOff: true,
    appointmentReminders: true,
    weeklyDigest: false,
    productUpdates: false,
  });

  const {
    register: registerProfile,
    handleSubmit: handleProfileSubmit,
    formState: { errors: profileErrors, isSubmitting: isSavingProfile },
  } = useForm<ProfileForm>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      fullName: MOCK_DOCTOR.fullName,
      email: MOCK_DOCTOR.email,
      qualification: MOCK_DOCTOR.qualification,
      registrationNumber: MOCK_DOCTOR.registrationNumber,
      specialization: MOCK_DOCTOR.specialization,
      experienceYears: MOCK_DOCTOR.experienceYears,
      clinicName: MOCK_DOCTOR.clinicName,
    },
  });

  const {
    register: registerPassword,
    handleSubmit: handlePasswordSubmit,
    reset: resetPassword,
    formState: { errors: passwordErrors, isSubmitting: isChangingPassword },
  } = useForm<PasswordForm>({
    resolver: zodResolver(passwordSchema),
  });

  const onProfileSubmit = async () => {
    await new Promise((resolve) => setTimeout(resolve, 600));
    setProfileSaved(true);
    setTimeout(() => setProfileSaved(false), 4000);
  };

  const onPasswordSubmit = async () => {
    setPasswordError(null);
    await new Promise((resolve) => setTimeout(resolve, 600));
    setPasswordSaved(true);
    resetPassword();
    setTimeout(() => setPasswordSaved(false), 4000);
  };

  const notificationItems: { key: keyof NotificationPrefs; label: string; description: string }[] =
    [
      {
        key: "sessionAlerts",
        label: "Live session alerts",
        description: "Notify me when a patient starts or completes an AI-guided session",
      },
      {
        key: "reportSignOff",
        label: "Report sign-off reminders",
        description: "Remind me when session reports are awaiting therapist sign-off",
      },
      {
        key: "appointmentReminders",
        label: "Appointment reminders",
        description: "Send reminders 30 minutes before scheduled consultations",
      },
      {
        key: "weeklyDigest",
        label: "Weekly adherence digest",
        description: "Summary of caseload adherence and posture accuracy every Monday",
      },
      {
        key: "productUpdates",
        label: "Platform updates",
        description: "News about new exercises, AI models, and product features",
      },
    ];

  return (
    <DashboardLayout>
      {/* Header */}
      <div className="flex items-center gap-3 mb-8">
        <div className="p-2 rounded-lg bg-primary/10 border border-primary/20">
          <Settings className="w-5 h-5 text-primary" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Account Settings</h1>
          <p className="text-sm text-muted-foreground">
            Manage your professional profile, security, and notification preferences
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* LEFT: Profile + Security */}
        <div className="xl:col-span-2 space-y-6">
          {/* Profile */}
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-semibold text-slate-200 flex items-center gap-2">
                <UserRound className="w-4 h-4 text-primary" />
                Professional Profile
              </h2>
              <Badge variant="success" className="text-[10px]">
                Verified Clinician
              </Badge>
            </div>

            {profileSaved && (
              <div className="mb-4 flex items-center gap-2 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-sm">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                Profile updated successfully.
              </div>
            )}

            <form onSubmit={handleProfileSubmit(onProfileSubmit)} className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-muted-foreground mb-1.5 block">Full Name *</label>
                  <Input {...registerProfile("fullName")} className="bg-slate-800/60" />
                  {profileErrors.fullName && (
                    <p className="text-xs text-red-400 mt-1 flex items-center gap-1">
                      <AlertCircle className="w-3 h-3" />
                      {profileErrors.fullName.message}
                    </p>
                  )}
                </div>

                <div>
                  <label className="text-xs text-muted-foreground mb-1.5 block">Email *</label>
                  <Input {...registerProfile("email")} type="email" className="bg-slate-800/60" />
                  {profileErrors.email && (
                    <p className="text-xs text-red-400 mt-1 flex items-center gap-1">
                      <AlertCircle className="w-3 h-3" />
                      {profileErrors.email.message}
                    </p>
                  )}
                </div>

                <div>
                  <label className="text-xs text-muted-foreground mb-1.5 block">
                    Qualification *
                  </label>
                  <Input {...registerProfile("qualification")} className="bg-slate-800/60" />
                  {profileErrors.qualification && (
                    <p className="text-xs text-red-400 mt-1">
                      {profileErrors.qualification.message}
                    </p>
                  )}
                </div>

                <div>
                  <label className="text-xs text-muted-foreground mb-1.5 block">
                    License / Registration No. *
                  </label>
                  <Input {...registerProfile("registrationNumber")} className="bg-slate-800/60" />
                  {profileErrors.registrationNumber && (
                    <p className="text-xs text-red-400 mt-1">
                      {profileErrors.registrationNumber.message}
                    </p>
                  )}
                </div>

                <div className="sm:col-span-2">
                  <label className="text-xs text-muted-foreground mb-1.5 block">
                    Specialization *
                  </label>
                  <Input {...registerProfile("specialization")} className="bg-slate-800/60" />
                  {profileErrors.specialization && (
                    <p className="text-xs text-red-400 mt-1">
                      {profileErrors.specialization.message}
                    </p>
                  )}
                </div>

                <div>
                  <label className="text-xs text-muted-foreground mb-1.5 block">
                    Years of Experience
                  </label>
                  <Input
                    {...registerProfile("experienceYears")}
                    type="number"
                    min={0}
                    max={60}
                    className="bg-slate-800/60"
                  />
                  {profileErrors.experienceYears && (
                    <p className="text-xs text-red-400 mt-1">
                      {profileErrors.experienceYears.message}
                    </p>
                  )}
                </div>

                <div>
                  <label className="text-xs text-muted-foreground mb-1.5 block">
                    Clinic / Institution *
                  </label>
                  <Input {...registerProfile("clinicName")} className="bg-slate-800/60" />
                  {profileErrors.clinicName && (
                    <p className="text-xs text-red-400 mt-1">
                      {profileErrors.clinicName.message}
                    </p>
                  )}
                </div>
              </div>

              <Button
                type="submit"
                disabled={isSavingProfile}
                className="shadow-md shadow-primary/20"
              >
                {isSavingProfile ? (
                  <span className="flex items-center gap-2">
                    <span className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
                    Saving...
                  </span>
                ) : (
                  <span className="flex items-center gap-2">
                    <Save className="w-4 h-4" />
                    Save Profile
                  </span>
                )}
              </Button>
            </form>
          </div>

          {/* Security */}
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-slate-200 flex items-center gap-2 mb-4">
              <ShieldCheck className="w-4 h-4 text-emerald-400" />
              Security
            </h2>

            {passwordSaved && (
              <div className="mb-4 flex items-center gap-2 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-sm">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                Password updated successfully.
              </div>
            )}
            {passwordError && (
              <div className="mb-4 flex items-center gap-2 p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-400 text-sm">
                <AlertCircle className="w-4 h-4 shrink-0" />
                {passwordError}
              </div>
            )}

            <form onSubmit={handlePasswordSubmit(onPasswordSubmit)} className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                <div>
                  <label className="text-xs text-muted-foreground mb-1.5 block">
                    Current Password
                  </label>
                  <Input
                    {...registerPassword("currentPassword")}
                    type="password"
                    className="bg-slate-800/60"
                    placeholder="••••••••"
                  />
                  {passwordErrors.currentPassword && (
                    <p className="text-xs text-red-400 mt-1">
                      {passwordErrors.currentPassword.message}
                    </p>
                  )}
                </div>
                <div>
                  <label className="text-xs text-muted-foreground mb-1.5 block">New Password</label>
                  <Input
                    {...registerPassword("newPassword")}
                    type="password"
                    className="bg-slate-800/60"
                    placeholder="Min. 8 characters"
                  />
                  {passwordErrors.newPassword && (
                    <p className="text-xs text-red-400 mt-1">
                      {passwordErrors.newPassword.message}
                    </p>
                  )}
                </div>
                <div>
                  <label className="text-xs text-muted-foreground mb-1.5 block">
                    Confirm Password
                  </label>
                  <Input
                    {...registerPassword("confirmPassword")}
                    type="password"
                    className="bg-slate-800/60"
                    placeholder="Repeat new password"
                  />
                  {passwordErrors.confirmPassword && (
                    <p className="text-xs text-red-400 mt-1">
                      {passwordErrors.confirmPassword.message}
                    </p>
                  )}
                </div>
              </div>

              <Button type="submit" variant="outline" disabled={isChangingPassword}>
                {isChangingPassword ? (
                  <span className="flex items-center gap-2">
                    <span className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin" />
                    Updating...
                  </span>
                ) : (
                  <span className="flex items-center gap-2">
                    <Lock className="w-4 h-4" />
                    Update Password
                  </span>
                )}
              </Button>
            </form>
          </div>
        </div>

        {/* RIGHT: Notifications */}
        <div className="space-y-6">
          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-slate-200 flex items-center gap-2 mb-1">
              <Bell className="w-4 h-4 text-amber-400" />
              Notifications
            </h2>
            <p className="text-[11px] text-muted-foreground mb-4">
              Choose which clinical events should reach your inbox.
            </p>

            <div className="space-y-4">
              {notificationItems.map((item) => (
                <div
                  key={item.key}
                  className="flex items-start justify-between gap-3 pb-3 border-b border-border/40 last:border-0 last:pb-0"
                >
                  <div>
                    <p className="text-xs font-medium text-slate-200">{item.label}</p>
                    <p className="text-[11px] text-muted-foreground leading-relaxed mt-0.5">
                      {item.description}
                    </p>
                  </div>
                  <Toggle
                    label={item.label}
                    checked={prefs[item.key]}
                    onChange={(next) => setPrefs((prev) => ({ ...prev, [item.key]: next }))}
                  />
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-border/80 bg-slate-900/60 p-5">
            <h2 className="font-semibold text-slate-200 mb-3">Account Summary</h2>
            <dl className="space-y-2.5 text-xs">
              <div className="flex justify-between">
                <dt className="text-muted-foreground">Account ID</dt>
                <dd className="text-slate-300 font-mono">{MOCK_DOCTOR.id}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted-foreground">Role</dt>
                <dd>
                  <Badge variant="default" className="text-[10px]">
                    Doctor
                  </Badge>
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted-foreground">Verification</dt>
                <dd className="text-emerald-400 font-medium">Verified</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted-foreground">Member Since</dt>
                <dd className="text-slate-300">
                  {new Date(MOCK_DOCTOR.createdAt).toLocaleDateString([], {
                    month: "short",
                    year: "numeric",
                  })}
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-muted-foreground">Active Patients</dt>
                <dd className="text-slate-300 font-semibold">
                  {MOCK_DOCTOR.activePatientsCount}
                </dd>
              </div>
            </dl>
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
