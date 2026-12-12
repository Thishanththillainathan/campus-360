import "@testing-library/jest-dom/vitest";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { PlannerPage } from "../pages/PlannerPage";
import { AuthProvider } from "../lib/auth";
import { setStoredToken } from "../lib/api";

describe("PlannerPage", () => {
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
      if (url.includes("/planner")) {
        return new Response(
          JSON.stringify([
            {
              id: "t1",
              roadmap_task_id: "rt1",
              roadmap_task_title: "Implement a fixed-size ring buffer in C",
              title: "Complete ring buffer lab",
              notes: "Focus on wrap-around indices",
              due_date: "2026-12-12",
              priority: "high",
              status: "todo",
              created_at: "2026-12-11T00:00:00Z",
              updated_at: "2026-12-11T00:00:00Z",
            },
          ]),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(
        JSON.stringify({
          career_slug: "embedded-systems-engineer",
          career_title: "Embedded Systems Engineer",
          claimed_coverage: 40,
          evidenced_coverage: 12,
          total_tasks: 0,
          completed_tasks: 0,
          stages: [],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      );
    });
  });

  it("renders planner tasks and roadmap task linkage", async () => {
    render(
      <AuthProvider>
        <MemoryRouter>
          <PlannerPage />
        </MemoryRouter>
      </AuthProvider>
    );

    expect(await screen.findByText("Complete ring buffer lab")).toBeInTheDocument();
    expect(
      screen.getByText(/Linked: Implement a fixed-size ring buffer in C/i)
    ).toBeInTheDocument();
  });
});
