import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { Calendar, CheckCircle2, Clock, Link2, Plus, Target, Trash2 } from "lucide-react";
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
import type {
  LearningGoalItem,
  PlannerTaskItem,
  RoadmapResponse,
  StudentEventItem,
} from "../lib/types";

type PlannerTab = "all" | "today" | "upcoming" | "overdue" | "done";
type PlannerSection = "tasks" | "calendar" | "goals";

function todayIso(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export function PlannerPage() {
  const [section, setSection] = useState<PlannerSection>("tasks");
  const [tasks, setTasks] = useState<PlannerTaskItem[]>([]);
  const [events, setEvents] = useState<StudentEventItem[]>([]);
  const [goals, setGoals] = useState<LearningGoalItem[]>([]);
  const [roadmap, setRoadmap] = useState<RoadmapResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<PlannerTab>("all");

  // Create task modal
  const [createOpen, setCreateOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [dueDate, setDueDate] = useState(todayIso());
  const [priority, setPriority] = useState<"low" | "medium" | "high">("medium");
  const [taskKind, setTaskKind] = useState<"study" | "assignment">("study");
  const [subject, setSubject] = useState("");
  const [roadmapTaskId, setRoadmapTaskId] = useState("");
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);

  // Create event modal
  const [eventOpen, setEventOpen] = useState(false);
  const [evTitle, setEvTitle] = useState("");
  const [evType, setEvType] = useState<"academic" | "class" | "exam" | "workshop" | "personal">("academic");
  const [evStart, setEvStart] = useState("");
  const [evDesc, setEvDesc] = useState("");

  // Create goal modal
  const [goalOpen, setGoalOpen] = useState(false);
  const [goalTitle, setGoalTitle] = useState("");
  const [goalPeriod, setGoalPeriod] = useState<"weekly" | "monthly" | "milestone">("weekly");
  const [goalTarget, setGoalTarget] = useState("");

  const loadPlanner = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [taskRows, roadmapData, eventRows, goalRows] = await Promise.all([
        apiRequest<PlannerTaskItem[]>("/api/v1/planner"),
        apiRequest<RoadmapResponse>("/api/v1/roadmap").catch(() => null),
        apiRequest<StudentEventItem[]>("/api/v1/planner/events").catch(() => []),
        apiRequest<LearningGoalItem[]>("/api/v1/planner/goals").catch(() => []),
      ]);
      setTasks(Array.isArray(taskRows) ? taskRows : []);
      setRoadmap(roadmapData);
      setEvents(
        Array.isArray(eventRows)
          ? eventRows.filter((e): e is StudentEventItem => "event_type" in e && "start_at" in e)
          : []
      );
      setGoals(
        Array.isArray(goalRows)
          ? goalRows.filter((g): g is LearningGoalItem => "goal_period" in g && "progress" in g)
          : []
      );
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
    if (!roadmap || !Array.isArray(roadmap.stages)) return [];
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
          task_kind: taskKind,
          subject: subject.trim() || null,
          roadmap_task_id: roadmapTaskId || null,
          notes: notes || null,
        }),
      });
      setCreateOpen(false);
      setTitle("");
      setNotes("");
      setSubject("");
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

  const handleCreateEvent = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await apiRequest("/api/v1/planner/events", {
        method: "POST",
        body: JSON.stringify({
          title: evTitle,
          event_type: evType,
          start_at: new Date(evStart).toISOString(),
          description: evDesc.trim() || null,
        }),
      });
      setEventOpen(false);
      setEvTitle("");
      setEvStart("");
      setEvDesc("");
      await loadPlanner();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create event.");
    }
  };

  const handleDeleteEvent = async (eventId: string) => {
    await apiRequest(`/api/v1/planner/events/${eventId}`, { method: "DELETE" });
    setEvents((prev) => prev.filter((e) => e.id !== eventId));
  };

  const handleCreateGoal = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await apiRequest("/api/v1/planner/goals", {
        method: "POST",
        body: JSON.stringify({
          title: goalTitle,
          goal_period: goalPeriod,
          target_date: goalTarget || null,
          progress: 0,
        }),
      });
      setGoalOpen(false);
      setGoalTitle("");
      setGoalTarget("");
      await loadPlanner();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create learning goal.");
    }
  };

  const handleUpdateGoalProgress = async (goal: LearningGoalItem, progress: number) => {
    const updated = await apiRequest<LearningGoalItem>(`/api/v1/planner/goals/${goal.id}`, {
      method: "PATCH",
      body: JSON.stringify({ progress }),
    });
    setGoals((prev) => prev.map((g) => (g.id === goal.id ? updated : g)));
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-wide text-primary">
              Smart Student Planner
            </p>
            <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">
              Student Planner, Calendar &amp; Goals
            </h1>
            <p className="mt-1 text-sm text-muted">
              Manage study tasks, academic assignments, calendar events, learning goals, and roadmap milestones.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button type="button" variant="secondary" onClick={() => setEventOpen(true)}>
              <Calendar className="h-4 w-4" aria-hidden="true" />
              Add Event
            </Button>
            <Button type="button" variant="secondary" onClick={() => setGoalOpen(true)}>
              <Target className="h-4 w-4" aria-hidden="true" />
              Add Goal
            </Button>
            <Button type="button" onClick={() => setCreateOpen(true)}>
              <Plus className="h-4 w-4" aria-hidden="true" />
              Add Study Task
            </Button>
          </div>
        </div>

        {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}

        {/* Summary Dashboard Strip */}
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Card className="bg-surface">
            <p className="text-xs font-medium uppercase text-muted">Due Today</p>
            <p className="mt-1 font-serif text-2xl font-semibold text-ink">{counts.today}</p>
          </Card>
          <Card className="bg-surface">
            <p className="text-xs font-medium uppercase text-muted">Overdue Tasks</p>
            <p className="mt-1 font-serif text-2xl font-semibold text-danger">{counts.overdue}</p>
          </Card>
          <Card className="bg-surface">
            <p className="text-xs font-medium uppercase text-muted">Calendar Events</p>
            <p className="mt-1 font-serif text-2xl font-semibold text-ink">{events.length}</p>
          </Card>
          <Card className="bg-surface">
            <p className="text-xs font-medium uppercase text-muted">Learning Goals</p>
            <p className="mt-1 font-serif text-2xl font-semibold text-primary">
              {goals.filter((g) => g.status === "completed").length}/{goals.length}
            </p>
          </Card>
        </div>

        {/* Section Switcher */}
        <div className="flex flex-wrap gap-2 border-b border-border pb-3">
          {(
            [
              ["tasks", `Tasks & Assignments (${tasks.length})`],
              ["calendar", `Academic Calendar (${events.length})`],
              ["goals", `Learning Goals (${goals.length})`],
            ] as [PlannerSection, string][]
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setSection(key)}
              className={`rounded-lg px-3.5 py-1.5 text-xs font-medium ${
                section === key
                  ? "bg-primary-soft text-primary"
                  : "text-muted hover:bg-surface hover:text-ink"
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
        ) : section === "tasks" ? (
          <>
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

            {filteredTasks.length === 0 ? (
              <EmptyState
                icon={<Calendar className="h-8 w-8" />}
                title="No planner tasks in this view"
                description="Create a task or assignment and optionally link it to a roadmap milestone."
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
                          {task.task_kind === "assignment" ? (
                            <Badge tone="neutral">Assignment</Badge>
                          ) : null}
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
                          {task.subject ? <span>Subject: {task.subject}</span> : null}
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
          </>
        ) : section === "calendar" ? (
          <div className="space-y-3">
            {events.length === 0 ? (
              <EmptyState
                icon={<Calendar className="h-8 w-8" />}
                title="No calendar events scheduled"
                description="Add classes, exams, workshops, or personal milestones to your academic calendar."
                action={
                  <Button type="button" onClick={() => setEventOpen(true)}>
                    Add Calendar Event
                  </Button>
                }
              />
            ) : (
              events.map((ev) => (
                <Card key={ev.id} className="flex items-center justify-between gap-4">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <Badge tone="primary">{ev.event_type}</Badge>
                      <h2 className="font-serif text-lg font-semibold text-ink">{ev.title}</h2>
                    </div>
                    <p className="text-xs font-mono text-muted">
                      {new Date(ev.start_at).toLocaleString()}
                    </p>
                    {ev.description ? <p className="text-xs text-muted">{ev.description}</p> : null}
                  </div>
                  <button
                    type="button"
                    onClick={() => void handleDeleteEvent(ev.id)}
                    aria-label={`Delete event ${ev.title}`}
                    className="rounded-lg border border-border p-2 text-muted hover:text-danger"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </Card>
              ))
            )}
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {goals.length === 0 ? (
              <div className="md:col-span-2">
                <EmptyState
                  icon={<Target className="h-8 w-8" />}
                  title="No learning goals yet"
                  description="Track weekly, monthly, or milestone goals and earn achievements as you hit 100%."
                  action={
                    <Button type="button" onClick={() => setGoalOpen(true)}>
                      Create Learning Goal
                    </Button>
                  }
                />
              </div>
            ) : (
              goals.map((g) => (
                <Card key={g.id} className="space-y-3">
                  <div className="flex items-center justify-between">
                    <Badge tone={g.status === "completed" ? "primary" : "neutral"}>
                      {g.goal_period} · {g.status}
                    </Badge>
                    {g.target_date ? (
                      <span className="font-mono text-xs text-muted">Target: {g.target_date}</span>
                    ) : null}
                  </div>
                  <h2 className="font-serif text-lg font-semibold text-ink">{g.title}</h2>
                  <div className="space-y-1">
                    <div className="flex justify-between text-xs font-mono">
                      <span>Progress</span>
                      <span>{g.progress}%</span>
                    </div>
                    <input
                      type="range"
                      min={0}
                      max={100}
                      step={25}
                      value={g.progress}
                      onChange={(e) => void handleUpdateGoalProgress(g, Number(e.target.value))}
                      className="w-full accent-primary"
                    />
                  </div>
                </Card>
              ))
            )}
          </div>
        )}
      </div>

      {/* Create Task Modal */}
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
            <div className="space-y-1.5">
              <label htmlFor="planner-kind" className="block text-sm font-medium text-ink">
                Type
              </label>
              <select
                id="planner-kind"
                value={taskKind}
                onChange={(e) => setTaskKind(e.target.value as "study" | "assignment")}
                className="w-full rounded-lg border border-border bg-bg px-3.5 py-2.5 text-sm text-ink"
              >
                <option value="study">Study Task</option>
                <option value="assignment">Academic Assignment</option>
              </select>
            </div>
            <Input
              label="Subject (optional)"
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              placeholder="Embedded Systems / DBMS"
            />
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

      {/* Create Event Modal */}
      <Modal open={eventOpen} title="Add Calendar Event" onClose={() => setEventOpen(false)}>
        <form onSubmit={(e) => void handleCreateEvent(e)} className="space-y-3">
          <Input
            label="Event Title"
            required
            value={evTitle}
            onChange={(e) => setEvTitle(e.target.value)}
            placeholder="Operating Systems Mid-Sem Exam"
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1">
              <label htmlFor="ev-type" className="block text-sm font-medium text-ink">
                Event Type
              </label>
              <select
                id="ev-type"
                value={evType}
                onChange={(e) =>
                  setEvType(
                    e.target.value as "academic" | "class" | "exam" | "workshop" | "personal"
                  )
                }
                className="w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-ink"
              >
                <option value="academic">Academic</option>
                <option value="class">Class</option>
                <option value="exam">Examination</option>
                <option value="workshop">Workshop</option>
                <option value="personal">Personal</option>
              </select>
            </div>
            <Input
              label="Start Date & Time"
              type="datetime-local"
              required
              value={evStart}
              onChange={(e) => setEvStart(e.target.value)}
            />
          </div>
          <Textarea
            label="Description (optional)"
            rows={2}
            value={evDesc}
            onChange={(e) => setEvDesc(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setEventOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Save Event</Button>
          </div>
        </form>
      </Modal>

      {/* Create Goal Modal */}
      <Modal open={goalOpen} title="Add Learning Goal" onClose={() => setGoalOpen(false)}>
        <form onSubmit={(e) => void handleCreateGoal(e)} className="space-y-3">
          <Input
            label="Goal Title"
            required
            value={goalTitle}
            onChange={(e) => setGoalTitle(e.target.value)}
            placeholder="Complete 3 placement aptitude mock sets"
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1">
              <label htmlFor="goal-period" className="block text-sm font-medium text-ink">
                Period
              </label>
              <select
                id="goal-period"
                value={goalPeriod}
                onChange={(e) =>
                  setGoalPeriod(e.target.value as "weekly" | "monthly" | "milestone")
                }
                className="w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-ink"
              >
                <option value="weekly">Weekly Goal</option>
                <option value="monthly">Monthly Goal</option>
                <option value="milestone">Personal Milestone</option>
              </select>
            </div>
            <Input
              label="Target Date"
              type="date"
              value={goalTarget}
              onChange={(e) => setGoalTarget(e.target.value)}
            />
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setGoalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit">Save Goal</Button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
