import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Bookmark, BookOpen, CheckCircle2, ExternalLink, Plus, Search, ShieldCheck } from "lucide-react";
import { Link } from "react-router-dom";
import { AppShell } from "../../components/layout/AppShell";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { ErrorBanner } from "../../components/ui/ErrorBanner";
import { Input } from "../../components/ui/Input";
import { Skeleton } from "../../components/ui/Skeleton";
import { ApiError, apiRequest } from "../../lib/api";

interface ResourceItem {
  id: string;
  title: string;
  resource_type: string;
  url: string;
  provider: string;
  difficulty: string;
  estimated_minutes: number;
  description: string;
  skill_slug: string | null;
  skill_name: string | null;
  is_bookmarked: boolean;
}

interface MilestoneItem {
  id: string;
  title: string;
  skill_slug: string | null;
  skill_name: string | null;
  career_slug: string | null;
  target_date: string | null;
  status: "pending" | "in_progress" | "completed";
  verified_by_assessment: boolean;
  credential_id: string | null;
}

interface ProgressReport {
  roadmap_tasks_total: number;
  roadmap_tasks_completed: number;
  milestones_total: number;
  milestones_completed: number;
  milestones_verified: number;
  bookmarked_resources_count: number;
  passed_skill_quizzes_count: number;
  tracked_skills_count: number;
  due_revisions_count: number;
}

export function LearningCenterPage() {
  const [tab, setTab] = useState<"library" | "milestones" | "report">("library");
  const [resources, setResources] = useState<ResourceItem[]>([]);
  const [milestones, setMilestones] = useState<MilestoneItem[]>([]);
  const [report, setReport] = useState<ProgressReport | null>(null);
  const [search, setSearch] = useState("");
  const [bookmarkedOnly, setBookmarkedOnly] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [msTitle, setMsTitle] = useState("");
  const [msSkillSlug, setMsSkillSlug] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("q", search.trim());
      if (bookmarkedOnly) params.set("bookmarked_only", "true");
      const [resRows, msRows, repData] = await Promise.all([
        apiRequest<ResourceItem[]>(`/api/v1/learning/resources?${params.toString()}`),
        apiRequest<MilestoneItem[]>("/api/v1/learning/milestones"),
        apiRequest<ProgressReport>("/api/v1/learning/progress-report"),
      ]);
      setResources(resRows);
      setMilestones(msRows);
      setReport(repData);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load Learning Center.");
    } finally {
      setLoading(false);
    }
  }, [search, bookmarkedOnly]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const toggleBookmark = async (r: ResourceItem) => {
    setError(null);
    try {
      await apiRequest(`/api/v1/learning/resources/${r.id}/bookmark`, {
        method: r.is_bookmarked ? "DELETE" : "POST",
      });
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Bookmark failed.");
    }
  };

  const handleCreateMilestone = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      await apiRequest("/api/v1/learning/milestones", {
        method: "POST",
        body: JSON.stringify({
          title: msTitle.trim(),
          skill_slug: msSkillSlug.trim() || null,
        }),
      });
      setMsTitle("");
      setMsSkillSlug("");
      setNotice("Learning milestone added.");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add milestone.");
    }
  };

  const handleCompleteMilestone = async (id: string) => {
    setError(null);
    setNotice(null);
    try {
      const res = await apiRequest<{ notice: string; credential_code?: string }>(
        `/api/v1/learning/milestones/${id}`,
        { method: "PATCH", body: JSON.stringify({ status: "completed" }) }
      );
      setNotice(
        res.credential_code
          ? `${res.notice} Code: ${res.credential_code}`
          : res.notice
      );
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not complete milestone.");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="flex items-center gap-2">
              <BookOpen className="h-5 w-5 text-brand-primary" />
              <h1 className="font-display text-2xl font-bold text-slate-900">
                Advanced Learning Experience
              </h1>
            </div>
            <p className="mt-1 text-sm text-slate-600">
              Skill-linked curated resource library, verified learning milestones, and personalized study roadmaps.
            </p>
          </div>
          <Link to="/roadmap">
            <Button variant="secondary">Open Adaptive Roadmap</Button>
          </Link>
        </div>

        <div className="flex flex-wrap gap-2">
          {(
            [
              ["library", "Resource Library"],
              ["milestones", "Learning Milestones"],
              ["report", "Progress Report"],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setTab(key)}
              className={`rounded-xl px-4 py-2 text-xs font-semibold transition ${
                tab === key
                  ? "bg-brand-primary text-white"
                  : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        {error && <ErrorBanner message={error} />}
        {notice && (
          <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-800">
            {notice}
          </div>
        )}

        {loading ? (
          <Skeleton className="h-48" />
        ) : tab === "library" ? (
          <div className="space-y-4">
            <Card className="p-4">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
                <div className="relative flex-1">
                  <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                  <input
                    type="text"
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    placeholder="Search curated resources by title or skill..."
                    className="w-full rounded-xl border border-slate-300 py-2 pl-9 pr-3 text-sm"
                  />
                </div>
                <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700">
                  <input
                    type="checkbox"
                    checked={bookmarkedOnly}
                    onChange={(e) => setBookmarkedOnly(e.target.checked)}
                  />
                  Bookmarked only
                </label>
              </div>
            </Card>

            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {resources.slice(0, 30).map((r) => (
                <Card key={r.id} className="p-4">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="flex flex-wrap gap-1.5">
                        <Badge tone="primary">{r.resource_type}</Badge>
                        {r.skill_name && <Badge tone="neutral">{r.skill_name}</Badge>}
                        <Badge tone="neutral">{r.estimated_minutes} min</Badge>
                      </div>
                      <h3 className="mt-2 font-semibold text-slate-900">{r.title}</h3>
                      <p className="mt-1 text-xs text-slate-600">{r.description}</p>
                    </div>
                    <button
                      type="button"
                      onClick={() => toggleBookmark(r)}
                      aria-label="Toggle resource bookmark"
                      className={`rounded-lg border p-2 ${
                        r.is_bookmarked
                          ? "border-brand-primary bg-blue-50 text-brand-primary"
                          : "border-slate-200 text-slate-400 hover:text-slate-700"
                      }`}
                    >
                      <Bookmark className="h-4 w-4" />
                    </button>
                  </div>
                  <div className="mt-3 flex items-center justify-between text-xs">
                    <span className="text-slate-500">{r.provider}</span>
                    <a
                      href={r.url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 font-semibold text-brand-primary hover:underline"
                    >
                      Open Resource <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                  </div>
                </Card>
              ))}
            </div>
          </div>
        ) : tab === "milestones" ? (
          <div className="space-y-4">
            <Card className="p-5">
              <h2 className="font-display text-base font-bold text-slate-900">
                Add Learning Milestone
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Link a skill slug (e.g. c-programming) to automatically unlock a Verified Completion Credential when you pass that skill quiz (&gt;= 70%).
              </p>
              <form onSubmit={handleCreateMilestone} className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-3 sm:items-end">
                <Input
                  label="Milestone Title"
                  value={msTitle}
                  onChange={(e) => setMsTitle(e.target.value)}
                  placeholder="Milestone title"
                  required
                />
                <Input
                  label="Linked Skill Slug (Optional)"
                  value={msSkillSlug}
                  onChange={(e) => setMsSkillSlug(e.target.value)}
                  placeholder="Linked skill slug (optional)"
                />
                <Button type="submit">
                  <Plus className="mr-1.5 h-4 w-4" /> Create Milestone
                </Button>
              </form>
            </Card>

            <div className="space-y-3">
              {milestones.map((m) => (
                <Card key={m.id} className="p-4">
                  <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-semibold text-slate-900">{m.title}</span>
                        {m.skill_name && <Badge tone="neutral">{m.skill_name}</Badge>}
                        <Badge tone={m.status === "completed" ? "primary" : "warning"}>
                          {m.status}
                        </Badge>
                        {m.verified_by_assessment && (
                          <Badge tone="primary">
                            <ShieldCheck className="mr-1 inline h-3 w-3" /> Assessment Verified Credential
                          </Badge>
                        )}
                      </div>
                    </div>
                    {m.status !== "completed" && (
                      <Button className="px-3 py-1.5 text-xs" onClick={() => handleCompleteMilestone(m.id)}>
                        <CheckCircle2 className="mr-1.5 h-4 w-4" /> Mark Completed
                      </Button>
                    )}
                  </div>
                </Card>
              ))}
            </div>
          </div>
        ) : report ? (
          <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
            <Card className="p-4">
              <p className="text-xs text-slate-500">Roadmap Tasks Completed</p>
              <p className="mt-1 font-mono text-2xl font-bold text-slate-900">
                {report.roadmap_tasks_completed}/{report.roadmap_tasks_total}
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-xs text-slate-500">Verified Milestones</p>
              <p className="mt-1 font-mono text-2xl font-bold text-slate-900">
                {report.milestones_verified}/{report.milestones_completed}
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-xs text-slate-500">Passed Skill Quizzes</p>
              <p className="mt-1 font-mono text-2xl font-bold text-slate-900">
                {report.passed_skill_quizzes_count}
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-xs text-slate-500">Bookmarked Resources</p>
              <p className="mt-1 font-mono text-2xl font-bold text-slate-900">
                {report.bookmarked_resources_count}
              </p>
            </Card>
          </div>
        ) : null}
      </div>
    </AppShell>
  );
}
