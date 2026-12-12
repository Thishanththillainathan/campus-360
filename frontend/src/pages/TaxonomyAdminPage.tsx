import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { CheckCircle2, Download, FolderTree, Globe2, Layers, Plus, Search } from "lucide-react";
import { AppShell } from "../components/layout/AppShell";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Input } from "../components/ui/Input";
import { Modal } from "../components/ui/Modal";
import { Skeleton } from "../components/ui/Skeleton";
import { ApiError, apiRequest } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { EducationDomainTree } from "../lib/types";

interface QualificationEquiv {
  qualification_slug: string;
  country_code: string;
  country_name: string;
  local_title: string;
  accreditation_body: string;
  equivalence_note: string;
  official_source_url: string;
  verification_status: string;
}

interface DomainCoverageRow {
  domain_slug: string;
  domain_name: string;
  fields_count: number;
  disciplines_count: number;
  unmapped_disciplines_count: number;
  qualifications_count: number;
  specializations_count: number;
  careers_count: number;
  roles_count: number;
  skills_count: number;
  quizzes_count: number;
  lab_projects_count: number;
  certifications_count: number;
  is_complete: boolean;
  missing_areas: string[];
}

interface CoverageReport {
  total_domains: number;
  complete_domains: number;
  total_fields: number;
  total_disciplines: number;
  total_careers: number;
  total_roles: number;
  total_skills: number;
  total_certifications: number;
  domains: DomainCoverageRow[];
}

export function TaxonomyAdminPage() {
  const { user } = useAuth();
  const [tab, setTab] = useState<"tree" | "equivalences" | "coverage">("tree");
  const [tree, setTree] = useState<EducationDomainTree[]>([]);
  const [equivalences, setEquivalences] = useState<QualificationEquiv[]>([]);
  const [coverage, setCoverage] = useState<CoverageReport | null>(null);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [addDomainOpen, setAddDomainOpen] = useState(false);
  const [domSlug, setDomSlug] = useState("");
  const [domName, setDomName] = useState("");
  const [domDesc, setDomDesc] = useState("");
  const [domPathway, setDomPathway] = useState("academic");
  const [saving, setSaving] = useState(false);

  const isAdmin = ["admin", "institution_admin", "super_admin"].includes(user?.role || "");

  const loadTree = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const qs = search.trim() ? `?q=${encodeURIComponent(search.trim())}` : "";
      const [rows, eqRows, covReport] = await Promise.all([
        apiRequest<EducationDomainTree[]>(`/api/v1/taxonomy/tree${qs}`),
        apiRequest<QualificationEquiv[]>("/api/v1/taxonomy/equivalences").catch(() => []),
        apiRequest<CoverageReport>("/api/v1/taxonomy/coverage").catch(() => null),
      ]);
      setTree(rows);
      if (Array.isArray(eqRows)) setEquivalences(eqRows);
      if (covReport && Array.isArray(covReport.domains)) setCoverage(covReport);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not load education taxonomy.");
    } finally {
      setLoading(false);
    }
  }, [search]);

  useEffect(() => {
    void loadTree();
  }, [loadTree]);

  const totals = useMemo(() => {
    const disciplines = tree.reduce((acc, d) => acc + d.disciplines.length, 0);
    return { domains: tree.length, disciplines };
  }, [tree]);

  const handleCreateDomain = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await apiRequest("/api/v1/taxonomy/admin/domains", {
        method: "POST",
        body: JSON.stringify({
          slug: domSlug,
          name: domName,
          description: domDesc,
          pathway_type: domPathway,
        }),
      });
      setAddDomainOpen(false);
      setDomSlug("");
      setDomName("");
      setDomDesc("");
      setNotice("New education domain added.");
      await loadTree();
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not create domain.");
    } finally {
      setSaving(false);
    }
  };

  const handleExport = async () => {
    setError(null);
    try {
      const data = await apiRequest<object>("/api/v1/taxonomy/admin/export");
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "campus360-taxonomy.json";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Export requires admin role.");
    }
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-xs uppercase tracking-wide text-primary">
              Universal Education Architecture
            </p>
            <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">
              Education Taxonomy Catalogue
            </h1>
            <p className="mt-1 text-sm text-muted">
              {totals.domains} domains · {totals.disciplines} disciplines loaded dynamically from
              PostgreSQL.
            </p>
          </div>
          {isAdmin ? (
            <div className="flex gap-2">
              <Button type="button" variant="secondary" onClick={() => void handleExport()}>
                <Download className="h-4 w-4" aria-hidden="true" />
                Export JSON
              </Button>
              <Button type="button" onClick={() => setAddDomainOpen(true)}>
                <Plus className="h-4 w-4" aria-hidden="true" />
                Add Domain
              </Button>
            </div>
          ) : (
            <Badge tone="neutral">Read-only view ({user?.role || "student"})</Badge>
          )}
        </div>

        {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}
        {notice ? (
          <div className="rounded-lg border border-primary/30 bg-primary-soft px-4 py-2.5 text-sm text-primary">
            {notice}
          </div>
        ) : null}

        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="relative max-w-md flex-1">
            <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-muted" />
            <input
              type="search"
              aria-label="Search education taxonomy"
              placeholder="Filter domains, fields, disciplines, aliases, degrees..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full rounded-lg border border-border bg-bg py-2 pl-9 pr-3.5 text-sm text-ink"
            />
          </div>

          <div className="flex flex-wrap gap-2" role="tablist">
            <Button
              type="button"
              variant={tab === "tree" ? "primary" : "secondary"}
              onClick={() => setTab("tree")}
            >
              <Layers className="h-4 w-4" aria-hidden="true" />
              Fields &amp; Disciplines
            </Button>
            <Button
              type="button"
              variant={tab === "equivalences" ? "primary" : "secondary"}
              onClick={() => setTab("equivalences")}
            >
              <Globe2 className="h-4 w-4" aria-hidden="true" />
              Country Equivalences ({equivalences.length})
            </Button>
            <Button
              type="button"
              variant={tab === "coverage" ? "primary" : "secondary"}
              onClick={() => setTab("coverage")}
            >
              <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
              Coverage Audit ({coverage ? `${coverage.complete_domains}/${coverage.total_domains}` : "..."})
            </Button>
          </div>
        </div>

        {loading ? (
          <div className="space-y-3">
            <Skeleton className="h-24" />
            <Skeleton className="h-24" />
          </div>
        ) : tab === "tree" ? (
          <div className="grid gap-4 md:grid-cols-2">
            {tree.map((dom) => (
              <Card key={dom.id} className="space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <FolderTree className="h-4 w-4 text-primary" aria-hidden="true" />
                    <h2 className="font-serif text-xl font-semibold text-ink">{dom.name}</h2>
                  </div>
                  <Badge tone="primary">{dom.pathway_type}</Badge>
                </div>
                <p className="text-sm text-muted">{dom.description}</p>
                {dom.fields && dom.fields.length > 0 ? (
                  <div className="space-y-2 border-t border-border pt-2">
                    {dom.fields.map((field) => (
                      <div key={field.id} className="rounded-lg border border-border bg-surface p-2.5">
                        <p className="text-xs font-semibold text-ink">{field.name}</p>
                        <div className="mt-1.5 flex flex-wrap gap-1.5">
                          {dom.disciplines
                            .filter((d) => field.discipline_slugs.includes(d.slug))
                            .map((disc) => (
                              <Badge key={disc.id} tone="neutral">
                                {disc.name} ({disc.qualifications.length} deg)
                              </Badge>
                            ))}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="flex flex-wrap gap-1.5">
                    {dom.disciplines.map((disc) => (
                      <Badge key={disc.id} tone="neutral">
                        {disc.name}
                      </Badge>
                    ))}
                  </div>
                )}
              </Card>
            ))}
          </div>
        ) : tab === "equivalences" ? (
          <div className="grid gap-4 md:grid-cols-2">
            {equivalences.map((eq) => (
              <Card key={`${eq.qualification_slug}-${eq.country_code}`} className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs text-primary">
                    {eq.qualification_slug} · {eq.country_name} ({eq.country_code})
                  </span>
                  <Badge tone="warning">Verify Locally</Badge>
                </div>
                <h2 className="font-serif text-lg font-semibold text-ink">{eq.local_title}</h2>
                <p className="text-xs text-muted">
                  <strong>Accreditation / Body:</strong> {eq.accreditation_body}
                </p>
                <p className="text-sm text-ink">{eq.equivalence_note}</p>
                <a
                  href={eq.official_source_url}
                  target="_blank"
                  rel="noreferrer noopener"
                  className="inline-block text-xs font-medium text-primary underline"
                >
                  Official Verification Source
                </a>
              </Card>
            ))}
          </div>
        ) : coverage ? (
          <Card className="space-y-4">
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div className="rounded-lg border border-border bg-surface p-3">
                <p className="text-xs text-muted">Complete Domains</p>
                <p className="font-mono text-xl font-semibold text-primary">
                  {coverage.complete_domains}/{coverage.total_domains}
                </p>
              </div>
              <div className="rounded-lg border border-border bg-surface p-3">
                <p className="text-xs text-muted">Fields / Disciplines</p>
                <p className="font-mono text-xl font-semibold text-ink">
                  {coverage.total_fields} / {coverage.total_disciplines}
                </p>
              </div>
              <div className="rounded-lg border border-border bg-surface p-3">
                <p className="text-xs text-muted">Careers / Roles</p>
                <p className="font-mono text-xl font-semibold text-ink">
                  {coverage.total_careers} / {coverage.total_roles}
                </p>
              </div>
              <div className="rounded-lg border border-border bg-surface p-3">
                <p className="text-xs text-muted">Skills / Certs</p>
                <p className="font-mono text-xl font-semibold text-ink">
                  {coverage.total_skills} / {coverage.total_certifications}
                </p>
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-border text-muted">
                    <th className="py-2 pr-3">Domain</th>
                    <th className="py-2 pr-3">Fields</th>
                    <th className="py-2 pr-3">Disc</th>
                    <th className="py-2 pr-3">Careers</th>
                    <th className="py-2 pr-3">Roles</th>
                    <th className="py-2 pr-3">Skills</th>
                    <th className="py-2 pr-3">Quizzes</th>
                    <th className="py-2 pr-3">Labs</th>
                    <th className="py-2 pr-3">Certs</th>
                    <th className="py-2">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {coverage.domains.map((row) => (
                    <tr key={row.domain_slug} className="border-b border-border/60">
                      <td className="py-2 pr-3 font-medium text-ink">{row.domain_name}</td>
                      <td className="py-2 pr-3 font-mono">{row.fields_count}</td>
                      <td className="py-2 pr-3 font-mono">{row.disciplines_count}</td>
                      <td className="py-2 pr-3 font-mono">{row.careers_count}</td>
                      <td className="py-2 pr-3 font-mono">{row.roles_count}</td>
                      <td className="py-2 pr-3 font-mono">{row.skills_count}</td>
                      <td className="py-2 pr-3 font-mono">{row.quizzes_count}</td>
                      <td className="py-2 pr-3 font-mono">{row.lab_projects_count}</td>
                      <td className="py-2 pr-3 font-mono">{row.certifications_count}</td>
                      <td className="py-2">
                        <Badge tone={row.is_complete ? "primary" : "warning"}>
                          {row.is_complete ? "Verified Complete" : row.missing_areas.join(", ")}
                        </Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        ) : null}
      </div>

      <Modal open={addDomainOpen} title="Add Education Domain" onClose={() => setAddDomainOpen(false)}>
        <form onSubmit={(e) => void handleCreateDomain(e)} className="space-y-4">
          <Input label="Slug" required placeholder="maritime-studies" value={domSlug} onChange={(e) => setDomSlug(e.target.value)} />
          <Input label="Name" required placeholder="Maritime & Ocean Studies" value={domName} onChange={(e) => setDomName(e.target.value)} />
          <Input label="Description" required value={domDesc} onChange={(e) => setDomDesc(e.target.value)} />
          <div className="space-y-1.5">
            <label htmlFor="dom-pathway" className="block text-sm font-medium text-ink">Pathway type</label>
            <select id="dom-pathway" value={domPathway} onChange={(e) => setDomPathway(e.target.value)} className="w-full rounded-lg border border-border bg-bg px-3.5 py-2.5 text-sm text-ink">
              <option value="academic">Academic</option>
              <option value="vocational">Vocational</option>
              <option value="certification">Certification</option>
            </select>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setAddDomainOpen(false)}>Cancel</Button>
            <Button type="submit" loading={saving}>Create Domain</Button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
