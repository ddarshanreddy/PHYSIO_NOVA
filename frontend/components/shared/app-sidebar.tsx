"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuthStore } from "@/store/use-auth-store";
import {
  LayoutDashboard,
  Users,
  Dumbbell,
  UploadCloud,
  FileSignature,
  FileText,
  BarChart3,
  Calendar,
  Settings,
  Cpu,
  Activity,
  HeartPulse,
  Eye,
  ShieldCheck,
  BookOpen,
  X
} from "lucide-react";
import { Badge } from "@/components/ui/badge";

interface AppSidebarProps {
  isOpen?: boolean;
  onClose?: () => void;
}

export function AppSidebar({ isOpen = false, onClose }: AppSidebarProps) {
  const pathname = usePathname();
  const { currentRole } = useAuthStore();

  const doctorNav = [
    { label: "Dashboard", href: "/doctor/dashboard", icon: LayoutDashboard },
    { label: "My Patients", href: "/doctor/patients", icon: Users, badge: "28" },
    { label: "Exercise Library", href: "/doctor/exercises", icon: Dumbbell },
    { label: "Upload Exercise", href: "/doctor/exercises/upload", icon: UploadCloud },
    { label: "Prescriptions", href: "/doctor/prescriptions", icon: FileSignature },
    { label: "Session Reports", href: "/doctor/reports", icon: FileText, badge: "3" },
    { label: "Analytics", href: "/doctor/analytics", icon: BarChart3 },
    { label: "Appointments", href: "/doctor/appointments", icon: Calendar, badge: "Today" },
    { label: "Settings", href: "/doctor/settings", icon: Settings },
  ];

  const patientNav = [
    { label: "Overview", href: "/patient/dashboard", icon: LayoutDashboard },
    { label: "My Conditions", href: "/patient/conditions", icon: HeartPulse },
    { label: "My Exercises", href: "/patient/exercises", icon: Dumbbell },
    { label: "AI Rehab Live", href: "/patient/ai-rehab", icon: Cpu, badge: "Live" },
    { label: "My Progress", href: "/patient/progress", icon: BarChart3 },
    { label: "Session Reports", href: "/patient/reports", icon: FileText },
    { label: "Appointments", href: "/patient/appointments", icon: Calendar },
    { label: "Accessibility", href: "/accessibility", icon: Eye },
    { label: "Settings", href: "/patient/settings", icon: Settings },
  ];

  const adminNav = [
    { label: "Overview", href: "/admin/dashboard", icon: LayoutDashboard },
    { label: "User Management", href: "/admin/users", icon: Users },
    { label: "Doctor Verification", href: "/admin/doctors", icon: ShieldCheck, badge: "6 Pending" },
    { label: "Content Catalog", href: "/admin/content", icon: BookOpen },
    { label: "Platform Analytics", href: "/admin/analytics", icon: BarChart3 },
    { label: "System Settings", href: "/admin/settings", icon: Settings },
  ];

  const navItems =
    currentRole === "doctor" ? doctorNav : currentRole === "patient" ? patientNav : adminNav;

  return (
    <>
      {/* Mobile Backdrop */}
      {isOpen && (
        <div
          className="fixed inset-0 bg-black/60 z-40 md:hidden backdrop-blur-sm"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        className={`fixed md:sticky top-0 left-0 z-50 h-screen w-64 bg-slate-950 border-r border-border flex flex-col transition-transform duration-200 ease-in-out ${
          isOpen ? "translate-x-0" : "-translate-x-full md:translate-x-0"
        }`}
      >
        {/* Brand Header */}
        <div className="h-16 px-6 border-b border-border flex items-center justify-between">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-primary to-accent flex items-center justify-center text-white shadow-md shadow-primary/20">
              <Activity className="w-5 h-5" />
            </div>
            <div>
              <span className="font-extrabold text-base tracking-tight text-white">
                PHYSIO<span className="text-primary">_NOVA</span>
              </span>
              <span className="block text-[9px] uppercase tracking-widest text-muted-foreground font-semibold">
                Medical AI Platform
              </span>
            </div>
          </Link>

          {onClose && (
            <button
              onClick={onClose}
              className="md:hidden text-muted-foreground hover:text-white p-1 rounded-md"
            >
              <X className="w-5 h-5" />
            </button>
          )}
        </div>

        {/* Role Tag */}
        <div className="px-6 py-3 border-b border-border/50 bg-slate-900/40">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-medium text-muted-foreground uppercase tracking-wider">
              Workspace
            </span>
            <Badge
              variant={
                currentRole === "doctor"
                  ? "default"
                  : currentRole === "patient"
                  ? "violet"
                  : "warning"
              }
              className="text-[10px] uppercase font-bold"
            >
              {currentRole} Portal
            </Badge>
          </div>
        </div>

        {/* Navigation Links */}
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = pathname === item.href || (item.href !== "/doctor/dashboard" && item.href !== "/patient/dashboard" && item.href !== "/admin/dashboard" && pathname.startsWith(item.href));

            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={onClose}
                className={`flex items-center justify-between px-3.5 py-2.5 rounded-lg text-xs font-medium transition-all ${
                  isActive
                    ? "bg-primary/15 text-primary border border-primary/20 shadow-sm"
                    : "text-slate-400 hover:text-slate-100 hover:bg-slate-900"
                }`}
              >
                <div className="flex items-center gap-3">
                  <Icon className={`w-4 h-4 ${isActive ? "text-primary" : "text-slate-400"}`} />
                  <span>{item.label}</span>
                </div>
                {item.badge && (
                  <span
                    className={`text-[10px] font-bold px-1.5 py-0.5 rounded-full ${
                      item.badge === "Live"
                        ? "bg-red-500/20 text-red-400 border border-red-500/30 animate-pulse"
                        : "bg-slate-800 text-slate-300 border border-slate-700"
                    }`}
                  >
                    {item.badge}
                  </span>
                )}
              </Link>
            );
          })}
        </nav>

        {/* Quick Help / AI Status Footer */}
        <div className="p-4 border-t border-border bg-slate-900/60 m-3 rounded-xl border">
          <div className="flex items-center gap-2 mb-1.5">
            <div className="w-2 h-2 rounded-full bg-emerald-400" />
            <span className="text-[11px] font-semibold text-slate-200">AI Pose Engine</span>
          </div>
          <p className="text-[10px] text-muted-foreground leading-relaxed">
            MediaPipe computer vision pipeline standby.
          </p>
          <Link
            href="/patient/ai-rehab"
            className="text-[11px] text-primary hover:underline mt-2 inline-block font-medium"
          >
            Launch Pose Telemetry &rarr;
          </Link>
        </div>
      </aside>
    </>
  );
}

