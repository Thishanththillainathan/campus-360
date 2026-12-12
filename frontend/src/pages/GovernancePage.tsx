import { useCallback, useEffect, useState } from "react";
import { Accessibility, BarChart3, Building2, CheckCircle2 } from "lucide-react";
import { AppShell } from "../components/layout/AppShell";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Skeleton } from "../components/ui/Skeleton";
import { ApiError, apiRequest } from "../lib/api";
import { useAuth } from "../lib/auth";
import { useLocale, type FontScale } from "../lib/locale";
import type { LocaleCode } from "../i18n/translations";

interface StudentAnalytics {
  claimed_coverage: number;
  evidenced_coverage: number;
  average_confidence: number;
  quiz_attempts: number;
  quiz_pass_rate: number;
  roadmap_completion_rate: number;
  project_submissions: number;
  verified_projects: number;
  metric_definitions: Record<string, string>;
  disclaimer: string;
}

interface QualityCatalogReport {
  total_domains: number;
  total_careers: number;
  total_competencies: number;
  careers_by_domain: Record<string, number>;
  stale_or_unverified_careers: Array<{
    slug: string;
    title: string;
    verification_status: string;
  }>;
  unverified_competencies: Array<{
    slug: string;
    name: string;
    status: string;
  }>;
}

const STAFF_ROLES = new Set([
  "faculty",
  "dept_admin",
  "institution_admin",
  "admin",
  "super_admin",
]);

export function GovernancePage() {
  const { user } = useAuth();
  const { prefs, t, setLocalPrefs, savePrefsToServer } = useLocale();
  const [analytics, setAnalytics] = useState<StudentAnalytics | null>(null);
  const [quality, setQuality] = useState<QualityCatalogReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const isStaff = STAFF_ROLES.has(user?.role ?? "");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const stu = await apiRequest<StudentAnalytics>("/api/v1/analytics/student");
      setAnalytics(stu);
      if (isStaff) {
        const qual = await apiRequest<QualityCatalogReport>("/api/v1/analytics/quality");
        setQuality(qual);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load governance metrics.");
    } finally {
      setLoading(false);
    }
  }, [isStaff]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleSavePrefs = async () => {
    setSaving(true);
    setSavedMsg(null);
    setError(null);
    try {
      await savePrefsToServer();
      setSavedMsg(t.a11y.savedNotice);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save preferences.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <AppShell>
      <div className="mb-6">
        <p className="text-xs font-medium uppercase tracking-wider text-primary">
          M22–M24 Accessibility, Institutions &amp; Quality
        </p>
        <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">{t.a11y.title}</h1>
        <p className="mt-1 max-w-2xl text-sm text-muted">{t.a11y.subtitle}</p>
      </div>

      {error && (
        <div className="mb-4">
          <ErrorBanner message={error} onDismiss={() => setError(null)} />
        </div>
      )}
      {savedMsg && (
        <div
          role="status"
          className="mb-4 flex items-center gap-2 rounded-xl border border-primary/30 bg-primary-soft px-4 py-3 text-sm text-primary"
        >
          <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
          <span>{savedMsg}</span>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <div className="flex items-center gap-2">
            <Accessibility className="h-5 w-5 text-primary" aria-hidden="true" />
            <h2 className="font-serif text-xl font-semibold text-ink">{t.a11y.title}</h2>
          </div>

          <div className="mt-4 space-y-4">
            <div>
              <label htmlFor="locale-select" className="block text-sm font-medium text-ink">
                {t.a11y.languageLabel}
              </label>
              <select
                id="locale-select"
                value={prefs.locale}
                onChange={(e) => setLocalPrefs({ locale: e.target.value as LocaleCode })}
                className="mt-1 w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-ink"
              >
                <option value="en">English (EN)</option>
                <option value="ta">தமிழ் — Tamil (TA)</option>
                <option value="hi">हिन्दी — Hindi (HI)</option>
              </select>
            </div>

            <div>
              <label htmlFor="font-scale-select" className="block text-sm font-medium text-ink">
                {t.a11y.fontScaleLabel}
              </label>
              <select
                id="font-scale-select"
                value={prefs.font_scale}
                onChange={(e) =>
                  setLocalPrefs({ font_scale: Number(e.target.value) as FontScale })
                }
                className="mt-1 w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-ink"
              >
                <option value={100}>100% (Default 16px)</option>
                <option value={112}>112% (Large 18px)</option>
                <option value={125}>125% (Extra Large 20px)</option>
              </select>
            </div>

            <label className="flex items-center gap-2.5 text-sm text-ink">
              <input
                type="checkbox"
                checked={prefs.high_contrast}
                onChange={(e) => setLocalPrefs({ high_contrast: e.target.checked })}
              />
              {t.a11y.highContrastLabel}
            </label>

            <label className="flex items-center gap-2.5 text-sm text-ink">
              <input
                type="checkbox"
                checked={prefs.reduced_motion}
                onChange={(e) => setLocalPrefs({ reduced_motion: e.target.checked })}
              />
              {t.a11y.reducedMotionLabel}
            </label>

            <label className="flex items-center gap-2.5 text-sm text-ink">
              <input
                type="checkbox"
                checked={prefs.screen_reader_hints}
                onChange={(e) => setLocalPrefs({ screen_reader_hints: e.target.checked })}
              />
              Enable expanded screen-reader explanations
            </label>

            <Button onClick={() => void handleSavePrefs()} disabled={saving}>
              {saving ? "Saving..." : t.a11y.savePrefs}
            </Button>
          </div>
        </Card>

        <Card>
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <BarChart3 className="h-5 w-5 text-primary" aria-hidden="true" />
              <h2 className="font-serif text-xl font-semibold text-ink">
                Evidence &amp; Quality Analytics
              </h2>
            </div>
            <Badge tone="primary">Deterministic</Badge>
          </div>

          {loading || !analytics ? (
            <div className="mt-4 space-y-2">
              <Skeleton className="h-16" />
              <Skeleton className="h-16" />
            </div>
          ) : (
            <div className="mt-4 space-y-4">
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                <div className="rounded-lg border border-border bg-surface p-3">
                  <p className="text-xs text-muted">Claimed Coverage</p>
                  <p className="font-mono text-lg font-semibold text-ink">
                    {analytics.claimed_coverage}%
                  </p>
                </div>
                <div className="rounded-lg border border-border bg-surface p-3">
                  <p className="text-xs text-muted">Evidenced Coverage</p>
                  <p className="font-mono text-lg font-semibold text-primary">
                    {analytics.evidenced_coverage}%
                  </p>
                </div>
                <div className="rounded-lg border border-border bg-surface p-3">
                  <p className="text-xs text-muted">Avg Confidence</p>
                  <p className="font-mono text-lg font-semibold text-ink">
                    {analytics.average_confidence}
                  </p>
                </div>
                <div className="rounded-lg border border-border bg-surface p-3">
                  <p className="text-xs text-muted">Quiz Pass Rate</p>
                  <p className="font-mono text-lg font-semibold text-ink">
                    {analytics.quiz_pass_rate}%
                  </p>
                </div>
                <div className="rounded-lg border border-border bg-surface p-3">
                  <p className="text-xs text-muted">Roadmap Done</p>
                  <p className="font-mono text-lg font-semibold text-ink">
                    {analytics.roadmap_completion_rate}%
                  </p>
                </div>
                <div className="rounded-lg border border-border bg-surface p-3">
                  <p className="text-xs text-muted">Verified Projects</p>
                  <p className="font-mono text-lg font-semibold text-ink">
                    {analytics.verified_projects}/{analytics.project_submissions}
                  </p>
                </div>
              </div>

              <div className="rounded-lg border border-border bg-surface p-3 text-xs text-muted">
                <p className="font-medium text-ink">{analytics.disclaimer}</p>
                <p className="mt-1">{t.disclaimers.deterministic}</p>
              </div>
            </div>
          )}
        </Card>
      </div>

      {quality && (
        <Card className="mt-6">
          <div className="flex items-center gap-2">
            <Building2 className="h-5 w-5 text-primary" aria-hidden="true" />
            <h2 className="font-serif text-xl font-semibold text-ink">
              Catalogue Quality &amp; Freshness Intelligence (Staff View)
            </h2>
          </div>
          <p className="mt-1 text-xs text-muted">
            Domains: {quality.total_domains} • Careers: {quality.total_careers} • Competencies:{" "}
            {quality.total_competencies}
          </p>
          <div className="mt-3 grid gap-2 sm:grid-cols-3 md:grid-cols-5">
            {Object.entries(quality.careers_by_domain).map(([domainName, count]) => (
              <div key={domainName} className="rounded-lg border border-border bg-surface p-2.5">
                <p className="truncate text-xs text-muted">{domainName}</p>
                <p className="font-mono text-base font-semibold text-ink">{count} careers</p>
              </div>
            ))}
          </div>
        </Card>
      )}
    </AppShell>
  );
}
