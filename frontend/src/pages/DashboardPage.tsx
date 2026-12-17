import { useCallback, useEffect, useState } from "react";
import { ArrowRight, Award, Briefcase, Calendar, CheckSquare, Compass, FileBadge, Flame, FolderGit2, Users } from "lucide-react";
import { Link } from "react-router-dom";
import {
  ReadinessHistoryChart,
  SkillCoverageBarChart,
} from "../components/domain/CoverageChart";
import { DisclaimerBadge } from "../components/domain/DisclaimerBadge";
import { ExplainabilityPanel } from "../components/domain/ExplainabilityPanel";
import { AppShell } from "../components/layout/AppShell";
import { Badge } from "../components/ui/Badge";
import { Card } from "../components/ui/Card";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Skeleton } from "../components/ui/Skeleton";
import { ApiError, apiRequest } from "../lib/api";
import { useAuth } from "../lib/auth";
import type {
  GapAnalysis,
  MyAchievementsData,
  OpportunityApplicationItem,
  ProgressSnapshot,
  RoadmapResponse,
  SkillPassportData,
} from "../lib/types";

export function DashboardPage() {
  const { user, profile } = useAuth();
  const [analysis, setAnalysis] = useState<GapAnalysis | null>(null);
  const [roadmap, setRoadmap] = useState<RoadmapResponse | null>(null);
  const [history, setHistory] = useState<ProgressSnapshot[]>([]);
  const [passport, setPassport] = useState<SkillPassportData | null>(null);
  const [achievements, setAchievements] = useState<MyAchievementsData | null>(null);
  const [oppAppsCount, setOppAppsCount] = useState<number>(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [gapData, roadmapData, progressData, passData, achData, appRows] = await Promise.all([
        apiRequest<GapAnalysis>("/api/v1/analysis"),
        apiRequest<RoadmapResponse>("/api/v1/roadmap"),
        apiRequest<ProgressSnapshot[]>("/api/v1/progress"),
        apiRequest<SkillPassportData>("/api/v1/passport/me").catch(() => null),
        apiRequest<MyAchievementsData>("/api/v1/achievements/me").catch(() => null),
        apiRequest<OpportunityApplicationItem[]>("/api/v1/opportunities/my-applications").catch(() => []),
      ]);
      setAnalysis(gapData);
      setRoadmap(roadmapData);
      setHistory(progressData);
      setPassport(passData);
      setAchievements(achData);
      setOppAppsCount(Array.isArray(appRows) ? appRows.length : 0);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not load dashboard metrics.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const hasAnyAssessment =
    analysis !== null &&
    analysis.skills.some(
      (s) => s.claimed_level > 0 || s.has_project_url || s.has_completed_task || s.best_quiz_score !== null
    );

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-wide text-primary">
              Student Readiness Overview
            </p>
            <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">
              Welcome, {user?.full_name}
            </h1>
            <p className="mt-1 text-sm text-muted">
              {profile?.college ? `${profile.college} · ` : ""}
              {profile?.department ? `${profile.department} · ` : ""}
              Target:{" "}
              <strong className="font-medium text-ink">
                {analysis?.career_title || profile?.target_career_slug || "Unassigned"}
              </strong>
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Badge tone="primary">Weekly budget: {profile?.weekly_hours ?? 10} hrs</Badge>
            <Link
              to="/assess"
              className="inline-flex items-center gap-1.5 rounded-lg bg-primary px-3.5 py-2 text-xs font-medium text-white hover:bg-primary-hover"
            >
              Assess &amp; Prove Skills
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>
        </div>

        {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}

        {loading ? (
          <div className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Skeleton className="h-28" />
              <Skeleton className="h-28" />
              <Skeleton className="h-28" />
              <Skeleton className="h-28" />
            </div>
            <Skeleton className="h-72" />
          </div>
        ) : analysis && !hasAnyAssessment ? (
          <EmptyState
            icon={<CheckSquare className="h-8 w-8" />}
            title="Start by assessing your current skills"
            description="Your target career has been mapped. Self-rate your competencies, take verification quizzes, or attach project links to compute live readiness."
            action={
              <Link
                to="/assess"
                className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2.5 text-sm font-medium text-white hover:bg-primary-hover"
              >
                Open Skill Assessment
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            }
          />
        ) : analysis ? (
          <>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Card className="bg-surface">
                <p className="text-xs font-medium uppercase tracking-wide text-muted">
                  Claimed Readiness
                </p>
                <p className="mt-2 font-serif text-3xl font-semibold text-ink">
                  {analysis.claimed_coverage.toFixed(1)}%
                </p>
                <p className="mt-1 text-xs text-muted">Self-reported levels</p>
              </Card>

              <Card className="bg-surface">
                <p className="text-xs font-medium uppercase tracking-wide text-muted">
                  Evidenced Readiness
                </p>
                <p className="mt-2 font-serif text-3xl font-semibold text-primary">
                  {analysis.evidenced_coverage.toFixed(1)}%
                </p>
                <p className="mt-1 text-xs text-muted">Verified by quizzes, tasks &amp; URLs</p>
              </Card>

              <Card className="bg-surface">
                <p className="text-xs font-medium uppercase tracking-wide text-muted">
                  Roadmap Tasks
                </p>
                <p className="mt-2 font-serif text-3xl font-semibold text-ink">
                  {roadmap?.completed_tasks ?? 0}/{roadmap?.total_tasks ?? 0}
                </p>
                <p className="mt-1 text-xs text-muted">Completed learning milestones</p>
              </Card>

              <Card className="bg-surface">
                <p className="text-xs font-medium uppercase tracking-wide text-muted">
                  Remaining Gaps
                </p>
                <p className="mt-2 font-serif text-3xl font-semibold text-ink">
                  {analysis.prioritized_gaps.length}
                </p>
                <p className="mt-1 text-xs text-muted">{analysis.locked_count} locked by prereqs</p>
              </Card>
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <h2 className="font-serif text-xl font-semibold text-ink">
                  Claimed vs. Evidenced Coverage (Top Skills)
                </h2>
                <p className="mt-1 text-xs text-muted">
                  Light mint shows claimed proficiency; solid emerald shows evidence-weighted coverage.
                </p>
                <div className="mt-4">
                  <SkillCoverageBarChart skills={analysis.skills} />
                </div>
              </Card>

              <Card>
                <h2 className="font-serif text-xl font-semibold text-ink">
                  Progress History
                </h2>
                <p className="mt-1 text-xs text-muted">
                  Snapshots recorded after every assessment, quiz, project, or task completion.
                </p>
                <div className="mt-4">
                  {history.length > 0 ? (
                    <ReadinessHistoryChart history={history} />
                  ) : (
                    <div className="flex h-64 items-center justify-center rounded-lg border border-dashed border-border bg-surface p-6 text-center text-sm text-muted">
                      Complete a quiz, attach a project URL, or check off a roadmap task to chart
                      progress over time.
                    </div>
                  )}
                </div>
              </Card>
            </div>

            <section className="space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="font-serif text-2xl font-semibold text-ink">
                  Top Priority Gaps &amp; Explainability
                </h2>
                <Link
                  to="/roadmap"
                  className="inline-flex items-center gap-1.5 text-sm font-medium text-primary hover:underline"
                >
                  <Compass className="h-4 w-4" aria-hidden="true" />
                  Open Adaptive Roadmap
                </Link>
              </div>
              <div className="space-y-3">
                {analysis.prioritized_gaps.slice(0, 4).map((skill) => (
                  <Card key={skill.skill_slug} className="space-y-2.5">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-serif text-lg font-semibold text-ink">
                        {skill.skill_name}
                      </span>
                      <span className="font-mono text-xs text-muted">
                        effective {skill.effective_level}/{skill.required_level} · conf{" "}
                        {skill.confidence.toFixed(2)}
                      </span>
                    </div>
                    <ExplainabilityPanel skill={skill} />
                  </Card>
                ))}
              </div>
            </section>

            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <Link to="/passport" className="block">
                <Card className="h-full hover:border-primary/50 transition-colors">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium uppercase text-muted">Skill Passport</span>
                    <FileBadge className="h-4 w-4 text-primary" aria-hidden="true" />
                  </div>
                  <p className="mt-2 font-serif text-xl font-semibold text-ink">
                    {passport?.analytics.total_skills_assessed ?? 0} Skills ·{" "}
                    {passport?.analytics.certificates_earned ?? 0} Certs
                  </p>
                  <p className="mt-1 text-xs text-primary">Manage public portfolio →</p>
                </Card>
              </Link>

              <Link to="/achievements" className="block">
                <Card className="h-full hover:border-primary/50 transition-colors">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium uppercase text-muted">Points &amp; Streak</span>
                    <Flame className="h-4 w-4 text-primary" aria-hidden="true" />
                  </div>
                  <p className="mt-2 font-serif text-xl font-semibold text-ink">
                    {achievements?.total_points ?? 0} pts · {achievements?.current_streak ?? 0}d streak
                  </p>
                  <p className="mt-1 text-xs text-primary">
                    {achievements?.earned_achievements.length ?? 0} badges earned →
                  </p>
                </Card>
              </Link>

              <Link to="/opportunities" className="block">
                <Card className="h-full hover:border-primary/50 transition-colors">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium uppercase text-muted">Opportunities</span>
                    <Briefcase className="h-4 w-4 text-primary" aria-hidden="true" />
                  </div>
                  <p className="mt-2 font-serif text-xl font-semibold text-ink">
                    {oppAppsCount} Tracked
                  </p>
                  <p className="mt-1 text-xs text-primary">Explore internships &amp; hackathons →</p>
                </Card>
              </Link>

              <Link to="/teams" className="block">
                <Card className="h-full hover:border-primary/50 transition-colors">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-medium uppercase text-muted">Projects &amp; Teams</span>
                    <Users className="h-4 w-4 text-primary" aria-hidden="true" />
                  </div>
                  <p className="mt-2 font-serif text-xl font-semibold text-ink">
                    {passport?.projects.length ?? 0} Projects
                  </p>
                  <p className="mt-1 text-xs text-primary">Collaborate &amp; find mentors →</p>
                </Card>
              </Link>
            </div>

            <div className="flex flex-wrap gap-2 text-xs">
              <Link to="/career-intelligence" className="inline-flex items-center gap-1 rounded-full border border-primary/40 bg-primary-soft px-3 py-1.5 font-semibold text-primary hover:border-primary">
                Career Intelligence
              </Link>
              <Link to="/growth-analytics" className="inline-flex items-center gap-1 rounded-full border border-border bg-surface px-3 py-1.5 font-medium text-ink hover:border-primary">
                Growth Analytics
              </Link>
              <Link to="/learning-center" className="inline-flex items-center gap-1 rounded-full border border-border bg-surface px-3 py-1.5 font-medium text-ink hover:border-primary">
                Learning Library
              </Link>
              <Link to="/campus-connect" className="inline-flex items-center gap-1 rounded-full border border-border bg-surface px-3 py-1.5 font-medium text-ink hover:border-primary">
                Campus Connect
              </Link>
              <Link to="/projects" className="inline-flex items-center gap-1 rounded-full border border-border bg-surface px-3 py-1.5 font-medium text-ink hover:border-primary">
                <FolderGit2 className="h-3.5 w-3.5 text-primary" /> My Projects
              </Link>
              <Link to="/placement" className="inline-flex items-center gap-1 rounded-full border border-border bg-surface px-3 py-1.5 font-medium text-ink hover:border-primary">
                <Award className="h-3.5 w-3.5 text-primary" /> Placement Prep
              </Link>
              <Link to="/planner" className="inline-flex items-center gap-1 rounded-full border border-border bg-surface px-3 py-1.5 font-medium text-ink hover:border-primary">
                <Calendar className="h-3.5 w-3.5 text-primary" /> Smart Planner
              </Link>
              <Link to="/mentorship" className="inline-flex items-center gap-1 rounded-full border border-border bg-surface px-3 py-1.5 font-medium text-ink hover:border-primary">
                <Users className="h-3.5 w-3.5 text-primary" /> Peer Mentorship
              </Link>
            </div>

            <DisclaimerBadge text={analysis.disclaimer} />
          </>
        ) : null}
      </div>
    </AppShell>
  );
}
