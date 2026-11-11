"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { DashboardLayout } from "@/components/shared/dashboard-layout";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/shared/empty-state";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { adminService } from "@/services/admin.service";
import { User, UserRole } from "@/types";
import { Users, Search, ShieldCheck, Mail, Calendar } from "lucide-react";

const ROLE_BADGE: Record<string, "default" | "violet" | "warning" | "secondary"> = {
  doctor: "violet",
  patient: "default",
  admin: "warning",
  guest: "secondary",
};

export default function AdminUsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState<"all" | UserRole>("all");

  useEffect(() => {
    let active = true;
    adminService.getAllUsers().then((result) => {
      if (active) {
        setUsers(result);
        setIsLoading(false);
      }
    });
    return () => {
      active = false;
    };
  }, []);

  const filtered = useMemo(() => {
    const query = search.trim().toLowerCase();
    return users.filter((user) => {
      const matchesSearch =
        !query ||
        user.fullName.toLowerCase().includes(query) ||
        user.email.toLowerCase().includes(query) ||
        user.id.toLowerCase().includes(query);
      const matchesRole = roleFilter === "all" || user.role === roleFilter;
      return matchesSearch && matchesRole;
    });
  }, [users, search, roleFilter]);

  const counts = useMemo(
    () => ({
      all: users.length,
      doctor: users.filter((u) => u.role === "doctor").length,
      patient: users.filter((u) => u.role === "patient").length,
      admin: users.filter((u) => u.role === "admin").length,
    }),
    [users]
  );

  return (
    <DashboardLayout>
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-primary/10 border border-primary/20">
            <Users className="w-5 h-5 text-primary" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-slate-100">User Management</h1>
            <p className="text-sm text-muted-foreground">
              Search, filter, and inspect all platform accounts
            </p>
          </div>
        </div>

        <Button asChild variant="outline" size="sm" className="w-fit text-xs">
          <Link href="/admin/doctors">
            <ShieldCheck className="w-3.5 h-3.5 mr-1.5" />
            Doctor Verification Queue
          </Link>
        </Button>
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3 mb-6 p-4 rounded-xl border border-border/80 bg-slate-900/40">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-muted-foreground absolute left-3 top-1/2 -translate-y-1/2" />
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by name, email, or account ID..."
            className="pl-9 text-xs"
          />
        </div>

        <div className="w-full sm:w-52">
          <Select
            value={roleFilter}
            onValueChange={(v) => setRoleFilter(v as "all" | UserRole)}
          >
            <SelectTrigger className="text-xs">
              <SelectValue placeholder="All Roles" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Roles ({counts.all})</SelectItem>
              <SelectItem value="doctor">Doctors ({counts.doctor})</SelectItem>
              <SelectItem value="patient">Patients ({counts.patient})</SelectItem>
              <SelectItem value="admin">Administrators ({counts.admin})</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>

      {/* Table / Grid */}
      {isLoading ? (
        <div className="space-y-2">
          {[0, 1, 2, 3, 4].map((i) => (
            <div
              key={i}
              className="h-14 rounded-lg border border-border/60 bg-slate-900/50 animate-pulse"
            />
          ))}
        </div>
      ) : filtered.length === 0 ? (
        <EmptyState
          icon={Users}
          title="No users found"
          description="No accounts match your current search and role filter."
          actionLabel="Clear Filters"
          onAction={() => {
            setSearch("");
            setRoleFilter("all");
          }}
        />
      ) : (
        <div className="rounded-xl border border-border/80 bg-slate-900/60 overflow-hidden">
          {/* Header row (desktop) */}
          <div className="hidden md:grid grid-cols-12 gap-3 px-4 py-3 bg-slate-950/60 border-b border-border text-[10px] uppercase tracking-wider text-muted-foreground font-semibold">
            <span className="col-span-4">Account</span>
            <span className="col-span-2">Role</span>
            <span className="col-span-3">Account ID</span>
            <span className="col-span-2">Joined</span>
            <span className="col-span-1 text-right">Status</span>
          </div>

          <div className="divide-y divide-border/50">
            {filtered.map((user) => (
              <div
                key={user.id}
                className="grid grid-cols-1 md:grid-cols-12 gap-2 md:gap-3 px-4 py-3 items-center hover:bg-slate-900/40 transition-colors"
              >
                <div className="md:col-span-4 flex items-center gap-3 min-w-0">
                  <div className="w-8 h-8 rounded-full bg-slate-800 border border-slate-700 flex items-center justify-center text-[11px] font-bold text-slate-300 shrink-0">
                    {user.fullName
                      .split(" ")
                      .map((n) => n[0])
                      .slice(0, 2)
                      .join("")}
                  </div>
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-slate-100 truncate">
                      {user.fullName}
                    </p>
                    <p className="text-[11px] text-muted-foreground truncate flex items-center gap-1">
                      <Mail className="w-3 h-3 shrink-0" />
                      {user.email}
                    </p>
                  </div>
                </div>

                <div className="md:col-span-2">
                  <Badge variant={ROLE_BADGE[user.role] ?? "secondary"} className="text-[10px] capitalize">
                    {user.role}
                  </Badge>
                </div>

                <div className="md:col-span-3 font-mono text-[11px] text-muted-foreground">
                  {user.id}
                </div>

                <div className="md:col-span-2 text-[11px] text-muted-foreground flex items-center gap-1.5">
                  <Calendar className="w-3 h-3" />
                  {new Date(user.createdAt).toLocaleDateString()}
                </div>

                <div className="md:col-span-1 md:text-right">
                  <Badge variant="success" className="text-[10px]">
                    {user.isVerified === false ? "Pending" : "Active"}
                  </Badge>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {!isLoading && (
        <p className="text-[11px] text-muted-foreground mt-3 text-right">
          Showing {filtered.length} of {users.length} accounts
        </p>
      )}
    </DashboardLayout>
  );
}
