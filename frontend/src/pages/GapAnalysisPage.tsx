import { useCallback, useEffect, useMemo, useState } from "react";
import { ArrowRight, CheckCircle2, Layers, Lock, TriangleAlert } from "lucide-react";
import { Link } from "react-router-dom";
import { DisclaimerBadge } from "../components/domain/DisclaimerBadge";
import { ExplainabilityPanel } from "../components/domain/ExplainabilityPanel";
import { AppShell } from "../components/layout/AppShell";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Skeleton } from "../components/ui/Skeleton";
import { ApiError, apiRequest } from "../lib/api";
import type { CareerSummary, GapAnalysis } from "../lib/types";

interface CareerGoalItem {
  career_slug: string;
  career_title: string;
  priority_rank: number;
  is_primary: boolean;
}

interface MultiCareerAnalysis {
  goals: CareerGoalItem[];
  analyses: GapAnalysis[];
  shared_competencies: Array<{
    skill_slug: string;
    skill_name: string;
    competency_family: string;
    career_slugs: string[];
    combined_priority_score: number;
    effective_level: number;
    max_required_level: number;
  }>;
  recommended_sequence: string[];
}

type FilterTab = "all" | "gaps" | "met" | "partial" | "missing" | "locked";

export function GapAnalysisPage() {
  const [analysis, setAnalysis] = useState<GapAnalysis | null>(null);
  const [careers, setCareers] = useState<CareerSummary[]>([]);
  const [selectedSlugs, setSelectedSlugs] = useState<string[]>([]);
  const [multiCareer, setMultiCareer] = useState<MultiCareerAnalysis | null>(null);
  const [savingGoals, setSavingGoals] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<FilterTab>("all");

  const loadAnalysis = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [data, careerRows, goalRows, multiRes] = await Promise.all([
        apiRequest<GapAnalysis>("/api/v1/analysis"),
        apiRequest<CareerSummary[]>("/api/v1/careers").catch(() => []),
        apiRequest<CareerGoalItem[]>("/api/v1/goals").catch(() => []),
        apiRequest<MultiCareerAnalysis>("/api/v1/analysis/multi-career").catch(() => null),
      ]);
      setAnalysis(data);
      if (Array.isArray(careerRows)) {
        setCareers(careerRows);
      }
      if (Array.isArray(goalRows)) {
        setSelectedSlugs(goalRows.map((g) => g.career_slug));
      }
      if (
        multiRes &&
        Array.isArray(multiRes.goals) &&
        Array.isArray(multiRes.shared_competencies)
      ) {
        setMultiCareer(multiRes);
      }
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not calculate gap analysis.");
    } finally {
      setLoading(false);
    }
  }, []);

  const toggleCareerGoal = (slug: string) => {
    setSelectedSlugs((prev) => {
      if (prev.includes(slug)) {
        return prev.length > 1 ? prev.filter((s) => s !== slug) : prev;
      }
      if (prev.length >= 3) return prev;
      return [...prev, slug];
    });
  };

  const handleSaveGoals = async () => {
    if (selectedSlugs.length === 0) return;
    setSavingGoals(true);
    setError(null);
    try {
      await apiRequest("/api/v1/goals", {
        method: "PUT",
        body: JSON.stringify({ career_slugs: selectedSlugs }),
      });
      await loadAnalysis();
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Failed to save career goals.");
    } finally {
      setSavingGoals(false);
    }
  };

  useEffect(() => {
    void loadAnalysis();
  }, [loadAnalysis]);

  const visibleSkills = useMemo(() => {
    if (!analysis) return [];
    switch (tab) {
      case "gaps":
        return analysis.prioritized_gaps;
      case "met":
        return analysis.skills.filter((s) => s.status === "met");
      case "partial":
        return analysis.skills.filter((s) => s.status === "partial");
      case "missing":
        return analysis.skills.filter((s) => s.status === "missing");
      case "locked":
        return analysis.skills.filter((s) => s.is_locked);
      default:
        return analysis.skills;
    }
  }, [analysis, tab]);

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-wide text-primary">
              Explainable Competency Engine
            </p>
            <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">Gap Analysis</h1>
            <p className="mt-1 text-sm text-muted">
              {analysis
                ? `Target track: ${analysis.career_title}`
                : "Separating self-reported confidence from verified engineering evidence."}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              to="/assess"
              className="rounded-lg border border-border bg-bg px-4 py-2 text-sm font-medium text-ink hover:bg-surface"
            >
              Update Assessments
            </Link>
            <Link
              to="/roadmap"
              className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-white hover:bg-primary-hover"
            >
              View Roadmap
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </div>
        </div>

        {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}

        {loading ? (
          <div className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-3">
              <Skeleton className="h-28" />
              <Skeleton className="h-28" />
              <Skeleton className="h-28" />
            </div>
            <Skeleton className="h-44" />
          </div>
        ) : analysis ? (
          <>
            <div className="grid gap-4 sm:grid-cols-3">
              <Card className="bg-surface">
                <p className="text-xs font-medium uppercase tracking-wide text-muted">
                  Claimed Coverage
                </p>
                <p className="mt-2 font-serif text-4xl font-semibold text-ink">
                  {analysis.claimed_coverage.toFixed(1)}%
                </p>
                <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-border">
                  <div
                    className="h-full rounded-full bg-primary-ring"
                    style={{ width: `${Math.min(100, analysis.claimed_coverage)}%` }}
                  />
                </div>
              </Card>

              <Card className="bg-surface">
                <p className="text-xs font-medium uppercase tracking-wide text-muted">
                  Evidenced Coverage
                </p>
                <p className="mt-2 font-serif text-4xl font-semibold text-primary">
                  {analysis.evidenced_coverage.toFixed(1)}%
                </p>
                <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-border">
                  <div
                    className="h-full rounded-full bg-accent-bright"
                    style={{ width: `${Math.min(100, analysis.evidenced_coverage)}%` }}
                  />
                </div>
              </Card>

              <Card className="bg-surface">
                <p className="text-xs font-medium uppercase tracking-wide text-muted">
                  Skill Breakdown
                </p>
                <div className="mt-3 flex flex-wrap gap-2">
                  <Badge tone="primary">{analysis.met_count} Met</Badge>
                  <Badge tone="warning">{analysis.partial_count} Partial</Badge>
                  <Badge tone="danger">{analysis.missing_count} Missing</Badge>
                  <Badge tone="locked">{analysis.locked_count} Locked</Badge>
                </div>
                <p className="mt-3 font-mono text-xs text-muted">
                  Claimed-vs-evidenced gap: {analysis.coverage_gap.toFixed(1)} pts
                </p>
              </Card>
            </div>

            <DisclaimerBadge text={analysis.disclaimer} />

            <div className="flex flex-wrap gap-2" role="tablist" aria-label="Skill filters">
              {(
                [
                  ["all", `All (${analysis.skills.length})`],
                  ["gaps", `Priority Gaps (${analysis.prioritized_gaps.length})`],
                  ["met", `Met (${analysis.met_count})`],
                  ["partial", `Partial (${analysis.partial_count})`],
                  ["missing", `Missing (${analysis.missing_count})`],
                  ["locked", `Locked (${analysis.locked_count})`],
                ] as [FilterTab, string][]
              ).map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  role="tab"
                  aria-selected={tab === key}
                  onClick={() => setTab(key)}
                  className={`rounded-full border px-3.5 py-1.5 text-xs font-medium transition-colors ${
                    tab === key
                      ? "border-primary bg-primary text-white"
                      : "border-border bg-bg text-muted hover:bg-surface hover:text-ink"
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            <div className="space-y-4">
              {visibleSkills.map((skill) => (
                <Card key={skill.skill_slug} className="space-y-3">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <h2 className="font-serif text-xl font-semibold text-ink">
                          {skill.skill_name}
                        </h2>
                        <Badge tone="neutral">{skill.category}</Badge>
                        {skill.status === "met" ? (
                          <Badge tone="primary">
                            <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                            Met
                          </Badge>
                        ) : skill.status === "partial" ? (
                          <Badge tone="warning">
                            <TriangleAlert className="h-3 w-3" aria-hidden="true" />
                            Partial
                          </Badge>
                        ) : (
                          <Badge tone="danger">Missing</Badge>
                        )}
                      </div>
                      {skill.lock_reason ? (
                        <p className="inline-flex items-center gap-1.5 text-xs text-muted">
                          <Lock className="h-3.5 w-3.5 text-locked" aria-hidden="true" />
                          <span>{skill.lock_reason}</span>
                        </p>
                      ) : null}
                    </div>

                    <div className="grid grid-cols-3 gap-3 text-right font-mono text-xs">
                      <div>
                        <span className="block text-muted">Claimed</span>
                        <span className="font-semibold text-ink">
                          {skill.claimed_level}/{skill.required_level}
                        </span>
                      </div>
                      <div>
                        <span className="block text-muted">Effective</span>
                        <span className="font-semibold text-primary">
                          {skill.effective_level}/{skill.required_level}
                        </span>
                      </div>
                      <div>
                        <span className="block text-muted">Confidence</span>
                        <span className="font-semibold text-ink">
                          {skill.confidence.toFixed(2)}
                        </span>
                      </div>
                    </div>
                  </div>

                  <ExplainabilityPanel skill={skill} />
                </Card>
              ))}
            </div>

            {careers.length > 0 ? (
              <Card className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <Layers className="h-4 w-4 text-primary" aria-hidden="true" />
                      <h2 className="font-serif text-xl font-semibold text-ink">
                        Multi-Career Goal Comparison (M15 · Max 3)
                      </h2>
                    </div>
                    <p className="mt-0.5 text-xs text-muted">
                      Select up to 3 careers to surface shared competencies and highest-leverage learning order.
                    </p>
                  </div>
                  <Button
                    type="button"
                    loading={savingGoals}
                    onClick={() => void handleSaveGoals()}
                  >
                    Compare Selected ({selectedSlugs.length}/3)
                  </Button>
                </div>

                <div className="flex flex-wrap gap-2">
                  {careers.map((c) => {
                    const active = selectedSlugs.includes(c.slug);
                    return (
                      <button
                        key={c.slug}
                        type="button"
                        onClick={() => toggleCareerGoal(c.slug)}
                        className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
                          active
                            ? "border-primary bg-primary-soft text-primary"
                            : "border-border bg-bg text-muted hover:bg-surface"
                        }`}
                      >
                        {c.title}
                      </button>
                    );
                  })}
                </div>

                {multiCareer ? (
                  <div className="space-y-3 border-t border-border pt-3">
                    <div className="grid gap-3 sm:grid-cols-3">
                      {multiCareer.analyses.map((a) => (
                        <div
                          key={a.career_slug}
                          className="rounded-lg border border-border bg-surface p-3"
                        >
                          <p className="text-xs font-medium text-ink">{a.career_title}</p>
                          <p className="mt-1 font-mono text-sm text-primary">
                            Evidenced {a.evidenced_coverage.toFixed(1)}% · Claimed{" "}
                            {a.claimed_coverage.toFixed(1)}%
                          </p>
                        </div>
                      ))}
                    </div>

                    {multiCareer.shared_competencies.length > 0 ? (
                      <div>
                        <p className="text-xs font-medium text-ink">
                          Shared Competencies Across Goals
                        </p>
                        <div className="mt-1.5 flex flex-wrap gap-2">
                          {multiCareer.shared_competencies.slice(0, 6).map((sc) => (
                            <Badge key={sc.skill_slug} tone="primary">
                              {sc.skill_name} ({sc.career_slugs.length} goals)
                            </Badge>
                          ))}
                        </div>
                      </div>
                    ) : null}
                  </div>
                ) : null}
              </Card>
            ) : null}
          </>
        ) : null}
      </div>
    </AppShell>
  );
}
