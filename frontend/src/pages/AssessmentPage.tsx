import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import {
  CheckCircle2,
  ClipboardCheck,
  ExternalLink,
  FileQuestion,
  Link2,
  Lock,
  Search,
  Trash2,
} from "lucide-react";
import { DiffBanner } from "../components/domain/DiffBanner";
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
import { useAuth } from "../lib/auth";
import type {
  EvidenceItem,
  QuizSubmitResponse,
  RecalculationDiff,
  SkillQuizPayload,
  StudentSkillState,
} from "../lib/types";

const LEVEL_LABELS = ["0 · None", "1 · Aware", "2 · Basic", "3 · Applied", "4 · Strong"];

interface DisciplineTemplate {
  id: string;
  skill_slug: string;
  skill_name: string;
  assessment_type: string;
  title: string;
  instructions: string;
  rubric: Array<{ criterion?: string; max_points?: number }>;
  max_score: number;
  passing_score: number;
}

export function AssessmentPage() {
  const { profile } = useAuth();

  const [skills, setSkills] = useState<StudentSkillState[]>([]);
  const [draftClaims, setDraftClaims] = useState<Record<string, number>>({});
  const [evidenceList, setEvidenceList] = useState<EvidenceItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [diff, setDiff] = useState<RecalculationDiff | null>(null);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("all");

  // Evidence Modal
  const [evidenceSkill, setEvidenceSkill] = useState<StudentSkillState | null>(null);
  const [evTitle, setEvTitle] = useState("");
  const [evUrl, setEvUrl] = useState("");
  const [evNotes, setEvNotes] = useState("");
  const [evSubmitting, setEvSubmitting] = useState(false);

  // Quiz Modal
  const [quizSkill, setQuizSkill] = useState<StudentSkillState | null>(null);
  const [quizPayload, setQuizPayload] = useState<SkillQuizPayload | null>(null);
  const [quizAnswers, setQuizAnswers] = useState<Record<number, number>>({});
  const [quizResult, setQuizResult] = useState<QuizSubmitResponse | null>(null);
  const [quizLoading, setQuizLoading] = useState(false);
  const [quizSubmitting, setQuizSubmitting] = useState(false);

  // M14 Configurable Discipline Rubrics
  const [templates, setTemplates] = useState<DisciplineTemplate[]>([]);
  const [activeTemplate, setActiveTemplate] = useState<DisciplineTemplate | null>(null);
  const [rubricResponse, setRubricResponse] = useState("");
  const [rubricUrl, setRubricUrl] = useState("");
  const [rubricSubmitting, setRubricSubmitting] = useState(false);
  const [rubricMessage, setRubricMessage] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [skillRows, evRows, templateRows] = await Promise.all([
        apiRequest<StudentSkillState[]>("/api/v1/skills"),
        apiRequest<EvidenceItem[]>("/api/v1/skills/evidence"),
        apiRequest<DisciplineTemplate[]>("/api/v1/assessments/templates").catch(() => []),
      ]);
      setSkills(skillRows);
      setEvidenceList(evRows);
      if (Array.isArray(templateRows)) {
        setTemplates(templateRows);
      }
      const initialDraft: Record<string, number> = {};
      for (const s of skillRows) {
        initialDraft[s.skill_slug] = s.claimed_level;
      }
      setDraftClaims(initialDraft);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not load skill assessments.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const categories = useMemo(() => {
    const set = new Set(skills.map((s) => s.category));
    return ["all", ...Array.from(set).sort()];
  }, [skills]);

  const filteredSkills = useMemo(() => {
    const q = search.trim().toLowerCase();
    return skills.filter((s) => {
      if (categoryFilter !== "all" && s.category !== categoryFilter) return false;
      if (q && !s.skill_name.toLowerCase().includes(q) && !s.description.toLowerCase().includes(q)) {
        return false;
      }
      return true;
    });
  }, [skills, search, categoryFilter]);

  const hasUnsavedChanges = useMemo(
    () => skills.some((s) => (draftClaims[s.skill_slug] ?? s.claimed_level) !== s.claimed_level),
    [skills, draftClaims]
  );

  const assessedCount = useMemo(
    () => skills.filter((s) => s.claimed_level > 0).length,
    [skills]
  );

  const handleSaveClaims = async () => {
    setSaving(true);
    setError(null);
    try {
      const changed = skills
        .filter((s) => (draftClaims[s.skill_slug] ?? s.claimed_level) !== s.claimed_level)
        .map((s) => ({
          skill_slug: s.skill_slug,
          claimed_level: draftClaims[s.skill_slug] ?? s.claimed_level,
        }));
      if (changed.length === 0) return;

      const res = await apiRequest<{ updated: number; diff: RecalculationDiff | null }>(
        "/api/v1/skills",
        {
          method: "PUT",
          body: JSON.stringify({ claims: changed }),
        }
      );
      if (res.diff) setDiff(res.diff);
      await loadData();
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Failed to save skill ratings.");
    } finally {
      setSaving(false);
    }
  };

  const openQuiz = async (skill: StudentSkillState) => {
    setQuizSkill(skill);
    setQuizPayload(null);
    setQuizAnswers({});
    setQuizResult(null);
    setQuizLoading(true);
    try {
      const payload = await apiRequest<SkillQuizPayload>(`/api/v1/quiz/${skill.skill_slug}`);
      setQuizPayload(payload);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not load quiz.");
      setQuizSkill(null);
    } finally {
      setQuizLoading(false);
    }
  };

  const submitQuiz = async (e: FormEvent) => {
    e.preventDefault();
    if (!quizSkill || !quizPayload) return;
    const answers = quizPayload.questions.map((q) => quizAnswers[q.order_index] ?? -1);
    if (answers.some((a) => a < 0)) {
      setError("Please select an answer for every quiz question.");
      return;
    }
    setQuizSubmitting(true);
    setError(null);
    try {
      const res = await apiRequest<QuizSubmitResponse>(
        `/api/v1/quiz/${quizSkill.skill_slug}/submit`,
        {
          method: "POST",
          body: JSON.stringify({ answers }),
        }
      );
      setQuizResult(res);
      if (res.diff) setDiff(res.diff);
      await loadData();
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not submit quiz.");
    } finally {
      setQuizSubmitting(false);
    }
  };

  const handleAddEvidence = async (e: FormEvent) => {
    e.preventDefault();
    if (!evidenceSkill) return;
    setEvSubmitting(true);
    setError(null);
    try {
      const res = await apiRequest<{ evidence: EvidenceItem; diff: RecalculationDiff | null }>(
        "/api/v1/skills/evidence",
        {
          method: "POST",
          body: JSON.stringify({
            skill_slug: evidenceSkill.skill_slug,
            title: evTitle,
            url: evUrl,
            notes: evNotes || null,
          }),
        }
      );
      if (res.diff) setDiff(res.diff);
      setEvidenceSkill(null);
      setEvTitle("");
      setEvUrl("");
      setEvNotes("");
      await loadData();
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not attach project evidence.");
    } finally {
      setEvSubmitting(false);
    }
  };

  const handleDeleteEvidence = async (id: string) => {
    setError(null);
    try {
      await apiRequest<{ message: string }>(`/api/v1/skills/evidence/${id}`, {
        method: "DELETE",
      });
      await loadData();
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not remove evidence.");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-wide text-primary">
              Self-Assessment &amp; Proof
            </p>
            <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">
              Skill Assessment
            </h1>
            <p className="mt-1 text-sm text-muted">
              Rate your level (0–4) for{" "}
              <strong className="font-medium text-ink">
                {profile?.target_career_slug || "your target career"}
              </strong>
              , then back up claims with quizzes and project URLs.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <Badge tone="neutral">
              Rated {assessedCount}/{skills.length}
            </Badge>
            <Button
              type="button"
              onClick={() => void handleSaveClaims()}
              disabled={!hasUnsavedChanges}
              loading={saving}
            >
              Save Ratings
            </Button>
          </div>
        </div>

        {diff ? <DiffBanner diff={diff} onDismiss={() => setDiff(null)} /> : null}
        {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}

        <Card className="bg-surface">
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="relative sm:col-span-2">
              <Search
                className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-muted"
                aria-hidden="true"
              />
              <input
                type="search"
                aria-label="Search competencies"
                placeholder="Search skills (e.g., Embedded C, UART, RTOS)..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="w-full rounded-lg border border-border bg-bg py-2 pl-9 pr-3.5 text-sm text-ink"
              />
            </div>
            <select
              aria-label="Filter by category"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="rounded-lg border border-border bg-bg px-3 py-2 text-sm text-ink"
            >
              {categories.map((cat) => (
                <option key={cat} value={cat}>
                  {cat === "all" ? "All categories" : cat}
                </option>
              ))}
            </select>
          </div>
        </Card>

        {loading ? (
          <div className="space-y-3">
            <Skeleton className="h-28 w-full" />
            <Skeleton className="h-28 w-full" />
            <Skeleton className="h-28 w-full" />
          </div>
        ) : filteredSkills.length === 0 ? (
          <EmptyState
            title="No matching skills"
            description="Adjust your search term or category filter to view competencies."
          />
        ) : (
          <div className="space-y-4">
            {filteredSkills.map((skill) => {
              const currentDraft = draftClaims[skill.skill_slug] ?? skill.claimed_level;
              const skillEvidence = evidenceList.filter((e) => e.skill_slug === skill.skill_slug);

              return (
                <Card key={skill.skill_slug} className="space-y-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <h2 className="font-serif text-xl font-semibold text-ink">
                          {skill.skill_name}
                        </h2>
                        <Badge tone="neutral">{skill.category}</Badge>
                        {skill.is_locked ? (
                          <Badge tone="locked">
                            <Lock className="h-3 w-3" aria-hidden="true" />
                            {skill.lock_reason}
                          </Badge>
                        ) : null}
                      </div>
                      <p className="max-w-prose text-sm text-muted">{skill.description}</p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2 font-mono text-xs">
                      <span className="rounded bg-surface px-2 py-1 text-muted">
                        req: {skill.required_level}/4 · wt: {skill.importance_weight}
                      </span>
                      <span className="rounded bg-primary-soft px-2 py-1 text-primary">
                        eff: {skill.effective_level}/4 · conf: {skill.confidence.toFixed(2)}
                      </span>
                    </div>
                  </div>

                  <div className="space-y-2">
                    <p className="text-xs font-medium text-muted">Claimed proficiency level</p>
                    <div className="grid grid-cols-5 gap-2">
                      {[0, 1, 2, 3, 4].map((lvl) => {
                        const active = currentDraft === lvl;
                        return (
                          <button
                            key={lvl}
                            type="button"
                            onClick={() =>
                              setDraftClaims((prev) => ({
                                ...prev,
                                [skill.skill_slug]: lvl,
                              }))
                            }
                            className={`rounded-lg border px-2 py-2 text-xs font-medium transition-colors ${
                              active
                                ? "border-primary bg-primary text-white"
                                : "border-border bg-bg text-ink hover:bg-surface"
                            }`}
                          >
                            {LEVEL_LABELS[lvl]}
                          </button>
                        );
                      })}
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-3">
                    <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
                      {skill.best_quiz_score !== null ? (
                        <Badge tone={skill.best_quiz_score >= 70 ? "primary" : "warning"}>
                          <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                          Best quiz: {skill.best_quiz_score.toFixed(0)}%
                        </Badge>
                      ) : (
                        <span>No quiz attempt yet</span>
                      )}
                      {skill.has_project_url ? (
                        <Badge tone="primary">Project attached</Badge>
                      ) : null}
                    </div>

                    <div className="flex flex-wrap gap-2">
                      <Button
                        type="button"
                        variant="secondary"
                        onClick={() => void openQuiz(skill)}
                      >
                        <FileQuestion className="h-4 w-4 text-primary" aria-hidden="true" />
                        Take Quiz
                      </Button>
                      <Button
                        type="button"
                        variant="secondary"
                        onClick={() => setEvidenceSkill(skill)}
                      >
                        <Link2 className="h-4 w-4 text-primary" aria-hidden="true" />
                        Add Project URL
                      </Button>
                    </div>
                  </div>

                  {skillEvidence.length > 0 ? (
                    <ul className="space-y-2 rounded-lg bg-surface p-3 text-xs">
                      {skillEvidence.map((ev) => (
                        <li
                          key={ev.id}
                          className="flex flex-wrap items-center justify-between gap-2"
                        >
                          <div className="flex items-center gap-2">
                            <Badge tone="neutral">{ev.evidence_type}</Badge>
                            <span className="font-medium text-ink">{ev.title}</span>
                            {ev.url ? (
                              <a
                                href={ev.url}
                                target="_blank"
                                rel="noreferrer noopener"
                                className="inline-flex items-center gap-1 text-primary hover:underline"
                              >
                                Open link
                                <ExternalLink className="h-3 w-3" aria-hidden="true" />
                              </a>
                            ) : null}
                          </div>
                          {ev.evidence_type === "project_url" ? (
                            <button
                              type="button"
                              onClick={() => void handleDeleteEvidence(ev.id)}
                              aria-label={`Remove ${ev.title || "evidence"}`}
                              className="rounded p-1 text-muted hover:text-danger"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          ) : null}
                        </li>
                      ))}
                    </ul>
                  ) : null}
                </Card>
              );
            })}
          </div>
        )}
      </div>

      {/* Add Project Evidence Modal */}
      <Modal
        open={Boolean(evidenceSkill)}
        title={`Attach Project Evidence · ${evidenceSkill?.skill_name || ""}`}
        onClose={() => setEvidenceSkill(null)}
      >
        <form onSubmit={(e) => void handleAddEvidence(e)} className="space-y-4">
          <Input
            label="Project or repository title"
            required
            placeholder="Interrupt-driven UART Ring Buffer"
            value={evTitle}
            onChange={(e) => setEvTitle(e.target.value)}
          />
          <Input
            label="Project URL (https:// or http://)"
            type="url"
            required
            placeholder="https://github.com/username/project"
            value={evUrl}
            onChange={(e) => setEvUrl(e.target.value)}
          />
          <Textarea
            label="Notes (optional)"
            rows={2}
            placeholder="What you built and verified."
            value={evNotes}
            onChange={(e) => setEvNotes(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setEvidenceSkill(null)}>
              Cancel
            </Button>
            <Button type="submit" loading={evSubmitting}>
              Attach Evidence
            </Button>
          </div>
        </form>
      </Modal>

      {/* Skill Quiz Modal */}
      <Modal
        open={Boolean(quizSkill)}
        title={`Skill Verification Quiz · ${quizSkill?.skill_name || ""}`}
        onClose={() => setQuizSkill(null)}
      >
        {quizLoading ? (
          <div className="space-y-3">
            <Skeleton className="h-16 w-full" />
            <Skeleton className="h-16 w-full" />
          </div>
        ) : quizResult ? (
          <div className="space-y-4">
            <div className="rounded-lg border border-border bg-surface p-4">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-ink">Score</span>
                <span className="font-serif text-2xl font-semibold text-primary">
                  {quizResult.attempt.score_percent.toFixed(0)}% (
                  {quizResult.attempt.correct_count}/{quizResult.attempt.total_questions})
                </span>
              </div>
              <p className="mt-1 text-xs text-muted">
                {quizResult.attempt.passed
                  ? "Passed (>=70%). Evidence confidence upgraded."
                  : "Below 70% passing threshold. Review the explanations below and retry."}
              </p>
            </div>

            <div className="space-y-3">
              {quizResult.feedback.map((item) => (
                <div
                  key={item.order_index}
                  className="rounded-lg border border-border bg-bg p-3 text-xs space-y-1"
                >
                  <p className="font-medium text-ink">
                    Q{item.order_index}. {item.prompt}
                  </p>
                  <p className={item.is_correct ? "text-primary font-medium" : "text-danger font-medium"}>
                    {item.is_correct ? "Correct" : "Incorrect"}
                  </p>
                  <p className="text-muted">{item.explanation}</p>
                </div>
              ))}
            </div>

            <div className="flex justify-end">
              <Button type="button" onClick={() => setQuizSkill(null)}>
                Done
              </Button>
            </div>
          </div>
        ) : quizPayload ? (
          <form onSubmit={(e) => void submitQuiz(e)} className="space-y-5">
            <p className="text-xs text-muted">
              Passing threshold: {quizPayload.passing_threshold}% · Graded deterministically on
              the server.
            </p>
            {quizPayload.questions.map((q) => (
              <fieldset key={q.id} className="space-y-2 rounded-lg border border-border p-3.5">
                <legend className="px-1 text-sm font-medium text-ink">
                  {q.order_index}. {q.prompt}
                </legend>
                <div className="space-y-2">
                  {q.options.map((opt, idx) => {
                    const checked = quizAnswers[q.order_index] === idx;
                    return (
                      <label
                        key={idx}
                        className={`flex cursor-pointer items-center gap-2.5 rounded-lg border px-3 py-2 text-sm transition-colors ${
                          checked
                            ? "border-primary bg-primary-soft text-ink"
                            : "border-border bg-bg text-ink hover:bg-surface"
                        }`}
                      >
                        <input
                          type="radio"
                          name={`q-${q.order_index}`}
                          checked={checked}
                          onChange={() =>
                            setQuizAnswers((prev) => ({ ...prev, [q.order_index]: idx }))
                          }
                        />
                        <span>{opt}</span>
                      </label>
                    );
                  })}
                </div>
              </fieldset>
            ))}
            <div className="flex justify-end gap-2">
              <Button type="button" variant="secondary" onClick={() => setQuizSkill(null)}>
                Cancel
              </Button>
              <Button type="submit" loading={quizSubmitting}>
                Submit Answers
              </Button>
            </div>
          </form>
        ) : null}
      </Modal>

      {templates.length > 0 ? (
        <div className="mt-8 space-y-4">
          <div className="flex items-center gap-2">
            <ClipboardCheck className="h-5 w-5 text-primary" aria-hidden="true" />
            <h2 className="font-serif text-2xl font-semibold text-ink">
              Discipline Rubric Assessments (M14)
            </h2>
          </div>
          {rubricMessage ? (
            <div
              role="status"
              className="rounded-lg border border-primary/30 bg-primary-soft px-3 py-2 text-sm text-primary"
            >
              {rubricMessage}
            </div>
          ) : null}
          <div className="grid gap-4 md:grid-cols-2">
            {templates.slice(0, 6).map((tmpl) => (
              <Card key={tmpl.id} className="flex flex-col justify-between gap-3">
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <Badge tone="neutral">{tmpl.assessment_type}</Badge>
                    <span className="font-mono text-xs text-muted">
                      Pass ≥ {tmpl.passing_score}%
                    </span>
                  </div>
                  <h3 className="mt-2 font-serif text-lg font-semibold text-ink">{tmpl.title}</h3>
                  <p className="text-xs font-medium text-primary">{tmpl.skill_name}</p>
                  <p className="mt-1 text-sm text-muted">{tmpl.instructions}</p>
                </div>
                <Button
                  type="button"
                  variant="secondary"
                  onClick={() => {
                    setActiveTemplate(tmpl);
                    setRubricResponse("");
                    setRubricUrl("");
                  }}
                >
                  Open Rubric Submission
                </Button>
              </Card>
            ))}
          </div>
        </div>
      ) : null}

      <Modal
        open={Boolean(activeTemplate)}
        title={`Rubric Assessment · ${activeTemplate?.title || ""}`}
        onClose={() => setActiveTemplate(null)}
      >
        {activeTemplate ? (
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              setRubricSubmitting(true);
              setError(null);
              try {
                const selfScores: Record<string, number> = {};
                for (const item of activeTemplate.rubric) {
                  if (item.criterion && item.max_points) {
                    selfScores[item.criterion] = item.max_points;
                  }
                }
                const res = await apiRequest<{
                  score_percent: number;
                  status: string;
                  diff?: RecalculationDiff | null;
                }>("/api/v1/assessments/submit", {
                  method: "POST",
                  body: JSON.stringify({
                    template_id: activeTemplate.id,
                    response_text: rubricResponse.trim() || undefined,
                    attachment_url: rubricUrl.trim() || undefined,
                    self_check_scores: selfScores,
                    accommodations_applied: [],
                  }),
                });
                if (res.diff) setDiff(res.diff);
                setRubricMessage(
                  `Submitted "${activeTemplate.title}" (${res.score_percent.toFixed(0)}%, status: ${res.status}).`
                );
                setActiveTemplate(null);
                await loadData();
              } catch (err: unknown) {
                setError(
                  err instanceof ApiError ? err.message : "Failed to submit rubric assessment."
                );
              } finally {
                setRubricSubmitting(false);
              }
            }}
            className="space-y-4"
          >
            <p className="text-sm text-muted">{activeTemplate.instructions}</p>
            <Textarea
              label="Structured response / methodology"
              rows={3}
              value={rubricResponse}
              onChange={(e) => setRubricResponse(e.target.value)}
              placeholder="Explain your solution, calculations, or design rationale..."
            />
            <Input
              label="Optional artifact / repository URL (https://)"
              type="url"
              value={rubricUrl}
              onChange={(e) => setRubricUrl(e.target.value)}
              placeholder="https://github.com/username/artifact"
            />
            <div className="flex justify-end gap-2">
              <Button type="button" variant="secondary" onClick={() => setActiveTemplate(null)}>
                Cancel
              </Button>
              <Button type="submit" loading={rubricSubmitting}>
                Submit for Review
              </Button>
            </div>
          </form>
        ) : null}
      </Modal>
    </AppShell>
  );
}
