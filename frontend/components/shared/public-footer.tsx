import React from "react";
import Link from "next/link";
import { Activity, ShieldCheck, Heart, Eye } from "lucide-react";

export function PublicFooter() {
  return (
    <footer className="border-t border-border bg-slate-950 text-slate-400 text-xs">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8 mb-10">
          <div className="space-y-3 md:col-span-1">
            <Link href="/" className="flex items-center gap-2">
              <div className="w-7 h-7 rounded-lg bg-gradient-to-tr from-primary to-accent flex items-center justify-center text-white">
                <Activity className="w-4 h-4" />
              </div>
              <span className="font-extrabold text-base tracking-tight text-white">
                PHYSIO<span className="text-primary">_NOVA</span>
              </span>
            </Link>
            <p className="text-muted-foreground leading-relaxed text-[11px]">
              AI-powered physiotherapy rehabilitation and real-time posture analysis platform.
              Bridging clinical physiotherapists and patients through intelligent movement monitoring.
            </p>
            <div className="flex items-center gap-2 text-[10px] text-slate-400">
              <ShieldCheck className="w-3.5 h-3.5 text-primary" />
              <span>Designed with HIPAA privacy principles</span>
            </div>
          </div>

          <div>
            <h4 className="text-xs font-semibold text-slate-200 uppercase tracking-wider mb-3">
              Platform
            </h4>
            <ul className="space-y-2 text-[11px]">
              <li>
                <Link href="/about" className="hover:text-primary transition-colors">
                  About PHYSIO_NOVA
                </Link>
              </li>
              <li>
                <Link href="/patient/conditions" className="hover:text-primary transition-colors">
                  Condition Catalog
                </Link>
              </li>
              <li>
                <Link href="/patient/ai-rehab" className="hover:text-primary transition-colors">
                  AI Rehab Interface
                </Link>
              </li>
              <li>
                <Link href="/accessibility" className="hover:text-primary transition-colors flex items-center gap-1">
                  <Eye className="w-3 h-3" />
                  <span>Accessibility Center</span>
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h4 className="text-xs font-semibold text-slate-200 uppercase tracking-wider mb-3">
              Workspaces
            </h4>
            <ul className="space-y-2 text-[11px]">
              <li>
                <Link href="/doctor/dashboard" className="hover:text-primary transition-colors">
                  Doctor Clinical Dashboard
                </Link>
              </li>
              <li>
                <Link href="/patient/dashboard" className="hover:text-primary transition-colors">
                  Patient Home Dashboard
                </Link>
              </li>
              <li>
                <Link href="/admin/dashboard" className="hover:text-primary transition-colors">
                  Platform Administration
                </Link>
              </li>
              <li>
                <Link href="/doctor/prescriptions" className="hover:text-primary transition-colors">
                  Rehab Prescription Builder
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h4 className="text-xs font-semibold text-slate-200 uppercase tracking-wider mb-3">
              Medical Disclaimer
            </h4>
            <p className="text-[10px] text-muted-foreground leading-relaxed">
              PHYSIO_NOVA provides assisted exercise guidance and computer-vision posture telemetry.
              It does not replace personalized medical diagnosis, prescription, or direct supervision
              from a licensed physician or physical therapist.
            </p>
          </div>
        </div>

        <div className="border-t border-border/60 pt-6 flex flex-col sm:flex-row items-center justify-between gap-3 text-[11px] text-muted-foreground">
          <p>© {new Date().getFullYear()} PHYSIO_NOVA Technologies. All rights reserved.</p>
          <div className="flex items-center gap-4">
            <Link href="/accessibility" className="hover:text-primary">Accessibility Policy</Link>
            <Link href="/about" className="hover:text-primary">Clinical Privacy</Link>
            <Link href="/login" className="hover:text-primary">Provider Login</Link>
          </div>
        </div>
      </div>
    </footer>
  );
}

