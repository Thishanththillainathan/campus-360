import "@testing-library/jest-dom/vitest";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "../lib/auth";
import { setStoredToken } from "../lib/api";
import { LocaleProvider } from "../lib/locale";
import { AchievementCenter } from "../modules/achievements/AchievementCenter";
import { MentorshipHub } from "../modules/mentorship/MentorshipHub";
import { OpportunityHub } from "../modules/opportunities/OpportunityHub";
import { PassportPage } from "../modules/passport/PassportPage";
import { TeamsPage } from "../modules/teams/TeamsPage";

describe("Semi-final eight modules UI suites", () => {
  beforeEach(() => {
    setStoredToken("fake.token");
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/auth/me")) {
        return new Response(
          JSON.stringify({
            id: "u1",
            email: "aarav@campus360.in",
            full_name: "Aarav Sharma",
            role: "student",
            is_active: true,
            onboarding_completed: true,
            created_at: "2026-12-11T00:00:00Z",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/profile")) {
        return new Response(
          JSON.stringify({
            id: "p1",
            user_id: "u1",
            full_name: "Aarav Sharma",
            email: "aarav@campus360.in",
            college: "NIT Trichy",
            degree: "B.Tech",
            department: "ECE",
            academic_year: 3,
            semester: 5,
            target_career_slug: "embedded-systems-engineer",
            weekly_hours: 10,
            onboarding_completed: true,
            updated_at: "2026-12-11T00:00:00Z",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/passport/me/skills")) {
        return new Response(
          JSON.stringify({
            skills: [],
            improvement_history: [],
            available_evidence: [],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/passport/me")) {
        return new Response(
          JSON.stringify({
            id: "pass-1",
            user_id: "u1",
            full_name: "Aarav Sharma",
            slug: "aarav-sharma-1234",
            visibility: "public",
            headline: "Embedded & Web Systems Student",
            summary: "Focused on deterministic firmware.",
            avatar_url: null,
            university: "NIT Trichy",
            department: "ECE",
            academic_year: 3,
            career_interests: "Embedded Systems",
            technical_interests: "C, React",
            skills: [
              {
                skill_id: "s1",
                skill_slug: "c-programming",
                skill_name: "C Programming",
                category: "Embedded",
                competency_level: 4,
                source: "verified_quiz",
                confidence: 1.0,
                is_verified: true,
                updated_at: "2026-12-11T00:00:00Z",
              },
            ],
            certificates: [],
            evidence: [],
            projects: [],
            achievements: [],
            analytics: {
              total_skills_assessed: 1,
              verified_skills_count: 1,
              competency_distribution: { level_4: 1 },
              projects_completed: 0,
              certificates_earned: 0,
              achievements_earned: 0,
              total_points: 50,
              current_streak: 2,
            },
            updated_at: "2026-12-11T00:00:00Z",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/opportunities/bookmarks") || url.includes("/opportunities/my-applications")) {
        return new Response(JSON.stringify([]), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      if (url.includes("/opportunities")) {
        return new Response(
          JSON.stringify([
            {
              id: "opp-1",
              title: "Summer Embedded Internship",
              type: "internship",
              organizer: "Bosch",
              description: "Automotive firmware engineering.",
              eligibility: "ECE/CSE 3rd year",
              location: "Bengaluru",
              application_url: "https://careers.bosch.com",
              deadline: "2027-01-15",
              status: "active",
              is_expired: false,
              is_bookmarked: false,
              my_application_id: null,
              my_application_status: null,
              created_at: "2026-12-11T00:00:00Z",
              updated_at: "2026-12-11T00:00:00Z",
            },
          ]),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/achievements/me")) {
        return new Response(
          JSON.stringify({
            total_points: 125,
            leaderboard_opt_in: true,
            current_streak: 3,
            longest_streak: 5,
            last_activity_date: "2026-12-17",
            earned_achievements: [
              {
                id: "a1",
                slug: "first-assessment",
                name: "First Assessment Completed",
                description: "Completed your first assessment.",
                category: "assessment",
                criteria_type: "assessments_completed",
                criteria_threshold: 1,
                points: 50,
                badge_icon: "award",
                earned: true,
                earned_at: "2026-12-17T00:00:00Z",
              },
            ],
            available_achievements: [],
            point_history: [],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/leaderboard")) {
        return new Response(
          JSON.stringify({
            scope: "overall",
            my_rank: 1,
            my_points: 125,
            leaderboard_opt_in: true,
            entries: [
              {
                rank: 1,
                user_id: "u1",
                full_name: "Aarav Sharma",
                college: "NIT Trichy",
                total_points: 125,
                badges_count: 1,
                current_streak: 3,
                is_current_user: true,
              },
            ],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/teams")) {
        return new Response(
          JSON.stringify([
            {
              id: "t1",
              owner_id: "u1",
              owner_name: "Aarav Sharma",
              name: "Firmware Telemetry Squad",
              description: "Building CAN bus diagnostics.",
              category: "hardware",
              project_id: null,
              max_members: 4,
              visibility: "public",
              member_count: 1,
              is_member: true,
              is_owner: true,
              my_request_status: null,
              required_skills: [{ skill_id: "s1", skill_slug: "c-programming", skill_name: "C Programming" }],
              members: [
                {
                  id: "m1",
                  user_id: "u1",
                  full_name: "Aarav Sharma",
                  role: "owner",
                  responsibilities: "Team lead",
                  joined_at: "2026-12-17T00:00:00Z",
                },
              ],
              created_at: "2026-12-17T00:00:00Z",
              updated_at: "2026-12-17T00:00:00Z",
            },
          ]),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/mentorship/mentors")) {
        return new Response(
          JSON.stringify([
            {
              id: "mp1",
              user_id: "u2",
              full_name: "Priya Nair",
              role: "student",
              headline: "Embedded Linux Peer Mentor",
              bio: "Guides RTOS and C drivers.",
              experience: "Bosch Intern",
              interests: "Firmware",
              availability_note: "Weekends",
              is_accepting_requests: true,
              is_peer_mentor: true,
              status: "active",
              skills: [{ skill_id: "s1", skill_slug: "c-programming", skill_name: "C Programming" }],
              average_rating: 5.0,
              completed_sessions: 2,
            },
          ]),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(JSON.stringify([]), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    });
  });

  it("renders PassportPage with skills and analytics", async () => {
    render(
      <LocaleProvider>
        <AuthProvider>
          <MemoryRouter>
            <PassportPage />
          </MemoryRouter>
        </AuthProvider>
      </LocaleProvider>
    );
    expect(await screen.findByText("C Programming")).toBeInTheDocument();
    expect(screen.getByText(/Digital Skill Passport/i)).toBeInTheDocument();
  });

  it("renders OpportunityHub with seeded opportunities", async () => {
    render(
      <LocaleProvider>
        <AuthProvider>
          <MemoryRouter>
            <OpportunityHub />
          </MemoryRouter>
        </AuthProvider>
      </LocaleProvider>
    );
    expect(await screen.findByText("Summer Embedded Internship")).toBeInTheDocument();
  });

  it("renders AchievementCenter with badges and leaderboard", async () => {
    render(
      <LocaleProvider>
        <AuthProvider>
          <MemoryRouter>
            <AchievementCenter />
          </MemoryRouter>
        </AuthProvider>
      </LocaleProvider>
    );
    expect(await screen.findByText("First Assessment Completed")).toBeInTheDocument();
    expect(screen.getAllByText("125").length).toBeGreaterThanOrEqual(1);
  });

  it("renders TeamsPage and MentorshipHub", async () => {
    render(
      <LocaleProvider>
        <AuthProvider>
          <MemoryRouter>
            <TeamsPage />
          </MemoryRouter>
        </AuthProvider>
      </LocaleProvider>
    );
    expect(await screen.findByText("Firmware Telemetry Squad")).toBeInTheDocument();

    render(
      <LocaleProvider>
        <AuthProvider>
          <MemoryRouter>
            <MentorshipHub />
          </MemoryRouter>
        </AuthProvider>
      </LocaleProvider>
    );
    expect(await screen.findByText("Priya Nair")).toBeInTheDocument();
  });
});
