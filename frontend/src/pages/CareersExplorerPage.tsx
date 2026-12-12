import { useCallback, useEffect, useState } from "react";
import { Award, BookOpen, Briefcase, ExternalLink, GitCompare, Search, ShieldAlert, ShieldCheck } from "lucide-react";
import { AppShell } from "../components/layout/AppShell";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Modal } from "../components/ui/Modal";
import { Skeleton } from "../components/ui/Skeleton";
import { ApiError, apiRequest } from "../lib/api";

interface CareerRoleItem {
  slug: string;
  title: string;
  seniority_tier: string;
  summary: string;
  typical_skills: string[];
  career_progression_note: string;
}

interface CertificationItem {
  slug: string;
  name: string;
  issuing_body: string;
  jurisdiction: string;
  official_url: string;
  notes: string;
}

interface CareerDetailItem extends CareerItem {
  entry_requirements?: string | null;
  tools_technologies?: string[];
  practical_expectations?: string | null;
  internship_expectations?: string | null;
  progression_pathways?: string[];
  roles?: CareerRoleItem[];
  certifications?: CertificationItem[];
  source_title?: string | null;
  source_url?: string | null;
}

interface CareerItem {
  slug: string;
  title: string;
  description: string;
  target_role_summary: string;
  skill_count: number;
  domain_slug: string | null;
  domain_name: string | null;
  related_disciplines: string[];
  relevant_qualifications: string[];
  verification_status: string;
  jurisdiction: string;
  regulated_disclaimer: string | null;
}

interface CompareResult {
  careers: CareerItem[];
  common_skills: { skill_slug: string; skill_name: string; competency_family: string }[];
  career_specific_skills: Record<string, { skill_slug: string; skill_name: string; required_level: number }[]>;
  qualification_differences: Record<string, string[]>;
  practical_differences: Record<string, string | null>;
  disclaimer: string;
}

interface CompetencyItem {
  slug: string;
  name: string;
  category: string;
  competency_family: string;
  description: string;
  learning_outcomes: string[];
  assessment_methods: string[];
  source_title: string | null;
  source_url: string | null;
  verification_status: string;
  career_slugs: string[];
}

export function CareersExplorerPage() {
  const [tab, setTab] = useState<"careers" | "competencies">("careers");
  const [careers, setCareers] = useState<CareerItem[]>([]);
  const [competencies, setCompetencies] = useState<CompetencyItem[]>([]);
  const [search, setSearch] = useState("");
  const [familyFilter, setFamilyFilter] = useState("");
  const [selectedSlugs, setSelectedSlugs] = useState<string[]>([]);
  const [comparison, setComparison] = useState<CompareResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [domainFilter, setDomainFilter] = useState("");
  const [detailCareer, setDetailCareer] = useState<CareerDetailItem | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const qParam = search.trim() ? `q=${encodeURIComponent(search.trim())}` : "";
      const domParam = domainFilter ? `domain_slug=${encodeURIComponent(domainFilter)}` : "";
      const carQs = [qParam, domParam].filter(Boolean).join("&");
      const famParam = familyFilter ? `competency_family=${encodeURIComponent(familyFilter)}` : "";
      const compQs = [qParam, famParam].filter(Boolean).join("&");
      const [cRows, kRows] = await Promise.all([
        apiRequest<CareerItem[]>(`/api/v1/careers${carQs ? `?${carQs}` : ""}`),
        apiRequest<CompetencyItem[]>(`/api/v1/competencies${compQs ? `?${compQs}` : ""}`),
      ]);
      setCareers(cRows);
      setCompetencies(kRows);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not load career intelligence catalog.");
    } finally {
      setLoading(false);
    }
  }, [search, familyFilter, domainFilter]);

  const openCareerDetail = async (slug: string) => {
    setError(null);
    try {
      const det = await apiRequest<CareerDetailItem>(`/api/v1/careers/${slug}`);
      setDetailCareer(det);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not load career details.");
    }
  };

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const toggleCompare = (slug: string) => {
    setComparison(null);
    setSelectedSlugs((prev) => {
      if (prev.includes(slug)) return prev.filter((s) => s !== slug);
      if (prev.length >= 3) return prev;
      return [...prev, slug];
    });
  };

  const runCompare = async () => {
    if (selectedSlugs.length < 2) return;
    setError(null);
    try {
      const res = await apiRequest<CompareResult>(
        `/api/v1/careers/compare?slugs=${encodeURIComponent(selectedSlugs.join(","))}`
      );
      setComparison(res);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not compare selected careers.");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-wide text-primary">
              Career Intelligence &amp; Universal Competencies
            </p>
            <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">
              Explore Careers &amp; Competencies
            </h1>
            <p className="mt-1 text-sm text-muted">
              Browse verified multi-domain careers, compare up to 3 pathways, and inspect reusable
              competency standards.
            </p>
          </div>
          {tab === "careers" ? (
            <div className="flex items-center gap-2">
              <Badge tone="neutral">{selectedSlugs.length}/3 selected</Badge>
              <Button
                type="button"
                disabled={selectedSlugs.length < 2}
                onClick={() => void runCompare()}
              >
                <GitCompare className="h-4 w-4" aria-hidden="true" />
                Compare Selected
              </Button>
            </div>
          ) : null}
        </div>

        {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}

        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex gap-2" role="tablist">
            <button
              type="button"
              role="tab"
              aria-selected={tab === "careers"}
              onClick={() => setTab("careers")}
              className={`rounded-full border px-4 py-1.5 text-xs font-medium ${
                tab === "careers"
                  ? "border-primary bg-primary text-white"
                  : "border-border bg-bg text-muted hover:bg-surface"
              }`}
            >
              Career Catalog ({careers.length})
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={tab === "competencies"}
              onClick={() => setTab("competencies")}
              className={`rounded-full border px-4 py-1.5 text-xs font-medium ${
                tab === "competencies"
                  ? "border-primary bg-primary text-white"
                  : "border-border bg-bg text-muted hover:bg-surface"
              }`}
            >
              Universal Competencies ({competencies.length})
            </button>
          </div>

          <div className="flex flex-wrap gap-2">
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted" />
              <input
                type="search"
                aria-label="Search careers or competencies"
                placeholder="Search careers, disciplines, skills..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="rounded-lg border border-border bg-bg py-1.5 pl-9 pr-3 text-sm text-ink"
              />
            </div>
            {tab === "careers" ? (
              <select
                aria-label="Filter by domain"
                value={domainFilter}
                onChange={(e) => setDomainFilter(e.target.value)}
                className="rounded-lg border border-border bg-bg px-3 py-1.5 text-sm text-ink"
              >
                <option value="">All 10 domains</option>
                <option value="engineering-technology">Engineering &amp; Technology</option>
                <option value="science">Science</option>
                <option value="commerce-finance">Commerce &amp; Finance</option>
                <option value="management">Management</option>
                <option value="arts-humanities">Arts &amp; Humanities</option>
                <option value="medicine-healthcare">Medicine &amp; Healthcare</option>
                <option value="law">Law</option>
                <option value="agriculture-environmental">Agriculture &amp; Environment</option>
                <option value="architecture-design">Architecture &amp; Design</option>
                <option value="polytechnic-vocational">Polytechnic &amp; Vocational</option>
              </select>
            ) : null}
            {tab === "competencies" ? (
              <select
                aria-label="Filter by competency family"
                value={familyFilter}
                onChange={(e) => setFamilyFilter(e.target.value)}
                className="rounded-lg border border-border bg-bg px-3 py-1.5 text-sm text-ink"
              >
                <option value="">All families</option>
                <option value="domain_specific">Domain-Specific</option>
                <option value="technical">Technical</option>
                <option value="practical">Practical</option>
                <option value="analytical">Analytical</option>
                <option value="communication">Communication</option>
                <option value="critical_thinking">Critical Thinking</option>
                <option value="research">Research</option>
                <option value="creativity">Creativity</option>
                <option value="leadership">Leadership</option>
                <option value="industry_tools">Industry Tools</option>
              </select>
            ) : null}
          </div>
        </div>

        {comparison ? (
          <Card className="border-primary/30 bg-surface space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-serif text-2xl font-semibold text-ink">
                Side-by-Side Career Comparison
              </h2>
              <button
                type="button"
                onClick={() => setComparison(null)}
                className="text-xs font-medium text-primary hover:underline"
              >
                Close comparison
              </button>
            </div>
            <p className="text-xs text-muted">{comparison.disclaimer}</p>
            <div>
              <h3 className="text-sm font-semibold text-ink">
                Shared Competencies ({comparison.common_skills.length})
              </h3>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {comparison.common_skills.map((s) => (
                  <Badge key={s.skill_slug} tone="primary">
                    {s.skill_name}
                  </Badge>
                ))}
              </div>
            </div>
            <div className="grid gap-4 md:grid-cols-3">
              {comparison.careers.map((c) => (
                <div key={c.slug} className="rounded-lg border border-border bg-bg p-4 space-y-2">
                  <h3 className="font-serif text-lg font-semibold text-ink">{c.title}</h3>
                  <p className="text-xs text-muted">
                    <strong>Qualifications:</strong>{" "}
                    {(comparison.qualification_differences[c.slug] || []).join(", ") || "Varied"}
                  </p>
                  <p className="text-xs text-muted">
                    <strong>Practical:</strong> {comparison.practical_differences[c.slug] || "—"}
                  </p>
                  <div>
                    <p className="text-xs font-medium text-ink">Career-Specific Skills:</p>
                    <div className="mt-1 flex flex-wrap gap-1">
                      {(comparison.career_specific_skills[c.slug] || []).map((sk) => (
                        <Badge key={sk.skill_slug} tone="neutral">
                          {sk.skill_name} (L{sk.required_level})
                        </Badge>
                      ))}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </Card>
        ) : null}

        {loading ? (
          <div className="space-y-3">
            <Skeleton className="h-32" />
            <Skeleton className="h-32" />
          </div>
        ) : tab === "careers" ? (
          <div className="grid gap-4 md:grid-cols-2">
            {careers.map((c) => {
              const selected = selectedSlugs.includes(c.slug);
              return (
                <Card key={c.slug} className="flex flex-col justify-between gap-4">
                  <div className="space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <Badge tone="primary">{c.domain_name || "Cross-Domain"}</Badge>
                      <span className="inline-flex items-center gap-1 font-mono text-xs text-primary">
                        <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                        {c.verification_status}
                      </span>
                    </div>
                    <h2 className="font-serif text-2xl font-semibold text-ink">{c.title}</h2>
                    <p className="text-sm text-muted">{c.description}</p>
                    <div className="flex flex-wrap gap-1.5 pt-1">
                      {c.related_disciplines.map((d) => (
                        <Badge key={d} tone="neutral">
                          {d}
                        </Badge>
                      ))}
                    </div>
                    {c.regulated_disclaimer ? (
                      <p className="inline-flex items-start gap-1.5 rounded-lg border border-warning/30 bg-surface p-2 text-xs text-warning">
                        <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                        <span>{c.regulated_disclaimer}</span>
                      </p>
                    ) : null}
                  </div>

                  <div className="flex items-center justify-between border-t border-border pt-3">
                    <span className="font-mono text-xs text-muted">
                      {c.skill_count} competencies · {c.jurisdiction}
                    </span>
                    <div className="flex gap-2">
                      <Button
                        type="button"
                        variant="secondary"
                        className="px-3 py-1.5 text-xs"
                        onClick={() => void openCareerDetail(c.slug)}
                      >
                        Roles &amp; Certs
                      </Button>
                      <Button
                        type="button"
                        className="px-3 py-1.5 text-xs"
                        variant={selected ? "primary" : "secondary"}
                        onClick={() => toggleCompare(c.slug)}
                      >
                        {selected ? "Selected" : "Compare"}
                      </Button>
                    </div>
                  </div>
                </Card>
              );
            })}
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {competencies.map((sk) => (
              <Card key={sk.slug} className="space-y-2.5">
                <div className="flex items-center justify-between gap-2">
                  <Badge tone="primary">{sk.competency_family}</Badge>
                  <Badge tone="neutral">{sk.category}</Badge>
                </div>
                <h2 className="font-serif text-xl font-semibold text-ink">{sk.name}</h2>
                <p className="text-sm text-muted">{sk.description}</p>
                {sk.learning_outcomes.length > 0 ? (
                  <ul className="list-disc pl-5 text-xs text-muted space-y-0.5">
                    {sk.learning_outcomes.map((o) => (
                      <li key={o}>{o}</li>
                    ))}
                  </ul>
                ) : null}
                <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border pt-2 text-xs text-muted">
                  <span className="inline-flex items-center gap-1">
                    <BookOpen className="h-3.5 w-3.5 text-primary" />
                    Used in {sk.career_slugs.length} career(s)
                  </span>
                  {sk.source_url ? (
                    <a
                      href={sk.source_url}
                      target="_blank"
                      rel="noreferrer noopener"
                      className="inline-flex items-center gap-1 text-primary hover:underline"
                    >
                      {sk.source_title || "Official source"}
                      <ExternalLink className="h-3 w-3" />
                    </a>
                  ) : null}
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>

      <Modal
        open={Boolean(detailCareer)}
        title={detailCareer ? `${detailCareer.title} — Roles & Qualifications` : ""}
        onClose={() => setDetailCareer(null)}
      >
        {detailCareer ? (
          <div className="space-y-4 text-sm">
            {detailCareer.regulated_disclaimer ? (
              <p className="rounded-lg border border-warning/30 bg-surface p-2.5 text-xs text-warning">
                {detailCareer.regulated_disclaimer}
              </p>
            ) : null}

            {detailCareer.tools_technologies && detailCareer.tools_technologies.length > 0 ? (
              <div>
                <p className="text-xs font-semibold text-ink">Tools &amp; Software</p>
                <div className="mt-1 flex flex-wrap gap-1.5">
                  {detailCareer.tools_technologies.map((tool) => (
                    <Badge key={tool} tone="neutral">
                      {tool}
                    </Badge>
                  ))}
                </div>
              </div>
            ) : null}

            {detailCareer.internship_expectations ? (
              <div>
                <p className="text-xs font-semibold text-ink">Internship &amp; Practical Expectation</p>
                <p className="mt-0.5 text-xs text-muted">{detailCareer.internship_expectations}</p>
              </div>
            ) : null}

            {detailCareer.roles && detailCareer.roles.length > 0 ? (
              <div className="space-y-2">
                <p className="inline-flex items-center gap-1.5 text-xs font-semibold text-ink">
                  <Briefcase className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
                  Structured Industry Roles ({detailCareer.roles.length})
                </p>
                {detailCareer.roles.map((role) => (
                  <div key={role.slug} className="rounded-lg border border-border bg-surface p-2.5">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-medium text-ink">{role.title}</span>
                      <Badge tone="primary">{role.seniority_tier}</Badge>
                    </div>
                    <p className="mt-1 text-xs text-muted">{role.summary}</p>
                  </div>
                ))}
              </div>
            ) : null}

            {detailCareer.certifications && detailCareer.certifications.length > 0 ? (
              <div className="space-y-2">
                <p className="inline-flex items-center gap-1.5 text-xs font-semibold text-ink">
                  <Award className="h-3.5 w-3.5 text-primary" aria-hidden="true" />
                  Verified Certifications &amp; Credentials
                </p>
                {detailCareer.certifications.map((cert) => (
                  <div key={cert.slug} className="rounded-lg border border-border p-2.5 text-xs">
                    <p className="font-medium text-ink">
                      {cert.name} ({cert.jurisdiction})
                    </p>
                    <p className="text-muted">
                      {cert.issuing_body} — {cert.notes}
                    </p>
                    <a
                      href={cert.official_url}
                      target="_blank"
                      rel="noreferrer noopener"
                      className="text-primary underline"
                    >
                      Official Portal
                    </a>
                  </div>
                ))}
              </div>
            ) : null}
          </div>
        ) : null}
      </Modal>
    </AppShell>
  );
}
