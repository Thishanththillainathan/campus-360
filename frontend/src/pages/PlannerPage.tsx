import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { Calendar, CheckCircle2, Clock, Link2, Plus, Trash2 } from "lucide-react";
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
import type { PlannerTaskItem, RoadmapResponse } from "../lib/types";

type PlannerTab = "all" | "today" | "upcoming" | "overdue" | "done";

function todayIso(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export function PlannerPage() {
  const [tasks, setTasks] = useState<PlannerTaskItem[]>([]);
  const [roadmap, setRoadmap] = useState<RoadmapResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<PlannerTab>("all");

  // Create modal
  const [createOpen, setCreateOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [dueDate, setDueDate] = useState(todayIso());
  const [priority, setPriority] = useState<"low" | "medium" | "high">("medium");
  const [roadmapTaskId, setRoadmapTaskId] = useState("");
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadPlanner = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [taskRows, roadmapData] = await Promise.all([
        apiRequest<PlannerTaskItem[]>("/api/v1/planner"),
        apiRequest<RoadmapResponse>("/api/v1/roadmap").catch(() => null),
      ]);
      setTasks(taskRows);
      setRoadmap(roadmapData);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not load planner tasks.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadPlanner();
  }, [loadPlanner]);

  const roadmapOptions = useMemo(() => {
    if (!roadmap) return [];
    return roadmap.stages.flatMap((st) =>
      st.tasks.map((t) => ({
        id: t.id,
        label: `${t.skill_name}: ${t.title}${t.is_locked ? " (Locked)" : ""}`,
      }))
    );
  }, [roadmap]);

  const today = todayIso();

  const filteredTasks = useMemo(() => {
    return tasks.filter((t) => {
      if (tab === "done") return t.status === "done";
      if (tab === "today") return t.status !== "done" && t.due_date === today;
      if (tab === "upcoming") return t.status !== "done" && t.due_date !== null && t.due_date > today;
      if (tab === "overdue") return t.status !== "done" && t.due_date !== null && t.due_date < today;
      return true;
    });
  }, [tasks, tab, today]);

  const counts = useMemo(() => {
    return {
      all: tasks.length,
      today: tasks.filter((t) => t.status !== "done" && t.due_date === today).length,
      upcoming: tasks.filter((t) => t.status !== "done" && t.due_date !== null && t.due_date > today).length,
      overdue: tasks.filter((t) => t.status !== "done" && t.due_date !== null && t.due_date < today).length,
      done: tasks.filter((t) => t.status === "done").length,
    };
  }, [tasks, today]);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await apiRequest<PlannerTaskItem>("/api/v1/planner", {
        method: "POST",
        body: JSON.stringify({
          title,
          due_date: dueDate || null,
          priority,
          status: "todo",
          roadmap_task_id: roadmapTaskId || null,
          notes: notes || null,
        }),
      });
      setCreateOpen(false);
      setTitle("");
      setNotes("");
      setRoadmapTaskId("");
      await loadPlanner();
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not create planner task.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleStatusChange = async (
    taskId: string,
    status: "todo" | "in_progress" | "done"
  ) => {
    setError(null);
    try {
      const updated = await apiRequest<PlannerTaskItem>(`/api/v1/planner/${taskId}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      setTasks((prev) => prev.map((t) => (t.id === taskId ? updated : t)));
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not update task status.");
    }
  };

  const handleDelete = async (taskId: string) => {
    setError(null);
    try {
      await apiRequest<{ message: string }>(`/api/v1/planner/${taskId}`, {
        method: "DELETE",
      });
      setTasks((prev) => prev.filter((t) => t.id !== taskId));
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not delete task.");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-wide text-primary">
              Weekly Execution
            </p>
            <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">
              Student Planner
            </h1>
            <p className="mt-1 text-sm text-muted">
              Schedule study sessions with due dates, priorities, and direct roadmap task links.
            </p>
          </div>
          <Button type="button" onClick={() => setCreateOpen(true)}>
            <Plus className="h-4 w-4" aria-hidden="true" />
            Add Study Task
          </Button>
        </div>

        {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}

        <div className="flex flex-wrap gap-2" role="tablist" aria-label="Planner views">
          {(
            [
              ["all", `All (${counts.all})`],
              ["today", `Today (${counts.today})`],
              ["upcoming", `Upcoming (${counts.upcoming})`],
              ["overdue", `Overdue (${counts.overdue})`],
              ["done", `Completed (${counts.done})`],
            ] as [PlannerTab, string][]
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

        {loading ? (
          <div className="space-y-3">
            <Skeleton className="h-20" />
            <Skeleton className="h-20" />
          </div>
        ) : filteredTasks.length === 0 ? (
          <EmptyState
            icon={<Calendar className="h-8 w-8" />}
            title="No planner tasks in this view"
            description="Create a task and optionally link it to a roadmap milestone to stay on pace."
            action={
              <Button type="button" onClick={() => setCreateOpen(true)}>
                <Plus className="h-4 w-4" aria-hidden="true" />
                Add First Task
              </Button>
            }
          />
        ) : (
          <div className="space-y-3">
            {filteredTasks.map((task) => {
              const isOverdue =
                task.status !== "done" && task.due_date !== null && task.due_date < today;

              return (
                <Card key={task.id} className="flex flex-wrap items-center justify-between gap-4">
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2
                        className={`font-serif text-lg font-semibold ${
                          task.status === "done" ? "line-through text-muted" : "text-ink"
                        }`}
                      >
                        {task.title}
                      </h2>
                      <Badge
                        tone={
                          task.priority === "high"
                            ? "danger"
                            : task.priority === "medium"
                              ? "warning"
                              : "neutral"
                        }
                      >
                        {task.priority}
                      </Badge>
                      {task.status === "done" ? (
                        <Badge tone="primary">
                          <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                          Done
                        </Badge>
                      ) : isOverdue ? (
                        <Badge tone="danger">Overdue</Badge>
                      ) : null}
                    </div>

                    {task.notes ? <p className="text-sm text-muted">{task.notes}</p> : null}

                    <div className="flex flex-wrap items-center gap-3 text-xs text-muted">
                      {task.due_date ? (
                        <span className="inline-flex items-center gap-1 font-mono">
                          <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                          Due {task.due_date}
                        </span>
                      ) : null}
                      {task.roadmap_task_title ? (
                        <span className="inline-flex items-center gap-1 text-primary">
                          <Link2 className="h-3.5 w-3.5" aria-hidden="true" />
                          Linked: {task.roadmap_task_title}
                        </span>
                      ) : null}
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <select
                      aria-label={`Status for ${task.title}`}
                      value={task.status}
                      onChange={(e) =>
                        void handleStatusChange(
                          task.id,
                          e.target.value as "todo" | "in_progress" | "done"
                        )
                      }
                      className="rounded-lg border border-border bg-bg px-3 py-1.5 text-xs font-medium text-ink"
                    >
                      <option value="todo">To Do</option>
                      <option value="in_progress">In Progress</option>
                      <option value="done">Done</option>
                    </select>
                    <button
                      type="button"
                      onClick={() => void handleDelete(task.id)}
                      aria-label={`Delete ${task.title}`}
                      className="rounded-lg border border-border p-2 text-muted hover:bg-surface hover:text-danger"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </Card>
              );
            })}
          </div>
        )}
      </div>

      <Modal open={createOpen} title="New Planner Task" onClose={() => setCreateOpen(false)}>
        <form onSubmit={(e) => void handleCreate(e)} className="space-y-4">
          <Input
            label="Task title"
            required
            placeholder="Practice UART interrupt ring buffer"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <div className="grid gap-4 sm:grid-cols-2">
            <Input
              label="Due date"
              type="date"
              value={dueDate}
              onChange={(e) => setDueDate(e.target.value)}
            />
            <div className="space-y-1.5">
              <label htmlFor="planner-priority" className="block text-sm font-medium text-ink">
                Priority
              </label>
              <select
                id="planner-priority"
                value={priority}
                onChange={(e) => setPriority(e.target.value as "low" | "medium" | "high")}
                className="w-full rounded-lg border border-border bg-bg px-3.5 py-2.5 text-sm text-ink"
              >
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
              </select>
            </div>
          </div>

          <div className="space-y-1.5">
            <label htmlFor="planner-roadmap-link" className="block text-sm font-medium text-ink">
              Link to roadmap task (optional)
            </label>
            <select
              id="planner-roadmap-link"
              value={roadmapTaskId}
              onChange={(e) => setRoadmapTaskId(e.target.value)}
              className="w-full rounded-lg border border-border bg-bg px-3.5 py-2.5 text-sm text-ink"
            >
              <option value="">None (standalone study task)</option>
              {roadmapOptions.map((opt) => (
                <option key={opt.id} value={opt.id}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <Textarea
            label="Notes (optional)"
            rows={2}
            placeholder="Target 2 focused hours before lab."
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
          />

          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setCreateOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={submitting}>
              Save Task
            </Button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
