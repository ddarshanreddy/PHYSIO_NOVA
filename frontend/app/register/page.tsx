"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import * as z from "zod";
import { useAuthStore } from "@/store/use-auth-store";
import { UserRole } from "@/types";
import { authService } from "@/services/auth.service";
import { ApiError } from "@/services/api-client";
import { PublicNavbar } from "@/components/shared/public-navbar";
import { PublicFooter } from "@/components/shared/public-footer";
import { DemoBanner } from "@/components/shared/demo-banner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";
import {
  Activity,
  Stethoscope,
  User,
  ShieldCheck,
  CheckCircle2,
  Lock,
  Mail,
  Phone,
  Building,
  GraduationCap,
  AlertTriangle,
} from "lucide-react";

const registerSchema = z
  .object({
    role: z.enum(["doctor", "patient"]),
    fullName: z.string().min(2, "Full name must be at least 2 characters"),
    email: z.string().email("Valid email required"),
    password: z.string().min(6, "Password must be at least 6 characters"),
    confirmPassword: z.string(),
    phone: z.string().min(8, "Valid phone number required"),
    disclaimerAccepted: z.boolean().refine((val) => val === true, {
      message: "You must accept the medical disclaimer to proceed",
    }),

    // Doctor specific fields (conditional)
    qualification: z.string().optional(),
    registrationNumber: z.string().optional(),
    specialization: z.string().optional(),
    experienceYears: z.string().optional(),
    clinicName: z.string().optional(),

    // Patient specific fields (conditional)
    age: z.string().optional(),
    gender: z.string().optional(),
    emergencyContact: z.string().optional(),
    medicalNotes: z.string().optional(),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  })
  .refine(
    (data) =>
      data.role !== "patient" ||
      (Boolean(data.age) && Number(data.age) >= 1 && Number(data.age) <= 120),
    {
      message: "A valid age is required for patients",
      path: ["age"],
    }
  )
  .refine(
    (data) =>
      data.role !== "patient" ||
      Boolean(data.emergencyContact && data.emergencyContact.trim().length >= 3),
    {
      message: "An emergency contact is required for patients",
      path: ["emergencyContact"],
    }
  )
  .refine(
    (data) =>
      data.role !== "doctor" ||
      Boolean(
        data.qualification?.trim() &&
          data.registrationNumber?.trim() &&
          data.specialization?.trim() &&
          data.experienceYears &&
          data.clinicName?.trim()
      ),
    {
      message: "All clinician credential fields are required",
      path: ["qualification"],
    }
  );

type RegisterFormData = z.infer<typeof registerSchema>;

export default function RegisterPage() {
  const router = useRouter();
  const { loginWithUser } = useAuthStore();
  const [selectedRole, setSelectedRole] = useState<UserRole>("doctor");
  const [isSubmitted, setIsSubmitted] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormData>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      role: "doctor",
      fullName: "",
      email: "",
      password: "",
      confirmPassword: "",
      phone: "",
      disclaimerAccepted: false,
    },
  });

  const handleRoleChange = (role: "doctor" | "patient") => {
    setSelectedRole(role);
    setValue("role", role);
  };

  const onSubmit = async (data: RegisterFormData) => {
    setIsSubmitted(true);
    setSubmitError(null);
    try {
      if (data.role === "patient") {
        const result = await authService.registerPatient({
          fullName: data.fullName,
          email: data.email,
          password: data.password,
          phone: data.phone,
          age: Number(data.age),
          gender: data.gender,
          emergencyContact: data.emergencyContact ?? "",
          medicalHistoryNotes: data.medicalNotes,
          disclaimerAccepted: data.disclaimerAccepted,
        });
        if (result.user) loginWithUser(result.user);
        router.replace("/patient/dashboard");
      } else {
        const result = await authService.registerDoctor({
          fullName: data.fullName,
          email: data.email,
          password: data.password,
          phone: data.phone,
          qualification: data.qualification ?? "",
          registrationNumber: data.registrationNumber ?? "",
          specialization: data.specialization ?? "",
          experienceYears: Number(data.experienceYears),
          clinicName: data.clinicName ?? "",
          disclaimerAccepted: data.disclaimerAccepted,
        });
        if (result.user) loginWithUser(result.user);
        router.replace("/doctor/dashboard");
      }
    } catch (error) {
      setSubmitError(
        error instanceof ApiError
          ? error.message
          : "Registration failed. Please try again."
      );
      setIsSubmitted(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0b0f19] text-slate-100 flex flex-col">
      <DemoBanner />
      <PublicNavbar />

      <main className="flex-1 max-w-3xl mx-auto w-full px-4 sm:px-6 py-12">
        <div className="text-center space-y-2 mb-8">
          <div className="w-10 h-10 mx-auto rounded-xl bg-gradient-to-tr from-primary to-accent flex items-center justify-center text-white shadow-lg shadow-primary/20">
            <Activity className="w-5 h-5" />
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold tracking-tight text-white">
            Register for PHYSIO_NOVA
          </h1>
          <p className="text-xs text-muted-foreground max-w-md mx-auto">
            Create your account to initiate supervised clinical rehabilitation programs
          </p>
        </div>

        {/* Role Toggle */}
        <div className="grid grid-cols-2 p-1 rounded-xl bg-slate-900 border border-slate-800 mb-6">
          <button
            type="button"
            onClick={() => handleRoleChange("doctor")}
            className={`py-2.5 text-xs font-semibold rounded-lg flex items-center justify-center gap-2 transition-all ${
              selectedRole === "doctor"
                ? "bg-primary text-white shadow-sm"
                : "text-muted-foreground hover:text-white"
            }`}
          >
            <Stethoscope className="w-4 h-4" />
            <span>Physiotherapist / Clinician</span>
          </button>
          <button
            type="button"
            onClick={() => handleRoleChange("patient")}
            className={`py-2.5 text-xs font-semibold rounded-lg flex items-center justify-center gap-2 transition-all ${
              selectedRole === "patient"
                ? "bg-accent text-white shadow-sm"
                : "text-muted-foreground hover:text-white"
            }`}
          >
            <User className="w-4 h-4" />
            <span>Rehabilitation Patient</span>
          </button>
        </div>

        {/* Registration Form */}
        <div className="rounded-2xl border border-border/80 bg-slate-900/60 p-6 sm:p-8 shadow-xl">
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-6 text-xs">
            {/* Core credentials */}
            <div className="space-y-4">
              <h3 className="text-xs font-semibold text-primary uppercase tracking-wider">
                1. Account Credentials
              </h3>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <label className="font-medium text-slate-200">Full Legal Name</label>
                  <Input {...register("fullName")} placeholder="e.g. Dr. Jane Foster" />
                  {errors.fullName && (
                    <p className="text-red-400 text-[11px]">{errors.fullName.message}</p>
                  )}
                </div>

                <div className="space-y-1.5">
                  <label className="font-medium text-slate-200">Email Address</label>
                  <Input {...register("email")} type="email" placeholder="jane.foster@domain.com" />
                  {errors.email && (
                    <p className="text-red-400 text-[11px]">{errors.email.message}</p>
                  )}
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <label className="font-medium text-slate-200">Password</label>
                  <Input {...register("password")} type="password" placeholder="••••••••" />
                  {errors.password && (
                    <p className="text-red-400 text-[11px]">{errors.password.message}</p>
                  )}
                </div>

                <div className="space-y-1.5">
                  <label className="font-medium text-slate-200">Confirm Password</label>
                  <Input
                    {...register("confirmPassword")}
                    type="password"
                    placeholder="••••••••"
                  />
                  {errors.confirmPassword && (
                    <p className="text-red-400 text-[11px]">{errors.confirmPassword.message}</p>
                  )}
                </div>
              </div>

              <div className="space-y-1.5">
                <label className="font-medium text-slate-200">Contact Phone Number</label>
                <Input {...register("phone")} placeholder="+1 (555) 000-0000" />
                {errors.phone && (
                  <p className="text-red-400 text-[11px]">{errors.phone.message}</p>
                )}
              </div>
            </div>

            {/* Role Specific Section */}
            {selectedRole === "doctor" ? (
              <div className="space-y-4 pt-4 border-t border-border/50">
                <h3 className="text-xs font-semibold text-primary uppercase tracking-wider">
                  2. Clinical Credentials & Practice
                </h3>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="space-y-1.5">
                    <label className="font-medium text-slate-200">Degree / Qualification</label>
                    <Input
                      {...register("qualification")}
                      placeholder="e.g. DPT, PT, OCS, MS Physiotherapy"
                    />
                  </div>

                  <div className="space-y-1.5">
                    <label className="font-medium text-slate-200">License / Registration Number</label>
                    <Input {...register("registrationNumber")} placeholder="e.g. PT-NY-19284" />
                  </div>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="space-y-1.5">
                    <label className="font-medium text-slate-200">Clinical Specialization</label>
                    <Input
                      {...register("specialization")}
                      placeholder="e.g. Orthopedics, Sports Rehab, Neurological"
                    />
                  </div>

                  <div className="space-y-1.5">
                    <label className="font-medium text-slate-200">Clinic / Hospital Affiliation</label>
                    <Input
                      {...register("clinicName")}
                      placeholder="e.g. Metro Physical Therapy Institute"
                    />
                  </div>
                </div>
              </div>
            ) : (
              <div className="space-y-4 pt-4 border-t border-border/50">
                <h3 className="text-xs font-semibold text-accent uppercase tracking-wider">
                  2. Patient Profile & Emergency Contact
                </h3>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="space-y-1.5">
                    <label className="font-medium text-slate-200">Age</label>
                    <Input {...register("age")} type="number" placeholder="42" />
                  </div>

                  <div className="space-y-1.5">
                    <label className="font-medium text-slate-200">Gender (Optional)</label>
                    <Select {...register("gender")}>
                      <option value="">Prefer not to state</option>
                      <option value="Female">Female</option>
                      <option value="Male">Male</option>
                      <option value="Non-binary">Non-binary</option>
                    </Select>
                  </div>
                </div>

                <div className="space-y-1.5">
                  <label className="font-medium text-slate-200">Emergency Contact</label>
                  <Input
                    {...register("emergencyContact")}
                    placeholder="Name & Relationship (e.g. Spouse +1-555-0192)"
                  />
                </div>

                <div className="space-y-1.5">
                  <label className="font-medium text-slate-200">
                    Relevant Medical History Notes (Optional)
                  </label>
                  <Textarea
                    {...register("medicalNotes")}
                    placeholder="Prior surgical interventions, chronic injuries, or current symptom triggers..."
                  />
                </div>
              </div>
            )}

            {/* Medical Disclaimer */}
            <div className="p-4 rounded-xl bg-slate-950/60 border border-slate-800 space-y-3 pt-4 border-t border-border/50">
              <div className="flex items-start gap-2.5">
                <ShieldCheck className="w-4 h-4 text-primary shrink-0 mt-0.5" />
                <p className="text-[11px] text-muted-foreground leading-relaxed">
                  <strong className="text-slate-200">Mandatory Healthcare Disclaimer:</strong>{" "}
                  PHYSIO_NOVA is an assisted exercise guidance and telemetry software platform.
                  It does not replace personalized medical examination, diagnosis, or emergency care.
                  Always exercise within the limits prescribed by your licensed provider.
                </p>
              </div>

              <label className="flex items-center gap-2 cursor-pointer text-slate-200 font-medium">
                <input
                  type="checkbox"
                  {...register("disclaimerAccepted")}
                  className="rounded border-slate-700 bg-slate-900 text-primary focus:ring-primary h-4 w-4"
                />
                <span>I acknowledge and accept the medical disclaimer and terms of care</span>
              </label>
              {errors.disclaimerAccepted && (
                <p className="text-red-400 text-[11px]">{errors.disclaimerAccepted.message}</p>
              )}
            </div>

            {submitError && (
              <div
                role="alert"
                className="flex items-start gap-2 p-3 rounded-lg bg-red-500/10 border border-red-500/30 text-red-400 text-xs"
              >
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{submitError}</span>
              </div>
            )}

            <Button
              type="submit"
              disabled={isSubmitting || isSubmitted}
              className="w-full text-xs font-semibold py-2.5 shadow-lg shadow-primary/25"
            >
              {isSubmitted ? "Creating Account..." : "Complete Registration"}
            </Button>
          </form>
        </div>

        <p className="text-center text-xs text-muted-foreground mt-6">
          Already registered?{" "}
          <Link href="/login" className="text-primary hover:underline font-semibold">
            Sign in here
          </Link>
        </p>
      </main>

      <PublicFooter />
    </div>
  );
}

