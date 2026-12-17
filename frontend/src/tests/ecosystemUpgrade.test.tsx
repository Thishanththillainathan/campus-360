import "@testing-library/jest-dom/vitest";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { setStoredToken } from "../lib/api";
import { AuthProvider } from "../lib/auth";
import { LocaleProvider } from "../lib/locale";
import { AdminDashboardPage } from "../modules/admin/AdminDashboardPage";
import { CampusConnectPage } from "../modules/campus-connect/CampusConnectPage";
import { CareerIntelligencePage } from "../modules/career-intelligence/CareerIntelligencePage";
import { VerifyCredentialPage } from "../modules/credentials/VerifyCredentialPage";

class ResizeObserverMock {
  observe() {}
  unobserve() {}
  disconnect() {}
}

describe("Ecosystem Upgrade Modules 9-16 UI suites", () => {
  beforeEach(() => {
    vi.stubGlobal("ResizeObserver", ResizeObserverMock);
    setStoredToken("fake.token");
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/auth/me")) {
        return new Response(
          JSON.stringify({
            id: "u1",
            email: "aarav@campus360.in",
            full_name: "Aarav Sharma",
            role: "campus_admin",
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
            target_career_slug: "embedded-systems-engineer",
            weekly_hours: 10,
            onboarding_completed: true,
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/preferences")) {
        return new Response(JSON.stringify({ locale: "en", theme: "light" }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      if (url.includes("/career-intelligence/me")) {
        return new Response(
          JSON.stringify({
            career_slug: "embedded-systems-engineer",
            career_title: "Embedded Systems Engineer",
            readiness_score: 72.5,
            readiness_tier: "Interview Ready",
            formula_summary: "35% Verified Skills + 20% Assessments + 15% Approved Projects + 10% Verified Certificates + 10% Placement Prep + 10% Roadmap",
            claimed_coverage: 80.0,
            evidenced_coverage: 65.0,
            verification_gap: 15.0,
            met_count: 3,
            weak_count: 1,
            missing_count: 1,
            locked_count: 0,
            components: [
              {
                key: "verified_skills",
                label: "Verified Competencies",
                raw_score: 65.0,
                weight: 0.35,
                weighted_contribution: 22.75,
                explanation: "65.0% evidence-backed coverage.",
              },
            ],
            skills: [
              {
                skill_slug: "c-programming",
                skill_name: "C Programming Fundamentals",
                category: "Programming",
                required_level: 3,
                claimed_level: 3,
                effective_level: 3,
                gap: 0,
                status: "met",
                is_locked: false,
                lock_reason: null,
                priority_score: 10,
                confidence: 1.0,
                explanation: "Verified via quiz & project.",
                recommended_resources: [],
                in_planner: false,
              },
            ],
            recommended_activities: [],
            history: [],
            disclaimer: "Deterministic score disclaimer.",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/credentials/verify/")) {
        return new Response(
          JSON.stringify({
            credential_code: "C360-CERT-ABCDEF1234",
            credential_type: "certificate",
            title: "ARM RTOS Mastery",
            issuer_name: "ARM Education",
            description: "Verified hardware engineering credential",
            holder_name: "Aarav Sharma",
            holder_university: "NIT Trichy",
            holder_department: "ECE",
            passport_slug: "aarav-ece",
            status: "verified",
            is_authentic: true,
            integrity_verified: true,
            issued_at: "2026-12-10T00:00:00Z",
            expires_at: null,
            reviewed_at: "2026-12-11T00:00:00Z",
            revoked_at: null,
            revoked_reason: null,
            qr_svg_url: "/api/v1/credentials/verify/C360-CERT-ABCDEF1234/qr.svg",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/campus/events/my-history")) {
        return new Response(JSON.stringify([]), { status: 200, headers: { "Content-Type": "application/json" } });
      }
      if (url.includes("/campus/events")) {
        return new Response(
          JSON.stringify([
            {
              id: "ev1",
              title: "Rack It Up 2026 Demo Showcase",
              category: "hackathon",
              organizer: "CAMPUS 360",
              location: "Auditorium",
              description: "Project presentations",
              event_date: "2026-12-25T10:00:00Z",
              capacity: 200,
              registered_count: 14,
              my_registration_status: null,
            },
          ]),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/campus/clubs") || url.includes("/campus/announcements")) {
        return new Response(JSON.stringify([]), { status: 200, headers: { "Content-Type": "application/json" } });
      }
      if (url.includes("/admin/overview")) {
        return new Response(
          JSON.stringify({
            students_count: 42,
            mentors_count: 8,
            pending_certificates: 3,
            pending_project_evidences: 2,
            active_opportunities: 6,
            active_campus_events: 3,
            open_moderation_reports: 1,
            verified_credentials: 18,
            average_readiness_score: 68.4,
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(JSON.stringify([]), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    });
  });

  it("renders CareerIntelligencePage with readiness score, formula, and gap items", async () => {
    render(
      <LocaleProvider>
        <AuthProvider>
          <MemoryRouter>
            <CareerIntelligencePage />
          </MemoryRouter>
        </AuthProvider>
      </LocaleProvider>
    );
    expect(await screen.findByText(/Embedded Systems Engineer/i)).toBeInTheDocument();
    expect(await screen.findByText("72.5%")).toBeInTheDocument();
    expect(await screen.findByText("C Programming Fundamentals")).toBeInTheDocument();
  });

  it("renders VerifyCredentialPage with verified public credential status", async () => {
    render(
      <MemoryRouter initialEntries={["/verify/C360-CERT-ABCDEF1234"]}>
        <Routes>
          <Route path="/verify/:credentialCode" element={<VerifyCredentialPage />} />
        </Routes>
      </MemoryRouter>
    );
    expect(await screen.findByText("ARM RTOS Mastery")).toBeInTheDocument();
    expect(await screen.findByText(/Verified & Authentic/i)).toBeInTheDocument();
  });

  it("renders CampusConnectPage with seeded events", async () => {
    render(
      <LocaleProvider>
        <AuthProvider>
          <MemoryRouter>
            <CampusConnectPage />
          </MemoryRouter>
        </AuthProvider>
      </LocaleProvider>
    );
    expect(await screen.findByText("Rack It Up 2026 Demo Showcase")).toBeInTheDocument();
  });

  it("renders AdminDashboardPage overview for staff role", async () => {
    render(
      <LocaleProvider>
        <AuthProvider>
          <MemoryRouter>
            <AdminDashboardPage />
          </MemoryRouter>
        </AuthProvider>
      </LocaleProvider>
    );
    expect(await screen.findByText("Platform Administration & Governance")).toBeInTheDocument();
    expect(await screen.findByText("68.4%")).toBeInTheDocument();
  });
});
