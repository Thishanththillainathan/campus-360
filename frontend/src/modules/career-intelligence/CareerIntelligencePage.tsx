import { useCallback, useEffect, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  BookOpen,
  CalendarPlus,
  CheckCircle2,
  Compass,
  Lock,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import { Link } from "react-router-dom";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { DisclaimerBadge } from "../../components/domain/DisclaimerBadge";
import { AppShell } from "../../components/layout/AppShell";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/EmptyState";
import { ErrorBanner } from "../../components/ui/ErrorBanner";
import { Skeleton } from "../../components/ui/Skeleton";
import { ApiError, apiRequest } from "../../lib/api";

interface ReadinessComponent {
  key: string;
  label: string;
  raw_score: number;
  weight: number;
  weighted_contribution: number;
  explanation: string;
}

interface GapSkillItem {
  skill_slug: string;
  skill_name: string;
  category: string;
  required_level: number;
  claimed_level: number;
  effective_level: number;
  gap: number;
  status: "met" | "partial" | "missing";
  is_locked: boolean;
  lock_reason: string | null;
  priority_score: number;
  confidence: number;
  explanation: string;
  recommended_resources: Array<{
    id: string;
    title: string;
    resource_type: string;
    url: string;
    provider: string;
    estimated_minutes: number;
  }>;
  in_planner: boolean;
}

interface CareerIntelligencePayload {
  career_slug: string;
  career_title: string;
  readiness_score: number;
  readiness_tier: string;
  formula_summary: string;
  claimed_coverage: number;
  evidenced_coverage: number;
  verification_gap: number;
  met_count: number;
  weak_count: number;
  missing_count: number;
  locked_count: number;
  components: ReadinessComponent[];
  skills: GapSkillItem[];
  recommended_activities: Array<{
    skill_slug: string;
    skill_name: string;
    action: string;
    priority_score: number;
    in_planner: boolean;
  }>;
  history: Array<{
    id: string;
    total_score: number;
    trigger_source: string;
    created_at: string;
  }>;
  disclaimer: string;
}

type GapFilter = "all" | "missing" | "partial" | "met" | "locked";

export function CareerIntelligencePage() {
  const [data, setData] = useState<CareerIntelligencePayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [recalculating, setRecalculating] = useState(false);
  const [addingSlug, setAddingSlug] = useState<string | null>(null);
  const [filter, setFilter] = useState<GapFilter>("all");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<CareerIntelligencePayload>("/api/v1/career-intelligence/me");
      setData(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load Career Intelligence.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleRecalculate = async () => {
    setRecalculating(true);
    setError(null);
    setNotice(null);
    try {
      const res = await apiRequest<CareerIntelligencePayload>(
        "/api/v1/career-intelligence/recalculate",
        { method: "POST" }
      );
      setData(res);
      setNotice("Career Readiness snapshot recalculated and persisted.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to recalculate readiness.");
    } finally {
      setRecalculating(false);
    }
  };

  const handleAddToPlanner = async (skillSlug: string) => {
    setAddingSlug(skillSlug);
    setError(null);
    setNotice(null);
    try {
      const res = await apiRequest<{ title: string; already_exists: boolean }>(
        `/api/v1/career-intelligence/gaps/${encodeURIComponent(skillSlug)}/add-to-planner`,
        { method: "POST" }
      );
      setNotice(
        res.already_exists
          ? `Already in your Smart Planner: ${res.title}`
          : `Added to Smart Planner: ${res.title}`
      );
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create planner task.");
    } finally {
      setAddingSlug(null);
    }
  };

  const filteredSkills = (data?.skills ?? []).filter((s) => {
    if (filter === "all") return true;
    if (filter === "locked") return s.is_locked;
    return s.status === filter;
  });

  const tierTone =
    !data
      ? "neutral"
      : data.readiness_score >= 65
      ? "primary"
      : data.readiness_score >= 40
      ? "warning"
      : "danger";

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="flex items-center gap-2">
              <Compass className="h-5 w-5 text-brand-primary" />
              <h1 className="font-display text-2xl font-bold text-slate-900">
                Career Intelligence & Readiness
              </h1>
            </div>
            <p className="mt-1 text-sm text-slate-600">
              Transparent, deterministic readiness scoring, verified vs. claimed gaps, and planner-linked roadmaps.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button variant="secondary" onClick={handleRecalculate} disabled={recalculating || loading}>
              <RefreshCw className={`mr-1.5 h-4 w-4 ${recalculating ? "animate-spin" : ""}`} />
              {recalculating ? "Recalculating..." : "Recalculate Snapshot"}
            </Button>
            <Link to="/gaps">
              <Button variant="secondary">
                Multi-Career Gaps <ArrowRight className="ml-1.5 h-4 w-4" />
              </Button>
            </Link>
          </div>
        </div>

        {error && <ErrorBanner message={error} />}
        {notice && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800">
            {notice}
          </div>
        )}

        {loading ? (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <Skeleton className="h-44" />
            <Skeleton className="h-44 md:col-span-2" />
          </div>
        ) : !data ? (
          <EmptyState
            icon={<Compass className="h-8 w-8 text-slate-400" />}
            title="Select a target career first"
            description="Choose a career path in Profile or Careers Explorer to compute your Career Readiness Score and skill gaps."
            action={
              <Link to="/profile">
                <Button>Set Target Career</Button>
              </Link>
            }
          />
        ) : (
          <>
            {/* Score Overview + Formula Card */}
            <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
              <Card className="p-6">
                <div className="flex items-start justify-between">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                      Target Career
                    </p>
                    <h2 className="mt-1 font-display text-lg font-bold text-slate-900">
                      {data.career_title}
                    </h2>
                  </div>
                  <Badge tone={tierTone}>{data.readiness_tier}</Badge>
                </div>

                <div className="mt-5 flex items-baseline gap-2">
                  <span className="font-mono text-4xl font-bold text-slate-900">
                    {data.readiness_score.toFixed(1)}%
                  </span>
                  <span className="text-xs text-slate-500">Deterministic Score</span>
                </div>

                <div className="mt-4 grid grid-cols-2 gap-2 text-xs">
                  <div className="rounded-lg bg-slate-50 p-2.5">
                    <span className="text-slate-500">Evidenced Skills</span>
                    <p className="mt-0.5 font-mono font-bold text-slate-900">
                      {data.evidenced_coverage.toFixed(1)}%
                    </p>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2.5">
                    <span className="text-slate-500">Self-Claimed</span>
                    <p className="mt-0.5 font-mono font-bold text-slate-900">
                      {data.claimed_coverage.toFixed(1)}%
                    </p>
                  </div>
                </div>

                <p className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-[11px] text-slate-600">
                  <strong>Formula:</strong> {data.formula_summary}
                </p>
                <div className="mt-3">
                  <DisclaimerBadge text={data.disclaimer} />
                </div>
              </Card>

              {/* 6-Dimension Breakdown */}
              <Card className="p-6 lg:col-span-2">
                <div className="flex items-center justify-between">
                  <h3 className="font-display text-base font-bold text-slate-900">
                    Readiness Score Breakdown
                  </h3>
                  <div className="flex gap-2 text-xs">
                    <Badge tone="primary">{data.met_count} Met</Badge>
                    <Badge tone="warning">{data.weak_count} Weak</Badge>
                    <Badge tone="danger">{data.missing_count} Missing</Badge>
                  </div>
                </div>
                <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
                  {data.components.map((comp) => (
                    <div
                      key={comp.key}
                      className="rounded-xl border border-slate-200 bg-white p-3.5"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-semibold text-slate-900">{comp.label}</span>
                        <span className="font-mono text-xs font-bold text-brand-primary">
                          +{comp.weighted_contribution.toFixed(1)} pts ({(comp.weight * 100).toFixed(0)}%)
                        </span>
                      </div>
                      <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-100">
                        <div
                          className="h-full rounded-full bg-brand-primary transition-all"
                          style={{ width: `${Math.min(100, Math.max(0, comp.raw_score))}%` }}
                        />
                      </div>
                      <p className="mt-2 text-xs text-slate-600">{comp.explanation}</p>
                    </div>
                  ))}
                </div>
              </Card>
            </div>

            {/* Readiness History Chart */}
            <Card className="p-6">
              <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <h3 className="font-display text-base font-bold text-slate-900">
                    Career Readiness Progress History
                  </h3>
                  <p className="text-xs text-slate-500">
                    Snapshots automatically recorded whenever assessments, projects, certificates, or placement tests change.
                  </p>
                </div>
              </div>
              {data.history.length > 0 ? (
                <div className="mt-4 h-56 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart
                      data={data.history.map((h) => ({
                        date: new Date(h.created_at).toLocaleDateString(),
                        score: h.total_score,
                        trigger: h.trigger_source,
                      }))}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Line
                        type="monotone"
                        dataKey="score"
                        name="Readiness %"
                        stroke="#2563eb"
                        strokeWidth={2.5}
                        dot={{ r: 4 }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <p className="mt-4 text-sm text-slate-500">
                  No snapshots recorded yet. Click Recalculate Snapshot to save your baseline.
                </p>
              )}
            </Card>

            {/* Career Gap Analyzer */}
            <Card className="p-6">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <h3 className="font-display text-base font-bold text-slate-900">
                    Career Gap Analyzer & Recommended Actions
                  </h3>
                  <p className="text-xs text-slate-500">
                    Compare target career requirements against verified levels and sync gap actions straight to your Smart Planner.
                  </p>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {(["all", "missing", "partial", "met", "locked"] as GapFilter[]).map((key) => (
                    <button
                      key={key}
                      type="button"
                      onClick={() => setFilter(key)}
                      className={`rounded-lg px-3 py-1.5 text-xs font-medium capitalize transition ${
                        filter === key
                          ? "bg-brand-primary text-white"
                          : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                      }`}
                    >
                      {key === "partial" ? "Weak" : key}
                    </button>
                  ))}
                </div>
              </div>

              <div className="mt-4 space-y-3">
                {filteredSkills.map((sk) => (
                  <div
                    key={sk.skill_slug}
                    className="rounded-xl border border-slate-200 bg-slate-50/50 p-4"
                  >
                    <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-semibold text-slate-900">{sk.skill_name}</span>
                          <Badge tone="neutral">{sk.category}</Badge>
                          {sk.status === "met" && (
                            <Badge tone="primary">
                              <CheckCircle2 className="mr-1 inline h-3 w-3" /> Target Met
                            </Badge>
                          )}
                          {sk.status === "partial" && (
                            <Badge tone="warning">Weak (Gap: {sk.gap})</Badge>
                          )}
                          {sk.status === "missing" && (
                            <Badge tone="danger">
                              <AlertTriangle className="mr-1 inline h-3 w-3" /> Missing (Gap: {sk.gap})
                            </Badge>
                          )}
                          {sk.is_locked && (
                            <Badge tone="locked">
                              <Lock className="mr-1 inline h-3 w-3" /> Prerequisite Locked
                            </Badge>
                          )}
                        </div>
                        <p className="mt-1.5 text-xs text-slate-600">
                          Required: L{sk.required_level} · Verified: L{sk.effective_level} · Self-Claimed: L{sk.claimed_level}
                        </p>
                        <p className="mt-1 text-xs text-slate-700">{sk.explanation}</p>
                        {sk.lock_reason && (
                          <p className="mt-1 text-xs font-medium text-amber-700">{sk.lock_reason}</p>
                        )}
                      </div>

                      <div className="flex shrink-0 flex-wrap gap-2">
                        {sk.status !== "met" && (
                          <Button
                            className="px-3 py-1.5 text-xs"
                            variant={sk.in_planner ? "secondary" : "primary"}
                            onClick={() => handleAddToPlanner(sk.skill_slug)}
                            disabled={addingSlug === sk.skill_slug}
                          >
                            <CalendarPlus className="mr-1.5 h-3.5 w-3.5" />
                            {sk.in_planner ? "In Planner" : "Add to Planner"}
                          </Button>
                        )}
                        <Link to="/assess">
                          <Button className="px-3 py-1.5 text-xs" variant="secondary">
                            <ShieldCheck className="mr-1.5 h-3.5 w-3.5" /> Verify Skill
                          </Button>
                        </Link>
                      </div>
                    </div>

                    {sk.recommended_resources.length > 0 && (
                      <div className="mt-3 border-t border-slate-200 pt-2.5">
                        <p className="mb-1.5 flex items-center gap-1 text-[11px] font-semibold uppercase text-slate-500">
                          <BookOpen className="h-3.5 w-3.5" /> Linked Learning Resources
                        </p>
                        <div className="flex flex-wrap gap-2">
                          {sk.recommended_resources.map((r) => (
                            <a
                              key={r.id}
                              href={r.url}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs text-slate-700 hover:border-brand-primary hover:text-brand-primary"
                            >
                              {r.title} ({r.estimated_minutes}m)
                            </a>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </Card>
          </>
        )}
      </div>
    </AppShell>
  );
}
