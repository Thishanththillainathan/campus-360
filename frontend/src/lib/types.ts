export interface User {
  id: string;
  email: string;
  full_name: string;
  role?: string;
  is_active: boolean;
  email_verified?: boolean;
  onboarding_completed: boolean;
  created_at: string;
}

export interface SpecializationNode {
  id: string;
  department_id: string;
  slug: string;
  name: string;
}

export interface DepartmentNode {
  id: string;
  discipline_id: string;
  slug: string;
  name: string;
  institution_variation: string | null;
  specializations: SpecializationNode[];
}

export interface QualificationNode {
  id: string;
  discipline_id: string;
  slug: string;
  name: string;
  level_type: string;
  duration_years: number;
  pathway_type: string;
}

export interface DisciplineAliasNode {
  id: string;
  discipline_id: string;
  alias_name: string;
  country_code: string;
  system_tag: string;
}

export interface DomainFieldNode {
  id: string;
  domain_id: string;
  slug: string;
  name: string;
  description: string;
  sort_order: number;
  discipline_slugs: string[];
}

export interface DisciplineNode {
  id: string;
  domain_id: string;
  field_id?: string | null;
  slug: string;
  name: string;
  description: string;
  qualifications: QualificationNode[];
  departments: DepartmentNode[];
  aliases?: DisciplineAliasNode[];
}

export interface EducationDomainTree {
  id: string;
  slug: string;
  name: string;
  description: string;
  pathway_type: string;
  taxonomy_version: string;
  fields?: DomainFieldNode[];
  disciplines: DisciplineNode[];
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface StudentProfile {
  id: string;
  user_id: string;
  full_name: string;
  email: string;
  college: string | null;
  degree: string | null;
  department: string | null;
  domain_id: string | null;
  discipline_id: string | null;
  qualification_id: string | null;
  department_id: string | null;
  specialization_id: string | null;
  pathway_type: string;
  academic_year: number | null;
  semester: number | null;
  target_career_slug: string | null;
  weekly_hours: number;
  career_goals: string | null;
  interests: string | null;
  onboarding_completed: boolean;
  updated_at: string;
}

export interface ProfileUpdatePayload {
  full_name?: string | null;
  college?: string | null;
  degree?: string | null;
  department?: string | null;
  domain_id?: string | null;
  discipline_id?: string | null;
  qualification_id?: string | null;
  department_id?: string | null;
  specialization_id?: string | null;
  pathway_type?: "academic" | "vocational" | "certification";
  academic_year?: number | null;
  semester?: number | null;
  target_career_slug?: string | null;
  weekly_hours: number;
  career_goals?: string | null;
  interests?: string | null;
  onboarding_completed?: boolean;
}

export interface CareerSummary {
  slug: string;
  title: string;
  description: string;
  target_role_summary: string;
  framework_version: string;
  skill_count: number;
}

export interface StudentSkillState {
  skill_slug: string;
  skill_name: string;
  category: string;
  description: string;
  required_level: number;
  importance_weight: number;
  claimed_level: number;
  effective_level: number;
  confidence: number;
  confidence_tier: string;
  best_quiz_score: number | null;
  has_project_url: boolean;
  has_completed_task: boolean;
  is_locked: boolean;
  lock_reason: string | null;
}

export interface EvidenceItem {
  id: string;
  skill_slug: string;
  skill_name: string;
  evidence_type: string;
  title: string | null;
  url: string | null;
  notes: string | null;
  is_demo: boolean;
  created_at: string;
}

export interface QuizQuestionPublic {
  id: string;
  order_index: number;
  prompt: string;
  options: string[];
}

export interface QuizAttemptSummary {
  id: string;
  score_percent: number;
  correct_count: number;
  total_questions: number;
  passed: boolean;
  created_at: string;
}

export interface SkillQuizPayload {
  skill_slug: string;
  skill_name: string;
  passing_threshold: number;
  questions: QuizQuestionPublic[];
  recent_attempts: QuizAttemptSummary[];
}

export interface QuizQuestionFeedback {
  order_index: number;
  prompt: string;
  selected_index: number;
  correct_index: number;
  is_correct: boolean;
  explanation: string;
}

export interface RecalculationDiff {
  claimed_before: number;
  claimed_after: number;
  evidenced_before: number;
  evidenced_after: number;
  evidenced_delta: number;
  newly_unlocked_skills: string[];
  reordered_top_priorities: string[];
  summary: string;
}

export interface QuizSubmitResponse {
  attempt: QuizAttemptSummary;
  feedback: QuizQuestionFeedback[];
  diff: RecalculationDiff | null;
}

export interface SkillEvaluation {
  skill_slug: string;
  skill_name: string;
  category: string;
  required_level: number;
  importance_weight: number;
  claimed_level: number;
  effective_level: number;
  confidence: number;
  confidence_tier: string;
  quiz_cap: number | null;
  best_quiz_score: number | null;
  has_completed_task: boolean;
  has_project_url: boolean;
  gap: number;
  dependents_count: number;
  priority_score: number;
  status: "met" | "partial" | "missing";
  is_locked: boolean;
  unmet_prerequisites: string[];
  lock_reason: string | null;
  explanation: string;
  estimated_effort_hours: number;
}

export interface GapAnalysis {
  career_slug: string;
  career_title: string;
  claimed_coverage: number;
  evidenced_coverage: number;
  coverage_gap: number;
  met_count: number;
  partial_count: number;
  missing_count: number;
  locked_count: number;
  skills: SkillEvaluation[];
  prioritized_gaps: SkillEvaluation[];
  disclaimer: string;
}

export interface RoadmapTaskItem {
  id: string;
  learning_task_id: string;
  skill_slug: string;
  skill_name: string;
  title: string;
  task_type: string;
  description: string;
  resource_url: string;
  estimated_hours: number;
  priority_score: number;
  is_completed: boolean;
  completed_at: string | null;
  is_locked: boolean;
  lock_reason: string | null;
}

export interface RoadmapStageItem {
  id: string;
  stage_number: number;
  title: string;
  depth: number;
  tasks: RoadmapTaskItem[];
}

export interface RoadmapResponse {
  career_slug: string;
  career_title: string;
  claimed_coverage: number;
  evidenced_coverage: number;
  total_tasks: number;
  completed_tasks: number;
  stages: RoadmapStageItem[];
}

export interface ProgressSnapshot {
  id: string;
  claimed_coverage: number;
  evidenced_coverage: number;
  event_type: string;
  event_summary: string;
  diff_json: RecalculationDiff | null;
  created_at: string;
}

export interface PlannerTaskItem {
  id: string;
  roadmap_task_id: string | null;
  roadmap_task_title: string | null;
  category_id?: string | null;
  category_name?: string | null;
  task_kind?: string;
  subject?: string | null;
  title: string;
  notes: string | null;
  due_date: string | null;
  priority: "low" | "medium" | "high";
  status: "todo" | "in_progress" | "done";
  created_at: string;
  updated_at: string;
}

export const CAREER_OPTIONS = [
  {
    slug: "embedded-systems-engineer",
    title: "Embedded Systems Engineer",
    summary: "Firmware, RTOS, microcontrollers, hardware buses, and safety-critical debugging.",
  },
  {
    slug: "full-stack-web-developer",
    title: "Full-Stack Web Developer",
    summary: "TypeScript, React, REST APIs, relational databases, authentication, and deployment.",
  },
  {
    slug: "data-analyst",
    title: "Data Analyst",
    summary: "SQL, Python data wrangling, statistics, experimentation, and executive visualization.",
  },
] as const;

// --- Semi-Final Modules Types ---

export interface PassportSkillItem {
  skill_id: string;
  skill_slug: string;
  skill_name: string;
  category: string;
  competency_level: number;
  source: string;
  confidence: number;
  is_verified: boolean;
  updated_at: string;
}

export interface CertificateItem {
  id: string;
  title: string;
  issuer: string;
  issue_date: string | null;
  credential_id: string | null;
  file_url: string | null;
  verification_status: string;
  created_at: string;
}

export interface PassportEvidenceItem {
  id: string;
  evidence_id: string;
  skill_slug: string;
  skill_name: string;
  evidence_type: string;
  title: string | null;
  url: string | null;
  created_at: string;
}

export interface PassportProjectSummary {
  id: string;
  title: string;
  category: string;
  github_url: string | null;
  demo_url: string | null;
  skills: string[];
  approved_evidence_count: number;
  pending_evidence_count: number;
}

export interface PassportAchievementSummary {
  slug: string;
  name: string;
  description: string;
  category: string;
  points: number;
  earned_at: string;
}

export interface PassportAnalytics {
  total_skills_assessed: number;
  verified_skills_count: number;
  competency_distribution: Record<string, number>;
  projects_completed: number;
  certificates_earned: number;
  achievements_earned: number;
  total_points: number;
  current_streak: number;
}

export interface SkillPassportData {
  id?: string;
  user_id?: string;
  full_name: string;
  email?: string | null;
  slug: string;
  visibility: "public" | "private";
  headline: string;
  summary: string;
  avatar_url: string | null;
  university: string | null;
  department: string | null;
  academic_year: number | null;
  career_interests: string | null;
  technical_interests: string | null;
  skills: PassportSkillItem[];
  certificates: CertificateItem[];
  evidence: PassportEvidenceItem[];
  projects: PassportProjectSummary[];
  achievements: PassportAchievementSummary[];
  analytics: PassportAnalytics;
  updated_at: string;
}

export interface OpportunityItem {
  id: string;
  title: string;
  type: string;
  organizer: string;
  description: string;
  eligibility: string;
  location: string;
  application_url: string;
  deadline: string | null;
  status: string;
  is_expired: boolean;
  is_bookmarked: boolean;
  my_application_id: string | null;
  my_application_status: string | null;
  created_at: string;
  updated_at: string;
}

export interface OpportunityApplicationItem {
  id: string;
  opportunity_id: string;
  opportunity_title: string;
  opportunity_type: string;
  organizer: string;
  deadline: string | null;
  application_url: string;
  status: string;
  applied_at: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface StudentProjectSkillItem {
  skill_id: string;
  skill_slug: string;
  skill_name: string;
  category: string;
  proficiency_note: string | null;
  verification_state: string;
}

export interface StudentProjectEvidenceItem {
  id: string;
  project_id: string;
  evidence_url: string;
  evidence_type: string;
  description: string | null;
  status: string;
  reviews: Array<{
    id: string;
    reviewer_id: string | null;
    reviewer_name: string | null;
    status: string;
    remarks: string;
    reviewed_at: string;
  }>;
  created_at: string;
  updated_at: string;
}

export interface StudentProjectItem {
  id: string;
  user_id: string;
  title: string;
  description: string;
  category: string;
  technologies: string[];
  start_date: string | null;
  completion_date: string | null;
  github_url: string | null;
  demo_url: string | null;
  skills: StudentProjectSkillItem[];
  evidence: StudentProjectEvidenceItem[];
  created_at: string;
  updated_at: string;
}

export interface AchievementItem {
  id: string;
  slug: string;
  name: string;
  description: string;
  category: string;
  criteria_type: string;
  criteria_threshold: number;
  points: number;
  badge_icon: string;
  earned: boolean;
  earned_at: string | null;
}

export interface MyAchievementsData {
  total_points: number;
  leaderboard_opt_in: boolean;
  current_streak: number;
  longest_streak: number;
  last_activity_date: string | null;
  earned_achievements: AchievementItem[];
  available_achievements: AchievementItem[];
  point_history: Array<{
    id: string;
    points: number;
    reason: string;
    reference_type: string | null;
    reference_id: string | null;
    created_at: string;
  }>;
}

export interface LeaderboardData {
  scope: string;
  my_rank: number | null;
  my_points: number;
  leaderboard_opt_in: boolean;
  entries: Array<{
    rank: number;
    user_id: string;
    full_name: string;
    college: string | null;
    total_points: number;
    badges_count: number;
    current_streak: number;
    is_current_user: boolean;
  }>;
}

export interface StudentEventItem {
  id: string;
  title: string;
  event_type: "academic" | "class" | "exam" | "workshop" | "personal";
  start_at: string;
  end_at: string | null;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export interface LearningGoalItem {
  id: string;
  title: string;
  goal_period: "weekly" | "monthly" | "milestone";
  target_date: string | null;
  status: "active" | "completed" | "paused";
  progress: number;
  created_at: string;
  updated_at: string;
}

export interface TeamItem {
  id: string;
  owner_id: string;
  owner_name: string;
  name: string;
  description: string;
  category: string;
  project_id: string | null;
  max_members: number;
  visibility: string;
  member_count: number;
  is_member: boolean;
  is_owner: boolean;
  my_request_status: string | null;
  required_skills: Array<{ skill_id: string; skill_slug: string; skill_name: string }>;
  members: Array<{
    id: string;
    user_id: string;
    full_name: string;
    role: string;
    responsibilities: string | null;
    joined_at: string;
  }>;
  created_at: string;
  updated_at: string;
}

export interface PeerMentorItem {
  id: string;
  user_id: string;
  full_name: string;
  role: string;
  headline: string;
  bio: string;
  experience: string | null;
  interests: string | null;
  availability_note: string;
  is_accepting_requests: boolean;
  is_peer_mentor: boolean;
  status: string;
  skills: Array<{ skill_id: string; skill_slug: string; skill_name: string }>;
  average_rating: number | null;
  completed_sessions: number;
}
