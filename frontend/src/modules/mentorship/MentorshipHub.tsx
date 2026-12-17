import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Calendar, CheckCircle2, MessageSquarePlus, Star, UserPlus, Users } from "lucide-react";
import { AppShell } from "../../components/layout/AppShell";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { ErrorBanner } from "../../components/ui/ErrorBanner";
import { Input, Textarea } from "../../components/ui/Input";
import { Modal } from "../../components/ui/Modal";
import { Skeleton } from "../../components/ui/Skeleton";
import { ApiError, apiRequest } from "../../lib/api";
import { useAuth } from "../../lib/auth";
import type { PeerMentorItem } from "../../lib/types";

interface SkillOption {
  slug: string;
  name: string;
}

interface MentorshipRequestItem {
  id: string;
  student_id: string;
  student_name: string;
  mentor_id: string;
  mentor_name: string;
  status: string;
  consent_granted: boolean;
  learning_objectives: string | null;
  notes: string | null;
  created_at: string;
}

interface MentorshipSessionItem {
  id: string;
  request_id: string;
  student_id: string;
  student_name: string;
  mentor_id: string;
  mentor_name: string;
  scheduled_at: string;
  topic: string;
  duration_minutes: number;
  status: string;
  meeting_notes: string | null;
  feedback: Array<{
    id: string;
    author_name: string;
    rating: number;
    comments: string;
  }>;
}

export function MentorshipHub() {
  const { user } = useAuth();
  const [mentors, setMentors] = useState<PeerMentorItem[]>([]);
  const [skills, setSkills] = useState<SkillOption[]>([]);
  const [requests, setRequests] = useState<MentorshipRequestItem[]>([]);
  const [sessions, setSessions] = useState<MentorshipSessionItem[]>([]);

  const [search, setSearch] = useState("");
  const [skillFilter, setSkillFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Become a Mentor Modal
  const [profileOpen, setProfileOpen] = useState(false);
  const [headline, setHeadline] = useState("");
  const [bio, setBio] = useState("");
  const [experience, setExperience] = useState("");
  const [interests, setInterests] = useState("");
  const [availability, setAvailability] = useState("Weekends 5-7 PM IST");
  const [mentorSkills, setMentorSkills] = useState<string[]>([]);
  const [savingProfile, setSavingProfile] = useState(false);

  // Request Mentorship Modal
  const [requestTarget, setRequestTarget] = useState<PeerMentorItem | null>(null);
  const [objectives, setObjectives] = useState("");
  const [reqMessage, setReqMessage] = useState("");

  // Session Scheduler Modal
  const [sessionReq, setSessionReq] = useState<MentorshipRequestItem | null>(null);
  const [sessionTopic, setSessionTopic] = useState("");
  const [sessionAt, setSessionAt] = useState("");

  // Feedback Modal
  const [feedbackSession, setFeedbackSession] = useState<MentorshipSessionItem | null>(null);
  const [fbRating, setFbRating] = useState("5");
  const [fbComments, setFbComments] = useState("");

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("q", search.trim());
      if (skillFilter) params.set("skill_slug", skillFilter);
      const qs = params.toString() ? `?${params.toString()}` : "";

      const [mRows, skRows, reqRows, sessRows] = await Promise.all([
        apiRequest<PeerMentorItem[]>(`/api/v1/mentorship/mentors${qs}`),
        apiRequest<SkillOption[]>("/api/v1/competencies"),
        apiRequest<MentorshipRequestItem[]>("/api/v1/mentorship/requests/me"),
        apiRequest<MentorshipSessionItem[]>("/api/v1/mentorship/sessions/me"),
      ]);
      setMentors(mRows);
      setSkills(skRows);
      setRequests(reqRows);
      setSessions(sessRows);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load Peer Mentorship Network.");
    } finally {
      setLoading(false);
    }
  }, [search, skillFilter]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleSaveMentorProfile = async (e: FormEvent) => {
    e.preventDefault();
    setSavingProfile(true);
    setError(null);
    try {
      await apiRequest("/api/v1/mentorship/profile", {
        method: "POST",
        body: JSON.stringify({
          headline,
          bio,
          experience: experience.trim() || null,
          interests: interests.trim() || null,
          availability_note: availability,
          is_accepting_requests: true,
          status: "active",
          skill_slugs: mentorSkills,
        }),
      });
      setProfileOpen(false);
      setNotice("Peer mentor profile published.");
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save mentor profile.");
    } finally {
      setSavingProfile(false);
    }
  };

  const handleSendRequest = async (e: FormEvent) => {
    e.preventDefault();
    if (!requestTarget) return;
    setError(null);
    try {
      await apiRequest("/api/v1/mentorship/requests", {
        method: "POST",
        body: JSON.stringify({
          mentor_user_id: requestTarget.user_id,
          learning_objectives: objectives,
          message: reqMessage.trim() || null,
          consent_granted: true,
        }),
      });
      setRequestTarget(null);
      setObjectives("");
      setReqMessage("");
      setNotice("Mentorship request sent.");
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not send request.");
    }
  };

  const handleRespondRequest = async (reqId: string, statusVal: "active" | "declined") => {
    setError(null);
    try {
      await apiRequest(`/api/v1/mentorship/requests/${reqId}`, {
        method: "PATCH",
        body: JSON.stringify({ status: statusVal }),
      });
      setNotice(`Mentorship request ${statusVal === "active" ? "approved" : "declined"}.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update mentorship request.");
    }
  };

  const handleScheduleSession = async (e: FormEvent) => {
    e.preventDefault();
    if (!sessionReq) return;
    setError(null);
    try {
      await apiRequest("/api/v1/mentorship/sessions", {
        method: "POST",
        body: JSON.stringify({
          request_id: sessionReq.id,
          topic: sessionTopic,
          scheduled_at: new Date(sessionAt).toISOString(),
          duration_minutes: 45,
        }),
      });
      setSessionReq(null);
      setSessionTopic("");
      setSessionAt("");
      setNotice("Mentorship session scheduled.");
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not schedule session.");
    }
  };

  const handleCompleteSession = async (sessionId: string) => {
    setError(null);
    try {
      await apiRequest(`/api/v1/mentorship/sessions/${sessionId}`, {
        method: "PATCH",
        body: JSON.stringify({ status: "completed" }),
      });
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not complete session.");
    }
  };

  const handleSubmitFeedback = async (e: FormEvent) => {
    e.preventDefault();
    if (!feedbackSession) return;
    setError(null);
    try {
      await apiRequest("/api/v1/mentorship/feedback", {
        method: "POST",
        body: JSON.stringify({
          session_id: feedbackSession.id,
          rating: Number(fbRating),
          comments: fbComments,
        }),
      });
      setFeedbackSession(null);
      setFbComments("");
      setNotice("Session feedback submitted.");
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not submit feedback.");
    }
  };

  const toggleMentorSkill = (slug: string) => {
    setMentorSkills((prev) =>
      prev.includes(slug) ? prev.filter((s) => s !== slug) : [...prev, slug]
    );
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-wide text-primary">
              Peer Mentorship Network
            </p>
            <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">
              Mentor Discovery, Requests &amp; Sessions
            </h1>
            <p className="mt-1 text-sm text-muted">
              Connect with peer mentors by skill, define learning objectives, schedule sessions, and record feedback.
            </p>
          </div>
          <Button type="button" onClick={() => setProfileOpen(true)}>
            <UserPlus className="h-4 w-4" aria-hidden="true" />
            Become / Edit Peer Mentor Profile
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
          <div className="grid gap-3 md:grid-cols-2">
            <Input
              label="Search mentors"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search name, expertise, interests..."
            />
            <div>
              <label htmlFor="mentor-skill-filter" className="block text-sm font-medium text-ink mb-1">
                Filter by Skill
              </label>
              <select
                id="mentor-skill-filter"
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
          </div>
        </Card>

        {loading ? (
          <Skeleton className="h-64" />
        ) : (
          <div className="grid gap-6 lg:grid-cols-2">
            {/* Mentor Directory */}
            <Card className="space-y-4">
              <div className="flex items-center gap-2">
                <Users className="h-5 w-5 text-primary" aria-hidden="true" />
                <h2 className="font-serif text-xl font-semibold text-ink">
                  Peer Mentor Directory ({mentors.length})
                </h2>
              </div>
              {mentors.length === 0 ? (
                <p className="text-sm text-muted">
                  No peer mentors matched yet. Students can publish a peer mentor profile above!
                </p>
              ) : (
                <div className="space-y-3">
                  {mentors.map((m) => (
                    <div key={m.id} className="rounded-lg border border-border p-3 space-y-2">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <p className="font-medium text-ink">{m.full_name}</p>
                          <p className="text-xs text-primary">{m.headline}</p>
                        </div>
                        {m.user_id !== user?.id ? (
                          <Button
                            type="button"
                            className="px-3 py-1.5 text-xs"
                            onClick={() => setRequestTarget(m)}
                          >
                            Request Mentorship
                          </Button>
                        ) : (
                          <Badge tone="primary">Your Profile</Badge>
                        )}
                      </div>
                      {m.bio ? <p className="text-xs text-muted">{m.bio}</p> : null}
                      <div className="flex flex-wrap gap-1.5">
                        {m.skills.map((sk) => (
                          <Badge key={sk.skill_id} tone="neutral">
                            {sk.skill_name}
                          </Badge>
                        ))}
                      </div>
                      <div className="flex items-center justify-between text-[11px] text-muted">
                        <span>Availability: {m.availability_note || "Flexible"}</span>
                        {m.average_rating !== null ? (
                          <span className="inline-flex items-center gap-1 text-primary font-mono">
                            <Star className="h-3 w-3" /> {m.average_rating}/5 ({m.completed_sessions} sessions)
                          </span>
                        ) : null}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>

            {/* Requests & Sessions Dashboard */}
            <div className="space-y-6">
              <Card className="space-y-3">
                <h2 className="font-serif text-xl font-semibold text-ink">
                  Mentorship Requests ({requests.length})
                </h2>
                {requests.length === 0 ? (
                  <p className="text-sm text-muted">No mentorship requests sent or received yet.</p>
                ) : (
                  <div className="space-y-2.5">
                    {requests.map((r) => {
                      const amMentor = r.mentor_id === user?.id;
                      return (
                        <div key={r.id} className="rounded-lg border border-border p-3 text-xs space-y-2">
                          <div className="flex items-center justify-between">
                            <p className="font-medium text-ink">
                              {amMentor ? `Mentee: ${r.student_name}` : `Mentor: ${r.mentor_name}`}
                            </p>
                            <Badge
                              tone={
                                r.status === "active"
                                  ? "primary"
                                  : r.status === "pending"
                                    ? "warning"
                                    : "danger"
                              }
                            >
                              {r.status}
                            </Badge>
                          </div>
                          {r.learning_objectives ? (
                            <p className="text-muted">
                              <strong>Objectives:</strong> {r.learning_objectives}
                            </p>
                          ) : null}
                          <div className="flex flex-wrap gap-2">
                            {amMentor && r.status === "pending" ? (
                              <>
                                <Button
                                  type="button"
                                  className="px-2.5 py-1 text-xs"
                                  onClick={() => void handleRespondRequest(r.id, "active")}
                                >
                                  Approve
                                </Button>
                                <Button
                                  type="button"
                                  variant="secondary"
                                  className="px-2.5 py-1 text-xs"
                                  onClick={() => void handleRespondRequest(r.id, "declined")}
                                >
                                  Decline
                                </Button>
                              </>
                            ) : null}
                            {r.status === "active" ? (
                              <Button
                                type="button"
                                variant="secondary"
                                className="px-2.5 py-1 text-xs"
                                onClick={() => setSessionReq(r)}
                              >
                                <Calendar className="h-3.5 w-3.5" /> Schedule Session
                              </Button>
                            ) : null}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </Card>

              <Card className="space-y-3">
                <h2 className="font-serif text-xl font-semibold text-ink">
                  Mentorship Sessions &amp; Feedback ({sessions.length})
                </h2>
                {sessions.length === 0 ? (
                  <p className="text-sm text-muted">No scheduled sessions yet.</p>
                ) : (
                  <div className="space-y-2.5">
                    {sessions.map((s) => (
                      <div key={s.id} className="rounded-lg border border-border bg-surface p-3 text-xs space-y-2">
                        <div className="flex items-center justify-between">
                          <p className="font-medium text-ink">{s.topic}</p>
                          <Badge tone={s.status === "completed" ? "primary" : "neutral"}>
                            {s.status}
                          </Badge>
                        </div>
                        <p className="text-muted">
                          {s.mentor_name} ↔ {s.student_name} ·{" "}
                          {new Date(s.scheduled_at).toLocaleString()} ({s.duration_minutes}m)
                        </p>
                        {s.feedback.length > 0 ? (
                          <div className="space-y-1 border-t border-border pt-2">
                            {s.feedback.map((fb) => (
                              <p key={fb.id} className="text-ink">
                                <strong>{fb.author_name}</strong> ({fb.rating}/5): {fb.comments}
                              </p>
                            ))}
                          </div>
                        ) : null}
                        <div className="flex gap-2">
                          {s.status === "scheduled" ? (
                            <Button
                              type="button"
                              variant="secondary"
                              className="px-2.5 py-1 text-xs"
                              onClick={() => void handleCompleteSession(s.id)}
                            >
                              Mark Completed
                            </Button>
                          ) : null}
                          <Button
                            type="button"
                            className="px-2.5 py-1 text-xs"
                            onClick={() => setFeedbackSession(s)}
                          >
                            <MessageSquarePlus className="h-3.5 w-3.5" /> Add Feedback
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </Card>
            </div>
          </div>
        )}
      </div>

      {/* Peer Mentor Profile Modal */}
      <Modal
        open={profileOpen}
        title="Peer Mentor Profile"
        onClose={() => setProfileOpen(false)}
      >
        <form onSubmit={(e) => void handleSaveMentorProfile(e)} className="space-y-3">
          <Input
            label="Mentor Headline"
            required
            value={headline}
            onChange={(e) => setHeadline(e.target.value)}
            placeholder="Final-Year ECE · Embedded C & RTOS Peer Mentor"
          />
          <Textarea
            label="Introduction / Bio"
            rows={2}
            value={bio}
            onChange={(e) => setBio(e.target.value)}
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              label="Experience"
              value={experience}
              onChange={(e) => setExperience(e.target.value)}
              placeholder="2 internships, SIH finalist"
            />
            <Input
              label="Availability"
              value={availability}
              onChange={(e) => setAvailability(e.target.value)}
            />
          </div>
          <Input
            label="Interests"
            value={interests}
            onChange={(e) => setInterests(e.target.value)}
          />
          <div className="space-y-1.5">
            <p className="text-sm font-medium text-ink">Mentoring Skills</p>
            <div className="max-h-36 overflow-y-auto rounded-lg border border-border p-2 grid grid-cols-2 gap-1.5 text-xs">
              {skills.slice(0, 40).map((s) => (
                <label key={s.slug} className="flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={mentorSkills.includes(s.slug)}
                    onChange={() => toggleMentorSkill(s.slug)}
                  />
                  <span className="truncate">{s.name}</span>
                </label>
              ))}
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setProfileOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={savingProfile}>
              Publish Mentor Profile
            </Button>
          </div>
        </form>
      </Modal>

      {/* Request Mentorship Modal */}
      <Modal
        open={Boolean(requestTarget)}
        title={`Request Mentorship · ${requestTarget?.full_name || ""}`}
        onClose={() => setRequestTarget(null)}
      >
        <form onSubmit={(e) => void handleSendRequest(e)} className="space-y-3">
          <Textarea
            label="Learning Objectives"
            required
            minLength={5}
            rows={3}
            value={objectives}
            onChange={(e) => setObjectives(e.target.value)}
            placeholder="Describe the skills or project goals you want guidance on..."
          />
          <Input
            label="Personal Note (optional)"
            value={reqMessage}
            onChange={(e) => setReqMessage(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setRequestTarget(null)}>
              Cancel
            </Button>
            <Button type="submit">Send Request</Button>
          </div>
        </form>
      </Modal>

      {/* Schedule Session Modal */}
      <Modal
        open={Boolean(sessionReq)}
        title="Schedule Mentorship Session"
        onClose={() => setSessionReq(null)}
      >
        <form onSubmit={(e) => void handleScheduleSession(e)} className="space-y-3">
          <Input
            label="Session Topic"
            required
            value={sessionTopic}
            onChange={(e) => setSessionTopic(e.target.value)}
            placeholder="Portfolio code review & placement roadmap"
          />
          <Input
            label="Date & Time"
            type="datetime-local"
            required
            value={sessionAt}
            onChange={(e) => setSessionAt(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setSessionReq(null)}>
              Cancel
            </Button>
            <Button type="submit">Schedule</Button>
          </div>
        </form>
      </Modal>

      {/* Session Feedback Modal */}
      <Modal
        open={Boolean(feedbackSession)}
        title={`Session Feedback · ${feedbackSession?.topic || ""}`}
        onClose={() => setFeedbackSession(null)}
      >
        <form onSubmit={(e) => void handleSubmitFeedback(e)} className="space-y-3">
          <div className="space-y-1">
            <label htmlFor="fb-rating" className="block text-sm font-medium text-ink">
              Rating (1-5)
            </label>
            <select
              id="fb-rating"
              value={fbRating}
              onChange={(e) => setFbRating(e.target.value)}
              className="w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-ink"
            >
              <option value="5">5 - Outstanding</option>
              <option value="4">4 - Very Helpful</option>
              <option value="3">3 - Helpful</option>
              <option value="2">2 - Fair</option>
              <option value="1">1 - Needs Improvement</option>
            </select>
          </div>
          <Textarea
            label="Comments"
            required
            rows={3}
            value={fbComments}
            onChange={(e) => setFbComments(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setFeedbackSession(null)}>
              Cancel
            </Button>
            <Button type="submit">Submit Feedback</Button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
