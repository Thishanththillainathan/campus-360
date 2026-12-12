import { useCallback, useEffect, useState, type FormEvent } from "react";
import { CheckCircle2, Clock, ExternalLink, FlaskConical, Send } from "lucide-react";
import { AppShell } from "../components/layout/AppShell";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Input, Textarea } from "../components/ui/Input";
import { Modal } from "../components/ui/Modal";
import { Skeleton } from "../components/ui/Skeleton";
import { ApiError, apiRequest } from "../lib/api";

interface LabProjectItem {
  id: string;
  slug: string;
  domain_name: string | null;
  discipline_name: string;
  title: string;
  project_type: string;
  difficulty: string;
  objectives: string[];
  instructions: string;
  deliverables: string[];
  required_skills: string[];
  evidence_requirements: string;
  estimated_hours: number;
}

interface ProjectSubmissionItem {
  id: string;
  project_id: string;
  project_title: string;
  project_type: string;
  discipline_name: string;
  artifact_url: string;
  summary_text: string;
  status: string;
  review_feedback: string | null;
  score_percent: number | null;
  submitted_at: string;
}

export function ProjectsLabPage() {
  const [projects, setProjects] = useState<LabProjectItem[]>([]);
  const [submissions, setSubmissions] = useState<ProjectSubmissionItem[]>([]);
  const [typeFilter, setTypeFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [activeProj, setActiveProj] = useState<LabProjectItem | null>(null);
  const [artifactUrl, setArtifactUrl] = useState("");
  const [summaryText, setSummaryText] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadLab = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const qs = typeFilter ? `?project_type=${encodeURIComponent(typeFilter)}` : "";
      const [projs, subs] = await Promise.all([
        apiRequest<LabProjectItem[]>(`/api/v1/projects${qs}`),
        apiRequest<ProjectSubmissionItem[]>("/api/v1/projects/submissions"),
      ]);
      setProjects(projs);
      setSubmissions(subs);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not load Projects Lab.");
    } finally {
      setLoading(false);
    }
  }, [typeFilter]);

  useEffect(() => {
    void loadLab();
  }, [loadLab]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!activeProj) return;
    setSubmitting(true);
    setError(null);
    try {
      await apiRequest("/api/v1/projects/submissions", {
        method: "POST",
        body: JSON.stringify({
          project_id: activeProj.id,
          artifact_url: artifactUrl,
          summary_text: summaryText,
        }),
      });
      setActiveProj(null);
      setArtifactUrl("");
      setSummaryText("");
      await loadLab();
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not submit project.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-wide text-primary">
              Practical &amp; Research Lab
            </p>
            <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">
              Cross-Disciplinary Projects &amp; Portfolio
            </h1>
            <p className="mt-1 text-sm text-muted">
              Complete real hardware, software, financial, legal, healthcare, design, or research
              projects and submit evidence for verification.
            </p>
          </div>
          <select
            aria-label="Filter projects by type"
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            className="rounded-lg border border-border bg-bg px-3 py-2 text-sm text-ink"
          >
            <option value="">All project types</option>
            <option value="hardware">Hardware</option>
            <option value="software">Software</option>
            <option value="engineering_prototype">Engineering Prototype</option>
            <option value="financial_analysis">Financial Analysis</option>
            <option value="legal_research">Legal Research</option>
            <option value="healthcare_activity">Healthcare Activity</option>
            <option value="design_portfolio">Design Portfolio</option>
            <option value="research">Academic Research</option>
            <option value="agricultural_experiment">Agricultural Experiment</option>
          </select>
        </div>

        {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}

        {submissions.length > 0 ? (
          <section className="space-y-3">
            <h2 className="font-serif text-2xl font-semibold text-ink">
              Your Project Submissions &amp; Portfolio ({submissions.length})
            </h2>
            <div className="grid gap-3 md:grid-cols-2">
              {submissions.map((sub) => (
                <Card key={sub.id} className="bg-surface space-y-2">
                  <div className="flex items-center justify-between gap-2">
                    <Badge tone={sub.status === "verified" ? "primary" : "warning"}>
                      {sub.status === "verified" ? (
                        <CheckCircle2 className="h-3 w-3" />
                      ) : null}
                      {sub.status === "verified" ? "Verified Portfolio" : "Pending Review (Unverified)"}
                    </Badge>
                    {sub.score_percent !== null ? (
                      <span className="font-mono text-xs font-semibold text-primary">
                        {sub.score_percent}%
                      </span>
                    ) : null}
                  </div>
                  <h3 className="font-serif text-lg font-semibold text-ink">{sub.project_title}</h3>
                  <p className="text-xs text-muted">{sub.summary_text}</p>
                  {sub.review_feedback ? (
                    <p className="text-xs text-ink">
                      <strong>Reviewer:</strong> {sub.review_feedback}
                    </p>
                  ) : null}
                  <a
                    href={sub.artifact_url}
                    target="_blank"
                    rel="noreferrer noopener"
                    className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
                  >
                    Open submitted artifact
                    <ExternalLink className="h-3 w-3" />
                  </a>
                </Card>
              ))}
            </div>
          </section>
        ) : null}

        {loading ? (
          <div className="space-y-3">
            <Skeleton className="h-32" />
            <Skeleton className="h-32" />
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {projects.map((p) => (
              <Card key={p.id} className="flex flex-col justify-between gap-4">
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <Badge tone="primary">
                      <FlaskConical className="h-3 w-3" />
                      {p.project_type}
                    </Badge>
                    <span className="inline-flex items-center gap-1 font-mono text-xs text-muted">
                      <Clock className="h-3 w-3" />
                      {p.estimated_hours}h · {p.difficulty}
                    </span>
                  </div>
                  <h2 className="font-serif text-xl font-semibold text-ink">{p.title}</h2>
                  <p className="text-xs font-medium text-primary">{p.discipline_name}</p>
                  <p className="text-sm text-muted">{p.instructions}</p>
                  <p className="text-xs text-muted">
                    <strong>Evidence:</strong> {p.evidence_requirements}
                  </p>
                </div>

                <div className="flex items-center justify-between border-t border-border pt-3">
                  <span className="font-mono text-xs text-muted">
                    {p.required_skills.length} skill(s)
                  </span>
                  <Button type="button" onClick={() => setActiveProj(p)}>
                    <Send className="h-4 w-4" />
                    Submit Artifact
                  </Button>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>

      <Modal
        open={Boolean(activeProj)}
        title={`Submit Project · ${activeProj?.title || ""}`}
        onClose={() => setActiveProj(null)}
      >
        <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
          <Input
            label="Artifact URL (https:// or http://)"
            type="url"
            required
            placeholder="https://github.com/username/project"
            value={artifactUrl}
            onChange={(e) => setArtifactUrl(e.target.value)}
          />
          <Textarea
            label="Implementation & verification summary"
            required
            minLength={10}
            rows={4}
            placeholder="Describe deliverables completed, test outputs, and key findings."
            value={summaryText}
            onChange={(e) => setSummaryText(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setActiveProj(null)}>
              Cancel
            </Button>
            <Button type="submit" loading={submitting}>
              Submit for Review
            </Button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
