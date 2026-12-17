import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import {
  Bookmark,
  BookmarkCheck,
  Calendar,
  CheckCircle2,
  Compass,
  ExternalLink,
  Plus,
  Search,
  Send,
  Shield,
} from "lucide-react";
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
import { useAuth } from "../../lib/auth";
import type { OpportunityApplicationItem, OpportunityItem } from "../../lib/types";

const OPPORTUNITY_TYPES = [
  { value: "", label: "All Categories" },
  { value: "internship", label: "Internships" },
  { value: "hackathon", label: "Hackathons" },
  { value: "scholarship", label: "Scholarships" },
  { value: "workshop", label: "Workshops" },
  { value: "technical_competition", label: "Technical Competitions" },
  { value: "student_ambassador", label: "Student Ambassador" },
  { value: "conference", label: "Conferences" },
  { value: "training_program", label: "Training Programs" },
];

const APP_STATUSES = ["SAVED", "APPLIED", "SHORTLISTED", "SELECTED", "REJECTED", "WITHDRAWN"] as const;
const ADMIN_ROLES = new Set(["faculty", "dept_admin", "institution_admin", "admin", "super_admin"]);

export function OpportunityHub() {
  const { user } = useAuth();
  const isAdmin = ADMIN_ROLES.has(user?.role ?? "");

  const [tab, setTab] = useState<"discover" | "saved" | "applications" | "deadlines" | "admin">("discover");
  const [items, setItems] = useState<OpportunityItem[]>([]);
  const [bookmarks, setBookmarks] = useState<OpportunityItem[]>([]);
  const [applications, setApplications] = useState<OpportunityApplicationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Filters
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [hideExpired, setHideExpired] = useState(true);

  // Details & apply modal
  const [selectedOpp, setSelectedOpp] = useState<OpportunityItem | null>(null);
  const [applyNotes, setApplyNotes] = useState("");
  const [intelById, setIntelById] = useState<
    Record<
      string,
      {
        eligibility_status: "eligible" | "missing_info" | "ineligible";
        career_relevance: string;
        criteria_checks: Array<{ criterion: string; status: string; explanation: string }>;
        readiness_checklist: string[];
      }
    >
  >({});
  const [oppAnalytics, setOppAnalytics] = useState<{
    conversion_rate_percent: number;
    upcoming_deadlines: Array<{ opportunity_id: string; title: string; days_remaining: number }>;
  } | null>(null);

  // Admin form
  const [adminOpen, setAdminOpen] = useState(false);
  const [editingOpp, setEditingOpp] = useState<OpportunityItem | null>(null);
  const [formTitle, setFormTitle] = useState("");
  const [formType, setFormType] = useState("internship");
  const [formOrganizer, setFormOrganizer] = useState("");
  const [formLocation, setFormLocation] = useState("Remote / India");
  const [formUrl, setFormUrl] = useState("");
  const [formDeadline, setFormDeadline] = useState("");
  const [formEligibility, setFormEligibility] = useState("");
  const [formDescription, setFormDescription] = useState("");
  const [savingAdmin, setSavingAdmin] = useState(false);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("q", search.trim());
      if (typeFilter) params.set("type", typeFilter);
      if (hideExpired) params.set("include_expired", "false");

      const qs = params.toString() ? `?${params.toString()}` : "";
      const [oppRows, bmRows, appRows, intelRows, analyticsData] = await Promise.all([
        apiRequest<OpportunityItem[]>(`/api/v1/opportunities${qs}`),
        apiRequest<OpportunityItem[]>("/api/v1/opportunities/bookmarks"),
        apiRequest<OpportunityApplicationItem[]>("/api/v1/opportunities/my-applications"),
        apiRequest<
          Array<{
            opportunity_id: string;
            eligibility_status: "eligible" | "missing_info" | "ineligible";
            career_relevance: string;
            criteria_checks: Array<{ criterion: string; status: string; explanation: string }>;
            readiness_checklist: string[];
          }>
        >("/api/v1/opportunity-intelligence/feed").catch(() => []),
        apiRequest<{
          conversion_rate_percent: number;
          upcoming_deadlines: Array<{ opportunity_id: string; title: string; days_remaining: number }>;
        }>("/api/v1/opportunity-intelligence/analytics/me").catch(() => null),
      ]);
      setItems(oppRows);
      setBookmarks(bmRows);
      setApplications(appRows);
      if (Array.isArray(intelRows)) {
        const mapped: typeof intelById = {};
        for (const item of intelRows) mapped[item.opportunity_id] = item;
        setIntelById(mapped);
      }
      if (analyticsData) setOppAnalytics(analyticsData);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load opportunities.");
    } finally {
      setLoading(false);
    }
  }, [search, typeFilter, hideExpired]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleToggleBookmark = async (opp: OpportunityItem) => {
    setError(null);
    try {
      if (opp.is_bookmarked) {
        await apiRequest(`/api/v1/opportunities/${opp.id}/bookmark`, { method: "DELETE" });
      } else {
        await apiRequest(`/api/v1/opportunities/${opp.id}/bookmark`, { method: "POST" });
      }
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update bookmark.");
    }
  };

  const handleApply = async (opp: OpportunityItem, statusVal: string = "APPLIED") => {
    setError(null);
    setNotice(null);
    try {
      await apiRequest(`/api/v1/opportunities/${opp.id}/apply`, {
        method: "POST",
        body: JSON.stringify({ status: statusVal, notes: applyNotes.trim() || null }),
      });
      setNotice(`Application status recorded as ${statusVal} for ${opp.title}.`);
      setSelectedOpp(null);
      setApplyNotes("");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not track application.");
    }
  };

  const handleUpdateApplicationStatus = async (appId: string, statusVal: string) => {
    setError(null);
    try {
      const updated = await apiRequest<OpportunityApplicationItem>(
        `/api/v1/opportunities/applications/${appId}`,
        {
          method: "PATCH",
          body: JSON.stringify({ status: statusVal }),
        }
      );
      setApplications((prev) => prev.map((a) => (a.id === appId ? updated : a)));
      setNotice(`Updated status to ${statusVal}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update application status.");
    }
  };

  const openAdminModal = (opp?: OpportunityItem) => {
    if (opp) {
      setEditingOpp(opp);
      setFormTitle(opp.title);
      setFormType(opp.type);
      setFormOrganizer(opp.organizer);
      setFormLocation(opp.location);
      setFormUrl(opp.application_url);
      setFormDeadline(opp.deadline || "");
      setFormEligibility(opp.eligibility);
      setFormDescription(opp.description);
    } else {
      setEditingOpp(null);
      setFormTitle("");
      setFormType("internship");
      setFormOrganizer("");
      setFormLocation("Remote / India");
      setFormUrl("");
      setFormDeadline("");
      setFormEligibility("");
      setFormDescription("");
    }
    setAdminOpen(true);
  };

  const handleSaveAdmin = async (e: FormEvent) => {
    e.preventDefault();
    setSavingAdmin(true);
    setError(null);
    try {
      const payload = {
        title: formTitle,
        type: formType,
        organizer: formOrganizer,
        location: formLocation,
        application_url: formUrl,
        deadline: formDeadline || null,
        eligibility: formEligibility,
        description: formDescription,
      };
      if (editingOpp) {
        await apiRequest(`/api/v1/opportunities/${editingOpp.id}`, {
          method: "PATCH",
          body: JSON.stringify(payload),
        });
        setNotice("Opportunity updated.");
      } else {
        await apiRequest("/api/v1/opportunities", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        setNotice("Opportunity published.");
      }
      setAdminOpen(false);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save opportunity.");
    } finally {
      setSavingAdmin(false);
    }
  };

  const handleArchiveOpp = async (id: string) => {
    setError(null);
    try {
      await apiRequest(`/api/v1/opportunities/${id}`, { method: "DELETE" });
      setNotice("Opportunity archived.");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not archive opportunity.");
    }
  };

  const deadlineGroups = useMemo(() => {
    const withDeadlines = items.filter((o) => o.deadline !== null);
    const upcoming = withDeadlines.filter((o) => !o.is_expired);
    const expired = withDeadlines.filter((o) => o.is_expired);
    return { upcoming, expired };
  }, [items]);

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-wide text-primary">
              Opportunity Tracker
            </p>
            <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">
              Opportunities, Bookmarks &amp; Applications
            </h1>
            <p className="mt-1 text-sm text-muted">
              Discover verified internships, hackathons, scholarships, workshops, and track every deadline.
            </p>
          </div>
          {isAdmin ? (
            <Button type="button" onClick={() => openAdminModal()}>
              <Plus className="h-4 w-4" aria-hidden="true" />
              New Opportunity
            </Button>
          ) : null}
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

        <div className="flex flex-wrap gap-2" role="tablist" aria-label="Opportunity sections">
          {(
            [
              ["discover", `Discover (${items.length})`],
              ["saved", `Saved (${bookmarks.length})`],
              ["applications", `My Applications (${applications.length})`],
              ["deadlines", `Deadlines (${deadlineGroups.upcoming.length})`],
              ...(isAdmin ? [["admin", "Admin Manage"]] : []),
            ] as [typeof tab, string][]
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              role="tab"
              aria-selected={tab === key}
              onClick={() => setTab(key)}
              className={`rounded-full border px-4 py-1.5 text-xs font-medium transition-colors ${
                tab === key
                  ? "border-primary bg-primary text-white"
                  : "border-border bg-bg text-muted hover:bg-surface hover:text-ink"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        {tab === "discover" || tab === "admin" ? (
          <Card>
            <div className="grid gap-3 md:grid-cols-4">
              <div className="md:col-span-2">
                <label htmlFor="opp-search" className="block text-xs font-medium text-muted mb-1">
                  Search opportunities
                </label>
                <div className="relative">
                  <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted" aria-hidden="true" />
                  <input
                    id="opp-search"
                    value={search}
                    onChange={(e) => setSearch(e.target.value)}
                    placeholder="Search title, organizer, skill..."
                    className="w-full rounded-lg border border-border bg-bg pl-9 pr-3 py-2 text-sm text-ink"
                  />
                </div>
              </div>
              <div>
                <label htmlFor="opp-type" className="block text-xs font-medium text-muted mb-1">
                  Category
                </label>
                <select
                  id="opp-type"
                  value={typeFilter}
                  onChange={(e) => setTypeFilter(e.target.value)}
                  className="w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-ink"
                >
                  {OPPORTUNITY_TYPES.map((t) => (
                    <option key={t.value} value={t.value}>
                      {t.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="flex items-end">
                <label className="flex items-center gap-2 text-xs font-medium text-ink pb-2">
                  <input
                    type="checkbox"
                    checked={hideExpired}
                    onChange={(e) => setHideExpired(e.target.checked)}
                  />
                  Active deadlines only
                </label>
              </div>
            </div>
          </Card>
        ) : null}

        {loading ? (
          <div className="grid gap-4 md:grid-cols-2">
            <Skeleton className="h-44" />
            <Skeleton className="h-44" />
          </div>
        ) : tab === "discover" || tab === "saved" ? (
          (() => {
            const list = tab === "discover" ? items : bookmarks;
            if (list.length === 0) {
              return (
                <EmptyState
                  icon={<Compass className="h-8 w-8" />}
                  title={tab === "saved" ? "No bookmarked opportunities" : "No matching opportunities"}
                  description={
                    tab === "saved"
                      ? "Bookmark opportunities from the Discover tab to keep them handy."
                      : "Try adjusting your search keywords or category filters."
                  }
                />
              );
            }
            return (
              <div className="grid gap-4 md:grid-cols-2">
                {list.map((opp) => (
                  <Card key={opp.id} className="flex flex-col justify-between gap-4">
                    <div className="space-y-2">
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Badge tone="primary">{opp.type.replace(/_/g, " ")}</Badge>
                          {opp.is_expired ? (
                            <Badge tone="danger">Expired</Badge>
                          ) : opp.deadline ? (
                            <Badge tone="neutral">Due {opp.deadline}</Badge>
                          ) : null}
                          {opp.my_application_status ? (
                            <Badge tone="primary">{opp.my_application_status}</Badge>
                          ) : null}
                          {intelById[opp.id] ? (
                            <Badge
                              tone={
                                intelById[opp.id].eligibility_status === "eligible"
                                  ? "primary"
                                  : intelById[opp.id].eligibility_status === "missing_info"
                                  ? "warning"
                                  : "danger"
                              }
                            >
                              {intelById[opp.id].eligibility_status === "eligible"
                                ? "Eligible"
                                : intelById[opp.id].eligibility_status === "missing_info"
                                ? "Needs Info"
                                : "Ineligible"}
                            </Badge>
                          ) : null}
                          {intelById[opp.id]?.career_relevance === "High Career Match" ? (
                            <Badge tone="primary">Career Match</Badge>
                          ) : null}
                        </div>
                        <button
                          type="button"
                          onClick={() => void handleToggleBookmark(opp)}
                          aria-label={opp.is_bookmarked ? `Remove bookmark ${opp.title}` : `Bookmark ${opp.title}`}
                          className="rounded-lg border border-border p-1.5 text-muted hover:text-primary"
                        >
                          {opp.is_bookmarked ? (
                            <BookmarkCheck className="h-4 w-4 text-primary" />
                          ) : (
                            <Bookmark className="h-4 w-4" />
                          )}
                        </button>
                      </div>
                      <h2 className="font-serif text-xl font-semibold text-ink">{opp.title}</h2>
                      <p className="text-xs font-medium text-primary">
                        {opp.organizer} · {opp.location}
                      </p>
                      <p className="text-sm text-muted line-clamp-3">{opp.description}</p>
                      {opp.eligibility ? (
                        <p className="text-xs text-muted">
                          <strong>Eligibility:</strong> {opp.eligibility}
                        </p>
                      ) : null}
                      {intelById[opp.id]?.criteria_checks?.[0] ? (
                        <p className="text-[11px] text-muted">
                          <strong>Check:</strong> {intelById[opp.id].criteria_checks[0].explanation}
                        </p>
                      ) : null}
                    </div>

                    <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3">
                      <div className="flex items-center gap-2">
                        <Button
                          type="button"
                          variant="secondary"
                          className="px-3 py-1.5 text-xs"
                          onClick={() => setSelectedOpp(opp)}
                        >
                          Details &amp; Track
                        </Button>
                        <Button
                          type="button"
                          variant="secondary"
                          className="px-2.5 py-1.5 text-xs"
                          onClick={async () => {
                            try {
                              const res = await apiRequest<{ created_tasks: number }>(
                                `/api/v1/opportunity-intelligence/${opp.id}/prep-tasks`,
                                { method: "POST" }
                              );
                              setNotice(
                                res.created_tasks > 0
                                  ? `Added ${res.created_tasks} readiness task(s) to Smart Planner.`
                                  : "Readiness prep tasks already in Smart Planner."
                              );
                            } catch (err) {
                              setError(err instanceof ApiError ? err.message : "Could not add prep tasks.");
                            }
                          }}
                        >
                          + Prep Tasks
                        </Button>
                        {oppAnalytics && oppAnalytics.conversion_rate_percent > 0 ? (
                          <span className="text-[11px] text-muted">
                            {oppAnalytics.conversion_rate_percent}% conv.
                          </span>
                        ) : null}
                        <a
                          href={opp.application_url}
                          target="_blank"
                          rel="noreferrer noopener"
                          className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
                        >
                          Apply Link <ExternalLink className="h-3 w-3" />
                        </a>
                      </div>
                      {!opp.my_application_status ? (
                        <Button
                          type="button"
                          className="px-3 py-1.5 text-xs"
                          onClick={() => void handleApply(opp, "APPLIED")}
                        >
                          <Send className="h-3.5 w-3.5" aria-hidden="true" />
                          Mark Applied
                        </Button>
                      ) : null}
                    </div>
                  </Card>
                ))}
              </div>
            );
          })()
        ) : tab === "applications" ? (
          applications.length === 0 ? (
            <EmptyState
              icon={<Send className="h-8 w-8" />}
              title="No tracked applications yet"
              description="Track applications directly from any opportunity card to monitor progress from SAVED to SELECTED."
            />
          ) : (
            <div className="space-y-3">
              {applications.map((app) => (
                <Card key={app.id} className="flex flex-wrap items-center justify-between gap-4">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="font-serif text-lg font-semibold text-ink">
                        {app.opportunity_title}
                      </h2>
                      <Badge tone="neutral">{app.opportunity_type.replace(/_/g, " ")}</Badge>
                    </div>
                    <p className="text-xs text-muted">
                      {app.organizer}
                      {app.deadline ? ` · Deadline ${app.deadline}` : ""}
                    </p>
                    {app.notes ? <p className="text-xs text-ink">{app.notes}</p> : null}
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      aria-label={`Application status for ${app.opportunity_title}`}
                      value={app.status}
                      onChange={(e) => void handleUpdateApplicationStatus(app.id, e.target.value)}
                      className="rounded-lg border border-border bg-bg px-3 py-1.5 text-xs font-medium text-ink"
                    >
                      {APP_STATUSES.map((st) => (
                        <option key={st} value={st}>
                          {st}
                        </option>
                      ))}
                    </select>
                    <a
                      href={app.application_url}
                      target="_blank"
                      rel="noreferrer noopener"
                      className="rounded-lg border border-border p-2 text-muted hover:text-primary"
                      aria-label={`Open link for ${app.opportunity_title}`}
                    >
                      <ExternalLink className="h-4 w-4" />
                    </a>
                  </div>
                </Card>
              ))}
            </div>
          )
        ) : tab === "deadlines" ? (
          <div className="grid gap-6 md:grid-cols-2">
            <Card className="space-y-3">
              <div className="flex items-center gap-2">
                <Calendar className="h-5 w-5 text-primary" />
                <h2 className="font-serif text-xl font-semibold text-ink">
                  Upcoming Deadlines ({deadlineGroups.upcoming.length})
                </h2>
              </div>
              {deadlineGroups.upcoming.map((opp) => (
                <div key={opp.id} className="flex items-center justify-between rounded-lg border border-border p-3 text-sm">
                  <div>
                    <p className="font-medium text-ink">{opp.title}</p>
                    <p className="text-xs text-muted">{opp.organizer}</p>
                  </div>
                  <Badge tone="primary">{opp.deadline}</Badge>
                </div>
              ))}
            </Card>
            <Card className="space-y-3">
              <h2 className="font-serif text-xl font-semibold text-ink">
                Expired Opportunities ({deadlineGroups.expired.length})
              </h2>
              {deadlineGroups.expired.length === 0 ? (
                <p className="text-sm text-muted">No expired opportunities in current filter.</p>
              ) : (
                deadlineGroups.expired.map((opp) => (
                  <div key={opp.id} className="flex items-center justify-between rounded-lg border border-border p-3 text-sm opacity-75">
                    <div>
                      <p className="font-medium text-ink">{opp.title}</p>
                      <p className="text-xs text-muted">{opp.organizer}</p>
                    </div>
                    <Badge tone="danger">{opp.deadline}</Badge>
                  </div>
                ))
              )}
            </Card>
          </div>
        ) : (
          <div className="space-y-3">
            <div className="flex items-center gap-2 text-xs text-muted">
              <Shield className="h-4 w-4 text-primary" />
              <span>Admin management view — create, update, or archive listings.</span>
            </div>
            {items.map((opp) => (
              <Card key={opp.id} className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="font-medium text-ink">{opp.title}</p>
                  <p className="text-xs text-muted">
                    {opp.organizer} · {opp.type} · Status: {opp.status}
                  </p>
                </div>
                <div className="flex gap-2">
                  <Button
                    type="button"
                    variant="secondary"
                    className="px-3 py-1.5 text-xs"
                    onClick={() => openAdminModal(opp)}
                  >
                    Edit
                  </Button>
                  <Button
                    type="button"
                    variant="secondary"
                    className="px-3 py-1.5 text-xs"
                    onClick={() => void handleArchiveOpp(opp.id)}
                  >
                    Archive
                  </Button>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* Opportunity Details & Application Modal */}
      <Modal
        open={Boolean(selectedOpp)}
        title={selectedOpp?.title || "Opportunity"}
        onClose={() => setSelectedOpp(null)}
      >
        {selectedOpp ? (
          <div className="space-y-4 text-sm">
            <div className="flex flex-wrap gap-2">
              <Badge tone="primary">{selectedOpp.type.replace(/_/g, " ")}</Badge>
              <Badge tone="neutral">{selectedOpp.location}</Badge>
              {selectedOpp.deadline ? <Badge tone="warning">Deadline: {selectedOpp.deadline}</Badge> : null}
            </div>
            <p className="text-ink">{selectedOpp.description}</p>
            {selectedOpp.eligibility ? (
              <p className="text-xs text-muted">
                <strong>Eligibility:</strong> {selectedOpp.eligibility}
              </p>
            ) : null}
            <Textarea
              label="Application Notes (optional)"
              rows={2}
              value={applyNotes}
              onChange={(e) => setApplyNotes(e.target.value)}
              placeholder="Track referral, submission date, or checklist items..."
            />
            <div className="flex flex-wrap justify-between gap-2">
              <a
                href={selectedOpp.application_url}
                target="_blank"
                rel="noreferrer noopener"
                className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
              >
                Open Official Link <ExternalLink className="h-3.5 w-3.5" />
              </a>
              <div className="flex gap-2">
                <Button
                  type="button"
                  variant="secondary"
                  onClick={() => void handleApply(selectedOpp, "SAVED")}
                >
                  Save to Tracker
                </Button>
                <Button type="button" onClick={() => void handleApply(selectedOpp, "APPLIED")}>
                  Mark as Applied
                </Button>
              </div>
            </div>
          </div>
        ) : null}
      </Modal>

      {/* Admin Create/Edit Modal */}
      <Modal
        open={adminOpen}
        title={editingOpp ? "Edit Opportunity" : "Create Opportunity"}
        onClose={() => setAdminOpen(false)}
      >
        <form onSubmit={(e) => void handleSaveAdmin(e)} className="space-y-3">
          <Input label="Title" required value={formTitle} onChange={(e) => setFormTitle(e.target.value)} />
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1">
              <label htmlFor="admin-opp-type" className="block text-sm font-medium text-ink">
                Category
              </label>
              <select
                id="admin-opp-type"
                value={formType}
                onChange={(e) => setFormType(e.target.value)}
                className="w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-ink"
              >
                {OPPORTUNITY_TYPES.filter((t) => t.value).map((t) => (
                  <option key={t.value} value={t.value}>
                    {t.label}
                  </option>
                ))}
              </select>
            </div>
            <Input
              label="Organizer"
              required
              value={formOrganizer}
              onChange={(e) => setFormOrganizer(e.target.value)}
            />
            <Input
              label="Location"
              required
              value={formLocation}
              onChange={(e) => setFormLocation(e.target.value)}
            />
            <Input
              label="Deadline"
              type="date"
              value={formDeadline}
              onChange={(e) => setFormDeadline(e.target.value)}
            />
          </div>
          <Input
            label="Application URL (https://)"
            type="url"
            required
            value={formUrl}
            onChange={(e) => setFormUrl(e.target.value)}
          />
          <Input
            label="Eligibility"
            value={formEligibility}
            onChange={(e) => setFormEligibility(e.target.value)}
          />
          <Textarea
            label="Description"
            required
            rows={3}
            value={formDescription}
            onChange={(e) => setFormDescription(e.target.value)}
          />
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setAdminOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" loading={savingAdmin}>
              Save Opportunity
            </Button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
