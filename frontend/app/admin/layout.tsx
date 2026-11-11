import React from "react";
import { RouteGuard } from "@/components/auth/route-guard";

export default function AdminPortalLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return <RouteGuard role="admin">{children}</RouteGuard>;
}
