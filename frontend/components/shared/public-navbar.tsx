"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Activity, Eye, Menu, X, ArrowRight } from "lucide-react";
import { Button } from "@/components/ui/button";

export function PublicNavbar() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  return (
    <header className="sticky top-0 z-50 w-full border-b border-border/70 bg-slate-950/80 backdrop-blur-xl">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        {/* Logo */}
        <Link href="/" className="flex items-center gap-2.5 group">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-primary via-blue-600 to-accent flex items-center justify-center text-white shadow-lg shadow-primary/25 group-hover:scale-105 transition-transform">
            <Activity className="w-5 h-5" />
          </div>
          <div>
            <span className="font-extrabold text-lg tracking-tight text-white">
              PHYSIO<span className="text-primary">_NOVA</span>
            </span>
            <span className="block text-[9px] uppercase tracking-widest text-slate-400 font-semibold">
              Rehabilitation AI
            </span>
          </div>
        </Link>

        {/* Desktop Nav */}
        <nav className="hidden md:flex items-center gap-7 text-xs font-medium text-slate-300">
          <Link href="/about" className="hover:text-primary transition-colors">
            About Platform
          </Link>
          <Link href="/patient/conditions" className="hover:text-primary transition-colors">
            Condition Catalog
          </Link>
          <Link href="/accessibility" className="hover:text-primary transition-colors flex items-center gap-1.5">
            <Eye className="w-3.5 h-3.5" />
            <span>Accessibility</span>
          </Link>
          <Link href="/doctor/dashboard" className="text-slate-400 hover:text-white transition-colors">
            Doctor Portal
          </Link>
          <Link href="/patient/dashboard" className="text-slate-400 hover:text-white transition-colors">
            Patient Portal
          </Link>
        </nav>

        {/* Action Buttons */}
        <div className="hidden sm:flex items-center gap-3">
          <Button asChild variant="ghost" size="sm" className="text-xs">
            <Link href="/login">Sign In</Link>
          </Button>
          <Button asChild variant="default" size="sm" className="text-xs shadow-md shadow-primary/20">
            <Link href="/register">
              <span>Get Started</span>
              <ArrowRight className="w-3.5 h-3.5 ml-1.5" />
            </Link>
          </Button>
        </div>

        {/* Mobile menu toggle */}
        <button
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          className="md:hidden p-2 rounded-lg text-slate-400 hover:text-white focus:outline-none"
          aria-label="Toggle navigation menu"
        >
          {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
        </button>
      </div>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="md:hidden border-b border-border bg-slate-950 px-4 pt-2 pb-6 space-y-3 animate-in slide-in-from-top-4 duration-200">
          <Link
            href="/about"
            onClick={() => setMobileMenuOpen(false)}
            className="block py-2 text-sm text-slate-300 hover:text-primary"
          >
            About Platform
          </Link>
          <Link
            href="/patient/conditions"
            onClick={() => setMobileMenuOpen(false)}
            className="block py-2 text-sm text-slate-300 hover:text-primary"
          >
            Condition Catalog
          </Link>
          <Link
            href="/accessibility"
            onClick={() => setMobileMenuOpen(false)}
            className="block py-2 text-sm text-slate-300 hover:text-primary"
          >
            Accessibility Center
          </Link>
          <Link
            href="/doctor/dashboard"
            onClick={() => setMobileMenuOpen(false)}
            className="block py-2 text-sm text-slate-300 hover:text-primary"
          >
            Doctor Workspace
          </Link>
          <Link
            href="/patient/dashboard"
            onClick={() => setMobileMenuOpen(false)}
            className="block py-2 text-sm text-slate-300 hover:text-primary"
          >
            Patient Workspace
          </Link>
          <div className="pt-3 border-t border-border flex flex-col gap-2">
            <Button asChild variant="outline" size="sm" className="w-full justify-center text-xs">
              <Link href="/login" onClick={() => setMobileMenuOpen(false)}>
                Sign In
              </Link>
            </Button>
            <Button asChild variant="default" size="sm" className="w-full justify-center text-xs">
              <Link href="/register" onClick={() => setMobileMenuOpen(false)}>
                Get Started
              </Link>
            </Button>
          </div>
        </div>
      )}
    </header>
  );
}

