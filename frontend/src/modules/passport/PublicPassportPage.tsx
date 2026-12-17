import { useEffect, useState } from "react";
import { Award, ExternalLink, FileBadge, FolderGit2, ShieldCheck } from "lucide-react";
import { Link, useParams } from "react-router-dom";
import { BrandMark } from "../../components/layout/BrandMark";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { Skeleton } from "../../components/ui/Skeleton";
import { ApiError, apiRequest } from "../../lib/api";
import type { SkillPassportData } from "../../lib/types";

export function PublicPassportPage() {
  const { slug } = useParams<{ slug: string }>();
  const [passport, setPassport] = useState<SkillPassportData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!slug) return;
    setLoading(true);
    setError(null);
    apiRequest<SkillPassportData>(`/api/v1/passport/${encodeURIComponent(slug)}`, {}, { skipAuth: true })
      .then((data) => setPassport(data))
      .catch((err) => {
        setError(
          err instanceof ApiError
            ? err.message
            : "This Skill Passport is private or does not exist."
        );
      })
      .finally(() => setLoading(false));
  }, [slug]);

  return (
    <div className="min-h-screen bg-bg text-ink">
      <header className="border-b border-border bg-bg/95">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-3 sm:px-6">
          <BrandMark to="/" />
          <Link to="/login" className="text-xs font-medium text-primary hover:underline">
            Sign in to CAMPUS 360
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6">
        {loading ? (
          <Skeleton className="h-72" />
        ) : error || !passport ? (
          <Card className="text-center py-12 space-y-2">
            <h1 className="font-serif text-2xl font-semibold text-ink">
              Passport Unavailable
            </h1>
            <p className="text-sm text-muted">
              {error || "This Digital Skill Passport is set to private or could not be found."}
            </p>
          </Card>
        ) : (
          <>
            <Card className="bg-surface">
              <div className="flex flex-wrap items-start justify-between gap-4">
                <div className="flex items-center gap-4">
                  {passport.avatar_url ? (
                    <img
                      src={passport.avatar_url}
                      alt={passport.full_name}
                      className="h-16 w-16 rounded-full border border-border object-cover"
                    />
                  ) : null}
                  <div>
                    <Badge tone="primary">CAMPUS 360 Verified Skill Passport</Badge>
                    <h1 className="mt-2 font-serif text-3xl font-semibold text-ink">
                      {passport.full_name}
                    </h1>
                    {passport.headline ? (
                      <p className="text-sm font-medium text-primary">{passport.headline}</p>
                    ) : null}
                    <p className="mt-1 text-xs text-muted">
                      {[passport.university, passport.department, passport.academic_year ? `Year ${passport.academic_year}` : null]
                        .filter(Boolean)
                        .join(" · ")}
                    </p>
                  </div>
                </div>
                <div className="flex flex-wrap gap-2 text-xs">
                  <Badge tone="neutral">{passport.analytics.total_skills_assessed} Skills</Badge>
                  <Badge tone="primary">{passport.analytics.verified_skills_count} Verified</Badge>
                  <Badge tone="neutral">{passport.analytics.projects_completed} Projects</Badge>
                  <Badge tone="neutral">{passport.analytics.certificates_earned} Certificates</Badge>
                </div>
              </div>
              {passport.summary ? (
                <p className="mt-4 text-sm text-ink">{passport.summary}</p>
              ) : null}
            </Card>

            <Card className="space-y-3">
              <h2 className="font-serif text-xl font-semibold text-ink">Verified &amp; Assessed Skills</h2>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                {passport.skills.map((s) => (
                  <div key={s.skill_id} className="rounded-lg border border-border bg-surface p-3">
                    <div className="flex items-center justify-between">
                      <span className="font-medium text-ink">{s.skill_name}</span>
                      <Badge tone={s.is_verified ? "primary" : "neutral"}>
                        {s.is_verified ? <ShieldCheck className="h-3 w-3" /> : null}
                        L{s.competency_level}/4
                      </Badge>
                    </div>
                    <p className="mt-1 text-xs text-muted">
                      {s.category} · {s.source}
                    </p>
                  </div>
                ))}
              </div>
            </Card>

            <div className="grid gap-6 md:grid-cols-2">
              <Card className="space-y-3">
                <div className="flex items-center gap-2">
                  <FolderGit2 className="h-5 w-5 text-primary" />
                  <h2 className="font-serif text-xl font-semibold text-ink">Projects</h2>
                </div>
                {passport.projects.length === 0 ? (
                  <p className="text-sm text-muted">No public projects listed.</p>
                ) : (
                  passport.projects.map((p) => (
                    <div key={p.id} className="rounded-lg border border-border p-3 space-y-1">
                      <p className="font-medium text-ink">{p.title}</p>
                      <p className="text-xs text-muted">{p.category}</p>
                      <div className="flex flex-wrap gap-1">
                        {p.skills.map((sk) => (
                          <Badge key={sk} tone="neutral">{sk}</Badge>
                        ))}
                      </div>
                      {p.github_url ? (
                        <a
                          href={p.github_url}
                          target="_blank"
                          rel="noreferrer noopener"
                          className="inline-flex items-center gap-1 text-xs text-primary hover:underline"
                        >
                          Repository <ExternalLink className="h-3 w-3" />
                        </a>
                      ) : null}
                    </div>
                  ))
                )}
              </Card>

              <Card className="space-y-3">
                <div className="flex items-center gap-2">
                  <FileBadge className="h-5 w-5 text-primary" />
                  <h2 className="font-serif text-xl font-semibold text-ink">
                    Certificates &amp; Achievements
                  </h2>
                </div>
                {passport.certificates.map((c) => (
                  <div key={c.id} className="rounded-lg border border-border p-3 text-xs">
                    <p className="font-medium text-ink">{c.title}</p>
                    <p className="text-muted">
                      {c.issuer} {c.issue_date ? `· ${c.issue_date}` : ""}
                    </p>
                  </div>
                ))}
                {passport.achievements.length > 0 ? (
                  <div className="flex flex-wrap gap-1.5 pt-2">
                    {passport.achievements.map((a) => (
                      <Badge key={a.slug} tone="primary">
                        <Award className="h-3 w-3" />
                        {a.name}
                      </Badge>
                    ))}
                  </div>
                ) : null}
              </Card>
            </div>
          </>
        )}
      </main>
    </div>
  );
}
