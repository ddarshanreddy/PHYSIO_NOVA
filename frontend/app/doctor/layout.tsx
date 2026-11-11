import React from "react";
import { RouteGuard } from "@/components/auth/route-guard";

export default function DoctorPortalLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return <RouteGuard role="doctor">{children}</RouteGuard>;
}
