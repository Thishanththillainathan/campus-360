import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  Award,
  CheckCircle2,
  Copy,
  Download,
  ExternalLink,
  Eye,
  EyeOff,
  FileBadge,
  Link2,
  Plus,
  QrCode,
  ShieldCheck,
  Trash2,
} from "lucide-react";
import { Link } from "react-router-dom";
import { AppShell } from "../../components/layout/AppShell";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { ErrorBanner } from "../../components/ui/ErrorBanner";
import { Input, Textarea } from "../../components/ui/Input";
import { Skeleton } from "../../components/ui/Skeleton";
import { ApiError, apiRequest, resolveApiUrl } from "../../lib/api";
import type { SkillPassportData } from "../../lib/types";

interface SkillsDetailPayload {
  skills: SkillPassportData["skills"];
  improvement_history: Array<{
    event_type: string;
    event_summary: string;
    claimed_coverage: number;
    evidenced_coverage: number;
    created_at: string;
  }>;
  available_evidence: Array<{
    id: string;
    skill_slug: string;
    skill_name: string;
    evidence_type: string;
    title: string | null;
    url: string | null;
    created_at: string;
  }>;
}

export function PassportPage() {
  const [passport, setPassport] = useState<SkillPassportData | null>(null);
  const [skillsDetail, setSkillsDetail] = useState<SkillsDetailPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Profile form state
  const [slug, setSlug] = useState("");
  const [visibility, setVisibility] = useState<"public" | "private">("private");
  const [headline, setHeadline] = useState("");
  const [summary, setSummary] = useState("");
  const [avatarUrl, setAvatarUrl] = useState("");
  const [university, setUniversity] = useState("");
  const [department, setDepartment] = useState("");
  const [academicYear, setAcademicYear] = useState("");
  const [careerInterests, setCareerInterests] = useState("");
  const [technicalInterests, setTechnicalInterests] = useState("");
  const [savingProfile, setSavingProfile] = useState(false);

  // Certificate form state
  const [certTitle, setCertTitle] = useState("");
  const [certIssuer, setCertIssuer] = useState("");
  const [certDate, setCertDate] = useState("");
  const [certCredentialId, setCertCredentialId] = useState("");
  const [certUrl, setCertUrl] = useState("");
  const [addingCert, setAddingCert] = useState(false);

  // Module 10 Verified Digital Credentials & QR
  const [credentials, setCredentials] = useState<
    Array<{
      id: string;
      credential_code: string;
      credential_type: string;
      title: string;
      issuer_name: string;
      status: string;
      qr_svg_url: string;
      verify_path: string;
    }>
  >([]);
  const [generatingBadge, setGeneratingBadge] = useState(false);

  const loadPassport = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [pData, sData, credRows] = await Promise.all([
        apiRequest<SkillPassportData>("/api/v1/passport/me"),
        apiRequest<SkillsDetailPayload>("/api/v1/passport/me/skills"),
        apiRequest<
          Array<{
            id: string;
            credential_code: string;
            credential_type: string;
            title: string;
            issuer_name: string;
            status: string;
            qr_svg_url: string;
            verify_path: string;
          }>
        >("/api/v1/credentials/me").catch(() => []),
      ]);
      setPassport(pData);
      setSkillsDetail(sData);
      setCredentials(Array.isArray(credRows) ? credRows : []);
      setSlug(pData.slug);
      setVisibility(pData.visibility);
      setHeadline(pData.headline);
      setSummary(pData.summary);
      setAvatarUrl(pData.avatar_url || "");
      setUniversity(pData.university || "");
      setDepartment(pData.department || "");
      setAcademicYear(pData.academic_year ? String(pData.academic_year) : "");
      setCareerInterests(pData.career_interests || "");
      setTechnicalInterests(pData.technical_interests || "");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load Digital Skill Passport.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadPassport();
  }, [loadPassport]);

  const handleSaveProfile = async (e: FormEvent) => {
    e.preventDefault();
    setSavingProfile(true);
    setError(null);
    setNotice(null);
    try {
      const updated = await apiRequest<SkillPassportData>("/api/v1/passport/me", {
        method: "PATCH",
        body: JSON.stringify({
          slug: slug.trim(),
          visibility,
          headline: headline.trim(),
          summary: summary.trim(),
          avatar_url: avatarUrl.trim() || null,
          university: university.trim() || null,
          department: department.trim() || null,
          academic_year: academicYear ? Number(academicYear) : null,
          career_interests: careerInterests.trim() || null,
          technical_interests: technicalInterests.trim() || null,
        }),
      });
      setPassport(updated);
      setNotice("Digital Skill Passport updated.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not update passport.");
    } finally {
      setSavingProfile(false);
    }
  };

  const handleAddCert = async (e: FormEvent) => {
    e.preventDefault();
    setAddingCert(true);
    setError(null);
    setNotice(null);
    try {
      await apiRequest("/api/v1/passport/me/certificates", {
        method: "POST",
        body: JSON.stringify({
          title: certTitle,
          issuer: certIssuer,
          issue_date: certDate || null,
          credential_id: certCredentialId.trim() || null,
          file_url: certUrl.trim() || null,
        }),
      });
      setCertTitle("");
      setCertIssuer("");
      setCertDate("");
      setCertCredentialId("");
      setCertUrl("");
      setNotice("Certificate added to your passport.");
      await loadPassport();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add certificate.");
    } finally {
      setAddingCert(false);
    }
  };

  const handleDeleteCert = async (id: string) => {
    setError(null);
    try {
      await apiRequest(`/api/v1/passport/me/certificates/${id}`, { method: "DELETE" });
      await loadPassport();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete certificate.");
    }
  };

  const handleAttachEvidence = async (evidenceId: string) => {
    setError(null);
    setNotice(null);
    try {
      await apiRequest("/api/v1/passport/me/evidence", {
        method: "POST",
        body: JSON.stringify({ evidence_id: evidenceId }),
      });
      setNotice("Evidence linked to your Skill Passport.");
      await loadPassport();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not attach evidence.");
    }
  };

  const handleDetachEvidence = async (peId: string) => {
    setError(null);
    try {
      await apiRequest(`/api/v1/passport/me/evidence/${peId}`, { method: "DELETE" });
      await loadPassport();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not detach evidence.");
    }
  };

  const handleCopyPublicUrl = async () => {
    if (!passport) return;
    const shareUrl = `${window.location.origin}/passport/${passport.slug}`;
    try {
      await navigator.clipboard.writeText(shareUrl);
      setNotice(`Copied public passport URL: ${shareUrl}`);
    } catch {
      setNotice(`Public passport path: /passport/${passport.slug}`);
    }
  };

  const handleDownloadJson = () => {
    if (!passport) return;
    const exportPayload = {
      full_name: passport.full_name,
      slug: passport.slug,
      headline: passport.headline,
      summary: passport.summary,
      university: passport.university,
      department: passport.department,
      academic_year: passport.academic_year,
      analytics: passport.analytics,
      skills: passport.skills.map((s) => ({
        name: s.skill_name,
        category: s.category,
        level: s.competency_level,
        source: s.source,
        verified: s.is_verified,
      })),
      certificates: passport.certificates,
      projects: passport.projects,
      achievements: passport.achievements,
    };
    const blob = new Blob([JSON.stringify(exportPayload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${passport.slug}-skill-passport.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const attachedEvIds = new Set(passport?.evidence.map((e) => e.evidence_id) ?? []);

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-wide text-primary">
              Verified Student Identity
            </p>
            <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">
              Digital Skill Passport
            </h1>
            <p className="mt-1 text-sm text-muted">
              Showcase assessed competencies, verified certificates, project evidence, and achievements.
            </p>
          </div>
          {passport ? (
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={passport.visibility === "public" ? "primary" : "neutral"}>
                {passport.visibility === "public" ? (
                  <Eye className="h-3.5 w-3.5" aria-hidden="true" />
                ) : (
                  <EyeOff className="h-3.5 w-3.5" aria-hidden="true" />
                )}
                {passport.visibility === "public" ? "Public Passport" : "Private Passport"}
              </Badge>
              <Button type="button" variant="secondary" onClick={() => void handleCopyPublicUrl()}>
                <Copy className="h-4 w-4" aria-hidden="true" />
                Copy Link
              </Button>
              {passport.visibility === "public" ? (
                <Link
                  to={`/passport/${passport.slug}`}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-bg px-3 py-2 text-xs font-medium text-ink hover:bg-surface"
                >
                  <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                  View Public
                </Link>
              ) : null}
              <Button type="button" variant="secondary" onClick={handleDownloadJson}>
                <Download className="h-4 w-4" aria-hidden="true" />
                Export JSON
              </Button>
            </div>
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

        {loading || !passport ? (
          <div className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
              <Skeleton className="h-24" />
              <Skeleton className="h-24" />
              <Skeleton className="h-24" />
              <Skeleton className="h-24" />
              <Skeleton className="h-24" />
            </div>
            <Skeleton className="h-72" />
          </div>
        ) : (
          <>
            {/* Passport Analytics */}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
              <Card className="bg-surface">
                <p className="text-xs font-medium uppercase tracking-wide text-muted">
                  Skills Assessed
                </p>
                <p className="mt-1 font-serif text-3xl font-semibold text-ink">
                  {passport.analytics.total_skills_assessed}
                </p>
                <p className="text-xs text-primary">
                  {passport.analytics.verified_skills_count} verified
                </p>
              </Card>
              <Card className="bg-surface">
                <p className="text-xs font-medium uppercase tracking-wide text-muted">
                  Projects Completed
                </p>
                <p className="mt-1 font-serif text-3xl font-semibold text-ink">
                  {passport.analytics.projects_completed}
                </p>
                <p className="text-xs text-muted">{passport.projects.length} total mapped</p>
              </Card>
              <Card className="bg-surface">
                <p className="text-xs font-medium uppercase tracking-wide text-muted">
                  Certificates
                </p>
                <p className="mt-1 font-serif text-3xl font-semibold text-ink">
                  {passport.analytics.certificates_earned}
                </p>
                <p className="text-xs text-muted">Credentials attached</p>
              </Card>
              <Card className="bg-surface">
                <p className="text-xs font-medium uppercase tracking-wide text-muted">
                  Achievements
                </p>
                <p className="mt-1 font-serif text-3xl font-semibold text-ink">
                  {passport.analytics.achievements_earned}
                </p>
                <p className="text-xs text-primary">{passport.analytics.total_points} pts</p>
              </Card>
              <Card className="bg-surface">
                <p className="text-xs font-medium uppercase tracking-wide text-muted">
                  Competency Split
                </p>
                <div className="mt-2 flex flex-wrap gap-1 text-[11px] font-mono">
                  <Badge tone="neutral">L4: {passport.analytics.competency_distribution.level_4 ?? 0}</Badge>
                  <Badge tone="primary">L3: {passport.analytics.competency_distribution.level_3 ?? 0}</Badge>
                  <Badge tone="warning">L2: {passport.analytics.competency_distribution.level_2 ?? 0}</Badge>
                </div>
              </Card>
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              {/* Passport Profile & Privacy */}
              <Card className="space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="font-serif text-xl font-semibold text-ink">
                    Professional Profile &amp; Privacy
                  </h2>
                  <Badge tone="neutral">/{passport.slug}</Badge>
                </div>
                <form onSubmit={(e) => void handleSaveProfile(e)} className="space-y-3">
                  <div className="grid gap-3 sm:grid-cols-2">
                    <Input
                      label="Public URL Slug"
                      required
                      value={slug}
                      onChange={(e) => setSlug(e.target.value)}
                    />
                    <div className="space-y-1.5">
                      <label htmlFor="passport-visibility" className="block text-sm font-medium text-ink">
                        Passport Visibility
                      </label>
                      <select
                        id="passport-visibility"
                        value={visibility}
                        onChange={(e) => setVisibility(e.target.value as "public" | "private")}
                        className="w-full rounded-lg border border-border bg-bg px-3.5 py-2.5 text-sm text-ink"
                      >
                        <option value="private">Private (Only you)</option>
                        <option value="public">Public (Shareable URL)</option>
                      </select>
                    </div>
                  </div>
                  <Input
                    label="Headline"
                    value={headline}
                    onChange={(e) => setHeadline(e.target.value)}
                    placeholder="B.Tech ECE · Embedded & Firmware Developer"
                  />
                  <div className="grid gap-3 sm:grid-cols-3">
                    <Input
                      label="University"
                      value={university}
                      onChange={(e) => setUniversity(e.target.value)}
                    />
                    <Input
                      label="Department"
                      value={department}
                      onChange={(e) => setDepartment(e.target.value)}
                    />
                    <Input
                      label="Academic Year"
                      type="number"
                      min={1}
                      max={6}
                      value={academicYear}
                      onChange={(e) => setAcademicYear(e.target.value)}
                    />
                  </div>
                  <Input
                    label="Profile Image URL (optional)"
                    type="url"
                    value={avatarUrl}
                    onChange={(e) => setAvatarUrl(e.target.value)}
                    placeholder="https://..."
                  />
                  <Textarea
                    label="Professional Summary"
                    rows={3}
                    value={summary}
                    onChange={(e) => setSummary(e.target.value)}
                  />
                  <div className="grid gap-3 sm:grid-cols-2">
                    <Input
                      label="Career Interests"
                      value={careerInterests}
                      onChange={(e) => setCareerInterests(e.target.value)}
                    />
                    <Input
                      label="Technical Interests"
                      value={technicalInterests}
                      onChange={(e) => setTechnicalInterests(e.target.value)}
                    />
                  </div>
                  <Button type="submit" loading={savingProfile}>
                    Save Passport Settings
                  </Button>
                </form>
              </Card>

              {/* Certificates Section */}
              <Card className="space-y-4">
                <div className="flex items-center gap-2">
                  <FileBadge className="h-5 w-5 text-primary" aria-hidden="true" />
                  <h2 className="font-serif text-xl font-semibold text-ink">
                    Certificates &amp; Credentials
                  </h2>
                </div>
                <form onSubmit={(e) => void handleAddCert(e)} className="space-y-3 rounded-lg border border-border bg-surface p-3">
                  <div className="grid gap-3 sm:grid-cols-2">
                    <Input
                      label="Certificate Title"
                      required
                      value={certTitle}
                      onChange={(e) => setCertTitle(e.target.value)}
                      placeholder="AWS Certified Cloud Practitioner"
                    />
                    <Input
                      label="Issuing Organization"
                      required
                      value={certIssuer}
                      onChange={(e) => setCertIssuer(e.target.value)}
                      placeholder="Amazon Web Services"
                    />
                    <Input
                      label="Issue Date"
                      type="date"
                      value={certDate}
                      onChange={(e) => setCertDate(e.target.value)}
                    />
                    <Input
                      label="Credential ID (optional)"
                      value={certCredentialId}
                      onChange={(e) => setCertCredentialId(e.target.value)}
                    />
                  </div>
                  <Input
                    label="Certificate Attachment / Verification URL"
                    type="url"
                    value={certUrl}
                    onChange={(e) => setCertUrl(e.target.value)}
                    placeholder="https://..."
                  />
                  <Button type="submit" loading={addingCert}>
                    <Plus className="h-4 w-4" aria-hidden="true" />
                    Add Certificate
                  </Button>
                </form>

                {passport.certificates.length === 0 ? (
                  <p className="text-sm text-muted">No certificates added yet.</p>
                ) : (
                  <div className="space-y-2.5">
                    {passport.certificates.map((c) => (
                      <div
                        key={c.id}
                        className="flex items-start justify-between gap-3 rounded-lg border border-border p-3"
                      >
                        <div className="space-y-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <p className="font-medium text-ink">{c.title}</p>
                            <Badge tone={c.verification_status === "verified" ? "primary" : "warning"}>
                              {c.verification_status}
                            </Badge>
                          </div>
                          <p className="text-xs text-muted">
                            {c.issuer}
                            {c.issue_date ? ` · Issued ${c.issue_date}` : ""}
                            {c.credential_id ? ` · ID: ${c.credential_id}` : ""}
                          </p>
                          {c.file_url ? (
                            <a
                              href={c.file_url}
                              target="_blank"
                              rel="noreferrer noopener"
                              className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
                            >
                              View Certificate <ExternalLink className="h-3 w-3" />
                            </a>
                          ) : null}
                        </div>
                        <button
                          type="button"
                          onClick={() => void handleDeleteCert(c.id)}
                          aria-label={`Delete certificate ${c.title}`}
                          className="rounded-lg border border-border p-1.5 text-muted hover:text-danger"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    ))}
                  </div>
                )}
              </Card>
            </div>

            {/* Skill Portfolio */}
            <Card className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="font-serif text-xl font-semibold text-ink">
                    Skill Portfolio &amp; Competency Levels
                  </h2>
                  <p className="text-xs text-muted">
                    Synchronized directly from your CAMPUS 360 skill assessments, quizzes, and approved project evidence.
                  </p>
                </div>
                <Link to="/assess" className="text-xs font-medium text-primary hover:underline">
                  Update Skill Assessments →
                </Link>
              </div>
              {passport.skills.length === 0 ? (
                <p className="text-sm text-muted">
                  Complete a skill assessment or quiz to populate your Skill Passport.
                </p>
              ) : (
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {passport.skills.map((sk) => (
                    <div key={sk.skill_id} className="rounded-lg border border-border bg-surface p-3 space-y-1.5">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <p className="font-medium text-ink">{sk.skill_name}</p>
                          <p className="text-xs text-muted">{sk.category}</p>
                        </div>
                        <Badge tone={sk.is_verified ? "primary" : "neutral"}>
                          {sk.is_verified ? (
                            <ShieldCheck className="h-3 w-3" aria-hidden="true" />
                          ) : null}
                          L{sk.competency_level}/4
                        </Badge>
                      </div>
                      <div className="flex items-center justify-between text-[11px] font-mono text-muted">
                        <span>Source: {sk.source}</span>
                        <span>Conf: {sk.confidence.toFixed(2)}</span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </Card>

            {/* Curated Evidence Section */}
            <div className="grid gap-6 lg:grid-cols-2">
              <Card className="space-y-3">
                <div className="flex items-center gap-2">
                  <Link2 className="h-5 w-5 text-primary" aria-hidden="true" />
                  <h2 className="font-serif text-xl font-semibold text-ink">
                    Curated Passport Evidence ({passport.evidence.length})
                  </h2>
                </div>
                {passport.evidence.length === 0 ? (
                  <p className="text-sm text-muted">
                    Attach evidence items from your assessments and projects below to feature them on your passport.
                  </p>
                ) : (
                  <ul className="space-y-2">
                    {passport.evidence.map((ev) => (
                      <li
                        key={ev.id}
                        className="flex items-center justify-between gap-3 rounded-lg border border-border p-3 text-xs"
                      >
                        <div>
                          <p className="font-medium text-ink">
                            {ev.title || ev.evidence_type} ·{" "}
                            <span className="text-primary">{ev.skill_name}</span>
                          </p>
                          {ev.url ? (
                            <a
                              href={ev.url}
                              target="_blank"
                              rel="noreferrer noopener"
                              className="text-primary hover:underline"
                            >
                              {ev.url}
                            </a>
                          ) : null}
                        </div>
                        <Button
                          type="button"
                          variant="secondary"
                          className="px-2.5 py-1 text-xs"
                          onClick={() => void handleDetachEvidence(ev.id)}
                        >
                          Remove
                        </Button>
                      </li>
                    ))}
                  </ul>
                )}

                {skillsDetail && skillsDetail.available_evidence.length > 0 ? (
                  <div className="border-t border-border pt-3 space-y-2">
                    <p className="text-xs font-medium text-muted">
                      Available Evidence to Attach
                    </p>
                    <div className="space-y-1.5 max-h-52 overflow-y-auto">
                      {skillsDetail.available_evidence
                        .filter((av) => !attachedEvIds.has(av.id))
                        .map((av) => (
                          <div
                            key={av.id}
                            className="flex items-center justify-between gap-2 rounded-lg border border-border bg-surface px-3 py-2 text-xs"
                          >
                            <span>
                              <strong>{av.skill_name}</strong>: {av.title || av.evidence_type}
                            </span>
                            <Button
                              type="button"
                              className="px-2.5 py-1 text-xs"
                              onClick={() => void handleAttachEvidence(av.id)}
                            >
                              Attach
                            </Button>
                          </div>
                        ))}
                    </div>
                  </div>
                ) : null}
              </Card>

              <Card className="space-y-3">
                <div className="flex items-center gap-2">
                  <Award className="h-5 w-5 text-primary" aria-hidden="true" />
                  <h2 className="font-serif text-xl font-semibold text-ink">
                    Earned Badges &amp; Improvement History
                  </h2>
                </div>
                {passport.achievements.length > 0 ? (
                  <div className="flex flex-wrap gap-2">
                    {passport.achievements.map((a) => (
                      <Badge key={a.slug} tone="primary">
                        {a.name} (+{a.points} pts)
                      </Badge>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-muted">Complete quizzes, projects, or milestones to earn badges.</p>
                )}

                {skillsDetail && skillsDetail.improvement_history.length > 0 ? (
                  <div className="border-t border-border pt-3 space-y-2">
                    <p className="text-xs font-medium text-muted">Recent Skill Progression</p>
                    <ul className="space-y-1.5 max-h-56 overflow-y-auto text-xs">
                      {skillsDetail.improvement_history.slice(0, 8).map((h, idx) => (
                        <li key={idx} className="rounded-lg border border-border bg-surface px-3 py-2">
                          <div className="flex items-center justify-between font-mono text-[11px] text-primary">
                            <span>{h.event_type}</span>
                            <span>Evidenced: {h.evidenced_coverage.toFixed(1)}%</span>
                          </div>
                          <p className="mt-0.5 text-ink">{h.event_summary}</p>
                        </li>
                      ))}
                    </ul>
                  </div>
                ) : null}
              </Card>
            </div>

            {/* Verified Digital Credentials & QR Ledger (Module 10) */}
            <Card className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <QrCode className="h-5 w-5 text-primary" aria-hidden="true" />
                  <div>
                    <h2 className="font-serif text-xl font-semibold text-ink">
                      Verified Digital Credentials &amp; QR Verification
                    </h2>
                    <p className="text-xs text-muted">
                      Cryptographically signed credential codes verify authenticity publicly without exposing private student data.
                    </p>
                  </div>
                </div>
                <Button
                  type="button"
                  variant="secondary"
                  className="px-3 py-1.5 text-xs"
                  loading={generatingBadge}
                  onClick={async () => {
                    setGeneratingBadge(true);
                    setError(null);
                    try {
                      await apiRequest("/api/v1/credentials/passport-badge", { method: "POST" });
                      setNotice("Passport QR verification credential ready.");
                      await loadPassport();
                    } catch (err) {
                      setError(err instanceof ApiError ? err.message : "Could not generate passport QR badge.");
                    } finally {
                      setGeneratingBadge(false);
                    }
                  }}
                >
                  <QrCode className="h-3.5 w-3.5" aria-hidden="true" />
                  Generate Passport QR Badge
                </Button>
              </div>
              {credentials.length === 0 ? (
                <p className="text-sm text-muted">
                  Add a certificate or generate a Passport QR badge to create your verifiable credentials ledger.
                </p>
              ) : (
                <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-3">
                  {credentials.map((cred) => (
                    <div
                      key={cred.id}
                      className="flex items-start justify-between gap-3 rounded-lg border border-border bg-surface p-3 text-xs"
                    >
                      <div className="space-y-1">
                        <Badge
                          tone={
                            cred.status === "verified"
                              ? "primary"
                              : cred.status === "pending"
                              ? "warning"
                              : "danger"
                          }
                        >
                          {cred.status}
                        </Badge>
                        <p className="font-semibold text-ink">{cred.title}</p>
                        <p className="text-muted">{cred.issuer_name}</p>
                        <p className="font-mono text-[11px] text-primary">{cred.credential_code}</p>
                        <Link
                          to={cred.verify_path}
                          className="inline-flex items-center gap-1 font-medium text-primary hover:underline"
                        >
                          Open Public Verification <ExternalLink className="h-3 w-3" />
                        </Link>
                      </div>
                      <img
                        src={resolveApiUrl(cred.qr_svg_url)}
                        alt={`QR ${cred.credential_code}`}
                        className="h-16 w-16 shrink-0 rounded border border-border bg-white p-1"
                      />
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </>
        )}
      </div>
    </AppShell>
  );
}
