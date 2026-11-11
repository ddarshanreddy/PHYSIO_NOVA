"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useAuthStore } from "@/store/use-auth-store";
import {
  Bell,
  Search,
  Eye,
  LogOut,
  Settings,
  ChevronDown,
  User as UserIcon,
  Menu,
  X
} from "lucide-react";
import { Badge } from "@/components/ui/badge";

interface AppHeaderProps {
  onToggleSidebar?: () => void;
  isSidebarOpen?: boolean;
}

export function AppHeader({ onToggleSidebar, isSidebarOpen }: AppHeaderProps) {
  const { currentUser, currentRole, logout } = useAuthStore();
  const [showNotifications, setShowNotifications] = useState(false);
  const [showUserMenu, setShowUserMenu] = useState(false);

  return (
    <header className="h-16 border-b border-border bg-slate-950/80 backdrop-blur-md px-4 sm:px-6 flex items-center justify-between sticky top-0 z-30">
      <div className="flex items-center gap-3">
        {onToggleSidebar && (
          <button
            onClick={onToggleSidebar}
            className="md:hidden p-2 rounded-lg text-muted-foreground hover:text-foreground hover:bg-slate-900 focus:outline-none"
            aria-label="Toggle navigation menu"
          >
            {isSidebarOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        )}

        <div className="relative hidden sm:block w-64 md:w-80">
          <Search className="w-4 h-4 text-muted-foreground absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder={
              currentRole === "doctor"
                ? "Search patients, exercises, conditions..."
                : currentRole === "patient"
                ? "Search prescribed exercises, guides..."
                : "Search users, system telemetry..."
            }
            className="w-full h-9 rounded-lg border border-border bg-slate-900/80 pl-9 pr-3 text-xs text-foreground placeholder:text-muted-foreground focus:outline-none focus:border-primary transition-colors"
          />
        </div>
      </div>

      <div className="flex items-center gap-3">
        {/* Accessibility quick link */}
        <Link
          href="/accessibility"
          className="p-2 rounded-lg text-muted-foreground hover:text-primary hover:bg-slate-900 transition-colors"
          title="Accessibility Center"
          aria-label="Open Accessibility Center"
        >
          <Eye className="w-4 h-4" />
        </Link>

        {/* Notifications dropdown trigger */}
        <div className="relative">
          <button
            onClick={() => setShowNotifications(!showNotifications)}
            className="relative p-2 rounded-lg text-muted-foreground hover:text-foreground hover:bg-slate-900 transition-colors"
            aria-label="View notifications"
          >
            <Bell className="w-4 h-4" />
            <span className="absolute top-1.5 right-1.5 w-2 h-2 rounded-full bg-primary" />
          </button>

          {showNotifications && (
            <div className="absolute right-0 mt-2 w-80 rounded-xl border border-border bg-slate-900 p-4 shadow-2xl z-50 animate-in fade-in zoom-in-95 duration-150">
              <div className="flex items-center justify-between pb-3 border-b border-border">
                <span className="text-xs font-semibold text-foreground">Notifications</span>
                <Badge variant="default" className="text-[10px]">3 New</Badge>
              </div>
              <div className="space-y-3 pt-3 text-xs">
                <div className="p-2 rounded-lg bg-slate-800/60 border border-slate-700/50">
                  <p className="font-medium text-slate-200">Patient Eleanor completed session</p>
                  <p className="text-muted-foreground text-[11px] mt-0.5">Posture accuracy 91% on Chin Tucks</p>
                  <span className="text-[10px] text-primary mt-1 block">15 minutes ago</span>
                </div>
                <div className="p-2 rounded-lg bg-slate-800/60 border border-slate-700/50">
                  <p className="font-medium text-slate-200">Virtual Telehealth in 2 hours</p>
                  <p className="text-muted-foreground text-[11px] mt-0.5">Scheduled with Eleanor Vance</p>
                  <span className="text-[10px] text-primary mt-1 block">1 hour ago</span>
                </div>
                <div className="p-2 rounded-lg bg-slate-800/60 border border-slate-700/50">
                  <p className="font-medium text-slate-200">Weekly adherence report ready</p>
                  <p className="text-muted-foreground text-[11px] mt-0.5">Overall patient compliance at 88%</p>
                  <span className="text-[10px] text-primary mt-1 block">Yesterday</span>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* User Account Menu */}
        <div className="relative">
          <button
            onClick={() => setShowUserMenu(!showUserMenu)}
            className="flex items-center gap-2 p-1.5 rounded-lg hover:bg-slate-900 border border-transparent hover:border-border transition-colors text-left"
          >
            <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-primary to-accent flex items-center justify-center text-xs font-bold text-white shadow-sm">
              {currentUser?.fullName?.charAt(0) || "U"}
            </div>
            <div className="hidden lg:block text-xs">
              <p className="font-medium text-slate-200 leading-none">{currentUser?.fullName || "Physio User"}</p>
              <p className="text-[11px] text-muted-foreground mt-0.5 capitalize">{currentRole}</p>
            </div>
            <ChevronDown className="w-3.5 h-3.5 text-muted-foreground hidden lg:block" />
          </button>

          {showUserMenu && (
            <div className="absolute right-0 mt-2 w-56 rounded-xl border border-border bg-slate-900 p-2 shadow-2xl z-50 animate-in fade-in zoom-in-95 duration-150">
              <div className="px-3 py-2 border-b border-border text-xs mb-1">
                <p className="font-semibold text-slate-200">{currentUser?.fullName}</p>
                <p className="text-muted-foreground text-[11px] truncate">{currentUser?.email || "user@physionova.health"}</p>
              </div>

              <Link
                href={
                  currentRole === "doctor"
                    ? "/doctor/settings"
                    : currentRole === "patient"
                    ? "/patient/settings"
                    : "/admin/settings"
                }
                onClick={() => setShowUserMenu(false)}
                className="flex items-center gap-2 px-3 py-2 text-xs text-slate-300 hover:text-white hover:bg-slate-800 rounded-lg transition-colors"
              >
                <Settings className="w-3.5 h-3.5" />
                <span>Account Settings</span>
              </Link>

              <Link
                href="/accessibility"
                onClick={() => setShowUserMenu(false)}
                className="flex items-center gap-2 px-3 py-2 text-xs text-slate-300 hover:text-white hover:bg-slate-800 rounded-lg transition-colors"
              >
                <Eye className="w-3.5 h-3.5" />
                <span>Accessibility Center</span>
              </Link>

              <div className="border-t border-border mt-1 pt-1">
                <button
                  onClick={() => {
                    setShowUserMenu(false);
                    logout();
                  }}
                  className="w-full flex items-center gap-2 px-3 py-2 text-xs text-red-400 hover:text-red-300 hover:bg-red-950/40 rounded-lg transition-colors"
                >
                  <LogOut className="w-3.5 h-3.5" />
                  <span>Log Out (Demo)</span>
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}

