import { useCallback, useEffect, useState, type FormEvent } from "react";
import { CheckCircle2, Plus, UserCheck, Users, XCircle } from "lucide-react";
import { AppShell } from "../../components/layout/AppShell";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/EmptyState";
import { ErrorBanner } from "../../components/ui/ErrorBanner";
import { Input, Textarea } from "../../components/ui/Input";
import { Modal } from "../../components/ui/Modal";
import { Skeleton } from "../../components/ui/Skeleton";
import { ApiError, apiRequest } from "../../lib/api";
import type { TeamItem } from "../../lib/types";

interface SkillOption {
  slug: string;
  name: string;
  category: string;
}

interface JoinRequestItem {
  id: string;
  team_id: string;
  team_name: string;
  user_id: string;
  user_name: string;
  message: string | null;
  status: string;
  created_at: string;
}

interface TeamTaskItem {
  id: string;
  team_id: string;
  assigned_to: string | null;
  assigned_to_name: string | null;
  title: string;
  description: string | null;
  status: "todo" | "in_progress" | "done";
  milestone: string | null;
  due_at: string | null;
}

export function TeamsPage() {
  const [teams, setTeams] = useState<TeamItem[]>([]);
  const [skills, setSkills] = useState<SkillOption[]>([]);
  const [selectedTeam, setSelectedTeam] = useState<TeamItem | null>(null);
  const [joinRequests, setJoinRequests] = useState<JoinRequestItem[]>([]);
  const [teamTasks, setTeamTasks] = useState<TeamTaskItem[]>([]);

  const [search, setSearch] = useState("");
  const [skillFilter, setSkillFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [myTeamsOnly, setMyTeamsOnly] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Create Team Modal
  const [createOpen, setCreateOpen] = useState(false);
  const [teamName, setTeamName] = useState("");
  const [teamDesc, setTeamDesc] = useState("");
  const [teamCat, setTeamCat] = useState("software");
  const [teamMax, setTeamMax] = useState("5");
  const [teamSkills, setTeamSkills] = useState<string[]>([]);
  const [creating, setCreating] = useState(false);

  // Task form in workspace
  const [taskTitle, setTaskTitle] = useState("");
  const [taskMilestone, setTaskMilestone] = useState("");

  const loadTeams = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("q", search.trim());
      if (skillFilter) params.set("skill_slug", skillFilter);
      if (categoryFilter) params.set("category", categoryFilter);
      if (myTeamsOnly) params.set("my_teams_only", "true");

      const qs = params.toString() ? `?${params.toString()}` : "";
      const [tRows, skRows] = await Promise.all([
        apiRequest<TeamItem[]>(`/api/v1/teams${qs}`),
        apiRequest<SkillOption[]>("/api/v1/competencies"),
      ]);
      setTeams(tRows);
      setSkills(skRows);
      if (selectedTeam) {
        const refreshed = tRows.find((t) => t.id === selectedTeam.id) || null;
        setSelectedTeam(refreshed);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load teams.");
    } finally {
      setLoading(false);
    }
  }, [search, skillFilter, categoryFilter, myTeamsOnly, selectedTeam]);

  useEffect(() => {
    void loadTeams();
  }, [loadTeams]);

  const loadWorkspace = useCallback(async (team: TeamItem) => {
    try {
      if (team.is_owner) {
        const reqs = await apiRequest<JoinRequestItem[]>(`/api/v1/teams/${team.id}/join-requests`);
        setJoinRequests(reqs);
      } else {
        setJoinRequests([]);
      }
      if (team.is_member) {
        const tks = await apiRequest<TeamTaskItem[]>(`/api/v1/teams/${team.id}/tasks`);
        setTeamTasks(tks);
      } else {
        setTeamTasks([]);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load team workspace.");
    }
  }, []);

  useEffect(() => {
    if (selectedTeam) {
      void loadWorkspace(selectedTeam);
    }
  }, [selectedTeam, loadWorkspace]);

  const handleCreateTeam = async (e: FormEvent) => {
    e.preventDefault();
    setCreating(true);
    setError(null);
    try {
      const created = await apiRequest<TeamItem>("/api/v1/teams", {
        method: "POST",
        body: JSON.stringify({
          name: teamName,
          description: teamDesc,
          category: teamCat,
          max_members: Number(teamMax),
          visibility: "public",
          required_skill_slugs: teamSkills,
        }),
      });
      setCreateOpen(false);
      setTeamName("");
      setTeamDesc("");
      setTeamSkills([]);
      setNotice(`Created team "${created.name}".`);
      setSelectedTeam(created);
      await loadTeams();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create team.");
    } finally {
      setCreating(false);
    }
  };

  const handleRequestJoin = async (teamId: string) => {
    setError(null);
    setNotice(null);
    try {
      await apiRequest(`/api/v1/teams/${teamId}/join-requests`, {
        method: "POST",
        body: JSON.stringify({ message: "Excited to contribute skills to this project team!" }),
      });
      setNotice("Join request sent to the team owner.");
      await loadTeams();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not send join request.");
    }
  };

  const handleRespondRequest = async (reqId: string, statusVal: "approved" | "rejected") => {
    if (!selectedTeam) return;
    setError(null);
    try {
      await apiRequest(`/api/v1/teams/join-requests/${reqId}`, {
        method: "PATCH",
        body: JSON.stringify({ status: statusVal }),
      });
      setNotice(`Join request ${statusVal}.`);
      await loadTeams();
      await loadWorkspace(selectedTeam);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not process join request.");
    }
  };

  const handleCreateTask = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedTeam) return;
    setError(null);
    try {
      await apiRequest(`/api/v1/teams/${selectedTeam.id}/tasks`, {
        method: "POST",
        body: JSON.stringify({
          title: taskTitle,
          milestone: taskMilestone.trim() || null,
        }),
      });
      setTaskTitle("");
      setTaskMilestone("");
      await loadWorkspace(selectedTeam);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create team task.");
    }
  };

  const handleUpdateTaskStatus = async (
    taskId: string,
    statusVal: "todo" | "in_progress" | "done"
  ) => {
    if (!selectedTeam) return;
    try {
      await apiRequest(`/api/v1/teams/${selectedTeam.id}/tasks/${taskId}`, {
        method: "PATCH",
        body: JSON.stringify({ status: statusVal }),
      });
      await loadWorkspace(selectedTeam);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update team task.");
    }
  };

  const toggleSkill = (slug: string) => {
    setTeamSkills((prev) =>
      prev.includes(slug) ? prev.filter((s) => s !== slug) : [...prev, slug]
    );
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-wide text-primary">
              Student Collaboration
            </p>
            <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">
              Team Formation &amp; Project Workspaces
            </h1>
            <p className="mt-1 text-sm text-muted">
              Find teammates by skills and project category, manage join requests, and coordinate team tasks.
            </p>
          </div>
          <Button type="button" onClick={() => setCreateOpen(true)}>
            <Plus className="h-4 w-4" aria-hidden="true" />
            Create Team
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

        <Card>
          <div className="grid gap-3 md:grid-cols-4">
            <Input
              label="Search teams"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search name or description..."
            />
            <div>
              <label htmlFor="team-skill-filter" className="block text-sm font-medium text-ink mb-1">
                Filter by Skill
              </label>
              <select
                id="team-skill-filter"
                value={skillFilter}
                onChange={(e) => setSkillFilter(e.target.value)}
                className="w-full rounded-lg border border-border bg-bg px-3 py-2.5 text-sm text-ink"
              >
                <option value="">All Skills</option>
                {skills.map((s) => (
                  <option key={s.slug} value={s.slug}>
                    {s.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label htmlFor="team-cat-filter" className="block text-sm font-medium text-ink mb-1">
                Category
              </label>
              <select
                id="team-cat-filter"
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                className="w-full rounded-lg border border-border bg-bg px-3 py-2.5 text-sm text-ink"
              >
                <option value="">All Categories</option>
                <option value="software">Software</option>
                <option value="hardware">Hardware &amp; IoT</option>
                <option value="hackathon">Hackathon</option>
                <option value="research">Research</option>
                <option value="design">Design</option>
                <option value="finance">Finance &amp; Analytics</option>
              </select>
            </div>
            <div className="flex items-end pb-2">
              <label className="flex items-center gap-2 text-xs font-medium text-ink">
                <input
                  type="checkbox"
                  checked={myTeamsOnly}
                  onChange={(e) => setMyTeamsOnly(e.target.checked)}
                />
                My teams only
              </label>
            </div>
          </div>
        </Card>

        {loading ? (
          <Skeleton className="h-64" />
        ) : teams.length === 0 ? (
          <EmptyState
            icon={<Users className="h-8 w-8" />}
            title="No collaboration teams found"
            description="Create a new project team and specify the skills you are looking for."
            action={
              <Button type="button" onClick={() => setCreateOpen(true)}>
                Create First Team
              </Button>
            }
          />
        ) : (
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="space-y-3 lg:col-span-1">
              {teams.map((t) => (
                <Card
                  key={t.id}
                  className={`cursor-pointer space-y-2 transition-colors ${
                    selectedTeam?.id === t.id ? "border-primary bg-primary-soft/30" : ""
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => setSelectedTeam(t)}
                      className="text-left font-serif text-lg font-semibold text-ink hover:text-primary"
                    >
                      {t.name}
                    </button>
                    <Badge tone={t.is_member ? "primary" : "neutral"}>
                      {t.member_count}/{t.max_members}
                    </Badge>
                  </div>
                  <p className="text-xs text-muted line-clamp-2">{t.description}</p>
                  <div className="flex flex-wrap gap-1">
                    <Badge tone="neutral">{t.category}</Badge>
                    {t.required_skills.slice(0, 3).map((sk) => (
                      <Badge key={sk.skill_id} tone="primary">
                        {sk.skill_name}
                      </Badge>
                    ))}
                  </div>
                  <div className="flex items-center justify-between pt-2 border-t border-border text-xs">
                    <span className="text-muted">Lead: {t.owner_name}</span>
                    {t.is_member ? (
                      <Button
                        type="button"
                        variant="secondary"
                        className="px-2.5 py-1 text-xs"
                        onClick={() => setSelectedTeam(t)}
                      >
                        Open Workspace
                      </Button>
                    ) : t.my_request_status === "pending" ? (
                      <Badge tone="warning">Request Pending</Badge>
                    ) : (
                      <Button
                        type="button"
                        className="px-2.5 py-1 text-xs"
                        onClick={() => void handleRequestJoin(t.id)}
                      >
                        Request to Join
                      </Button>
                    )}
                  </div>
                </Card>
              ))}
            </div>

            <Card className="lg:col-span-2 space-y-5">
              {!selectedTeam ? (
                <div className="py-12 text-center text-sm text-muted">
                  Select a team on the left to inspect members, manage join requests, or work on tasks.
                </div>
              ) : (
                <>
                  <div className="flex flex-wrap items-start justify-between gap-3 border-b border-border pb-4">
                    <div>
                      <div className="flex items-center gap-2">
                        <h2 className="font-serif text-2xl font-semibold text-ink">
                          {selectedTeam.name}
                        </h2>
                        <Badge tone="primary">{selectedTeam.category}</Badge>
                      </div>
                      <p className="mt-1 text-sm text-muted">{selectedTeam.description}</p>
                    </div>
                    {!selectedTeam.is_member && selectedTeam.my_request_status !== "pending" ? (
                      <Button type="button" onClick={() => void handleRequestJoin(selectedTeam.id)}>
                        Request to Join
                      </Button>
                    ) : null}
                  </div>

                  {/* Members */}
                  <div className="space-y-2">
                    <h3 className="font-serif text-lg font-semibold text-ink">
                      Team Members ({selectedTeam.members.length}/{selectedTeam.max_members})
                    </h3>
                    <div className="grid gap-2 sm:grid-cols-2">
                      {selectedTeam.members.map((m) => (
                        <div
                          key={m.id}
                          className="flex items-center justify-between rounded-lg border border-border bg-surface p-2.5 text-xs"
                        >
                          <div>
                            <p className="font-medium text-ink">{m.full_name}</p>
                            {m.responsibilities ? (
                              <p className="text-muted">{m.responsibilities}</p>
                            ) : null}
                          </div>
                          <Badge tone={m.role === "owner" ? "primary" : "neutral"}>{m.role}</Badge>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Owner Join Request Manager */}
                  {selectedTeam.is_owner ? (
                    <div className="space-y-2 border-t border-border pt-4">
                      <h3 className="font-serif text-lg font-semibold text-ink">
                        Join Requests ({joinRequests.filter((r) => r.status === "pending").length} pending)
                      </h3>
                      {joinRequests.length === 0 ? (
                        <p className="text-xs text-muted">No join requests yet.</p>
                      ) : (
                        <div className="space-y-2">
                          {joinRequests.map((req) => (
                            <div
                              key={req.id}
                              className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-border p-3 text-xs"
                            >
                              <div>
                                <p className="font-medium text-ink">{req.user_name}</p>
                                {req.message ? <p className="text-muted">{req.message}</p> : null}
                              </div>
                              {req.status === "pending" ? (
                                <div className="flex gap-2">
                                  <Button
                                    type="button"
                                    className="px-2.5 py-1 text-xs"
                                    onClick={() => void handleRespondRequest(req.id, "approved")}
                                  >
                                    <UserCheck className="h-3.5 w-3.5" /> Approve
                                  </Button>
                                  <Button
                                    type="button"
                                    variant="secondary"
                                    className="px-2.5 py-1 text-xs"
                                    onClick={() => void handleRespondRequest(req.id, "rejected")}
                                  >
                                    <XCircle className="h-3.5 w-3.5" /> Reject
                                  </Button>
                                </div>
                              ) : (
                                <Badge tone={req.status === "approved" ? "primary" : "danger"}>
                                  {req.status}
                                </Badge>
                              )}
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  ) : null}

                  {/* Team Task Board (Members Only) */}
                  {selectedTeam.is_member ? (
                    <div className="space-y-3 border-t border-border pt-4">
                      <h3 className="font-serif text-lg font-semibold text-ink">
                        Team Workspace Tasks
                      </h3>
                      <form onSubmit={(e) => void handleCreateTask(e)} className="grid gap-2 sm:grid-cols-3">
                        <Input
                          label="Task title"
                          required
                          value={taskTitle}
                          onChange={(e) => setTaskTitle(e.target.value)}
                          placeholder="Implement API authentication"
                        />
                        <Input
                          label="Milestone (optional)"
                          value={taskMilestone}
                          onChange={(e) => setTaskMilestone(e.target.value)}
                          placeholder="Sprint 1"
                        />
                        <div className="flex items-end">
                          <Button type="submit" className="w-full">
                            Add Task
                          </Button>
                        </div>
                      </form>
                      <div className="space-y-2">
                        {teamTasks.map((tk) => (
                          <div
                            key={tk.id}
                            className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-border bg-surface p-3 text-xs"
                          >
                            <div>
                              <p className="font-medium text-ink">{tk.title}</p>
                              {tk.milestone ? (
                                <p className="text-muted">Milestone: {tk.milestone}</p>
                              ) : null}
                            </div>
                            <select
                              aria-label={`Status for ${tk.title}`}
                              value={tk.status}
                              onChange={(e) =>
                                void handleUpdateTaskStatus(
                                  tk.id,
                                  e.target.value as "todo" | "in_progress" | "done"
                                )
                              }
                              className="rounded-lg border border-border bg-bg px-2.5 py-1 text-xs text-ink"
                            >
                              <option value="todo">To Do</option>
                              <option value="in_progress">In Progress</option>
                              <option value="done">Done</option>
                            </select>
                          </div>
                        ))}
                      </div>
                    </div>
                  ) : null}
                </>
              )}
            </Card>
          </div>
        )}
      </div>

      <Modal open={createOpen} title="Create Collaboration Team" onClose={() => setCreateOpen(false)}>
        <form onSubmit={(e) => void handleCreateTeam(e)} className="space-y-3">
          <Input
            label="Team Name"
            required
            value={teamName}
            onChange={(e) => setTeamName(e.target.value)}
            placeholder="Embedded Telemetry Builders"
          />
          <Textarea
            label="Project Description"
            required
            minLength={10}
            rows={3}
            value={teamDesc}
            onChange={(e) => setTeamDesc(e.target.value)}
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1">
              <label htmlFor="create-team-cat" className="block text-sm font-medium text-ink">
                Category
              </label>
              <select
                id="create-team-cat"
                value={teamCat}
                onChange={(e) => setTeamCat(e.target.value)}
                className="w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-ink"
              >
                <option value="software">Software</option>
                <option value="hardware">Hardware &amp; IoT</option>
                <option value="hackathon">Hackathon</option>
                <option value="research">Research</option>
                <option value="design">Design</option>
                <option value="finance">Finance &amp; Analytics</option>
              </select>
            </div>
            <Input
              label="Max Team Size"
              type="number"
              min={2}
              max={20}
              value={teamMax}
              onChange={(e) => setTeamMax(e.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <p className="text-sm font-medium text-ink">Required Skills</p>
            <div className="max-h-36 overflow-y-auto rounded-lg border border-border p-2 grid grid-cols-2 gap-1.5 text-xs">
              {skills.slice(0, 40).map((s) => (
                <label key={s.slug} className="flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={teamSkills.includes(s.slug)}
                    onChange={() => toggleSkill(s.slug)}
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
            <Button type="submit" loading={creating}>
              Create Team
            </Button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
