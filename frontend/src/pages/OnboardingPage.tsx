import { useEffect, useMemo, useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { BrandMark } from "../components/layout/BrandMark";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Input, Textarea } from "../components/ui/Input";
import { ApiError, apiRequest } from "../lib/api";
import { useAuth } from "../lib/auth";
import type { CareerSummary, EducationDomainTree } from "../lib/types";

export function OnboardingPage() {
  const { profile, saveProfile } = useAuth();
  const navigate = useNavigate();

  const [taxonomy, setTaxonomy] = useState<EducationDomainTree[]>([]);
  const [careers, setCareers] = useState<CareerSummary[]>([]);
  const [pathwayType, setPathwayType] = useState<"academic" | "vocational" | "certification">("academic");
  const [domainId, setDomainId] = useState("");
  const [fieldId, setFieldId] = useState("");
  const [disciplineId, setDisciplineId] = useState("");
  const [qualificationId, setQualificationId] = useState("");
  const [departmentId, setDepartmentId] = useState("");
  const [specializationId, setSpecializationId] = useState("");

  const [college, setCollege] = useState("");
  const [academicYear, setAcademicYear] = useState("3");
  const [semester, setSemester] = useState("5");
  const [targetCareer, setTargetCareer] = useState("");
  const [weeklyHours, setWeeklyHours] = useState("10");
  const [careerGoals, setCareerGoals] = useState("");
  const [interests, setInterests] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    Promise.all([
      apiRequest<EducationDomainTree[]>("/api/v1/taxonomy/tree", {}, { skipAuth: true }),
      apiRequest<CareerSummary[]>("/api/v1/careers", {}, { skipAuth: true }),
    ])
      .then(([tree, careerRows]) => {
        setTaxonomy(tree);
        setCareers(careerRows);
        if (careerRows.length > 0) {
          setTargetCareer((prev) => prev || careerRows[0].slug);
        }
        if (tree.length > 0) {
          setDomainId((prev) => prev || tree[0].id);
        }
      })
      .catch(() => setError("Could not load education domains and careers."));
  }, []);

  useEffect(() => {
    if (!profile) return;
    setCollege(profile.college || "");
    setPathwayType((profile.pathway_type as "academic" | "vocational" | "certification") || "academic");
    if (profile.domain_id) setDomainId(profile.domain_id);
    if (profile.discipline_id) setDisciplineId(profile.discipline_id);
    if (profile.qualification_id) setQualificationId(profile.qualification_id);
    if (profile.department_id) setDepartmentId(profile.department_id);
    if (profile.specialization_id) setSpecializationId(profile.specialization_id);
    if (profile.academic_year) setAcademicYear(String(profile.academic_year));
    if (profile.semester) setSemester(String(profile.semester));
    if (profile.target_career_slug) setTargetCareer(profile.target_career_slug);
    setWeeklyHours(String(profile.weekly_hours || 10));
    setCareerGoals(profile.career_goals || "");
    setInterests(profile.interests || "");
  }, [profile]);

  const selectedDomain = useMemo(
    () => taxonomy.find((d) => d.id === domainId) || null,
    [taxonomy, domainId]
  );

  const fields = selectedDomain?.fields || [];
  const allDomainDisciplines = selectedDomain?.disciplines || [];
  const disciplines = useMemo(() => {
    if (!fieldId) return allDomainDisciplines;
    const f = fields.find((x) => x.id === fieldId);
    if (!f) return allDomainDisciplines;
    return allDomainDisciplines.filter((d) => f.discipline_slugs.includes(d.slug));
  }, [allDomainDisciplines, fields, fieldId]);
  const selectedDiscipline = useMemo(
    () => disciplines.find((d) => d.id === disciplineId) || disciplines[0] || null,
    [disciplines, disciplineId]
  );

  const qualifications = selectedDiscipline?.qualifications || [];
  const departments = selectedDiscipline?.departments || [];
  const selectedDepartment = useMemo(
    () => departments.find((d) => d.id === departmentId) || departments[0] || null,
    [departments, departmentId]
  );
  const specializations = selectedDepartment?.specializations || [];

  const handleDomainChange = (nextDomainId: string) => {
    setDomainId(nextDomainId);
    setFieldId("");
    const dom = taxonomy.find((d) => d.id === nextDomainId);
    const firstDisc = dom?.disciplines[0];
    setDisciplineId(firstDisc?.id || "");
    setQualificationId(firstDisc?.qualifications[0]?.id || "");
    setDepartmentId(firstDisc?.departments[0]?.id || "");
    setSpecializationId(firstDisc?.departments[0]?.specializations[0]?.id || "");
  };

  const handleDisciplineChange = (nextDiscId: string) => {
    setDisciplineId(nextDiscId);
    const disc = disciplines.find((d) => d.id === nextDiscId);
    setQualificationId(disc?.qualifications[0]?.id || "");
    setDepartmentId(disc?.departments[0]?.id || "");
    setSpecializationId(disc?.departments[0]?.specializations[0]?.id || "");
  };

  const handleDepartmentChange = (nextDeptId: string) => {
    setDepartmentId(nextDeptId);
    const dept = departments.find((d) => d.id === nextDeptId);
    setSpecializationId(dept?.specializations[0]?.id || "");
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const qual = qualifications.find((q) => q.id === (qualificationId || qualifications[0]?.id));
      const dept = selectedDepartment;
      await saveProfile({
        college: college || null,
        pathway_type: pathwayType,
        domain_id: selectedDomain?.id || null,
        discipline_id: selectedDiscipline?.id || null,
        qualification_id: qual?.id || null,
        department_id: dept?.id || null,
        specialization_id: specializationId || specializations[0]?.id || null,
        degree: qual?.name || null,
        department: dept?.name || null,
        academic_year: academicYear ? Number(academicYear) : null,
        semester: semester ? Number(semester) : null,
        target_career_slug: targetCareer,
        weekly_hours: Number(weeklyHours),
        career_goals: careerGoals,
        interests,
        onboarding_completed: true,
      });
      navigate("/dashboard", { replace: true });
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not save onboarding profile.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-surface px-4 py-10">
      <div className="mx-auto max-w-3xl space-y-6">
        <div className="flex items-center justify-between">
          <BrandMark to="/dashboard" />
          <span className="font-mono text-xs text-primary">Universal Education Setup</span>
        </div>

        <Card>
          <h1 className="font-serif text-3xl font-semibold text-ink">
            Configure your academic or vocational background
          </h1>
          <p className="mt-1 text-sm text-muted">
            Select your education pathway, domain, discipline, and target career. All options are
            loaded dynamically from the universal taxonomy.
          </p>

          {error ? (
            <div className="mt-4">
              <ErrorBanner message={error} onDismiss={() => setError(null)} />
            </div>
          ) : null}

          <form onSubmit={(e) => void handleSubmit(e)} className="mt-6 space-y-5">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <label htmlFor="onb-pathway" className="block text-sm font-medium text-ink">
                  Education pathway
                </label>
                <select
                  id="onb-pathway"
                  value={pathwayType}
                  onChange={(e) =>
                    setPathwayType(e.target.value as "academic" | "vocational" | "certification")
                  }
                  className="w-full rounded-lg border border-border bg-bg px-3.5 py-2.5 text-sm text-ink"
                >
                  <option value="academic">Academic Degree (College / University)</option>
                  <option value="vocational">Polytechnic / ITI / Vocational</option>
                  <option value="certification">Professional Certification Track</option>
                </select>
              </div>

              <Input
                label="Institution / Training Centre"
                placeholder="e.g., NIT Trichy / SRCC / Govt Polytechnic"
                value={college}
                onChange={(e) => setCollege(e.target.value)}
              />

              <div className="space-y-1.5">
                <label htmlFor="onb-domain" className="block text-sm font-medium text-ink">
                  Education domain
                </label>
                <select
                  id="onb-domain"
                  value={selectedDomain?.id || ""}
                  onChange={(e) => handleDomainChange(e.target.value)}
                  className="w-full rounded-lg border border-border bg-bg px-3.5 py-2.5 text-sm text-ink"
                >
                  {taxonomy.map((dom) => (
                    <option key={dom.id} value={dom.id}>
                      {dom.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <label htmlFor="onb-field" className="block text-sm font-medium text-ink">
                  Academic / Industry Field
                </label>
                <select
                  id="onb-field"
                  value={fieldId}
                  onChange={(e) => {
                    const nextF = e.target.value;
                    setFieldId(nextF);
                    const f = fields.find((x) => x.id === nextF);
                    const firstD = f
                      ? allDomainDisciplines.find((d) => f.discipline_slugs.includes(d.slug))
                      : allDomainDisciplines[0];
                    if (firstD) {
                      setDisciplineId(firstD.id);
                      setQualificationId(firstD.qualifications[0]?.id || "");
                      setDepartmentId(firstD.departments[0]?.id || "");
                    }
                  }}
                  className="w-full rounded-lg border border-border bg-bg px-3.5 py-2.5 text-sm text-ink"
                >
                  <option value="">All fields in domain</option>
                  {fields.map((f) => (
                    <option key={f.id} value={f.id}>
                      {f.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <label htmlFor="onb-discipline" className="block text-sm font-medium text-ink">
                  Discipline
                </label>
                <select
                  id="onb-discipline"
                  value={selectedDiscipline?.id || ""}
                  onChange={(e) => handleDisciplineChange(e.target.value)}
                  className="w-full rounded-lg border border-border bg-bg px-3.5 py-2.5 text-sm text-ink"
                >
                  {disciplines.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <label htmlFor="onb-qualification" className="block text-sm font-medium text-ink">
                  Degree / Qualification
                </label>
                <select
                  id="onb-qualification"
                  value={qualificationId || qualifications[0]?.id || ""}
                  onChange={(e) => setQualificationId(e.target.value)}
                  className="w-full rounded-lg border border-border bg-bg px-3.5 py-2.5 text-sm text-ink"
                >
                  {qualifications.map((q) => (
                    <option key={q.id} value={q.id}>
                      {q.name} ({q.level_type})
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <label htmlFor="onb-department" className="block text-sm font-medium text-ink">
                  Department / Division
                </label>
                <select
                  id="onb-department"
                  value={selectedDepartment?.id || ""}
                  onChange={(e) => handleDepartmentChange(e.target.value)}
                  className="w-full rounded-lg border border-border bg-bg px-3.5 py-2.5 text-sm text-ink"
                >
                  {departments.map((dept) => (
                    <option key={dept.id} value={dept.id}>
                      {dept.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <label htmlFor="onb-spec" className="block text-sm font-medium text-ink">
                  Specialization (optional)
                </label>
                <select
                  id="onb-spec"
                  value={specializationId || specializations[0]?.id || ""}
                  onChange={(e) => setSpecializationId(e.target.value)}
                  className="w-full rounded-lg border border-border bg-bg px-3.5 py-2.5 text-sm text-ink"
                >
                  {specializations.length === 0 ? <option value="">None</option> : null}
                  {specializations.map((sp) => (
                    <option key={sp.id} value={sp.id}>
                      {sp.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <Input
                  label="Year (1–6)"
                  type="number"
                  min={1}
                  max={6}
                  value={academicYear}
                  onChange={(e) => setAcademicYear(e.target.value)}
                />
                <Input
                  label="Semester"
                  type="number"
                  min={1}
                  max={12}
                  value={semester}
                  onChange={(e) => setSemester(e.target.value)}
                />
              </div>
            </div>

            <div className="space-y-2">
              <label htmlFor="onb-career" className="block text-sm font-medium text-ink">
                Target career path
              </label>
              <select
                id="onb-career"
                value={targetCareer}
                onChange={(e) => setTargetCareer(e.target.value)}
                className="w-full rounded-lg border border-border bg-bg px-3.5 py-2.5 text-sm text-ink"
              >
                {careers.map((c) => (
                  <option key={c.slug} value={c.slug}>
                    {c.title} ({c.skill_count} competencies)
                  </option>
                ))}
              </select>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                label="Weekly learning hours"
                type="number"
                min={1}
                max={80}
                required
                value={weeklyHours}
                onChange={(e) => setWeeklyHours(e.target.value)}
              />
              <Input
                label="Key interests (optional)"
                placeholder="Firmware, clinical care, valuation, UX research"
                value={interests}
                onChange={(e) => setInterests(e.target.value)}
              />
            </div>

            <Textarea
              label="Career goals"
              rows={3}
              placeholder="Describe the role or pathway you are preparing for."
              value={careerGoals}
              onChange={(e) => setCareerGoals(e.target.value)}
            />

            <Button type="submit" loading={submitting}>
              Save &amp; open dashboard
            </Button>
          </form>
        </Card>
      </div>
    </div>
  );
}
