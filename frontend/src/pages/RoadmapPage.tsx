import { useCallback, useEffect, useState } from "react";
import {
  CalendarClock,
  CheckCircle2,
  Clock,
  ExternalLink,
  Lock,
  RefreshCw,
} from "lucide-react";
import { DiffBanner } from "../components/domain/DiffBanner";
import { DisclaimerBadge } from "../components/domain/DisclaimerBadge";
import { AppShell } from "../components/layout/AppShell";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { EmptyState } from "../components/ui/EmptyState";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Skeleton } from "../components/ui/Skeleton";
import { ApiError, apiRequest } from "../lib/api";
import type { RecalculationDiff, RoadmapResponse } from "../lib/types";

interface PersonalizedSchedule {
  weekly_hours: number;
  session_length_minutes: number;
  preferred_modality: "balanced" | "reading" | "hands_on" | "project_first";
  due_revisions_count: number;
  sessions: Array<{
    day: string;
    focus_type: "roadmap_task" | "revision_review";
    skill_slug: string;
    skill_name: string;
    title: string;
    allocated_minutes: number;
    reason: string;
  }>;
}

export function RoadmapPage() {
  const [roadmap, setRoadmap] = useState<RoadmapResponse | null>(null);
  const [schedule, setSchedule] = useState<PersonalizedSchedule | null>(null);
  const [modality, setModality] = useState<
    "balanced" | "reading" | "hands_on" | "project_first"
  >("balanced");
  const [savingPrefs, setSavingPrefs] = useState(false);
  const [loading, setLoading] = useState(true);
  const [recalculating, setRecalculating] = useState(false);
  const [completingTaskId, setCompletingTaskId] = useState<string | null>(null);
  const [diff, setDiff] = useState<RecalculationDiff | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadRoadmap = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [data, sched] = await Promise.all([
        apiRequest<RoadmapResponse>("/api/v1/roadmap"),
        apiRequest<PersonalizedSchedule>("/api/v1/learning/schedule").catch(() => null),
      ]);
      setRoadmap(data);
      if (sched && Array.isArray(sched.sessions)) {
        setSchedule(sched);
        setModality(sched.preferred_modality);
      }
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not load roadmap.");
    } finally {
      setLoading(false);
    }
  }, []);

  const handleUpdateModality = async (
    nextModality: "balanced" | "reading" | "hands_on" | "project_first"
  ) => {
    setModality(nextModality);
    setSavingPrefs(true);
    setError(null);
    try {
      await apiRequest("/api/v1/learning/preferences", {
        method: "PUT",
        body: JSON.stringify({
          preferred_modality: nextModality,
          session_length_minutes: schedule?.session_length_minutes || 60,
          study_days: ["Mon", "Wed", "Fri", "Sat"],
          revision_interval_days: 7,
        }),
      });
      const sched = await apiRequest<PersonalizedSchedule>("/api/v1/learning/schedule");
      setSchedule(sched);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Failed to update study preferences.");
    } finally {
      setSavingPrefs(false);
    }
  };

  useEffect(() => {
    void loadRoadmap();
  }, [loadRoadmap]);

  const handleRecalculate = async () => {
    setRecalculating(true);
    setError(null);
    try {
      const data = await apiRequest<RoadmapResponse>("/api/v1/roadmap/generate", {
        method: "POST",
      });
      setRoadmap(data);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not recalculate roadmap.");
    } finally {
      setRecalculating(false);
    }
  };

  const handleCompleteTask = async (taskId: string) => {
    setCompletingTaskId(taskId);
    setError(null);
    try {
      const res = await apiRequest<{
        roadmap: RoadmapResponse;
        diff: RecalculationDiff;
      }>(`/api/v1/roadmap/tasks/${taskId}/complete`, {
        method: "POST",
      });
      setRoadmap(res.roadmap);
      setDiff(res.diff);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not complete task.");
    } finally {
      setCompletingTaskId(null);
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-wide text-primary">
              Prerequisite-Ordered Stages
            </p>
            <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">
              Adaptive Learning Roadmap
            </h1>
            <p className="mt-1 text-sm text-muted">
              {roadmap
                ? `${roadmap.career_title} · ${roadmap.completed_tasks}/${roadmap.total_tasks} tasks completed`
                : "Stages unlock sequentially as foundational competencies reach required evidence."}
            </p>
          </div>
          <Button
            type="button"
            variant="secondary"
            loading={recalculating}
            onClick={() => void handleRecalculate()}
          >
            <RefreshCw className="h-4 w-4" aria-hidden="true" />
            Recalculate Roadmap
          </Button>
        </div>

        {diff ? <DiffBanner diff={diff} onDismiss={() => setDiff(null)} /> : null}
        {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}

        {loading ? (
          <div className="space-y-4">
            <Skeleton className="h-24" />
            <Skeleton className="h-44" />
          </div>
        ) : roadmap && roadmap.stages.length === 0 ? (
          <EmptyState
            title="All career competencies met"
            description="Every required skill in your target track is currently satisfied by verified evidence."
          />
        ) : roadmap ? (
          <>
            <Card className="bg-surface">
              <div className="grid gap-4 sm:grid-cols-3">
                <div>
                  <span className="text-xs text-muted">Claimed coverage</span>
                  <p className="font-serif text-2xl font-semibold text-ink">
                    {roadmap.claimed_coverage.toFixed(1)}%
                  </p>
                </div>
                <div>
                  <span className="text-xs text-muted">Evidenced coverage</span>
                  <p className="font-serif text-2xl font-semibold text-primary">
                    {roadmap.evidenced_coverage.toFixed(1)}%
                  </p>
                </div>
                <div>
                  <span className="text-xs text-muted">Tasks completed</span>
                  <p className="font-serif text-2xl font-semibold text-ink">
                    {roadmap.completed_tasks} / {roadmap.total_tasks}
                  </p>
                </div>
              </div>
            </Card>

            <div className="space-y-6">
              {roadmap.stages.map((stage) => (
                <section key={stage.id} className="space-y-3">
                  <div className="flex items-center justify-between border-b border-border pb-2">
                    <h2 className="font-serif text-2xl font-semibold text-ink">
                      {stage.title}
                    </h2>
                    <span className="font-mono text-xs text-muted">
                      Topological depth {stage.depth}
                    </span>
                  </div>

                  <div className="grid gap-4 md:grid-cols-2">
                    {stage.tasks.map((task) => (
                      <Card
                        key={task.id}
                        className={`flex flex-col justify-between gap-4 ${
                          task.is_locked ? "bg-surface opacity-85" : "bg-bg"
                        }`}
                      >
                        <div className="space-y-2">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <Badge tone="neutral">{task.skill_name}</Badge>
                            <div className="flex items-center gap-2">
                              <Badge tone="neutral">{task.task_type}</Badge>
                              <span className="inline-flex items-center gap-1 font-mono text-xs text-muted">
                                <Clock className="h-3 w-3" aria-hidden="true" />
                                {task.estimated_hours}h
                              </span>
                            </div>
                          </div>

                          <h3 className="font-serif text-lg font-semibold text-ink">
                            {task.title}
                          </h3>
                          <p className="text-sm text-muted">{task.description}</p>

                          {task.is_locked && task.lock_reason ? (
                            <p className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-bg px-2.5 py-1.5 text-xs text-muted">
                              <Lock className="h-3.5 w-3.5 text-locked" aria-hidden="true" />
                              <span>{task.lock_reason}</span>
                            </p>
                          ) : null}
                        </div>

                        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-3">
                          <a
                            href={task.resource_url}
                            target="_blank"
                            rel="noreferrer noopener"
                            className="inline-flex items-center gap-1.5 text-xs font-medium text-primary hover:underline"
                          >
                            Open official resource
                            <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                          </a>

                          {task.is_completed ? (
                            <Badge tone="primary">
                              <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                              Completed
                            </Badge>
                          ) : (
                            <Button
                              type="button"
                              disabled={task.is_locked}
                              loading={completingTaskId === task.id}
                              onClick={() => void handleCompleteTask(task.id)}
                            >
                              {task.is_locked ? "Locked" : "Mark Complete"}
                            </Button>
                          )}
                        </div>
                      </Card>
                    ))}
                  </div>
                </section>
              ))}
            </div>

            <DisclaimerBadge />

            {schedule ? (
              <Card className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <CalendarClock className="h-4 w-4 text-primary" aria-hidden="true" />
                      <h2 className="font-serif text-xl font-semibold text-ink">
                        Personalized Study Schedule (M16)
                      </h2>
                    </div>
                    <p className="mt-0.5 text-xs text-muted">
                      Built from your {schedule.weekly_hours}h/week availability · Due revisions:{" "}
                      {schedule.due_revisions_count}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <label htmlFor="modality-select" className="text-xs font-medium text-ink">
                      Modality:
                    </label>
                    <select
                      id="modality-select"
                      disabled={savingPrefs}
                      value={modality}
                      onChange={(e) =>
                        void handleUpdateModality(
                          e.target.value as
                            | "balanced"
                            | "reading"
                            | "hands_on"
                            | "project_first"
                        )
                      }
                      className="rounded-lg border border-border bg-bg px-2.5 py-1.5 text-xs text-ink"
                    >
                      <option value="balanced">Balanced</option>
                      <option value="reading">Reading First</option>
                      <option value="hands_on">Hands-on Practice</option>
                      <option value="project_first">Project First</option>
                    </select>
                  </div>
                </div>

                {schedule.sessions.length === 0 ? (
                  <p className="text-xs text-muted">
                    No active unlocked tasks need scheduling right now.
                  </p>
                ) : (
                  <div className="grid gap-3 sm:grid-cols-2">
                    {schedule.sessions.slice(0, 6).map((s, idx) => (
                      <div
                        key={`${s.day}-${s.skill_slug}-${idx}`}
                        className="rounded-lg border border-border bg-surface p-3"
                      >
                        <div className="flex items-center justify-between gap-2 text-xs">
                          <span className="font-mono font-semibold text-primary">
                            {s.day} · {s.allocated_minutes}m
                          </span>
                          <Badge tone={s.focus_type === "revision_review" ? "warning" : "neutral"}>
                            {s.focus_type === "revision_review" ? "Revision" : "Roadmap Task"}
                          </Badge>
                        </div>
                        <p className="mt-1 text-sm font-medium text-ink">{s.title}</p>
                        <p className="mt-0.5 text-xs text-muted">
                          {s.skill_name} — {s.reason}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </Card>
            ) : null}
          </>
        ) : null}
      </div>
    </AppShell>
  );
}
