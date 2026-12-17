import { useEffect, useState } from "react";
import { ArrowRight, CheckCircle2, Lock, ShieldCheck, Sparkles } from "lucide-react";
import { Link } from "react-router-dom";
import { BrandMark } from "../components/layout/BrandMark";
import { Badge } from "../components/ui/Badge";
import { Card } from "../components/ui/Card";
import { useAuth } from "../lib/auth";

interface HealthResponse {
  status: string;
  database: string;
}

export function LandingPage() {
  const { user } = useAuth();
  const [health, setHealth] = useState<HealthResponse | null>(null);

  useEffect(() => {
    const base = import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") || "";
    const url = base ? `${base}/health` : "/health";
    fetch(url)
      .then((res) => res.json() as Promise<HealthResponse>)
      .then((data) => setHealth(data))
      .catch(() => setHealth({ status: "offline", database: "unreachable" }));
  }, []);

  return (
    <div className="min-h-screen bg-bg text-ink">
      <header className="border-b border-border bg-bg">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
          <BrandMark to="/" />
          <div className="flex items-center gap-3">
            {user ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-white hover:bg-primary-hover"
              >
                Open Dashboard
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="rounded-lg border border-border bg-bg px-4 py-2 text-sm font-medium text-ink hover:bg-surface"
                >
                  Sign in
                </Link>
                <Link
                  to="/register"
                  className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-white hover:bg-primary-hover"
                >
                  Get Started
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-12 sm:px-6 sm:py-16">
        <div className="grid items-start gap-10 lg:grid-cols-12">
          <div className="space-y-6 lg:col-span-7">
            <Badge tone="primary">
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              Deterministic Competency Engine · Zero AI Guesswork
            </Badge>
            <h1 className="font-serif text-4xl font-semibold tracking-tight text-ink sm:text-5xl">
              From Classroom Learning to Career Readiness.
            </h1>
            <p className="max-w-prose text-base text-muted">
              Stop guessing whether tutorials and coursework add up to job readiness. Pick a
              target role, rate your skills, back them up with quizzes and projects, and follow
              a prerequisite-aware roadmap that explains every single number.
            </p>
            <div className="flex flex-wrap items-center gap-3">
              <Link
                to={user ? "/dashboard" : "/register"}
                className="inline-flex items-center gap-2 rounded-lg bg-primary px-5 py-3 text-sm font-medium text-white hover:bg-primary-hover"
              >
                {user ? "Go to Your Dashboard" : "Create Student Account"}
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link
                to="/login"
                className="inline-flex items-center gap-2 rounded-lg border border-border bg-bg px-5 py-3 text-sm font-medium text-ink hover:bg-surface"
              >
                Sign in to Continue
              </Link>
            </div>
            {health ? (
              <p className="font-mono text-xs text-muted">
                System status: <span className="text-primary">{health.status}</span> · db{" "}
                {health.database}
              </p>
            ) : null}
          </div>

          <Card className="bg-surface lg:col-span-5">
            <div className="mb-4 flex justify-center rounded-lg border border-border bg-white p-3">
              <img
                src="/campus360-banner.png"
                alt="CAMPUS 360 — Learn, Plan, Grow"
                className="max-h-40 w-auto object-contain"
              />
            </div>
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs uppercase tracking-wide text-muted">
                Illustrative Example · Embedded Systems
              </span>
              <Badge tone="neutral">Demo preview</Badge>
            </div>
            <div className="mt-5 space-y-4 rounded-lg border border-border bg-bg p-4">
              <div className="flex items-baseline justify-between">
                <span className="text-sm font-medium text-ink">
                  Evidence-based skill coverage
                </span>
                <span className="font-serif text-3xl font-semibold text-primary">42%</span>
              </div>
              <div className="space-y-1.5">
                <div className="h-2.5 w-full overflow-hidden rounded-full bg-border">
                  <div className="h-full w-[42%] rounded-full bg-accent-bright" />
                </div>
                <div className="flex items-center justify-between font-mono text-xs text-muted">
                  <span>claimed: 74%</span>
                  <span>gap: 32 pts</span>
                </div>
              </div>
              <div className="space-y-2 border-t border-border pt-3 text-xs text-muted">
                <div className="flex items-center gap-2">
                  <CheckCircle2 className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
                  <span>Embedded C · Quiz passed (85%) · confidence 0.80</span>
                </div>
                <div className="flex items-center gap-2">
                  <Lock className="h-3.5 w-3.5 text-locked" aria-hidden="true" />
                  <span>CAN Bus Protocol locked · Needs Embedded C level 2</span>
                </div>
              </div>
            </div>
          </Card>
        </div>

        <section className="mt-16 grid gap-6 md:grid-cols-3">
          <Card className="bg-surface">
            <p className="font-mono text-xs text-primary">01 · ASSESS</p>
            <h2 className="mt-2 font-serif text-xl font-semibold text-ink">
              Claimed vs. Evidenced
            </h2>
            <p className="mt-2 text-sm text-muted">
              Self-rating starts at 0.3 confidence. Completing tasks, passing quizzes, and
              attaching projects earn up to 1.0 confidence.
            </p>
          </Card>
          <Card className="bg-surface">
            <p className="font-mono text-xs text-primary">02 · EXPLAIN</p>
            <h2 className="mt-2 font-serif text-xl font-semibold text-ink">
              Transparent Gap Math
            </h2>
            <p className="mt-2 text-sm text-muted">
              Every priority score shows exact weights, effective levels, and downstream
              dependents — never an opaque black-box score.
            </p>
          </Card>
          <Card className="bg-surface">
            <p className="font-mono text-xs text-primary">03 · ADAPT</p>
            <h2 className="mt-2 font-serif text-xl font-semibold text-ink">
              Prerequisite-Aware Roadmap
            </h2>
            <p className="mt-2 text-sm text-muted">
              Advanced competencies unlock automatically as you prove foundational skills,
              recalculating your plan on every milestone.
            </p>
          </Card>
        </section>

        <div className="mt-10 flex items-center gap-2 text-xs text-muted">
          <Sparkles className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
          <span>
            Note: CAMPUS 360 reports deterministic evidence-based skill coverage, not an
            employment probability.
          </span>
        </div>
      </main>
    </div>
  );
}
