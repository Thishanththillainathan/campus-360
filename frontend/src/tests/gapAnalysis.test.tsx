import "@testing-library/jest-dom/vitest";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { GapAnalysisPage } from "../pages/GapAnalysisPage";
import { AuthProvider } from "../lib/auth";
import { setStoredToken } from "../lib/api";

const MOCK_ANALYSIS = {
  career_slug: "embedded-systems-engineer",
  career_title: "Embedded Systems Engineer",
  claimed_coverage: 72.5,
  evidenced_coverage: 31.0,
  coverage_gap: 41.5,
  met_count: 1,
  partial_count: 1,
  missing_count: 1,
  locked_count: 1,
  disclaimer:
    "Evidence-based skill coverage reflects deterministic competency evidence, not an employment probability.",
  skills: [
    {
      skill_slug: "can-bus",
      skill_name: "CAN Bus & Automotive Networking",
      category: "Protocols",
      required_level: 3,
      importance_weight: 2,
      claimed_level: 0,
      effective_level: 0,
      confidence: 0.3,
      confidence_tier: "self_reported_only",
      quiz_cap: null,
      best_quiz_score: null,
      has_completed_task: false,
      has_project_url: false,
      gap: 3,
      dependents_count: 0,
      priority_score: 6.0,
      status: "missing",
      is_locked: true,
      unmet_prerequisites: ["embedded-c"],
      lock_reason: "Needs Embedded C & Register Programming level 2",
      explanation: "Claimed 0/3; effective 0/3; confidence 0.30 (self_reported_only)",
      estimated_effort_hours: 10,
    },
  ],
  prioritized_gaps: [],
};

describe("GapAnalysisPage", () => {
  beforeEach(() => {
    setStoredToken("fake.token");
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/auth/me")) {
        return new Response(
          JSON.stringify({
            id: "u1",
            email: "aarav@campus360.in",
            full_name: "Aarav",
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
            full_name: "Aarav",
            email: "aarav@campus360.in",
            college: "NIT Trichy",
            degree: "B.Tech",
            department: "ECE",
            academic_year: 3,
            semester: 5,
            target_career_slug: "embedded-systems-engineer",
            weekly_hours: 10,
            career_goals: null,
            interests: null,
            onboarding_completed: true,
            updated_at: "2026-12-11T00:00:00Z",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(JSON.stringify(MOCK_ANALYSIS), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    });
  });

  it("displays claimed vs evidenced coverage, lock reason, and explainability toggle", async () => {
    render(
      <AuthProvider>
        <MemoryRouter>
          <GapAnalysisPage />
        </MemoryRouter>
      </AuthProvider>
    );

    expect(await screen.findByText("72.5%")).toBeInTheDocument();
    expect(screen.getByText("31.0%")).toBeInTheDocument();
    expect(
      screen.getByText("Needs Embedded C & Register Programming level 2")
    ).toBeInTheDocument();

    const whyBtn = screen.getByRole("button", { name: /why this score/i });
    fireEvent.click(whyBtn);
    expect(screen.getByText(/Formula: priority = 2/i)).toBeInTheDocument();
  });
});
