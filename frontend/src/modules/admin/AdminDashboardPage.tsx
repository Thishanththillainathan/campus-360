import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  Award,
  CheckCircle2,
  Download,
  FileCheck,
  Flag,
  Shield,
  Users,
  XCircle,
} from "lucide-react";
import { AppShell } from "../../components/layout/AppShell";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { ErrorBanner } from "../../components/ui/ErrorBanner";
import { Input } from "../../components/ui/Input";
import { Skeleton } from "../../components/ui/Skeleton";
import { ApiError, apiRequest, getStoredToken, resolveApiUrl } from "../../lib/api";
import { useAuth } from "../../lib/auth";

interface AdminOverview {
  students_count: number;
  mentors_count: number;
  pending_certificates: number;
  pending_project_evidences: number;
  active_opportunities: number;
  active_campus_events: number;
  open_moderation_reports: number;
  verified_credentials: number;
  average_readiness_score: number;
}

interface PendingCert {
  id: string;
  title: string;
  issuer: string;
  student_name: string;
  student_email: string;
  verification_status: string;
  credential_code: string | null;
}

interface PendingProjectEv {
  id: string;
  project_title: string;
  student_name: string;
  evidence_type: string;
  evidence_url: string;
  status: string;
}

interface ModerationItem {
  id: string;
  target_type: string;
  reason: string;
  status: string;
  reporter_name: string;
  created_at: string;
}

interface StudentRow {
  id: string;
  full_name: string;
  email: string;
  role: string;
  is_active: boolean;
  target_career_slug: string | null;
}

interface MentorRow {
  id: string;
  full_name: string;
  email: string;
  headline: string;
  status: string;
  is_available: boolean;
}

interface AuditItem {
  id: string;
  action: string;
  resource_type: string;
  actor_name: string;
  created_at: string;
}

const ALLOWED_STAFF_ROLES = new Set([
  "admin",
  "super_admin",
  "institution_admin",
  "campus_admin",
  "dept_admin",
  "faculty",
  "reviewer",
]);

export function AdminDashboardPage() {
  const { user } = useAuth();
  const isStaff = Boolean(user?.role && ALLOWED_STAFF_ROLES.has(user.role));

  const [tab, setTab] = useState<"overview" | "verifications" | "users" | "moderation" | "audit">(
    "overview"
  );
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [certs, setCerts] = useState<PendingCert[]>([]);
  const [projectEvs, setProjectEvs] = useState<PendingProjectEv[]>([]);
  const [students, setStudents] = useState<StudentRow[]>([]);
  const [mentors, setMentors] = useState<MentorRow[]>([]);
  const [reports, setReports] = useState<ModerationItem[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  // Quick achievement creation
  const [achSlug, setAchSlug] = useState("");
  const [achName, setAchName] = useState("");
  const [achPoints, setAchPoints] = useState(50);

  const loadAdmin = useCallback(async () => {
    if (!isStaff) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [ov, certRows, evRows, studRows, mentorRows, modRows, logRows] = await Promise.all([
        apiRequest<AdminOverview>("/api/v1/admin/overview"),
        apiRequest<PendingCert[]>("/api/v1/admin/verifications/certificates?status_filter=all"),
        apiRequest<PendingProjectEv[]>("/api/v1/admin/verifications/projects?status_filter=all"),
        apiRequest<StudentRow[]>("/api/v1/admin/students").catch(() => []),
        apiRequest<MentorRow[]>("/api/v1/admin/mentors").catch(() => []),
        apiRequest<ModerationItem[]>("/api/v1/admin/moderation/reports?status_filter=all").catch(() => []),
        apiRequest<AuditItem[]>("/api/v1/admin/audit-logs?limit=30").catch(() => []),
      ]);
      setOverview(ov);
      setCerts(certRows);
      setProjectEvs(evRows);
      setStudents(studRows);
      setMentors(mentorRows);
      setReports(modRows);
      setAuditLogs(logRows);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load administration dashboard.");
    } finally {
      setLoading(false);
    }
  }, [isStaff]);

  useEffect(() => {
    void loadAdmin();
  }, [loadAdmin]);

  const handleCertDecision = async (certId: string, decision: "verified" | "rejected" | "revoked") => {
    setError(null);
    setNotice(null);
    try {
      await apiRequest(`/api/v1/admin/verifications/certificates/${certId}/review`, {
        method: "POST",
        body: JSON.stringify({ decision, remarks: `Reviewed via Admin Dashboard (${decision})` }),
      });
      setNotice(`Certificate marked as ${decision}.`);
      await loadAdmin();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Certificate review failed.");
    }
  };

  const handleProjectDecision = async (evId: string, decision: "approved" | "rejected") => {
    setError(null);
    setNotice(null);
    try {
      await apiRequest(`/api/v1/admin/verifications/projects/${evId}/review`, {
        method: "POST",
        body: JSON.stringify({ decision, remarks: `Reviewed via Admin Dashboard (${decision})` }),
      });
      setNotice(`Project evidence ${decision}.`);
      await loadAdmin();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Project review failed.");
    }
  };

  const handleModeration = async (reportId: string, action: "resolved_hide" | "dismissed") => {
    setError(null);
    try {
      await apiRequest(`/api/v1/admin/moderation/reports/${reportId}/resolve`, {
        method: "POST",
        body: JSON.stringify({ action }),
      });
      setNotice("Moderation report updated.");
      await loadAdmin();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Moderation update failed.");
    }
  };

  const handleExport = async (reportType: "students" | "credentials" | "readiness", format: "csv" | "json") => {
    const token = getStoredToken();
    const res = await fetch(
      resolveApiUrl(`/api/v1/admin/reports/export?report_type=${reportType}&format=${format}`),
      { headers: token ? { Authorization: `Bearer ${token}` } : {} }
    );
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `campus360_${reportType}_report.${format}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleCreateAchievement = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await apiRequest("/api/v1/admin/achievements", {
        method: "POST",
        body: JSON.stringify({
          slug: achSlug.trim(),
          name: achName.trim(),
          description: `Configured milestone: ${achName.trim()}`,
          criteria_type: "projects_verified",
          criteria_threshold: 1,
          points: Number(achPoints),
        }),
      });
      setAchSlug("");
      setAchName("");
      setNotice("Achievement rule created.");
      await loadAdmin();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save achievement rule.");
    }
  };

  if (!isStaff) {
    return (
      <AppShell>
        <Card className="p-8 text-center">
          <Shield className="mx-auto h-10 w-10 text-amber-500" />
          <h1 className="mt-3 font-display text-xl font-bold text-slate-900">
            Staff / Administrator Access Required
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Your account role ({user?.role}) does not have administrative governance permissions.
          </p>
        </Card>
      </AppShell>
    );
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <div className="flex items-center gap-2">
            <Shield className="h-5 w-5 text-brand-primary" />
            <h1 className="font-display text-2xl font-bold text-slate-900">
              Platform Administration & Governance
            </h1>
          </div>
          <p className="mt-1 text-sm text-slate-600">
            Centralized credential verification, project evidence review, user/mentor management, moderation, exports, and audit logs.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {(
            [
              ["overview", "Overview & Exports"],
              ["verifications", "Verification Queue"],
              ["users", "Students & Mentors"],
              ["moderation", "Moderation & Achievements"],
              ["audit", "Audit Logs"],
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
          <Skeleton className="h-56" />
        ) : tab === "overview" && overview ? (
          <div className="space-y-5">
            <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
              <Card className="p-4">
                <span className="text-xs text-slate-500">Registered Students</span>
                <p className="mt-1 font-mono text-2xl font-bold text-slate-900">{overview.students_count}</p>
              </Card>
              <Card className="p-4">
                <span className="text-xs text-slate-500">Pending Verifications</span>
                <p className="mt-1 font-mono text-2xl font-bold text-amber-600">
                  {overview.pending_certificates + overview.pending_project_evidences}
                </p>
              </Card>
              <Card className="p-4">
                <span className="text-xs text-slate-500">Verified Credentials</span>
                <p className="mt-1 font-mono text-2xl font-bold text-emerald-600">
                  {overview.verified_credentials}
                </p>
              </Card>
              <Card className="p-4">
                <span className="text-xs text-slate-500">Avg Career Readiness</span>
                <p className="mt-1 font-mono text-2xl font-bold text-brand-primary">
                  {overview.average_readiness_score.toFixed(1)}%
                </p>
              </Card>
            </div>

            <Card className="p-5">
              <h2 className="font-display text-base font-bold text-slate-900">
                Governance Compliance Exports
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                Download live institutional reports in CSV or JSON format.
              </p>
              <div className="mt-4 flex flex-wrap gap-2">
                <Button className="px-3 py-1.5 text-xs" variant="secondary" onClick={() => handleExport("students", "csv")}>
                  <Download className="mr-1.5 h-4 w-4" /> Students CSV
                </Button>
                <Button className="px-3 py-1.5 text-xs" variant="secondary" onClick={() => handleExport("credentials", "csv")}>
                  <Download className="mr-1.5 h-4 w-4" /> Credentials CSV
                </Button>
                <Button className="px-3 py-1.5 text-xs" variant="secondary" onClick={() => handleExport("readiness", "json")}>
                  <Download className="mr-1.5 h-4 w-4" /> Readiness JSON
                </Button>
              </div>
            </Card>
          </div>
        ) : tab === "verifications" ? (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            <Card className="p-5">
              <h2 className="flex items-center gap-1.5 font-display text-base font-bold text-slate-900">
                <FileCheck className="h-4 w-4 text-brand-primary" /> Certificate Verification Queue
              </h2>
              <div className="mt-3 space-y-3">
                {certs.map((c) => (
                  <div key={c.id} className="rounded-xl border border-slate-200 p-3 text-xs">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="font-semibold text-slate-900">{c.title}</p>
                        <p className="text-slate-600">
                          {c.issuer} · Student: {c.student_name}
                        </p>
                        {c.credential_code && (
                          <p className="mt-0.5 font-mono text-[11px] text-slate-500">
                            {c.credential_code}
                          </p>
                        )}
                      </div>
                      <Badge
                        tone={
                          c.verification_status === "verified"
                            ? "primary"
                            : c.verification_status === "pending"
                            ? "warning"
                            : "danger"
                        }
                      >
                        {c.verification_status}
                      </Badge>
                    </div>
                    <div className="mt-2.5 flex flex-wrap gap-2">
                      {c.verification_status !== "verified" && (
                        <Button className="px-3 py-1.5 text-xs" onClick={() => handleCertDecision(c.id, "verified")}>
                          <CheckCircle2 className="mr-1 h-3.5 w-3.5" /> Verify
                        </Button>
                      )}
                      {c.verification_status === "pending" && (
                        <Button
                          className="px-3 py-1.5 text-xs"
                          variant="secondary"
                          onClick={() => handleCertDecision(c.id, "rejected")}
                        >
                          <XCircle className="mr-1 h-3.5 w-3.5" /> Reject
                        </Button>
                      )}
                      {c.verification_status === "verified" && (
                        <Button
                          className="px-3 py-1.5 text-xs"
                          variant="secondary"
                          onClick={() => handleCertDecision(c.id, "revoked")}
                        >
                          Revoke
                        </Button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </Card>

            <Card className="p-5">
              <h2 className="font-display text-base font-bold text-slate-900">
                Project Evidence Review Queue
              </h2>
              <div className="mt-3 space-y-3">
                {projectEvs.map((ev) => (
                  <div key={ev.id} className="rounded-xl border border-slate-200 p-3 text-xs">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="font-semibold text-slate-900">{ev.project_title}</p>
                        <p className="text-slate-600">
                          {ev.student_name} · {ev.evidence_type}
                        </p>
                        <a
                          href={ev.evidence_url}
                          target="_blank"
                          rel="noreferrer"
                          className="text-brand-primary underline"
                        >
                          Inspect Evidence Link
                        </a>
                      </div>
                      <Badge
                        tone={
                          ev.status === "approved"
                            ? "primary"
                            : ev.status === "pending"
                            ? "warning"
                            : "danger"
                        }
                      >
                        {ev.status}
                      </Badge>
                    </div>
                    {ev.status === "pending" && (
                      <div className="mt-2.5 flex gap-2">
                        <Button className="px-3 py-1.5 text-xs" onClick={() => handleProjectDecision(ev.id, "approved")}>
                          Approve
                        </Button>
                        <Button
                          className="px-3 py-1.5 text-xs"
                          variant="secondary"
                          onClick={() => handleProjectDecision(ev.id, "rejected")}
                        >
                          Reject
                        </Button>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </Card>
          </div>
        ) : tab === "users" ? (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            <Card className="p-5">
              <h2 className="flex items-center gap-1.5 font-display text-base font-bold text-slate-900">
                <Users className="h-4 w-4 text-brand-primary" /> Students ({students.length})
              </h2>
              <div className="mt-3 max-h-80 space-y-2 overflow-y-auto text-xs">
                {students.map((s) => (
                  <div key={s.id} className="flex items-center justify-between rounded-lg border border-slate-200 p-2.5">
                    <div>
                      <p className="font-semibold text-slate-900">{s.full_name}</p>
                      <p className="text-slate-500">{s.email} · {s.role}</p>
                    </div>
                    <Badge tone={s.is_active ? "primary" : "danger"}>
                      {s.is_active ? "Active" : "Disabled"}
                    </Badge>
                  </div>
                ))}
              </div>
            </Card>

            <Card className="p-5">
              <h2 className="font-display text-base font-bold text-slate-900">
                Mentors ({mentors.length})
              </h2>
              <div className="mt-3 max-h-80 space-y-2 overflow-y-auto text-xs">
                {mentors.map((m) => (
                  <div key={m.id} className="flex items-center justify-between rounded-lg border border-slate-200 p-2.5">
                    <div>
                      <p className="font-semibold text-slate-900">{m.full_name}</p>
                      <p className="text-slate-500">{m.headline}</p>
                    </div>
                    <Badge tone={m.status === "active" ? "primary" : "warning"}>
                      {m.status}
                    </Badge>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        ) : tab === "moderation" ? (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            <Card className="p-5">
              <h2 className="flex items-center gap-1.5 font-display text-base font-bold text-slate-900">
                <Flag className="h-4 w-4 text-amber-500" /> Community Moderation Queue
              </h2>
              <div className="mt-3 space-y-2.5 text-xs">
                {reports.length === 0 ? (
                  <p className="text-slate-500">No moderation reports submitted.</p>
                ) : (
                  reports.map((r) => (
                    <div key={r.id} className="rounded-lg border border-slate-200 p-3">
                      <p className="font-semibold text-slate-900">
                        {r.target_type} · Reported by {r.reporter_name}
                      </p>
                      <p className="mt-1 text-slate-600">{r.reason}</p>
                      {r.status === "open" && (
                        <div className="mt-2 flex gap-2">
                          <Button className="px-3 py-1.5 text-xs" onClick={() => handleModeration(r.id, "resolved_hide")}>
                            Hide Content
                          </Button>
                          <Button
                            className="px-3 py-1.5 text-xs"
                            variant="secondary"
                            onClick={() => handleModeration(r.id, "dismissed")}
                          >
                            Dismiss
                          </Button>
                        </div>
                      )}
                    </div>
                  ))
                )}
              </div>
            </Card>

            <Card className="p-5">
              <h2 className="flex items-center gap-1.5 font-display text-base font-bold text-slate-900">
                <Award className="h-4 w-4 text-brand-primary" /> Configure Achievement Rule
              </h2>
              <form onSubmit={handleCreateAchievement} className="mt-3 space-y-3">
                <Input
                  label="Slug"
                  value={achSlug}
                  onChange={(e) => setAchSlug(e.target.value)}
                  placeholder="Slug (e.g. capstone-verified)"
                  required
                />
                <Input
                  label="Display Name"
                  value={achName}
                  onChange={(e) => setAchName(e.target.value)}
                  placeholder="Display Name"
                  required
                />
                <Input
                  label="Points Reward"
                  type="number"
                  min={0}
                  max={5000}
                  value={achPoints}
                  onChange={(e) => setAchPoints(Number(e.target.value))}
                  required
                />
                <Button type="submit" className="px-3 py-1.5 text-xs">
                  Create Achievement Rule
                </Button>
              </form>
            </Card>
          </div>
        ) : (
          <Card className="p-5">
            <h2 className="font-display text-base font-bold text-slate-900">Audit Trail</h2>
            <div className="mt-3 space-y-2 text-xs">
              {auditLogs.map((log) => (
                <div
                  key={log.id}
                  className="flex flex-wrap items-center justify-between rounded-lg border border-slate-200 px-3 py-2"
                >
                  <div>
                    <span className="font-semibold text-slate-900">{log.action}</span> ·{" "}
                    <span className="text-slate-600">{log.resource_type}</span> ·{" "}
                    <span className="text-slate-500">by {log.actor_name}</span>
                  </div>
                  <span className="font-mono text-[11px] text-slate-500">
                    {new Date(log.created_at).toLocaleString()}
                  </span>
                </div>
              ))}
            </div>
          </Card>
        )}
      </div>
    </AppShell>
  );
}
