import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  BarChart3,
  Briefcase,
  Building2,
  CheckCircle2,
  Code2,
  FileText,
  Play,
  Plus,
  Sparkles,
  Trash2,
} from "lucide-react";
import { AppShell } from "../components/layout/AppShell";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { Card } from "../components/ui/Card";
import { ErrorBanner } from "../components/ui/ErrorBanner";
import { Input, Textarea } from "../components/ui/Input";
import { Modal } from "../components/ui/Modal";
import { Skeleton } from "../components/ui/Skeleton";
import { ApiError, apiRequest } from "../lib/api";

interface ResumeData {
  full_name: string;
  email: string;
  headline: string;
  summary: string;
  verified_skills: { skill_name: string; effective_level: number; confidence: number }[];
  verified_projects: { title: string; discipline: string; artifact_url: string }[];
}

interface JdMatchResult {
  matched_skills: { skill_name: string; effective_level: number }[];
  missing_skills: { skill_name: string; effective_level: number }[];
  match_ratio_percent: number;
  disclaimer: string;
}

interface InterviewPromptItem {
  id: string;
  discipline_name: string;
  prompt_type: string;
  prompt: string;
  guidance: string;
  rubric_points: string[];
}

interface ApplicationItem {
  id: string;
  company_name: string;
  role_title: string;
  status: string;
  applied_date: string | null;
}

interface QuestionSetSummary {
  id: string;
  slug: string;
  title: string;
  category: string;
  difficulty: string;
  time_limit_minutes: number;
  question_count: number;
}

interface QuestionSetDetail extends QuestionSetSummary {
  questions: Array<{
    id: string;
    order_index: number;
    topic: string;
    question: string;
    options: string[];
  }>;
}

interface PlacementAttemptResult {
  id: string;
  set_id: string;
  set_title: string;
  category: string;
  difficulty: string;
  score: number | null;
  correct_count: number | null;
  total_questions: number;
  started_at: string;
  completed_at: string | null;
  feedback: Array<{
    question_id: string;
    order_index: number;
    topic: string;
    question: string;
    selected_answer: number;
    correct_answer: number;
    is_correct: boolean;
    explanation: string;
  }>;
}

interface PlacementAnalytics {
  total_tests_completed: number;
  average_score: number;
  best_score: number;
  category_performance: Array<{ category: string; attempts: number; average_score: number }>;
  topic_accuracy: Array<{ topic: string; total: number; correct: number; accuracy_percent: number }>;
  coding_problems_solved: number;
  interviews_logged: number;
  prep_tasks_completed: number;
  prep_tasks_total: number;
}

interface CodingLog {
  id: string;
  platform: string;
  profile_url: string | null;
  topic: string;
  problem_title: string;
  difficulty: string;
  status: string;
  notes: string | null;
  solved_at: string;
}

interface InterviewRecordItem {
  id: string;
  company: string;
  role: string;
  interview_type: "technical" | "hr" | "mock";
  interview_date: string | null;
  outcome: string;
  notes: string | null;
  feedback: string | null;
}

interface CompanyProfileItem {
  id: string;
  slug: string;
  name: string;
  industry: string;
  eligibility_criteria: string;
  selection_process: string[];
  prep_checklist: string[];
  target_roles: string[];
}

interface PrepTaskItem {
  id: string;
  company_id: string | null;
  title: string;
  category: string;
  status: "pending" | "in_progress" | "completed";
  due_date: string | null;
}

export function PlacementPage() {
  const [tab, setTab] = useState<"practice" | "coding" | "interviews" | "companies" | "resume" | "analytics" | "ecosystem">("practice");

  const [resume, setResume] = useState<ResumeData | null>(null);
  const [headline, setHeadline] = useState("");
  const [summary, setSummary] = useState("");
  const [prompts, setPrompts] = useState<InterviewPromptItem[]>([]);
  const [apps, setApps] = useState<ApplicationItem[]>([]);
  const [jdText, setJdText] = useState("");
  const [jdResult, setJdResult] = useState<JdMatchResult | null>(null);
  const [company, setCompany] = useState("");
  const [roleTitle, setRoleTitle] = useState("");

  // Module 05 additions
  const [questionSets, setQuestionSets] = useState<QuestionSetSummary[]>([]);
  const [attempts, setAttempts] = useState<PlacementAttemptResult[]>([]);
  const [analytics, setAnalytics] = useState<PlacementAnalytics | null>(null);
  const [codingLogs, setCodingLogs] = useState<CodingLog[]>([]);
  const [interviews, setInterviews] = useState<InterviewRecordItem[]>([]);
  const [companies, setCompanies] = useState<CompanyProfileItem[]>([]);
  const [prepTasks, setPrepTasks] = useState<PrepTaskItem[]>([]);

  // Active Mock Test
  const [activeAttemptId, setActiveAttemptId] = useState<string | null>(null);
  const [activeSet, setActiveSet] = useState<QuestionSetDetail | null>(null);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [testResult, setTestResult] = useState<PlacementAttemptResult | null>(null);
  const [submittingTest, setSubmittingTest] = useState(false);

  // Coding tracker form
  const [codePlatform, setCodePlatform] = useState("LeetCode");
  const [codeUrl, setCodeUrl] = useState("");
  const [codeTopic, setCodeTopic] = useState("");
  const [codeTitle, setCodeTitle] = useState("");
  const [codeDiff, setCodeDiff] = useState<"easy" | "medium" | "hard">("medium");

  // Interview log form
  const [intCompany, setIntCompany] = useState("");
  const [intRole, setIntRole] = useState("");
  const [intType, setIntType] = useState<"technical" | "hr" | "mock">("technical");
  const [intDate, setIntDate] = useState("");
  const [intOutcome, setIntOutcome] = useState("scheduled");
  const [intNotes, setIntNotes] = useState("");

  // Prep task form
  const [prepTitle, setPrepTitle] = useState("");

  // Module 15 Ecosystem states
  const [resumeQuality, setResumeQuality] = useState<{
    overall_score: number;
    rules: Array<{ rule: string; passed: boolean; score: number; max_score: number; explanation: string }>;
    disclaimer: string;
  } | null>(null);
  const [experiences, setExperiences] = useState<
    Array<{
      id: string;
      company_name: string;
      role: string;
      round_type: string;
      difficulty: string;
      outcome: string;
      experience_summary: string;
      tips: string;
      contributor_name: string;
    }>
  >([]);
  const [mockSessions, setMockSessions] = useState<
    Array<{
      id: string;
      interviewer_name: string;
      role_target: string;
      company_target: string | null;
      focus_area: string;
      scheduled_at: string;
      status: string;
      rating: number | null;
      feedback: string | null;
    }>
  >([]);
  const [expCompany, setExpCompany] = useState("");
  const [expRole, setExpRole] = useState("");
  const [expSummary, setExpSummary] = useState("");
  const [mockRole, setMockRole] = useState("");
  const [mockInterviewer, setMockInterviewer] = useState("Placement Peer Panel");
  const [mockDate, setMockDate] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [
        resData,
        promptRows,
        appRows,
        setRows,
        attRows,
        anaData,
        codeRows,
        intRows,
        compRows,
        prepRows,
        rqData,
        expRows,
        mockRows,
      ] = await Promise.all([
        apiRequest<ResumeData>("/api/v1/placement/resume"),
        apiRequest<InterviewPromptItem[]>("/api/v1/placement/interview-prompts"),
        apiRequest<ApplicationItem[]>("/api/v1/placement/applications"),
        apiRequest<QuestionSetSummary[]>("/api/v1/placement/question-sets").catch(() => []),
        apiRequest<PlacementAttemptResult[]>("/api/v1/placement/attempts/me").catch(() => []),
        apiRequest<PlacementAnalytics>("/api/v1/placement/analytics/me").catch(() => null),
        apiRequest<CodingLog[]>("/api/v1/placement/coding-practice").catch(() => []),
        apiRequest<InterviewRecordItem[]>("/api/v1/placement/interviews/me").catch(() => []),
        apiRequest<CompanyProfileItem[]>("/api/v1/placement/companies").catch(() => []),
        apiRequest<PrepTaskItem[]>("/api/v1/placement/prep-tasks").catch(() => []),
        apiRequest<{
          overall_score: number;
          rules: Array<{ rule: string; passed: boolean; score: number; max_score: number; explanation: string }>;
          disclaimer: string;
        }>("/api/v1/placement/resume/quality").catch(() => null),
        apiRequest<
          Array<{
            id: string;
            company_name: string;
            role: string;
            round_type: string;
            difficulty: string;
            outcome: string;
            experience_summary: string;
            tips: string;
            contributor_name: string;
          }>
        >("/api/v1/placement/interview-experiences").catch(() => []),
        apiRequest<
          Array<{
            id: string;
            interviewer_name: string;
            role_target: string;
            company_target: string | null;
            focus_area: string;
            scheduled_at: string;
            status: string;
            rating: number | null;
            feedback: string | null;
          }>
        >("/api/v1/placement/mock-interviews/me").catch(() => []),
      ]);
      setResume(resData);
      setHeadline(resData.headline);
      setSummary(resData.summary);
      setPrompts(promptRows);
      setApps(appRows);
      setQuestionSets(Array.isArray(setRows) ? setRows : []);
      setAttempts(Array.isArray(attRows) ? attRows : []);
      setAnalytics(anaData);
      setCodingLogs(Array.isArray(codeRows) ? codeRows : []);
      setInterviews(Array.isArray(intRows) ? intRows : []);
      setCompanies(Array.isArray(compRows) ? compRows : []);
      setPrepTasks(Array.isArray(prepRows) ? prepRows : []);
      setResumeQuality(rqData);
      setExperiences(Array.isArray(expRows) ? expRows : []);
      setMockSessions(Array.isArray(mockRows) ? mockRows : []);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not load placement tools.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleStartTest = async (setId: string) => {
    setError(null);
    setTestResult(null);
    try {
      const [detail, attempt] = await Promise.all([
        apiRequest<QuestionSetDetail>(`/api/v1/placement/question-sets/${setId}`),
        apiRequest<PlacementAttemptResult>("/api/v1/placement/attempts", {
          method: "POST",
          body: JSON.stringify({ set_id: setId }),
        }),
      ]);
      setActiveSet(detail);
      setActiveAttemptId(attempt.id);
      setAnswers({});
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not start mock test.");
    }
  };

  const handleSubmitTest = async (e: FormEvent) => {
    e.preventDefault();
    if (!activeAttemptId || !activeSet) return;
    setSubmittingTest(true);
    setError(null);
    try {
      const payloadAnswers = activeSet.questions.map((q) => ({
        question_id: q.id,
        answer: answers[q.id] ?? 0,
      }));
      const res = await apiRequest<PlacementAttemptResult>(
        `/api/v1/placement/attempts/${activeAttemptId}/submit`,
        {
          method: "POST",
          body: JSON.stringify({ answers: payloadAnswers }),
        }
      );
      setTestResult(res);
      setNotice(`Mock test graded server-side: ${res.score}% (${res.correct_count}/${res.total_questions}).`);
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not submit test.");
    } finally {
      setSubmittingTest(false);
    }
  };

  const handleAddCoding = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await apiRequest("/api/v1/placement/coding-practice", {
        method: "POST",
        body: JSON.stringify({
          platform: codePlatform,
          profile_url: codeUrl.trim() || null,
          topic: codeTopic,
          problem_title: codeTitle,
          difficulty: codeDiff,
          status: "solved",
        }),
      });
      setCodeTopic("");
      setCodeTitle("");
      setNotice("Coding problem logged.");
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not log coding practice.");
    }
  };

  const handleAddInterview = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await apiRequest("/api/v1/placement/interviews", {
        method: "POST",
        body: JSON.stringify({
          company: intCompany,
          role: intRole,
          interview_type: intType,
          interview_date: intDate || null,
          outcome: intOutcome,
          notes: intNotes.trim() || null,
        }),
      });
      setIntCompany("");
      setIntRole("");
      setIntDate("");
      setIntNotes("");
      setNotice("Interview record added.");
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not log interview.");
    }
  };

  const handleAddPrepTask = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await apiRequest("/api/v1/placement/prep-tasks", {
        method: "POST",
        body: JSON.stringify({ title: prepTitle, category: "company_prep" }),
      });
      setPrepTitle("");
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add preparation task.");
    }
  };

  const handleTogglePrepTask = async (task: PrepTaskItem) => {
    const next = task.status === "completed" ? "pending" : "completed";
    await apiRequest(`/api/v1/placement/prep-tasks/${task.id}`, {
      method: "PATCH",
      body: JSON.stringify({ status: next }),
    });
    await loadAll();
  };

  const handleSaveResume = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setNotice(null);
    try {
      const updated = await apiRequest<ResumeData>("/api/v1/placement/resume", {
        method: "PUT",
        body: JSON.stringify({ headline, summary }),
      });
      setResume(updated);
      setNotice("Resume profile saved.");
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not save resume.");
    }
  };

  const handleJdMatch = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const res = await apiRequest<JdMatchResult>("/api/v1/placement/jd-match", {
        method: "POST",
        body: JSON.stringify({ job_description: jdText }),
      });
      setJdResult(res);
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not analyze job description.");
    }
  };

  const handleAddApp = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await apiRequest("/api/v1/placement/applications", {
        method: "POST",
        body: JSON.stringify({ company_name: company, role_title: roleTitle, status: "applied" }),
      });
      setCompany("");
      setRoleTitle("");
      await loadAll();
    } catch (err: unknown) {
      setError(err instanceof ApiError ? err.message : "Could not add application.");
    }
  };

  const handleDeleteApp = async (id: string) => {
    await apiRequest(`/api/v1/placement/applications/${id}`, { method: "DELETE" });
    setApps((prev) => prev.filter((a) => a.id !== id));
  };

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <p className="font-mono text-xs uppercase tracking-wide text-primary">
            Placement Preparation Center
          </p>
          <h1 className="mt-1 font-serif text-3xl font-semibold text-ink">
            Aptitude, Technical Prep, Interviews &amp; Resume
          </h1>
          <p className="mt-1 text-sm text-muted">
            Practice server-graded aptitude and CS tests, track coding progress, prepare for companies, and build an evidence-backed resume.
          </p>
        </div>

        {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}
        {notice ? (
          <div
            role="status"
            className="flex items-center gap-2 rounded-lg border border-primary/20 bg-primary-soft px-4 py-2.5 text-sm text-primary"
          >
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>{notice}</span>
          </div>
        ) : null}

        <div className="flex flex-wrap gap-2" role="tablist">
          {(
            [
              ["practice", "Aptitude & Tech Tests"],
              ["coding", "Coding Tracker"],
              ["interviews", "Interviews & Prompts"],
              ["companies", "Company Prep"],
              ["resume", "Resume & JD Match"],
              ["analytics", "Placement Analytics"],
              ["ecosystem", "Resume Quality & Mocks"],
            ] as [typeof tab, string][]
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              role="tab"
              aria-selected={tab === key}
              onClick={() => setTab(key)}
              className={`rounded-full border px-3.5 py-1.5 text-xs font-medium transition-colors ${
                tab === key
                  ? "border-primary bg-primary text-white"
                  : "border-border bg-bg text-muted hover:text-ink"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        {loading ? (
          <Skeleton className="h-64" />
        ) : tab === "practice" ? (
          <div className="space-y-6">
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {questionSets.map((qs) => (
                <Card key={qs.id} className="flex flex-col justify-between gap-3">
                  <div className="space-y-1.5">
                    <div className="flex items-center justify-between gap-2">
                      <Badge tone="primary">{qs.category.replace(/_/g, " ")}</Badge>
                      <span className="font-mono text-xs text-muted">{qs.difficulty}</span>
                    </div>
                    <h2 className="font-serif text-lg font-semibold text-ink">{qs.title}</h2>
                    <p className="text-xs text-muted">
                      {qs.question_count} questions · {qs.time_limit_minutes} min
                    </p>
                  </div>
                  <Button type="button" onClick={() => void handleStartTest(qs.id)}>
                    <Play className="h-4 w-4" />
                    Start Practice Test
                  </Button>
                </Card>
              ))}
            </div>

            {attempts.length > 0 ? (
              <Card className="space-y-3">
                <h2 className="font-serif text-xl font-semibold text-ink">Recent Attempts</h2>
                <div className="grid gap-2 sm:grid-cols-2">
                  {attempts.slice(0, 6).map((a) => (
                    <div key={a.id} className="flex items-center justify-between rounded-lg border border-border bg-surface p-3 text-xs">
                      <div>
                        <p className="font-medium text-ink">{a.set_title}</p>
                        <p className="text-muted">
                          {a.completed_at ? "Completed" : "In Progress"} · {a.total_questions} Qs
                        </p>
                      </div>
                      {a.score !== null ? (
                        <Badge tone={a.score >= 60 ? "primary" : "warning"}>{a.score}%</Badge>
                      ) : null}
                    </div>
                  ))}
                </div>
              </Card>
            ) : null}
          </div>
        ) : tab === "coding" ? (
          <div className="grid gap-6 lg:grid-cols-3">
            <Card className="space-y-3">
              <div className="flex items-center gap-2">
                <Code2 className="h-5 w-5 text-primary" />
                <h2 className="font-serif text-xl font-semibold text-ink">Log Coding Practice</h2>
              </div>
              <form onSubmit={(e) => void handleAddCoding(e)} className="space-y-3">
                <Input
                  label="Platform"
                  required
                  value={codePlatform}
                  onChange={(e) => setCodePlatform(e.target.value)}
                />
                <Input
                  label="Profile URL (optional)"
                  type="url"
                  value={codeUrl}
                  onChange={(e) => setCodeUrl(e.target.value)}
                  placeholder="https://leetcode.com/u/..."
                />
                <Input
                  label="Topic"
                  required
                  value={codeTopic}
                  onChange={(e) => setCodeTopic(e.target.value)}
                  placeholder="Dynamic Programming / Trees"
                />
                <Input
                  label="Problem Title"
                  required
                  value={codeTitle}
                  onChange={(e) => setCodeTitle(e.target.value)}
                  placeholder="Longest Increasing Subsequence"
                />
                <select
                  aria-label="Problem difficulty"
                  value={codeDiff}
                  onChange={(e) => setCodeDiff(e.target.value as "easy" | "medium" | "hard")}
                  className="w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-ink"
                >
                  <option value="easy">Easy</option>
                  <option value="medium">Medium</option>
                  <option value="hard">Hard</option>
                </select>
                <Button type="submit" className="w-full">
                  <Plus className="h-4 w-4" /> Log Solved Problem
                </Button>
              </form>
            </Card>
            <Card className="lg:col-span-2 space-y-3">
              <h2 className="font-serif text-xl font-semibold text-ink">
                Solved Problems ({codingLogs.length})
              </h2>
              {codingLogs.length === 0 ? (
                <p className="text-sm text-muted">No coding problems logged yet.</p>
              ) : (
                <div className="space-y-2">
                  {codingLogs.map((log) => (
                    <div key={log.id} className="flex items-center justify-between rounded-lg border border-border p-3 text-xs">
                      <div>
                        <p className="font-medium text-ink">
                          {log.problem_title} · <span className="text-primary">{log.topic}</span>
                        </p>
                        <p className="text-muted">
                          {log.platform} · {new Date(log.solved_at).toLocaleDateString()}
                        </p>
                      </div>
                      <Badge tone={log.difficulty === "hard" ? "danger" : "primary"}>
                        {log.difficulty}
                      </Badge>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        ) : tab === "interviews" ? (
          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="space-y-4">
              <h2 className="font-serif text-xl font-semibold text-ink">
                Interview &amp; Mock Tracker ({interviews.length})
              </h2>
              <form onSubmit={(e) => void handleAddInterview(e)} className="space-y-3 rounded-lg border border-border bg-surface p-3">
                <div className="grid gap-2 sm:grid-cols-2">
                  <Input
                    label="Company"
                    required
                    value={intCompany}
                    onChange={(e) => setIntCompany(e.target.value)}
                  />
                  <Input
                    label="Role"
                    required
                    value={intRole}
                    onChange={(e) => setIntRole(e.target.value)}
                  />
                  <select
                    aria-label="Interview type"
                    value={intType}
                    onChange={(e) => setIntType(e.target.value as "technical" | "hr" | "mock")}
                    className="rounded-lg border border-border bg-bg px-3 py-2 text-sm text-ink"
                  >
                    <option value="technical">Technical</option>
                    <option value="hr">HR</option>
                    <option value="mock">Mock</option>
                  </select>
                  <Input
                    label="Date"
                    type="date"
                    value={intDate}
                    onChange={(e) => setIntDate(e.target.value)}
                  />
                </div>
                <Input
                  label="Outcome / Status"
                  value={intOutcome}
                  onChange={(e) => setIntOutcome(e.target.value)}
                  placeholder="scheduled / passed / feedback_received"
                />
                <Textarea
                  label="Notes & Feedback"
                  rows={2}
                  value={intNotes}
                  onChange={(e) => setIntNotes(e.target.value)}
                />
                <Button type="submit">Log Interview</Button>
              </form>
              <div className="space-y-2">
                {interviews.map((ir) => (
                  <div key={ir.id} className="rounded-lg border border-border p-3 text-xs space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-medium text-ink">
                        {ir.company} · {ir.role}
                      </span>
                      <Badge tone="primary">{ir.interview_type} · {ir.outcome}</Badge>
                    </div>
                    {ir.notes ? <p className="text-muted">{ir.notes}</p> : null}
                  </div>
                ))}
              </div>
            </Card>

            <Card className="space-y-3">
              <h2 className="font-serif text-xl font-semibold text-ink">
                Discipline Interview &amp; Case Practice
              </h2>
              <div className="space-y-3 max-h-[540px] overflow-y-auto pr-1">
                {prompts.map((pr) => (
                  <div key={pr.id} className="rounded-lg border border-border bg-surface p-3 space-y-1 text-xs">
                    <div className="flex items-center justify-between">
                      <Badge tone="primary">{pr.prompt_type}</Badge>
                      <span className="text-muted">{pr.discipline_name}</span>
                    </div>
                    <p className="font-medium text-ink">{pr.prompt}</p>
                    <p className="text-muted">{pr.guidance}</p>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        ) : tab === "companies" ? (
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="lg:col-span-2 grid gap-4 md:grid-cols-2">
              {companies.map((c) => (
                <Card key={c.id} className="space-y-3">
                  <div className="flex items-center gap-2">
                    <Building2 className="h-4 w-4 text-primary" />
                    <h2 className="font-serif text-xl font-semibold text-ink">{c.name}</h2>
                  </div>
                  <p className="text-xs font-medium text-primary">{c.industry}</p>
                  <p className="text-xs text-muted">
                    <strong>Eligibility:</strong> {c.eligibility_criteria}
                  </p>
                  <div className="text-xs space-y-1">
                    <p className="font-medium text-ink">Selection Process:</p>
                    <ul className="list-disc pl-4 text-muted space-y-0.5">
                      {c.selection_process.map((step) => (
                        <li key={step}>{step}</li>
                      ))}
                    </ul>
                  </div>
                  <div className="text-xs space-y-1">
                    <p className="font-medium text-ink">Prep Checklist:</p>
                    <ul className="list-disc pl-4 text-muted space-y-0.5">
                      {c.prep_checklist.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>
                  </div>
                </Card>
              ))}
            </div>
            <Card className="space-y-3">
              <h2 className="font-serif text-xl font-semibold text-ink">My Prep Tasks</h2>
              <form onSubmit={(e) => void handleAddPrepTask(e)} className="flex gap-2">
                <input
                  required
                  value={prepTitle}
                  onChange={(e) => setPrepTitle(e.target.value)}
                  placeholder="Add company prep task..."
                  className="flex-1 rounded-lg border border-border bg-bg px-3 py-2 text-sm text-ink"
                />
                <Button type="submit">Add</Button>
              </form>
              <ul className="space-y-2 text-xs">
                {prepTasks.map((pt) => (
                  <li key={pt.id} className="flex items-center justify-between rounded-lg border border-border p-2.5">
                    <label className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        checked={pt.status === "completed"}
                        onChange={() => void handleTogglePrepTask(pt)}
                      />
                      <span className={pt.status === "completed" ? "line-through text-muted" : "text-ink"}>
                        {pt.title}
                      </span>
                    </label>
                    <Badge tone={pt.status === "completed" ? "primary" : "neutral"}>{pt.status}</Badge>
                  </li>
                ))}
              </ul>
            </Card>
          </div>
        ) : tab === "analytics" ? (
          analytics ? (
            <div className="space-y-6">
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                <Card className="bg-surface">
                  <p className="text-xs font-medium uppercase text-muted">Tests Completed</p>
                  <p className="mt-2 font-serif text-3xl font-semibold text-ink">
                    {analytics.total_tests_completed}
                  </p>
                </Card>
                <Card className="bg-surface">
                  <p className="text-xs font-medium uppercase text-muted">Average Score</p>
                  <p className="mt-2 font-serif text-3xl font-semibold text-primary">
                    {analytics.average_score}%
                  </p>
                  <p className="text-xs text-muted">Best: {analytics.best_score}%</p>
                </Card>
                <Card className="bg-surface">
                  <p className="text-xs font-medium uppercase text-muted">Coding Solved</p>
                  <p className="mt-2 font-serif text-3xl font-semibold text-ink">
                    {analytics.coding_problems_solved}
                  </p>
                </Card>
                <Card className="bg-surface">
                  <p className="text-xs font-medium uppercase text-muted">Interviews &amp; Prep</p>
                  <p className="mt-2 font-serif text-3xl font-semibold text-ink">
                    {analytics.interviews_logged} / {analytics.prep_tasks_completed}
                  </p>
                  <p className="text-xs text-muted">Interviews / Prep done</p>
                </Card>
              </div>
              <Card className="space-y-3">
                <div className="flex items-center gap-2">
                  <BarChart3 className="h-5 w-5 text-primary" />
                  <h2 className="font-serif text-xl font-semibold text-ink">Topic-Wise Accuracy</h2>
                </div>
                {analytics.topic_accuracy.length === 0 ? (
                  <p className="text-sm text-muted">Complete a practice test to view topic accuracy.</p>
                ) : (
                  <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                    {analytics.topic_accuracy.map((ta) => (
                      <div key={ta.topic} className="rounded-lg border border-border bg-surface p-3 text-xs">
                        <div className="flex items-center justify-between">
                          <span className="font-medium text-ink">{ta.topic}</span>
                          <Badge tone="primary">{ta.accuracy_percent}%</Badge>
                        </div>
                        <p className="mt-1 text-muted">
                          {ta.correct}/{ta.total} correct
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </Card>
            </div>
          ) : null
        ) : tab === "ecosystem" ? (
          <div className="space-y-6">
            <Card className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="font-serif text-xl font-semibold text-ink">
                    Rule-Based Resume Quality Analyzer
                  </h2>
                  <p className="text-xs text-muted">
                    Deterministic evaluation of structure, action verbs, quantified metrics, and verified CAMPUS 360 backing.
                  </p>
                </div>
                {resumeQuality ? (
                  <Badge tone={resumeQuality.overall_score >= 70 ? "primary" : "warning"}>
                    Score: {resumeQuality.overall_score}/100
                  </Badge>
                ) : null}
              </div>
              {resumeQuality ? (
                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {resumeQuality.rules.map((r) => (
                    <div key={r.rule} className="rounded-lg border border-border bg-surface p-3 text-xs space-y-1">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-ink">{r.rule}</span>
                        <Badge tone={r.passed ? "primary" : "warning"}>
                          {r.score}/{r.max_score}
                        </Badge>
                      </div>
                      <p className="text-muted">{r.explanation}</p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-muted">Save a resume profile to inspect rule-based quality checks.</p>
              )}
            </Card>

            <div className="grid gap-6 lg:grid-cols-2">
              <Card className="space-y-4">
                <h2 className="font-serif text-xl font-semibold text-ink">Mock Interview Scheduler</h2>
                <form
                  onSubmit={async (e) => {
                    e.preventDefault();
                    try {
                      await apiRequest("/api/v1/placement/mock-interviews", {
                        method: "POST",
                        body: JSON.stringify({
                          role_target: mockRole,
                          interviewer_name: mockInterviewer,
                          scheduled_at: mockDate ? new Date(mockDate).toISOString() : new Date(Date.now() + 86400000).toISOString(),
                        }),
                      });
                      setMockRole("");
                      setNotice("Mock interview scheduled.");
                      await loadAll();
                    } catch (err) {
                      setError(err instanceof ApiError ? err.message : "Could not schedule mock interview.");
                    }
                  }}
                  className="grid gap-2 sm:grid-cols-2"
                >
                  <Input label="Target Role" required value={mockRole} onChange={(e) => setMockRole(e.target.value)} />
                  <Input label="Interviewer / Peer" required value={mockInterviewer} onChange={(e) => setMockInterviewer(e.target.value)} />
                  <Input label="Date & Time" type="datetime-local" value={mockDate} onChange={(e) => setMockDate(e.target.value)} />
                  <div className="flex items-end">
                    <Button type="submit" className="w-full">Schedule Mock Interview</Button>
                  </div>
                </form>
                <div className="space-y-2 text-xs">
                  {mockSessions.map((ms) => (
                    <div key={ms.id} className="flex items-center justify-between rounded-lg border border-border p-2.5">
                      <div>
                        <p className="font-semibold text-ink">{ms.role_target} · {ms.interviewer_name}</p>
                        <p className="text-muted">{new Date(ms.scheduled_at).toLocaleString()}</p>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge tone={ms.status === "completed" ? "primary" : "warning"}>{ms.status}</Badge>
                        {ms.status === "scheduled" && (
                          <Button
                            type="button"
                            variant="secondary"
                            className="px-2.5 py-1 text-xs"
                            onClick={async () => {
                              await apiRequest(`/api/v1/placement/mock-interviews/${ms.id}`, {
                                method: "PATCH",
                                body: JSON.stringify({ status: "completed", rating: 4 }),
                              });
                              await loadAll();
                            }}
                          >
                            Mark Done
                          </Button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </Card>

              <Card className="space-y-4">
                <h2 className="font-serif text-xl font-semibold text-ink">Interview Experience Repository</h2>
                <form
                  onSubmit={async (e) => {
                    e.preventDefault();
                    try {
                      await apiRequest("/api/v1/placement/interview-experiences", {
                        method: "POST",
                        body: JSON.stringify({
                          company_name: expCompany,
                          role: expRole,
                          experience_summary: expSummary,
                        }),
                      });
                      setExpCompany("");
                      setExpRole("");
                      setExpSummary("");
                      setNotice("Interview experience shared.");
                      await loadAll();
                    } catch (err) {
                      setError(err instanceof ApiError ? err.message : "Could not share experience.");
                    }
                  }}
                  className="space-y-2"
                >
                  <div className="grid gap-2 sm:grid-cols-2">
                    <Input label="Company" required value={expCompany} onChange={(e) => setExpCompany(e.target.value)} />
                    <Input label="Role" required value={expRole} onChange={(e) => setExpRole(e.target.value)} />
                  </div>
                  <Textarea
                    label="Rounds & Questions Asked"
                    required
                    minLength={15}
                    rows={2}
                    value={expSummary}
                    onChange={(e) => setExpSummary(e.target.value)}
                  />
                  <Button type="submit">Share Experience</Button>
                </form>
                <div className="max-h-56 space-y-2 overflow-y-auto text-xs">
                  {experiences.map((ex) => (
                    <div key={ex.id} className="rounded-lg border border-border bg-surface p-2.5 space-y-1">
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-ink">{ex.company_name} · {ex.role}</span>
                        <Badge tone="neutral">{ex.outcome}</Badge>
                      </div>
                      <p className="text-muted">{ex.experience_summary}</p>
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          </div>
        ) : (
          <div className="grid gap-6 lg:grid-cols-2">
            <Card className="space-y-4">
              <div className="flex items-center gap-2">
                <FileText className="h-5 w-5 text-primary" />
                <h2 className="font-serif text-xl font-semibold text-ink">
                  Evidence-Backed Resume Builder
                </h2>
              </div>
              <form onSubmit={(e) => void handleSaveResume(e)} className="space-y-3">
                <Input label="Headline" value={headline} onChange={(e) => setHeadline(e.target.value)} />
                <Textarea label="Career summary" rows={3} value={summary} onChange={(e) => setSummary(e.target.value)} />
                <Button type="submit">Save Resume</Button>
              </form>
              {resume ? (
                <div className="space-y-2 border-t border-border pt-3 text-xs">
                  <p className="font-medium text-ink">
                    Verified skills ({resume.verified_skills.length}):
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {resume.verified_skills.map((s) => (
                      <Badge key={s.skill_name} tone="primary">
                        {s.skill_name} (L{s.effective_level})
                      </Badge>
                    ))}
                  </div>
                  <p className="font-medium text-ink pt-1">
                    Verified portfolio projects ({resume.verified_projects.length}):
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {resume.verified_projects.map((p) => (
                      <Badge key={p.title} tone="neutral">
                        {p.title}
                      </Badge>
                    ))}
                  </div>
                </div>
              ) : null}
            </Card>

            <Card className="space-y-4">
              <div className="flex items-center gap-2">
                <Sparkles className="h-5 w-5 text-primary" />
                <h2 className="font-serif text-xl font-semibold text-ink">
                  Deterministic JD Competency Matcher
                </h2>
              </div>
              <form onSubmit={(e) => void handleJdMatch(e)} className="space-y-3">
                <Textarea
                  label="Paste job or internship description"
                  required
                  minLength={20}
                  rows={4}
                  placeholder="Paste required skills, responsibilities, and tools..."
                  value={jdText}
                  onChange={(e) => setJdText(e.target.value)}
                />
                <Button type="submit">Match Against Verified Skills</Button>
              </form>
              {jdResult ? (
                <div className="space-y-2 rounded-lg border border-border bg-surface p-3 text-xs">
                  <p className="font-serif text-lg font-semibold text-primary">
                    Competency overlap: {jdResult.match_ratio_percent}%
                  </p>
                  <p className="text-muted">{jdResult.disclaimer}</p>
                  <div className="flex flex-wrap gap-1.5">
                    {jdResult.matched_skills.map((m) => (
                      <Badge key={m.skill_name} tone="primary">Met: {m.skill_name}</Badge>
                    ))}
                    {jdResult.missing_skills.map((m) => (
                      <Badge key={m.skill_name} tone="warning">Gap: {m.skill_name}</Badge>
                    ))}
                  </div>
                </div>
              ) : null}
            </Card>

            <Card className="lg:col-span-2 space-y-4">
              <div className="flex items-center gap-2">
                <Briefcase className="h-5 w-5 text-primary" />
                <h2 className="font-serif text-xl font-semibold text-ink">Application Tracker</h2>
              </div>
              <form onSubmit={(e) => void handleAddApp(e)} className="grid gap-2 sm:grid-cols-3">
                <Input label="Company" required value={company} onChange={(e) => setCompany(e.target.value)} />
                <Input label="Role" required value={roleTitle} onChange={(e) => setRoleTitle(e.target.value)} />
                <div className="flex items-end">
                  <Button type="submit" className="w-full">
                    <Plus className="h-4 w-4" />
                    Track
                  </Button>
                </div>
              </form>
              <ul className="space-y-2 text-sm">
                {apps.map((a) => (
                  <li key={a.id} className="flex items-center justify-between rounded-lg border border-border px-3 py-2">
                    <span>
                      <strong>{a.company_name}</strong> · {a.role_title}{" "}
                      <Badge tone="neutral">{a.status}</Badge>
                    </span>
                    <button
                      type="button"
                      onClick={() => void handleDeleteApp(a.id)}
                      aria-label={`Delete ${a.company_name}`}
                      className="text-muted hover:text-danger"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </li>
                ))}
              </ul>
            </Card>
          </div>
        )}
      </div>

      {/* Mock Test Modal */}
      <Modal
        open={Boolean(activeSet)}
        title={activeSet?.title || "Practice Test"}
        onClose={() => {
          setActiveSet(null);
          setActiveAttemptId(null);
          setTestResult(null);
        }}
      >
        {activeSet ? (
          testResult ? (
            <div className="space-y-4 max-h-[70vh] overflow-y-auto pr-1 text-sm">
              <div className="rounded-lg border border-primary/30 bg-primary-soft p-3">
                <p className="font-serif text-xl font-semibold text-primary">
                  Score: {testResult.score}% ({testResult.correct_count}/{testResult.total_questions})
                </p>
              </div>
              {testResult.feedback.map((fb) => (
                <div key={fb.question_id} className="rounded-lg border border-border p-3 space-y-1 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-muted">Q{fb.order_index} · {fb.topic}</span>
                    <Badge tone={fb.is_correct ? "primary" : "danger"}>
                      {fb.is_correct ? "Correct" : "Incorrect"}
                    </Badge>
                  </div>
                  <p className="font-medium text-ink">{fb.question}</p>
                  <p className="text-muted">{fb.explanation}</p>
                </div>
              ))}
            </div>
          ) : (
            <form onSubmit={(e) => void handleSubmitTest(e)} className="space-y-4 max-h-[70vh] overflow-y-auto pr-1">
              {activeSet.questions.map((q) => (
                <div key={q.id} className="rounded-lg border border-border p-3 space-y-2 text-sm">
                  <p className="font-medium text-ink">
                    {q.order_index}. {q.question}
                  </p>
                  <div className="space-y-1.5">
                    {q.options.map((opt, idx) => (
                      <label key={idx} className="flex items-center gap-2 text-xs text-ink">
                        <input
                          type="radio"
                          name={`q-${q.id}`}
                          required
                          checked={answers[q.id] === idx}
                          onChange={() => setAnswers((prev) => ({ ...prev, [q.id]: idx }))}
                        />
                        <span>{opt}</span>
                      </label>
                    ))}
                  </div>
                </div>
              ))}
              <div className="flex justify-end gap-2">
                <Button type="button" variant="secondary" onClick={() => setActiveSet(null)}>
                  Cancel
                </Button>
                <Button type="submit" loading={submittingTest}>
                  Submit Test
                </Button>
              </div>
            </form>
          )
        ) : null}
      </Modal>
    </AppShell>
  );
}
