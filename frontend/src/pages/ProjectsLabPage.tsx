import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  CheckCircle2,
  Clock,
  ExternalLink,
  FlaskConical,
  FolderGit2,
  Plus,
  Send,
  ShieldAlert,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { AppShell } from "../components/layout/AppShell";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Input, Textarea } from "../components/ui/Input";
import { Modal } from "../components/ui/Modal";
import { Skeleton } from "../components/ui/Skeleton";
import { ApiError, apiRequest } from "../lib/api";
import type { StudentProjectItem } from "../lib/types";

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

interface SkillOption {
  slug: string;
  name: string;
  category: string;
}

export function ProjectsLabPage() {
  const [tab, setTab] = useState<"my_projects" | "lab">("my_projects");

  // Module 03: Student Projects & Skill Mapper
  const [myProjects, setMyProjects] = useState<StudentProjectItem[]>([]);
  const [allSkills, setAllSkills] = useState<SkillOption[]>([]);
  const [createOpen, setCreateOpen] = useState(false);
  const [projTitle, setProjTitle] = useState("");
  const [projDesc, setProjDesc] = useState("");
  const [projCategory, setProjCategory] = useState("software");
  const [projTech, setProjTech] = useState("");
  const [projStart, setProjStart] = useState("");
  const [projEnd, setProjEnd] = useState("");
  const [projGithub, setProjGithub] = useState("");
  const [projDemo, setProjDemo] = useState("");
  const [selectedSkillSlugs, setSelectedSkillSlugs] = useState<string[]>([]);
  const [savingProj, setSavingProj] = useState(false);

  // Evidence uploader modal
  const [evProject, setEvProject] = useState<StudentProjectItem | null>(null);
  const [evType, setEvType] = useState<"repository" | "screenshot" | "document" | "demo">("repository");
  const [evUrl, setEvUrl] = useState("");
  const [evDesc, setEvDesc] = useState("");
  const [savingEv, setSavingEv] = useState(false);

  // Skill mapping modal
  const [mapProject, setMapProject] = useState<StudentProjectItem | null>(null);
  const [mapSkillSlugs, setMapSkillSlugs] = useState<string[]>([]);

  // Existing Lab Projects
  const [projects, setProjects] = useState<LabProjectItem[]>([]);
  const [submissions, setSubmissions] = useState<ProjectSubmissionItem[]>([]);
  const [typeFilter, setTypeFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [activeProj, setActiveProj] = useState<LabProjectItem | null>(null);
  const [artifactUrl, setArtifactUrl] = useState("");
  const [summaryText, setSummaryText] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadLab = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const qs = typeFilter ? `?project_type=${encodeURIComponent(typeFilter)}` : "";
      const [myProjs, skillOpts, projs, subs] = await Promise.all([
        apiRequest<StudentProjectItem[]>("/api/v1/projects/my").catch(() => []),
        apiRequest<SkillOption[]>("/api/v1/competencies").catch(() => []),
        apiRequest<LabProjectItem[]>(`/api/v1/projects${qs}`),
        apiRequest<ProjectSubmissionItem[]>("/api/v1/projects/submissions"),
      ]);
      setMyProjects(Array.isArray(myProjs) ? myProjs : []);
      setAllSkills(Array.isArray(skillOpts) ? skillOpts : []);
      setProjects(projs);
      setSubmissions(subs);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not load Projects workspace.");
    } finally {
      setLoading(false);
    }
  }, [typeFilter]);

  useEffect(() => {
    void loadLab();
  }, [loadLab]);

  const handleCreateProject = async (e: FormEvent) => {
    e.preventDefault();
    setSavingProj(true);
    setError(null);
    try {
      await apiRequest("/api/v1/projects", {
        method: "POST",
        body: JSON.stringify({
          title: projTitle,
          description: projDesc,
          category: projCategory,
          technologies: projTech
            .split(",")
            .map((s) => s.trim())
            .filter(Boolean),
          start_date: projStart || null,
          completion_date: projEnd || null,
          github_url: projGithub.trim() || null,
          demo_url: projDemo.trim() || null,
          skill_slugs: selectedSkillSlugs,
        }),
      });
      setCreateOpen(false);
      setProjTitle("");
      setProjDesc("");
      setProjTech("");
      setProjStart("");
      setProjEnd("");
      setProjGithub("");
      setProjDemo("");
      setSelectedSkillSlugs([]);
      setNotice(
        "Project created. Mapped skills remain self-declared until supporting evidence is approved."
      );
      await loadLab();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create project.");
    } finally {
      setSavingProj(false);
    }
  };

  const handleDeleteProject = async (id: string) => {
    setError(null);
    try {
      await apiRequest(`/api/v1/projects/${id}`, { method: "DELETE" });
      await loadLab();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete project.");
    }
  };

  const handleAddEvidence = async (e: FormEvent) => {
    e.preventDefault();
    if (!evProject) return;
    setSavingEv(true);
    setError(null);
    try {
      await apiRequest(`/api/v1/projects/${evProject.id}/evidence`, {
        method: "POST",
        body: JSON.stringify({
          evidence_url: evUrl,
          evidence_type: evType,
          description: evDesc.trim() || null,
        }),
      });
      setEvProject(null);
      setEvUrl("");
      setEvDesc("");
      setNotice("Evidence uploaded with status 'pending review'.");
      await loadLab();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not attach project evidence.");
    } finally {
      setSavingEv(false);
    }
  };

  const handleMapSkills = async (e: FormEvent) => {
    e.preventDefault();
    if (!mapProject || mapSkillSlugs.length === 0) return;
    setError(null);
    try {
      await apiRequest(`/api/v1/projects/${mapProject.id}/skills`, {
        method: "POST",
        body: JSON.stringify({ skill_slugs: mapSkillSlugs }),
      });
      setMapProject(null);
      setMapSkillSlugs([]);
      setNotice("Skills mapped to project.");
      await loadLab();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not map skills.");
    }
  };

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

  const toggleCreateSkill = (slug: string) => {
    setSelectedSkillSlugs((prev) =>
      prev.includes(slug) ? prev.filter((s) => s !== slug) : [...prev, slug]
    );
  };

  const toggleMapSkill = (slug: string) => {
    setMapSkillSlugs((prev) =>
      prev.includes(slug) ? prev.filter((s) => s !== slug) : [...prev, slug]
    );
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-wide text-primary">
              Project-to-Skill Mapper &amp; Lab
            </p>
            <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">
              My Projects, Skill Mapping &amp; Practical Lab
            </h1>
            <p className="mt-1 text-sm text-muted">
              Document real projects, map competencies, upload evidence for review, or complete guided lab challenges.
            </p>
          </div>
          <Button type="button" onClick={() => setCreateOpen(true)}>
            <Plus className="h-4 w-4" aria-hidden="true" />
            Add My Project
          </Button>
        </div>

        {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}
        {notice ? (
          <div
            role="status"
            className="flex items-center gap-2 rounded-xl border border-primary/25 bg-primary-soft px-4 py-3 text-sm text-primary"
          >
            <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{notice}</span>
          </div>
        ) : null}

        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex gap-2" role="tablist">
            <button
              type="button"
              role="tab"
              aria-selected={tab === "my_projects"}
              onClick={() => setTab("my_projects")}
              className={`rounded-full border px-4 py-1.5 text-xs font-medium ${
                tab === "my_projects"
                  ? "border-primary bg-primary text-white"
                  : "border-border bg-bg text-muted hover:text-ink"
              }`}
            >
              My Projects &amp; Skill Mapper ({myProjects.length})
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === "lab"}
              onClick={() => setTab("lab")}
              className={`rounded-full border px-4 py-1.5 text-xs font-medium ${
                tab === "lab"
                  ? "border-primary bg-primary text-white"
                  : "border-border bg-bg text-muted hover:text-ink"
              }`}
            >
              Practical Lab Catalog ({projects.length})
            </button>
          </div>

          {tab === "lab" ? (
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
          ) : null}
        </div>

        {loading ? (
          <div className="space-y-3">
            <Skeleton className="h-32" />
            <Skeleton className="h-32" />
          </div>
        ) : tab === "my_projects" ? (
          myProjects.length === 0 ? (
            <EmptyState
              icon={<FolderGit2 className="h-8 w-8" />}
              title="No personal projects added yet"
              description="Add a project, map skills from the CAMPUS 360 competency framework, and attach evidence for verification."
              action={
                <Button type="button" onClick={() => setCreateOpen(true)}>
                  <Plus className="h-4 w-4" aria-hidden="true" />
                  Add First Project
                </Button>
              }
            />
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {myProjects.map((p) => (
                <Card key={p.id} className="space-y-3 flex flex-col justify-between">
                  <div className="space-y-2">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <Badge tone="primary">{p.category}</Badge>
                        <h2 className="mt-1 font-serif text-xl font-semibold text-ink">{p.title}</h2>
                      </div>
                      <button
                        type="button"
                        onClick={() => void handleDeleteProject(p.id)}
                        aria-label={`Delete project ${p.title}`}
                        className="rounded-lg border border-border p-1.5 text-muted hover:text-danger"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                    <p className="text-sm text-muted">{p.description}</p>

                    {p.technologies.length > 0 ? (
                      <div className="flex flex-wrap gap-1 text-[11px] font-mono">
                        {p.technologies.map((tech) => (
                          <span key={tech} className="rounded bg-surface px-2 py-0.5 text-ink border border-border">
                            {tech}
                          </span>
                        ))}
                      </div>
                    ) : null}

                    <div className="flex flex-wrap gap-3 text-xs">
                      {p.github_url ? (
                        <a
                          href={p.github_url}
                          target="_blank"
                          rel="noreferrer noopener"
                          className="inline-flex items-center gap-1 text-primary hover:underline"
                        >
                          GitHub Repo <ExternalLink className="h-3 w-3" />
                        </a>
                      ) : null}
                      {p.demo_url ? (
                        <a
                          href={p.demo_url}
                          target="_blank"
                          rel="noreferrer noopener"
                          className="inline-flex items-center gap-1 text-primary hover:underline"
                        >
                          Live Demo <ExternalLink className="h-3 w-3" />
                        </a>
                      ) : null}
                    </div>

                    {/* Mapped Skills */}
                    <div className="space-y-1 pt-2 border-t border-border">
                      <div className="flex items-center justify-between">
                        <p className="text-xs font-medium text-ink">
                          Mapped Competencies ({p.skills.length})
                        </p>
                        <button
                          type="button"
                          onClick={() => {
                            setMapProject(p);
                            setMapSkillSlugs([]);
                          }}
                          className="text-xs font-medium text-primary hover:underline"
                        >
                          + Map Skills
                        </button>
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {p.skills.map((sk) => (
                          <Badge
                            key={sk.skill_id}
                            tone={sk.verification_state === "approved_project_evidence" ? "primary" : "neutral"}
                          >
                            {sk.verification_state === "approved_project_evidence" ? (
                              <ShieldCheck className="h-3 w-3" />
                            ) : (
                              <ShieldAlert className="h-3 w-3" />
                            )}
                            {sk.skill_name} (
                            {sk.verification_state === "approved_project_evidence"
                              ? "Verified"
                              : "Self-declared"}
                            )
                          </Badge>
                        ))}
                      </div>
                    </div>

                    {/* Evidence items */}
                    <div className="space-y-1.5 pt-2 border-t border-border">
                      <div className="flex items-center justify-between">
                        <p className="text-xs font-medium text-ink">
                          Evidence ({p.evidence.length})
                        </p>
                        <button
                          type="button"
                          onClick={() => setEvProject(p)}
                          className="text-xs font-medium text-primary hover:underline"
                        >
                          + Attach Evidence
                        </button>
                      </div>
                      {p.evidence.map((ev) => (
                        <div
                          key={ev.id}
                          className="rounded-lg border border-border bg-surface p-2 text-xs space-y-1"
                        >
                          <div className="flex items-center justify-between">
                            <span className="font-mono">{ev.evidence_type}</span>
                            <Badge
                              tone={
                                ev.status === "approved"
                                  ? "primary"
                                  : ev.status === "rejected"
                                    ? "danger"
                                    : "warning"
                              }
                            >
                              {ev.status}
                            </Badge>
                          </div>
                          <a
                            href={ev.evidence_url}
                            target="_blank"
                            rel="noreferrer noopener"
                            className="block truncate text-primary hover:underline"
                          >
                            {ev.evidence_url}
                          </a>
                          {ev.reviews.length > 0 ? (
                            <p className="text-muted">
                              <strong>Review:</strong> {ev.reviews[0].remarks}
                            </p>
                          ) : null}
                        </div>
                      ))}
                    </div>
                  </div>
                </Card>
              ))}
            </div>
          )
        ) : (
          <>
            {submissions.length > 0 ? (
              <section className="space-y-3">
                <h2 className="font-serif text-2xl font-semibold text-ink">
                  Your Lab Project Submissions ({submissions.length})
                </h2>
                <div className="grid gap-3 md:grid-cols-2">
                  {submissions.map((sub) => (
                    <Card key={sub.id} className="bg-surface space-y-2">
                      <div className="flex items-center justify-between gap-2">
                        <Badge tone={sub.status === "verified" ? "primary" : "warning"}>
                          {sub.status === "verified" ? <CheckCircle2 className="h-3 w-3" /> : null}
                          {sub.status === "verified"
                            ? "Verified Portfolio"
                            : "Pending Review (Unverified)"}
                        </Badge>
                        {sub.score_percent !== null ? (
                          <span className="font-mono text-xs font-semibold text-primary">
                            {sub.score_percent}%
                          </span>
                        ) : null}
                      </div>
                      <h3 className="font-serif text-lg font-semibold text-ink">
                        {sub.project_title}
                      </h3>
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
          </>
        )}
      </div>

      {/* Add Student Project Modal */}
      <Modal open={createOpen} title="Add Project & Map Skills" onClose={() => setCreateOpen(false)}>
        <form onSubmit={(e) => void handleCreateProject(e)} className="space-y-3">
          <Input
            label="Project Title"
            required
            value={projTitle}
            onChange={(e) => setProjTitle(e.target.value)}
            placeholder="CAN Bus Telemetry Logger"
          />
          <Textarea
            label="Project Description"
            required
            minLength={10}
            rows={3}
            value={projDesc}
            onChange={(e) => setProjDesc(e.target.value)}
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              label="Category"
              required
              value={projCategory}
              onChange={(e) => setProjCategory(e.target.value)}
              placeholder="software / embedded / research"
            />
            <Input
              label="Technologies (comma-separated)"
              value={projTech}
              onChange={(e) => setProjTech(e.target.value)}
              placeholder="React, FastAPI, PostgreSQL"
            />
            <Input
              label="Start Date"
              type="date"
              value={projStart}
              onChange={(e) => setProjStart(e.target.value)}
            />
            <Input
              label="Completion Date"
              type="date"
              value={projEnd}
              onChange={(e) => setProjEnd(e.target.value)}
            />
            <Input
              label="GitHub Repo URL"
              type="url"
              value={projGithub}
              onChange={(e) => setProjGithub(e.target.value)}
              placeholder="https://github.com/..."
            />
            <Input
              label="Live Demo URL"
              type="url"
              value={projDemo}
              onChange={(e) => setProjDemo(e.target.value)}
              placeholder="https://..."
            />
          </div>
          <div className="space-y-1.5">
            <p className="text-sm font-medium text-ink">Map Existing Skills</p>
            <div className="max-h-36 overflow-y-auto rounded-lg border border-border p-2 grid grid-cols-2 gap-1.5 text-xs">
              {allSkills.slice(0, 50).map((s) => (
                <label key={s.slug} className="flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={selectedSkillSlugs.includes(s.slug)}
                    onChange={() => toggleCreateSkill(s.slug)}
                  />
                  <span className="truncate">{s.name}</span>
                </label>
              ))}
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setCreateOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={savingProj}>
              Save Project
            </Button>
          </div>
        </form>
      </Modal>

      {/* Map Additional Skills Modal */}
      <Modal
        open={Boolean(mapProject)}
        title={`Map Skills · ${mapProject?.title || ""}`}
        onClose={() => setMapProject(null)}
      >
        <form onSubmit={(e) => void handleMapSkills(e)} className="space-y-3">
          <div className="max-h-56 overflow-y-auto rounded-lg border border-border p-2 grid grid-cols-2 gap-1.5 text-xs">
            {allSkills.map((s) => (
              <label key={s.slug} className="flex items-center gap-1.5">
                <input
                  type="checkbox"
                  checked={mapSkillSlugs.includes(s.slug)}
                  onChange={() => toggleMapSkill(s.slug)}
                />
                <span className="truncate">{s.name}</span>
              </label>
            ))}
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setMapProject(null)}>
              Cancel
            </Button>
            <Button type="submit">Map Selected Skills</Button>
          </div>
        </form>
      </Modal>

      {/* Attach Evidence Modal */}
      <Modal
        open={Boolean(evProject)}
        title={`Attach Evidence · ${evProject?.title || ""}`}
        onClose={() => setEvProject(null)}
      >
        <form onSubmit={(e) => void handleAddEvidence(e)} className="space-y-3">
          <div className="space-y-1">
            <label htmlFor="ev-type-select" className="block text-sm font-medium text-ink">
              Evidence Type
            </label>
            <select
              id="ev-type-select"
              value={evType}
              onChange={(e) =>
                setEvType(e.target.value as "repository" | "screenshot" | "document" | "demo")
              }
              className="w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-ink"
            >
              <option value="repository">Repository Link</option>
              <option value="screenshot">Screenshot URL</option>
              <option value="document">Document / Report URL</option>
              <option value="demo">Live Demonstration URL</option>
            </select>
          </div>
          <Input
            label="Evidence URL (https://)"
            type="url"
            required
            value={evUrl}
            onChange={(e) => setEvUrl(e.target.value)}
            placeholder="https://github.com/..."
          />
          <Textarea
            label="Supporting Description"
            rows={2}
            value={evDesc}
            onChange={(e) => setEvDesc(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setEvProject(null)}>
              Cancel
            </Button>
            <Button type="submit" loading={savingEv}>
              Upload Evidence
            </Button>
          </div>
        </form>
      </Modal>

      {/* Lab Project Submit Modal */}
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
