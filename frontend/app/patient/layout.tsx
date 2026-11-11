import React from "react";
import { RouteGuard } from "@/components/auth/route-guard";

export default function PatientPortalLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return <RouteGuard role="patient">{children}</RouteGuard>;
}
