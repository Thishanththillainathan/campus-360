import { useCallback, useEffect, useState } from "react";
import { Award, BarChart3, CheckCircle2, Flame, FolderGit2, TrendingUp } from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AppShell } from "../../components/layout/AppShell";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { ErrorBanner } from "../../components/ui/ErrorBanner";
import { Skeleton } from "../../components/ui/Skeleton";
import { ApiError, apiRequest } from "../../lib/api";

interface GrowthAnalyticsData {
  period: "weekly" | "monthly";
  summary: {
    total_points: number;
    current_streak: number;
    longest_streak: number;
    last_activity_date: string | null;
    achievements_earned: number;
    projects_count: number;
    approved_evidences_count: number;
    verified_certificates_count: number;
  };
  period_comparison: {
    window_days: number;
    points_current: number;
    points_previous: number;
    points_delta: number;
    assessments_current: number;
    assessments_previous: number;
    assessments_delta: number;
  };
  skill_growth_timeline: Array<{
    date: string;
    evidenced_coverage: number;
    claimed_coverage: number;
    trigger: string;
  }>;
  readiness_timeline: Array<{
    date: string;
    total_score: number;
    trigger: string;
  }>;
  assessment_trends: Array<{
    date: string;
    skill_name: string;
    score: number;
    passed: boolean;
    kind: string;
  }>;
  achievement_history: Array<{
    name: string;
    category: string;
    points: number;
    earned_at: string;
  }>;
  opportunity_analytics: {
    bookmarked: number;
    applications_total: number;
    by_status: Record<string, number>;
  };
  placement_progress: {
    mock_tests_completed: number;
    best_mock_score: number;
    coding_problems_logged: number;
    prep_tasks_completed: number;
    prep_tasks_total: number;
    mock_interviews_count: number;
  };
  goal_and_task_stats: {
    goals_total: number;
    goals_completed: number;
    milestones_total: number;
    milestones_completed: number;
    tasks_total: number;
    tasks_completed: number;
    tasks_overdue: number;
    task_completion_rate: number;
  };
}

export function GrowthAnalyticsPage() {
  const [period, setPeriod] = useState<"weekly" | "monthly">("weekly");
  const [data, setData] = useState<GrowthAnalyticsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<GrowthAnalyticsData>(
        `/api/v1/growth-analytics/me?period=${period}`
      );
      setData(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load growth analytics.");
    } finally {
      setLoading(false);
    }
  }, [period]);

  useEffect(() => {
    void loadAnalytics();
  }, [loadAnalytics]);

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-brand-primary" />
              <h1 className="font-display text-2xl font-bold text-slate-900">
                Student Growth Analytics
              </h1>
            </div>
            <p className="mt-1 text-sm text-slate-600">
              Persisted growth metrics across competencies, assessments, projects, placements, opportunities, and goals.
            </p>
          </div>
          <div className="flex rounded-xl border border-slate-200 bg-white p-1">
            {(["weekly", "monthly"] as const).map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => setPeriod(p)}
                className={`rounded-lg px-4 py-1.5 text-xs font-semibold capitalize transition ${
                  period === p ? "bg-brand-primary text-white" : "text-slate-600 hover:bg-slate-100"
                }`}
              >
                {p} Report
              </button>
            ))}
          </div>
        </div>

        {error && <ErrorBanner message={error} />}

        {loading || !data ? (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
            <Skeleton className="h-28" />
            <Skeleton className="h-28" />
            <Skeleton className="h-28" />
            <Skeleton className="h-28" />
          </div>
        ) : (
          <>
            {/* Top KPI Cards */}
            <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
              <Card className="p-4">
                <div className="flex items-center justify-between text-xs text-slate-500">
                  <span>Points Earned</span>
                  <Award className="h-4 w-4 text-amber-500" />
                </div>
                <p className="mt-2 font-mono text-2xl font-bold text-slate-900">
                  {data.summary.total_points}
                </p>
                <p className="mt-1 text-xs text-slate-600">
                  Last {data.period_comparison.window_days}d: +{data.period_comparison.points_current} (
                  {data.period_comparison.points_delta >= 0 ? "+" : ""}
                  {data.period_comparison.points_delta} vs prev)
                </p>
              </Card>

              <Card className="p-4">
                <div className="flex items-center justify-between text-xs text-slate-500">
                  <span>Learning Streak</span>
                  <Flame className="h-4 w-4 text-orange-500" />
                </div>
                <p className="mt-2 font-mono text-2xl font-bold text-slate-900">
                  {data.summary.current_streak}d
                </p>
                <p className="mt-1 text-xs text-slate-600">
                  Longest streak: {data.summary.longest_streak} days
                </p>
              </Card>

              <Card className="p-4">
                <div className="flex items-center justify-between text-xs text-slate-500">
                  <span>Verified Evidence</span>
                  <FolderGit2 className="h-4 w-4 text-brand-primary" />
                </div>
                <p className="mt-2 font-mono text-2xl font-bold text-slate-900">
                  {data.summary.approved_evidences_count + data.summary.verified_certificates_count}
                </p>
                <p className="mt-1 text-xs text-slate-600">
                  {data.summary.approved_evidences_count} project · {data.summary.verified_certificates_count} certs
                </p>
              </Card>

              <Card className="p-4">
                <div className="flex items-center justify-between text-xs text-slate-500">
                  <span>Goal & Task Rate</span>
                  <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                </div>
                <p className="mt-2 font-mono text-2xl font-bold text-slate-900">
                  {data.goal_and_task_stats.task_completion_rate}%
                </p>
                <p className="mt-1 text-xs text-slate-600">
                  {data.goal_and_task_stats.tasks_completed}/{data.goal_and_task_stats.tasks_total} tasks ·{" "}
                  {data.goal_and_task_stats.tasks_overdue} overdue
                </p>
              </Card>
            </div>

            {/* Skill & Readiness Timeline */}
            <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
              <Card className="p-5">
                <h2 className="font-display text-base font-bold text-slate-900">
                  Skill Coverage Growth Timeline
                </h2>
                {data.skill_growth_timeline.length > 0 ? (
                  <div className="mt-4 h-56 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <AreaChart
                        data={data.skill_growth_timeline.map((r) => ({
                          date: new Date(r.date).toLocaleDateString(),
                          evidenced: r.evidenced_coverage,
                          claimed: r.claimed_coverage,
                        }))}
                      >
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                        <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Area
                          type="monotone"
                          dataKey="evidenced"
                          name="Evidenced %"
                          stroke="#2563eb"
                          fill="#dbeafe"
                        />
                        <Area
                          type="monotone"
                          dataKey="claimed"
                          name="Claimed %"
                          stroke="#94a3b8"
                          fill="#f1f5f9"
                        />
                      </AreaChart>
                    </ResponsiveContainer>
                  </div>
                ) : (
                  <p className="mt-6 text-sm text-slate-500">
                    No persisted skill growth snapshots yet. Complete a skill quiz or roadmap task to start tracking.
                  </p>
                )}
              </Card>

              <Card className="p-5">
                <h2 className="font-display text-base font-bold text-slate-900">
                  Recent Assessment Performance
                </h2>
                {data.assessment_trends.length > 0 ? (
                  <div className="mt-4 max-h-56 space-y-2 overflow-y-auto pr-1">
                    {data.assessment_trends.slice(-10).reverse().map((a, idx) => (
                      <div
                        key={idx}
                        className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-xs"
                      >
                        <div>
                          <p className="font-semibold text-slate-900">{a.skill_name}</p>
                          <p className="text-slate-500">
                            {a.kind.replace("_", " ")} · {new Date(a.date).toLocaleDateString()}
                          </p>
                        </div>
                        <Badge tone={a.passed ? "primary" : "warning"}>
                          {a.score.toFixed(0)}% {a.passed ? "Passed" : "Review"}
                        </Badge>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="mt-6 text-sm text-slate-500">
                    No quiz or discipline assessment attempts recorded yet.
                  </p>
                )}
              </Card>
            </div>

            {/* Placement, Opportunities & Achievements Summary */}
            <div className="grid grid-cols-1 gap-5 md:grid-cols-3">
              <Card className="p-5">
                <h3 className="flex items-center gap-1.5 font-display text-sm font-bold text-slate-900">
                  <BarChart3 className="h-4 w-4 text-brand-primary" /> Placement Preparation
                </h3>
                <ul className="mt-3 space-y-2 text-xs text-slate-700">
                  <li className="flex justify-between">
                    <span>Mock Tests Completed</span>
                    <strong>{data.placement_progress.mock_tests_completed}</strong>
                  </li>
                  <li className="flex justify-between">
                    <span>Best Mock Score</span>
                    <strong>{data.placement_progress.best_mock_score.toFixed(1)}%</strong>
                  </li>
                  <li className="flex justify-between">
                    <span>Coding Problems Logged</span>
                    <strong>{data.placement_progress.coding_problems_logged}</strong>
                  </li>
                  <li className="flex justify-between">
                    <span>Mock Interviews Scheduled</span>
                    <strong>{data.placement_progress.mock_interviews_count}</strong>
                  </li>
                  <li className="flex justify-between">
                    <span>Prep Checklist</span>
                    <strong>
                      {data.placement_progress.prep_tasks_completed}/{data.placement_progress.prep_tasks_total}
                    </strong>
                  </li>
                </ul>
              </Card>

              <Card className="p-5">
                <h3 className="font-display text-sm font-bold text-slate-900">
                  Opportunity Pipeline
                </h3>
                <div className="mt-3 space-y-2 text-xs text-slate-700">
                  <div className="flex justify-between">
                    <span>Bookmarked Opportunities</span>
                    <strong>{data.opportunity_analytics.bookmarked}</strong>
                  </div>
                  <div className="flex justify-between">
                    <span>Tracked Applications</span>
                    <strong>{data.opportunity_analytics.applications_total}</strong>
                  </div>
                  <div className="flex flex-wrap gap-1.5 pt-2">
                    {Object.entries(data.opportunity_analytics.by_status).map(([st, cnt]) => (
                      <Badge key={st} tone="neutral">
                        {st}: {cnt}
                      </Badge>
                    ))}
                    {Object.keys(data.opportunity_analytics.by_status).length === 0 && (
                      <span className="text-slate-500">No applications tracked yet.</span>
                    )}
                  </div>
                </div>
              </Card>

              <Card className="p-5">
                <h3 className="font-display text-sm font-bold text-slate-900">
                  Earned Achievements ({data.summary.achievements_earned})
                </h3>
                <div className="mt-3 space-y-2 text-xs">
                  {data.achievement_history.length > 0 ? (
                    data.achievement_history.slice(0, 5).map((ach, i) => (
                      <div key={i} className="flex items-center justify-between rounded-lg bg-slate-50 px-2.5 py-1.5">
                        <span className="font-medium text-slate-800">{ach.name}</span>
                        <Badge tone="primary">+{ach.points} pts</Badge>
                      </div>
                    ))
                  ) : (
                    <p className="text-slate-500">No badges earned yet.</p>
                  )}
                </div>
              </Card>
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
}
