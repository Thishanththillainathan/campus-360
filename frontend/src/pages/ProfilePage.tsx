import { useEffect, useState, type FormEvent } from "react";
import { CheckCircle2 } from "lucide-react";
import { AppShell } from "../components/layout/AppShell";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Input, Textarea } from "../components/ui/Input";
import { ApiError, apiRequest } from "../lib/api";
import { useAuth } from "../lib/auth";
import { CAREER_OPTIONS, type CareerSummary } from "../lib/types";

export function ProfilePage() {
  const { user, profile, saveProfile, logout } = useAuth();

  const [careerOptions, setCareerOptions] = useState<Array<{ slug: string; title: string }>>(
    CAREER_OPTIONS.map((c) => ({ slug: c.slug, title: c.title }))
  );

  const [fullName, setFullName] = useState("");
  const [college, setCollege] = useState("");
  const [degree, setDegree] = useState("");
  const [department, setDepartment] = useState("");
  const [academicYear, setAcademicYear] = useState("3");
  const [semester, setSemester] = useState("5");
  const [targetCareer, setTargetCareer] = useState<string>(CAREER_OPTIONS[0].slug);
  const [weeklyHours, setWeeklyHours] = useState("10");
  const [careerGoals, setCareerGoals] = useState("");
  const [interests, setInterests] = useState("");
  const [saving, setSaving] = useState(false);
  const [savedNotice, setSavedNotice] = useState(false);
  const [resendingVerification, setResendingVerification] = useState(false);
  const [verificationNotice, setVerificationNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<CareerSummary[]>("/api/v1/careers", {}, { skipAuth: true })
      .then((rows) => {
        if (Array.isArray(rows) && rows.length > 0) {
          setCareerOptions(rows.map((r) => ({ slug: r.slug, title: r.title })));
        }
      })
      .catch(() => {
        // Keep default CAREER_OPTIONS fallback if catalog request fails
      });
  }, []);

  useEffect(() => {
    if (!profile) return;
    setFullName(profile.full_name);
    setCollege(profile.college || "");
    setDegree(profile.degree || "");
    setDepartment(profile.department || "");
    setAcademicYear(profile.academic_year ? String(profile.academic_year) : "");
    setSemester(profile.semester ? String(profile.semester) : "");
    setTargetCareer(profile.target_career_slug || CAREER_OPTIONS[0].slug);
    setWeeklyHours(String(profile.weekly_hours || 10));
    setCareerGoals(profile.career_goals || "");
    setInterests(profile.interests || "");
  }, [profile]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSavedNotice(false);
    setSaving(true);
    try {
      await saveProfile({
        full_name: fullName,
        college,
        degree,
        department,
        academic_year: academicYear ? Number(academicYear) : null,
        semester: semester ? Number(semester) : null,
        target_career_slug: targetCareer,
        weekly_hours: Number(weeklyHours),
        career_goals: careerGoals,
        interests,
        onboarding_completed: true,
      });
      setSavedNotice(true);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not update profile.");
    } finally {
      setSaving(false);
    }
  };

  const handleResendVerification = async () => {
    setResendingVerification(true);
    setError(null);
    setVerificationNotice(null);
    try {
      const res = await apiRequest<{ message: string }>("/api/v1/auth/resend-verification", {
        method: "POST",
        body: JSON.stringify({}),
      });
      setVerificationNotice(res.message);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not resend verification email.");
    } finally {
      setResendingVerification(false);
    }
  };

  return (
    <AppShell>
      <div className="mx-auto max-w-3xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="font-serif text-3xl font-semibold text-ink">Profile &amp; Settings</h1>
            <p className="mt-1 text-sm text-muted">
              Update your academic background, weekly learning pace, or target career track.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {user?.email_verified ? (
              <Badge tone="primary">
                <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                Email verified
              </Badge>
            ) : (
              <Button
                type="button"
                variant="secondary"
                loading={resendingVerification}
                onClick={() => void handleResendVerification()}
              >
                Resend verification email
              </Button>
            )}
            {profile?.onboarding_completed ? (
              <Badge tone="primary">
                <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                Profile complete
              </Badge>
            ) : null}
          </div>
        </div>

        <Card>
          {error ? (
            <div className="mb-4">
              <ErrorBanner message={error} onDismiss={() => setError(null)} />
            </div>
          ) : null}
          {verificationNotice ? (
            <div
              role="status"
              className="mb-4 flex items-center gap-2 rounded-lg border border-primary/20 bg-primary-soft px-4 py-3 text-sm text-primary"
            >
              <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{verificationNotice}</span>
            </div>
          ) : null}
          {savedNotice ? (
            <div
              role="status"
              className="mb-4 flex items-center gap-2 rounded-lg border border-primary/20 bg-primary-soft px-4 py-3 text-sm text-primary"
            >
              <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>Profile updated successfully.</span>
            </div>
          ) : null}

          <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                label="Full name"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
              />
              <Input label="Email address" value={profile?.email || ""} disabled />
              <Input
                label="College"
                value={college}
                onChange={(e) => setCollege(e.target.value)}
              />
              <Input
                label="Degree"
                value={degree}
                onChange={(e) => setDegree(e.target.value)}
              />
              <Input
                label="Department"
                value={department}
                onChange={(e) => setDepartment(e.target.value)}
              />
              <div className="grid grid-cols-2 gap-3">
                <Input
                  label="Year"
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

            <div className="space-y-1.5">
              <label htmlFor="profile-career" className="block text-sm font-medium text-ink">
                Target career
              </label>
              <select
                id="profile-career"
                value={targetCareer}
                onChange={(e) => setTargetCareer(e.target.value)}
                className="w-full rounded-lg border border-border bg-bg px-3.5 py-2.5 text-sm text-ink"
              >
                {careerOptions.map((c) => (
                  <option key={c.slug} value={c.slug}>
                    {c.title}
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
                label="Interests"
                value={interests}
                onChange={(e) => setInterests(e.target.value)}
              />
            </div>

            <Textarea
              label="Career goals"
              rows={3}
              value={careerGoals}
              onChange={(e) => setCareerGoals(e.target.value)}
            />

            <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
              <Button type="submit" loading={saving}>
                Save changes
              </Button>
              <Button type="button" variant="secondary" onClick={() => void logout()}>
                Sign out
              </Button>
            </div>
          </form>
        </Card>
      </div>
    </AppShell>
  );
}
