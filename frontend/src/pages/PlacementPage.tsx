import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Briefcase, FileText, Plus, Sparkles, Trash2 } from "lucide-react";
import { AppShell } from "../components/layout/AppShell";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Input, Textarea } from "../components/ui/Input";
import { Skeleton } from "../components/ui/Skeleton";
import { ApiError, apiRequest } from "../lib/api";

interface ResumeData {
  full_name: string;
  email: string;
  headline: string;
  summary: string;
  verified_skills: { skill_name: string; effective_level: number; confidence: number }[];
  verified_projects: { title: string; discipline: string; artifact_url: string }[];
}

interface JdMatchResult {
  matched_skills: { skill_name: string; effective_level: number }[];
  missing_skills: { skill_name: string; effective_level: number }[];
  match_ratio_percent: number;
  disclaimer: string;
}

interface InterviewPromptItem {
  id: string;
  discipline_name: string;
  prompt_type: string;
  prompt: string;
  guidance: string;
  rubric_points: string[];
}

interface ApplicationItem {
  id: string;
  company_name: string;
  role_title: string;
  status: string;
  applied_date: string | null;
}

export function PlacementPage() {
  const [resume, setResume] = useState<ResumeData | null>(null);
  const [headline, setHeadline] = useState("");
  const [summary, setSummary] = useState("");
  const [prompts, setPrompts] = useState<InterviewPromptItem[]>([]);
  const [apps, setApps] = useState<ApplicationItem[]>([]);
  const [jdText, setJdText] = useState("");
  const [jdResult, setJdResult] = useState<JdMatchResult | null>(null);
  const [company, setCompany] = useState("");
  const [roleTitle, setRoleTitle] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [resData, promptRows, appRows] = await Promise.all([
        apiRequest<ResumeData>("/api/v1/placement/resume"),
        apiRequest<InterviewPromptItem[]>("/api/v1/placement/interview-prompts"),
        apiRequest<ApplicationItem[]>("/api/v1/placement/applications"),
      ]);
      setResume(resData);
      setHeadline(resData.headline);
      setSummary(resData.summary);
      setPrompts(promptRows);
      setApps(appRows);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not load placement tools.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleSaveResume = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      const updated = await apiRequest<ResumeData>("/api/v1/placement/resume", {
        method: "PUT",
        body: JSON.stringify({ headline, summary }),
      });
      setResume(updated);
      setNotice("Resume profile saved.");
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not save resume.");
    }
  };

  const handleJdMatch = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const res = await apiRequest<JdMatchResult>("/api/v1/placement/jd-match", {
        method: "POST",
        body: JSON.stringify({ job_description: jdText }),
      });
      setJdResult(res);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not analyze job description.");
    }
  };

  const handleAddApp = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await apiRequest("/api/v1/placement/applications", {
        method: "POST",
        body: JSON.stringify({ company_name: company, role_title: roleTitle, status: "applied" }),
      });
      setCompany("");
      setRoleTitle("");
      await loadAll();
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not add application.");
    }
  };

  const handleDeleteApp = async (id: string) => {
    await apiRequest(`/api/v1/placement/applications/${id}`, { method: "DELETE" });
    setApps((prev) => prev.filter((a) => a.id !== id));
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <p className="font-mono text-xs uppercase tracking-wide text-primary">
            Internship &amp; Placement Readiness
          </p>
          <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">
            Career Readiness, Resume &amp; Interview Prep
          </h1>
          <p className="mt-1 text-sm text-muted">
            Build an evidence-backed resume, match job descriptions deterministically, practice
            domain interview prompts, and track applications.
          </p>
        </div>

        {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}
        {notice ? (
          <div className="rounded-lg border border-primary/20 bg-primary-soft px-4 py-2.5 text-sm text-primary">
            {notice}
          </div>
        ) : null}

        {loading ? (
          <Skeleton className="h-64" />
        ) : (
          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="space-y-4">
              <div className="flex items-center gap-2">
                <FileText className="h-5 w-5 text-primary" />
                <h2 className="font-serif text-xl font-semibold text-ink">
                  Evidence-Backed Resume Builder
                </h2>
              </div>
              <form onSubmit={(e) => void handleSaveResume(e)} className="space-y-3">
                <Input label="Headline" value={headline} onChange={(e) => setHeadline(e.target.value)} />
                <Textarea label="Career summary" rows={3} value={summary} onChange={(e) => setSummary(e.target.value)} />
                <Button type="submit">Save Resume</Button>
              </form>
              {resume ? (
                <div className="space-y-2 border-t border-border pt-3 text-xs">
                  <p className="font-medium text-ink">
                    Verified skills ({resume.verified_skills.length}):
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {resume.verified_skills.map((s) => (
                      <Badge key={s.skill_name} tone="primary">
                        {s.skill_name} (L{s.effective_level})
                      </Badge>
                    ))}
                  </div>
                  <p className="font-medium text-ink pt-1">
                    Verified portfolio projects ({resume.verified_projects.length}):
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {resume.verified_projects.map((p) => (
                      <Badge key={p.title} tone="neutral">
                        {p.title}
                      </Badge>
                    ))}
                  </div>
                </div>
              ) : null}
            </Card>

            <Card className="space-y-4">
              <div className="flex items-center gap-2">
                <Sparkles className="h-5 w-5 text-primary" />
                <h2 className="font-serif text-xl font-semibold text-ink">
                  Deterministic JD Competency Matcher
                </h2>
              </div>
              <form onSubmit={(e) => void handleJdMatch(e)} className="space-y-3">
                <Textarea
                  label="Paste job or internship description"
                  required
                  minLength={20}
                  rows={4}
                  placeholder="Paste required skills, responsibilities, and tools..."
                  value={jdText}
                  onChange={(e) => setJdText(e.target.value)}
                />
                <Button type="submit">Match Against Verified Skills</Button>
              </form>
              {jdResult ? (
                <div className="space-y-2 rounded-lg border border-border bg-surface p-3 text-xs">
                  <p className="font-serif text-lg font-semibold text-primary">
                    Competency overlap: {jdResult.match_ratio_percent}%
                  </p>
                  <p className="text-muted">{jdResult.disclaimer}</p>
                  <div className="flex flex-wrap gap-1.5">
                    {jdResult.matched_skills.map((m) => (
                      <Badge key={m.skill_name} tone="primary">Met: {m.skill_name}</Badge>
                    ))}
                    {jdResult.missing_skills.map((m) => (
                      <Badge key={m.skill_name} tone="warning">Gap: {m.skill_name}</Badge>
                    ))}
                  </div>
                </div>
              ) : null}
            </Card>

            <Card className="space-y-4">
              <div className="flex items-center gap-2">
                <Briefcase className="h-5 w-5 text-primary" />
                <h2 className="font-serif text-xl font-semibold text-ink">Application Tracker</h2>
              </div>
              <form onSubmit={(e) => void handleAddApp(e)} className="grid gap-2 sm:grid-cols-3">
                <Input label="Company" required value={company} onChange={(e) => setCompany(e.target.value)} />
                <Input label="Role" required value={roleTitle} onChange={(e) => setRoleTitle(e.target.value)} />
                <div className="flex items-end">
                  <Button type="submit" className="w-full">
                    <Plus className="h-4 w-4" />
                    Track
                  </Button>
                </div>
              </form>
              <ul className="space-y-2 text-sm">
                {apps.map((a) => (
                  <li key={a.id} className="flex items-center justify-between rounded-lg border border-border px-3 py-2">
                    <span>
                      <strong>{a.company_name}</strong> · {a.role_title}{" "}
                      <Badge tone="neutral">{a.status}</Badge>
                    </span>
                    <button
                      type="button"
                      onClick={() => void handleDeleteApp(a.id)}
                      aria-label={`Delete ${a.company_name}`}
                      className="text-muted hover:text-danger"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </li>
                ))}
              </ul>
            </Card>

            <Card className="space-y-3">
              <h2 className="font-serif text-xl font-semibold text-ink">
                Discipline Interview &amp; Case Practice
              </h2>
              <div className="space-y-3 max-h-80 overflow-y-auto pr-1">
                {prompts.map((pr) => (
                  <div key={pr.id} className="rounded-lg border border-border bg-surface p-3 space-y-1 text-xs">
                    <div className="flex items-center justify-between">
                      <Badge tone="primary">{pr.prompt_type}</Badge>
                      <span className="text-muted">{pr.discipline_name}</span>
                    </div>
                    <p className="font-medium text-ink">{pr.prompt}</p>
                    <p className="text-muted">{pr.guidance}</p>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        )}
      </div>
    </AppShell>
  );
}
