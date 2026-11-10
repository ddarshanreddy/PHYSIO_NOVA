import { Button } from "@/components/ui/button";
import { Activity, Cpu, Server } from "lucide-react";

export default function Home() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center p-8 bg-gradient-to-b from-slate-50 to-slate-100 dark:from-slate-950 dark:to-slate-900">
      <div className="max-w-3xl w-full text-center space-y-8">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs font-semibold bg-primary/10 text-primary border border-primary/20">
          <Activity className="w-4 h-4" />
          <span>System Initialized & Bootstrapped</span>
        </div>

        <div className="space-y-4">
          <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight text-foreground">
            PHYSIO<span className="text-primary">_NOVA</span>
          </h1>
          <p className="text-lg text-muted-foreground max-w-xl mx-auto">
            AI-powered physiotherapy rehabilitation and real-time posture analysis platform.
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-4 text-left">
          <div className="p-4 rounded-xl border bg-card shadow-sm space-y-2">
            <div className="flex items-center gap-2 text-primary font-semibold text-sm">
              <Activity className="w-4 h-4" />
              <span>Frontend Core</span>
            </div>
            <p className="text-xs text-muted-foreground">
              Next.js App Router, Tailwind CSS, Shadcn UI, Zustand & React Query ready.
            </p>
          </div>

          <div className="p-4 rounded-xl border bg-card shadow-sm space-y-2">
            <div className="flex items-center gap-2 text-primary font-semibold text-sm">
              <Server className="w-4 h-4" />
              <span>Backend Core</span>
            </div>
            <p className="text-xs text-muted-foreground">
              FastAPI, SQLAlchemy, Pydantic, Alembic, and JWT auth architecture ready.
            </p>
          </div>

          <div className="p-4 rounded-xl border bg-card shadow-sm space-y-2">
            <div className="flex items-center gap-2 text-primary font-semibold text-sm">
              <Cpu className="w-4 h-4" />
              <span>AI Engine</span>
            </div>
            <p className="text-xs text-muted-foreground">
              Computer vision pipeline with MediaPipe, OpenCV, and PyTorch structure ready.
            </p>
          </div>
        </div>

        <div className="flex justify-center gap-4 pt-4">
          <Button variant="default">Environment Ready</Button>
          <Button variant="outline">Docs & Architecture</Button>
        </div>
      </div>
    </main>
  );
}
