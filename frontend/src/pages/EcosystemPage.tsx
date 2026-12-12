import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Flag, Globe2, MessageSquare, ShieldCheck, Users } from "lucide-react";
import { AppShell } from "../components/layout/AppShell";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Input, Textarea } from "../components/ui/Input";
import { Skeleton } from "../components/ui/Skeleton";
import { ApiError, apiRequest } from "../lib/api";
import { useLocale } from "../lib/locale";

interface MentorProfile {
  user_id: string;
  full_name: string;
  role: string;
  headline: string;
  expertise_domains: string[];
  disciplines: string[];
  bio: string;
  availability_note: string;
  is_accepting_requests: boolean;
}

interface MentorRelationship {
  id: string;
  student_id: string;
  student_name: string;
  mentor_id: string;
  mentor_name: string;
  status: string;
  consent_granted: boolean;
  notes: string | null;
  created_at: string;
}

interface CommunityGroup {
  id: string;
  slug: string;
  name: string;
  group_type: string;
  domain_slug: string | null;
  description: string;
  member_count: number;
  is_member: boolean;
}

interface DiscussionPost {
  id: string;
  group_id: string;
  author_name: string;
  title: string;
  body: string;
  created_at: string;
}

interface GlobalPathway {
  slug: string;
  country_code: string;
  country_name: string;
  career_slug: string | null;
  pathway_title: string;
  qualification_summary: string;
  licensing_body: string | null;
  language_requirements: string | null;
  further_education_options: string | null;
  document_checklist: string[];
  is_official_rule: boolean;
  disclaimer: string;
  source_title: string;
  source_url: string;
  source_type: string;
  jurisdiction: string;
  verification_status: string;
  last_reviewed_at: string | null;
}

export function EcosystemPage() {
  const { t } = useLocale();
  const [tab, setTab] = useState<"mentors" | "community" | "global">("mentors");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [mentors, setMentors] = useState<MentorProfile[]>([]);
  const [relationships, setRelationships] = useState<MentorRelationship[]>([]);
  const [requestNote, setRequestNote] = useState("");
  const [consentOnRequest, setConsentOnRequest] = useState(true);

  const [groups, setGroups] = useState<CommunityGroup[]>([]);
  const [selectedGroup, setSelectedGroup] = useState<CommunityGroup | null>(null);
  const [posts, setPosts] = useState<DiscussionPost[]>([]);
  const [postTitle, setPostTitle] = useState("");
  const [postBody, setPostBody] = useState("");

  const [pathways, setPathways] = useState<GlobalPathway[]>([]);
  const [countryFilter, setCountryFilter] = useState("");
  const [searchFilter, setSearchFilter] = useState("");

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [mList, relList, gList, pList] = await Promise.all([
        apiRequest<MentorProfile[]>("/api/v1/mentors"),
        apiRequest<MentorRelationship[]>("/api/v1/mentors/relationships"),
        apiRequest<CommunityGroup[]>("/api/v1/community/groups"),
        apiRequest<GlobalPathway[]>("/api/v1/global-pathways"),
      ]);
      setMentors(mList);
      setRelationships(relList);
      setGroups(gList);
      setPathways(pList);
      if (gList.length > 0 && !selectedGroup) {
        setSelectedGroup(gList[0]);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to load ecosystem workspace.");
    } finally {
      setLoading(false);
    }
  }, [selectedGroup]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const loadGroupPosts = useCallback(async (groupId: string) => {
    try {
      const rows = await apiRequest<DiscussionPost[]>(`/api/v1/community/groups/${groupId}/posts`);
      setPosts(rows);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to load posts.");
    }
  }, []);

  useEffect(() => {
    if (selectedGroup) {
      void loadGroupPosts(selectedGroup.id);
    }
  }, [selectedGroup, loadGroupPosts]);

  const handleRequestMentor = async (mentorUserId: string) => {
    setError(null);
    setNotice(null);
    try {
      await apiRequest<MentorRelationship>("/api/v1/mentors/requests", {
        method: "POST",
        body: JSON.stringify({
          mentor_user_id: mentorUserId,
          consent_granted: consentOnRequest,
          notes: requestNote.trim() || undefined,
        }),
      });
      setNotice("Mentorship request sent with your explicit consent preference.");
      setRequestNote("");
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not send mentorship request.");
    }
  };

  const handleToggleConsent = async (rel: MentorRelationship) => {
    setError(null);
    setNotice(null);
    try {
      await apiRequest<MentorRelationship>(`/api/v1/mentors/relationships/${rel.id}/consent`, {
        method: "POST",
        body: JSON.stringify({ consent_granted: !rel.consent_granted }),
      });
      setNotice(
        !rel.consent_granted
          ? "Progress sharing consent enabled for mentor."
          : "Progress sharing consent revoked immediately."
      );
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update consent.");
    }
  };

  const handleJoinGroup = async (groupId: string) => {
    setError(null);
    try {
      await apiRequest(`/api/v1/community/groups/${groupId}/join`, { method: "POST" });
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to join group.");
    }
  };

  const handleCreatePost = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedGroup) return;
    setError(null);
    try {
      await apiRequest<DiscussionPost>(`/api/v1/community/groups/${selectedGroup.id}/posts`, {
        method: "POST",
        body: JSON.stringify({ title: postTitle, body: postBody }),
      });
      setPostTitle("");
      setPostBody("");
      await loadGroupPosts(selectedGroup.id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create discussion post.");
    }
  };

  const handleReportPost = async (postId: string) => {
    setError(null);
    try {
      await apiRequest("/api/v1/community/reports", {
        method: "POST",
        body: JSON.stringify({
          target_type: "discussion_post",
          target_id: postId,
          reason: "Flagged by member for moderator review.",
        }),
      });
      setNotice("Moderation report recorded for review.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to submit moderation report.");
    }
  };

  const filteredPathways = pathways.filter((p) => {
    if (countryFilter && p.country_code !== countryFilter) return false;
    if (searchFilter.trim()) {
      const q = searchFilter.trim().toLowerCase();
      return (
        p.pathway_title.toLowerCase().includes(q) ||
        p.country_name.toLowerCase().includes(q) ||
        (p.career_slug ?? "").toLowerCase().includes(q)
      );
    }
    return true;
  });

  const countries = Array.from(
    new Map(pathways.map((p) => [p.country_code, p.country_name])).entries()
  );

  return (
    <AppShell>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-primary">
            M19–M21 Ecosystem
          </p>
          <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">
            Mentorship, Peer Community &amp; Global Pathways
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-muted">
            Consent-gated faculty mentorship, privacy-safe peer study spaces, and verified
            international qualification pathways.
          </p>
        </div>

        <div className="flex flex-wrap gap-2" role="tablist" aria-label="Ecosystem sections">
          <Button
            variant={tab === "mentors" ? "primary" : "secondary"}
            onClick={() => setTab("mentors")}
          >
            <Users className="mr-1.5 h-4 w-4" aria-hidden="true" />
            Mentors
          </Button>
          <Button
            variant={tab === "community" ? "primary" : "secondary"}
            onClick={() => setTab("community")}
          >
            <MessageSquare className="mr-1.5 h-4 w-4" aria-hidden="true" />
            Community
          </Button>
          <Button
            variant={tab === "global" ? "primary" : "secondary"}
            onClick={() => setTab("global")}
          >
            <Globe2 className="mr-1.5 h-4 w-4" aria-hidden="true" />
            Global Pathways
          </Button>
        </div>
      </div>

      {error && (
        <div className="mb-4">
          <ErrorBanner message={error} onDismiss={() => setError(null)} />
        </div>
      )}
      {notice && (
        <div
          role="status"
          className="mb-4 rounded-xl border border-primary/30 bg-primary-soft px-4 py-3 text-sm text-primary"
        >
          {notice}
        </div>
      )}

      {loading ? (
        <div className="grid gap-4 md:grid-cols-2">
          <Skeleton className="h-44" />
          <Skeleton className="h-44" />
        </div>
      ) : tab === "mentors" ? (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <div className="flex items-center justify-between gap-2">
              <h2 className="font-serif text-xl font-semibold text-ink">Faculty &amp; Mentors</h2>
              <Badge tone="primary">Consent-first</Badge>
            </div>
            <p className="mt-1 text-xs text-muted">
              Mentors only see your gap analysis and progress when you explicitly grant consent.
            </p>
            <div className="mt-3 space-y-3 rounded-lg border border-border bg-surface p-3">
              <Input
                label="Request note (optional)"
                value={requestNote}
                onChange={(e) => setRequestNote(e.target.value)}
                placeholder="e.g. Seeking feedback on CAN bus mini-project"
              />
              <label className="flex items-center gap-2 text-xs text-ink">
                <input
                  type="checkbox"
                  checked={consentOnRequest}
                  onChange={(e) => setConsentOnRequest(e.target.checked)}
                />
                Grant consent for mentor to view my competency progress
              </label>
            </div>

            {mentors.length === 0 ? (
              <p className="mt-4 text-sm text-muted">
                No public mentor profiles are registered yet. Faculty or mentor accounts can enable
                a profile via `/api/v1/mentors/profile`.
              </p>
            ) : (
              <div className="mt-4 space-y-3">
                {mentors.map((m) => (
                  <div key={m.user_id} className="rounded-lg border border-border p-3">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="font-medium text-ink">{m.full_name}</p>
                        <p className="text-xs text-primary">{m.headline}</p>
                      </div>
                      <Button
                        className="px-3 py-1.5 text-xs"
                        onClick={() => void handleRequestMentor(m.user_id)}
                      >
                        Request
                      </Button>
                    </div>
                    {m.bio && <p className="mt-1.5 text-xs text-muted">{m.bio}</p>}
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card>
            <h2 className="font-serif text-xl font-semibold text-ink">
              My Mentorship Relationships &amp; Consent
            </h2>
            {relationships.length === 0 ? (
              <p className="mt-3 text-sm text-muted">
                You have no active or pending mentorship requests.
              </p>
            ) : (
              <div className="mt-4 space-y-3">
                {relationships.map((rel) => (
                  <div key={rel.id} className="rounded-lg border border-border p-3">
                    <div className="flex items-center justify-between gap-2">
                      <div>
                        <p className="font-medium text-ink">{rel.mentor_name}</p>
                        <p className="text-xs text-muted">
                          Status: <span className="font-mono">{rel.status}</span>
                        </p>
                      </div>
                      <Badge tone={rel.consent_granted ? "primary" : "warning"}>
                        {rel.consent_granted ? "Consent Granted" : "Consent Off"}
                      </Badge>
                    </div>
                    <div className="mt-3 flex flex-wrap gap-2">
                      <Button
                        className="px-3 py-1.5 text-xs"
                        variant="secondary"
                        onClick={() => void handleToggleConsent(rel)}
                      >
                        <ShieldCheck className="mr-1.5 h-3.5 w-3.5" aria-hidden="true" />
                        {rel.consent_granted ? "Revoke Progress Access" : "Grant Progress Access"}
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      ) : tab === "community" ? (
        <div className="grid gap-6 lg:grid-cols-3">
          <Card>
            <h2 className="font-serif text-xl font-semibold text-ink">Study &amp; Project Groups</h2>
            <p className="mt-1 text-xs text-muted">
              Private student records, grades, and planner tasks are never visible in community groups.
            </p>
            <div className="mt-4 space-y-2.5">
              {groups.map((g) => (
                <div
                  key={g.id}
                  className={`rounded-lg border p-3 ${
                    selectedGroup?.id === g.id ? "border-primary bg-primary-soft/50" : "border-border"
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => setSelectedGroup(g)}
                    className="w-full text-left"
                  >
                    <p className="font-medium text-ink">{g.name}</p>
                    <p className="mt-0.5 text-xs text-muted">{g.description}</p>
                  </button>
                  <div className="mt-2 flex items-center justify-between text-xs text-muted">
                    <span>{g.member_count} members</span>
                    {g.is_member ? (
                      <Badge tone="primary">Joined</Badge>
                    ) : (
                      <Button className="px-3 py-1.5 text-xs" variant="secondary" onClick={() => void handleJoinGroup(g.id)}>
                        Join Group
                      </Button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <Card className="lg:col-span-2">
            <h2 className="font-serif text-xl font-semibold text-ink">
              {selectedGroup ? selectedGroup.name : "Discussion Feed"}
            </h2>
            {selectedGroup && (
              <form onSubmit={(e) => void handleCreatePost(e)} className="mt-4 space-y-3 rounded-lg border border-border bg-surface p-3">
                <Input
                  label="Post title"
                  required
                  value={postTitle}
                  onChange={(e) => setPostTitle(e.target.value)}
                  placeholder="Share a study takeaway or ask a peer question"
                />
                <Textarea
                  label="Message"
                  required
                  rows={2}
                  value={postBody}
                  onChange={(e) => setPostBody(e.target.value)}
                  placeholder="Write constructively. Do not include private credentials."
                />
                <Button type="submit" className="px-3 py-1.5 text-xs">
                  Publish Post
                </Button>
              </form>
            )}

            <div className="mt-4 space-y-3">
              {posts.length === 0 ? (
                <p className="text-sm text-muted">No posts in this group yet.</p>
              ) : (
                posts.map((post) => (
                  <div key={post.id} className="rounded-lg border border-border p-3">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="font-medium text-ink">{post.title}</p>
                        <p className="text-xs text-muted">by {post.author_name}</p>
                      </div>
                      <Button
                        className="px-3 py-1.5 text-xs"
                        variant="secondary"
                        onClick={() => void handleReportPost(post.id)}
                        aria-label={`Report post ${post.title}`}
                      >
                        <Flag className="mr-1 h-3.5 w-3.5" aria-hidden="true" />
                        Report
                      </Button>
                    </div>
                    <p className="mt-2 text-sm text-ink">{post.body}</p>
                  </div>
                ))
              )}
            </div>
          </Card>
        </div>
      ) : (
        <div className="space-y-4">
          <Card>
            <div className="flex flex-wrap items-end justify-between gap-3">
              <div className="max-w-xl">
                <h2 className="font-serif text-xl font-semibold text-ink">
                  Global Education &amp; Qualification Pathways
                </h2>
                <p className="mt-1 text-xs text-muted">{t.disclaimers.legalMedicalNote}</p>
              </div>
              <div className="flex flex-wrap gap-2">
                <select
                  aria-label="Filter by country"
                  value={countryFilter}
                  onChange={(e) => setCountryFilter(e.target.value)}
                  className="rounded-lg border border-border bg-bg px-3 py-2 text-sm text-ink"
                >
                  <option value="">All countries</option>
                  {countries.map(([code, name]) => (
                    <option key={code} value={code}>
                      {name} ({code})
                    </option>
                  ))}
                </select>
                <Input
                  label="Search pathways"
                  value={searchFilter}
                  onChange={(e) => setSearchFilter(e.target.value)}
                  placeholder="e.g. Germany, USA, Nursing"
                />
              </div>
            </div>
          </Card>

          <div className="grid gap-4 md:grid-cols-2">
            {filteredPathways.map((p) => (
              <Card key={p.slug}>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="font-mono text-xs text-primary">
                      {p.country_name} ({p.country_code}) • {p.jurisdiction}
                    </p>
                    <h3 className="mt-0.5 font-serif text-lg font-semibold text-ink">
                      {p.pathway_title}
                    </h3>
                  </div>
                  <Badge tone={p.is_official_rule ? "primary" : "warning"}>
                    {p.is_official_rule ? "Official Framework" : "Guidance"}
                  </Badge>
                </div>

                <p className="mt-2 text-sm text-ink">{p.qualification_summary}</p>
                {p.language_requirements && (
                  <p className="mt-2 text-xs text-muted">
                    <span className="font-medium text-ink">Language:</span> {p.language_requirements}
                  </p>
                )}
                {p.licensing_body && (
                  <p className="mt-1 text-xs text-muted">
                    <span className="font-medium text-ink">Regulatory / Licensing Body:</span>{" "}
                    {p.licensing_body}
                  </p>
                )}

                {p.document_checklist.length > 0 && (
                  <div className="mt-3">
                    <p className="text-xs font-medium text-ink">Document Checklist</p>
                    <ul className="mt-1 list-disc space-y-0.5 pl-4 text-xs text-muted">
                      {p.document_checklist.map((doc) => (
                        <li key={doc}>{doc}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className="mt-3 rounded-lg border border-border bg-surface p-2.5 text-xs text-muted">
                  <p className="font-medium text-ink">{p.disclaimer}</p>
                  <p className="mt-1">
                    Source:{" "}
                    <a
                      href={p.source_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-primary underline"
                    >
                      {p.source_title}
                    </a>{" "}
                    • Status: {p.verification_status}
                  </p>
                </div>
              </Card>
            ))}
          </div>
        </div>
      )}
    </AppShell>
  );
}
