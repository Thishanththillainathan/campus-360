import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Calendar, CheckCircle2, Megaphone, Plus, Users } from "lucide-react";
import { Link } from "react-router-dom";
import { AppShell } from "../../components/layout/AppShell";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { EmptyState } from "../../components/ui/EmptyState";
import { ErrorBanner } from "../../components/ui/ErrorBanner";
import { Input, Textarea } from "../../components/ui/Input";
import { Skeleton } from "../../components/ui/Skeleton";
import { ApiError, apiRequest } from "../../lib/api";

interface CampusEventItem {
  id: string;
  title: string;
  category: string;
  organizer: string;
  location: string;
  description: string;
  event_date: string;
  capacity: number;
  registered_count: number;
  my_registration_status: string | null;
}

interface EventHistoryItem {
  registration_id: string;
  event_id: string;
  title: string;
  category: string;
  event_date: string;
  status: string;
}

interface ClubItem {
  id: string;
  slug: string;
  name: string;
  group_type: string;
  category: string;
  join_policy: "open" | "approval";
  description: string;
  member_count: number;
  my_membership: { status: string; role: string } | null;
}

interface AnnouncementItem {
  id: string;
  group_name: string;
  title: string;
  body: string;
  is_pinned: boolean;
  author_name: string;
  created_at: string;
}

export function CampusConnectPage() {
  const [tab, setTab] = useState<"events" | "clubs" | "announcements">("events");
  const [events, setEvents] = useState<CampusEventItem[]>([]);
  const [history, setHistory] = useState<EventHistoryItem[]>([]);
  const [clubs, setClubs] = useState<ClubItem[]>([]);
  const [announcements, setAnnouncements] = useState<AnnouncementItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Create club form
  const [showClubForm, setShowClubForm] = useState(false);
  const [clubName, setClubName] = useState("");
  const [clubSlug, setClubSlug] = useState("");
  const [clubPolicy, setClubPolicy] = useState<"open" | "approval">("open");
  const [clubDesc, setClubDesc] = useState("");

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [evRows, histRows, clubRows, annRows] = await Promise.all([
        apiRequest<CampusEventItem[]>("/api/v1/campus/events"),
        apiRequest<EventHistoryItem[]>("/api/v1/campus/events/my-history").catch(() => []),
        apiRequest<ClubItem[]>("/api/v1/campus/clubs"),
        apiRequest<AnnouncementItem[]>("/api/v1/campus/announcements"),
      ]);
      setEvents(evRows);
      setHistory(histRows);
      setClubs(clubRows);
      setAnnouncements(annRows);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load Campus Connect.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const toggleEventRegistration = async (ev: CampusEventItem) => {
    setError(null);
    setNotice(null);
    try {
      const isReg = ev.my_registration_status && ev.my_registration_status !== "cancelled";
      await apiRequest(`/api/v1/campus/events/${ev.id}/register`, {
        method: isReg ? "DELETE" : "POST",
      });
      setNotice(isReg ? `Cancelled registration for ${ev.title}.` : `Registered for ${ev.title}!`);
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update registration.");
    }
  };

  const handleJoinClub = async (club: ClubItem) => {
    setError(null);
    setNotice(null);
    try {
      const res = await apiRequest<{ status: string }>(
        `/api/v1/campus/clubs/${club.id}/join`,
        { method: "POST" }
      );
      setNotice(
        res.status === "pending"
          ? `Membership request submitted to ${club.name}.`
          : `Joined ${club.name}!`
      );
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not join club.");
    }
  };

  const handleCreateClub = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await apiRequest("/api/v1/campus/clubs", {
        method: "POST",
        body: JSON.stringify({
          slug: clubSlug.trim() || clubName.toLowerCase().replace(/[^a-z0-9]+/g, "-").slice(0, 60),
          name: clubName.trim(),
          group_type: "club",
          join_policy: clubPolicy,
          description: clubDesc.trim(),
        }),
      });
      setShowClubForm(false);
      setClubName("");
      setClubSlug("");
      setClubDesc("");
      setNotice("Student club created.");
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create club.");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="flex items-center gap-2">
              <Users className="h-5 w-5 text-brand-primary" />
              <h1 className="font-display text-2xl font-bold text-slate-900">Campus Connect</h1>
            </div>
            <p className="mt-1 text-sm text-slate-600">
              Campus events, student clubs & communities, announcements, and collaborative project teams.
            </p>
          </div>
          <Link to="/teams">
            <Button variant="secondary">Open Team Workspaces</Button>
          </Link>
        </div>

        <div className="flex flex-wrap gap-2">
          {(
            [
              ["events", "Campus Events"],
              ["clubs", "Clubs & Communities"],
              ["announcements", "Announcements"],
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
          <Skeleton className="h-52" />
        ) : tab === "events" ? (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
            <div className="space-y-3 lg:col-span-2">
              {events.length === 0 ? (
                <EmptyState
                  icon={<Calendar className="h-8 w-8 text-slate-400" />}
                  title="No active campus events"
                  description="Campus events added by administrators will appear here."
                />
              ) : (
                events.map((ev) => {
                  const isReg = Boolean(
                    ev.my_registration_status && ev.my_registration_status !== "cancelled"
                  );
                  return (
                    <Card key={ev.id} className="p-5">
                      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                        <div>
                          <div className="flex flex-wrap items-center gap-2">
                            <Badge tone="primary">{ev.category}</Badge>
                            {isReg && (
                              <Badge tone="primary">
                                <CheckCircle2 className="mr-1 inline h-3 w-3" /> Registered
                              </Badge>
                            )}
                          </div>
                          <h2 className="mt-2 font-display text-lg font-bold text-slate-900">
                            {ev.title}
                          </h2>
                          <p className="mt-1 text-xs text-slate-500">
                            {ev.organizer} · {ev.location} ·{" "}
                            {new Date(ev.event_date).toLocaleString()}
                          </p>
                          <p className="mt-2 text-sm text-slate-700">{ev.description}</p>
                        </div>
                        <div className="flex shrink-0 flex-col items-end gap-2">
                          <span className="font-mono text-xs text-slate-500">
                            {ev.registered_count}/{ev.capacity} spots
                          </span>
                          <Button
                            className="px-3 py-1.5 text-xs"
                            variant={isReg ? "secondary" : "primary"}
                            onClick={() => toggleEventRegistration(ev)}
                          >
                            {isReg ? "Cancel Registration" : "Register"}
                          </Button>
                        </div>
                      </div>
                    </Card>
                  );
                })
              )}
            </div>

            <Card className="p-5">
              <h3 className="font-display text-base font-bold text-slate-900">
                My Event Participation History
              </h3>
              <div className="mt-3 space-y-2.5 text-xs">
                {history.length === 0 ? (
                  <p className="text-slate-500">You have not registered for any campus events yet.</p>
                ) : (
                  history.map((h) => (
                    <div key={h.registration_id} className="rounded-lg border border-slate-200 p-2.5">
                      <p className="font-semibold text-slate-900">{h.title}</p>
                      <div className="mt-1 flex items-center justify-between text-slate-500">
                        <span>{new Date(h.event_date).toLocaleDateString()}</span>
                        <Badge tone={h.status === "cancelled" ? "neutral" : "primary"}>
                          {h.status}
                        </Badge>
                      </div>
                    </div>
                  ))
                )}
              </div>
            </Card>
          </div>
        ) : tab === "clubs" ? (
          <div className="space-y-4">
            <div className="flex justify-end">
              <Button className="px-3 py-1.5 text-xs" onClick={() => setShowClubForm((v) => !v)}>
                <Plus className="mr-1.5 h-4 w-4" /> Create Club / Community
              </Button>
            </div>

            {showClubForm && (
              <Card className="p-5">
                <form onSubmit={handleCreateClub} className="grid grid-cols-1 gap-3 md:grid-cols-2">
                  <Input
                    label="Club Name"
                    value={clubName}
                    onChange={(e) => setClubName(e.target.value)}
                    placeholder="Club name (e.g. Open Source Systems Club)"
                    required
                  />
                  <div className="flex items-end gap-2">
                    <Input
                      label="URL Slug (Optional)"
                      value={clubSlug}
                      onChange={(e) => setClubSlug(e.target.value)}
                      placeholder="URL slug (optional)"
                    />
                    <select
                      value={clubPolicy}
                      onChange={(e) => setClubPolicy(e.target.value as "open" | "approval")}
                      className="rounded-xl border border-slate-300 px-3 py-2.5 text-sm"
                    >
                      <option value="open">Open Join</option>
                      <option value="approval">Approval Required</option>
                    </select>
                  </div>
                  <div className="md:col-span-2">
                    <Textarea
                      label="Club Focus & Goals"
                      value={clubDesc}
                      onChange={(e) => setClubDesc(e.target.value)}
                      placeholder="Describe the club focus, weekly builds, and peer learning goals (min 10 chars)..."
                      required
                    />
                  </div>
                  <div className="flex gap-2">
                    <Button type="submit" className="px-3 py-1.5 text-xs">
                      Save Club
                    </Button>
                    <Button
                      type="button"
                      className="px-3 py-1.5 text-xs"
                      variant="secondary"
                      onClick={() => setShowClubForm(false)}
                    >
                      Cancel
                    </Button>
                  </div>
                </form>
              </Card>
            )}

            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {clubs.map((club) => (
                <Card key={club.id} className="p-5">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="flex items-center gap-2">
                        <Badge tone="primary">{club.group_type.replace("_", " ")}</Badge>
                        <Badge tone="neutral">
                          {club.join_policy === "approval" ? "Approval" : "Open"}
                        </Badge>
                      </div>
                      <h3 className="mt-2 font-display text-base font-bold text-slate-900">
                        {club.name}
                      </h3>
                      <p className="mt-1 text-xs text-slate-600">{club.description}</p>
                    </div>
                  </div>
                  <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
                    <span className="text-xs text-slate-500">{club.member_count} active members</span>
                    {club.my_membership ? (
                      <Badge tone={club.my_membership.status === "active" ? "primary" : "warning"}>
                        {club.my_membership.status === "active"
                          ? `Member (${club.my_membership.role})`
                          : "Pending Approval"}
                      </Badge>
                    ) : (
                      <Button className="px-3 py-1.5 text-xs" onClick={() => handleJoinClub(club)}>
                        {club.join_policy === "approval" ? "Request to Join" : "Join"}
                      </Button>
                    )}
                  </div>
                </Card>
              ))}
            </div>
          </div>
        ) : (
          <div className="space-y-3">
            {announcements.length === 0 ? (
              <EmptyState
                icon={<Megaphone className="h-8 w-8 text-slate-400" />}
                title="No announcements yet"
                description="Official campus and club announcements appear here."
              />
            ) : (
              announcements.map((a) => (
                <Card key={a.id} className="p-5">
                  <div className="flex items-center gap-2">
                    {a.is_pinned && <Badge tone="warning">Pinned</Badge>}
                    <Badge tone="neutral">{a.group_name}</Badge>
                    <span className="text-xs text-slate-500">
                      {a.author_name} · {new Date(a.created_at).toLocaleDateString()}
                    </span>
                  </div>
                  <h3 className="mt-2 font-display text-base font-bold text-slate-900">{a.title}</h3>
                  <p className="mt-1 text-sm text-slate-700">{a.body}</p>
                </Card>
              ))
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}
