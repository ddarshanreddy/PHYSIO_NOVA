"use client";

import React from "react";
import {
  Dialog,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { ShieldCheck, Lock, EyeOff } from "lucide-react";

interface PrivacyNoticeModalProps {
  open: boolean;
  onAccept: () => void;
  onDecline: () => void;
}

export function PrivacyNoticeModal({ open, onAccept, onDecline }: PrivacyNoticeModalProps) {
  return (
    <Dialog open={open} onOpenChange={(val) => !val && onDecline()}>
      <DialogHeader>
        <div className="flex items-center gap-2 mb-2 text-primary">
          <ShieldCheck className="w-5 h-5" />
          <DialogTitle>Patient Privacy & Camera Consent</DialogTitle>
        </div>
        <DialogDescription>
          PHYSIO_NOVA uses your webcam exclusively to detect 33 skeletal landmarks in real time for
          posture and repetition monitoring.
        </DialogDescription>
      </DialogHeader>

      <div className="space-y-3 py-3 text-xs text-slate-300">
        <div className="flex items-start gap-2.5 p-2.5 rounded-lg bg-slate-800/60 border border-slate-700/60">
          <EyeOff className="w-4 h-4 text-emerald-400 shrink-0 mt-0.5" />
          <div>
            <p className="font-semibold text-slate-100">No Raw Video Storage</p>
            <p className="text-muted-foreground text-[11px] mt-0.5">
              Raw video frames are processed on-device and are never uploaded or permanently stored
              on external cloud servers.
            </p>
          </div>
        </div>

        <div className="flex items-start gap-2.5 p-2.5 rounded-lg bg-slate-800/60 border border-slate-700/60">
          <Lock className="w-4 h-4 text-primary shrink-0 mt-0.5" />
          <div>
            <p className="font-semibold text-slate-100">Biomechanical Telemetry Only</p>
            <p className="text-muted-foreground text-[11px] mt-0.5">
              Only numerical metrics (joint angles, repetition count, posture deviation scores) are
              transmitted to your assigned physiotherapist.
            </p>
          </div>
        </div>
      </div>

      <DialogFooter>
        <Button variant="outline" size="sm" onClick={onDecline}>
          Decline & Return
        </Button>
        <Button variant="default" size="sm" onClick={onAccept} className="shadow-md shadow-primary/20">
          I Understand & Enable Camera
        </Button>
      </DialogFooter>
    </Dialog>
  );
}

