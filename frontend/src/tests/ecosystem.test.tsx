import "@testing-library/jest-dom/vitest";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { AuthProvider } from "../lib/auth";
import { setStoredToken } from "../lib/api";
import { LocaleProvider } from "../lib/locale";
import { EcosystemPage } from "../pages/EcosystemPage";
import { GovernancePage } from "../pages/GovernancePage";
import { TaxonomyAdminPage } from "../pages/TaxonomyAdminPage";
import { CareersExplorerPage } from "../pages/CareersExplorerPage";

describe("Ecosystem and Governance multilingual accessibility suites", () => {
  beforeEach(() => {
    localStorage.clear();
    setStoredToken("fake.token");
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/auth/me")) {
        return new Response(
          JSON.stringify({
            id: "u1",
            email: "aarav@campus360.in",
            full_name: "Aarav",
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
            full_name: "Aarav",
            email: "aarav@campus360.in",
            college: "NIT Trichy",
            degree: "B.Tech",
            department: "ECE",
            academic_year: 3,
            semester: 5,
            target_career_slug: "embedded-systems-engineer",
            interests: ["Embedded"],
            weekly_hours: 10,
            career_goals: "Build firmware",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/preferences/accessibility") && (!init || init.method !== "PUT")) {
        return new Response(
          JSON.stringify({
            locale: "en",
            font_scale: 100,
            high_contrast: false,
            reduced_motion: false,
            screen_reader_hints: true,
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/analytics/student")) {
        return new Response(
          JSON.stringify({
            claimed_coverage: 60.0,
            evidenced_coverage: 45.0,
            average_confidence: 0.7,
            quiz_attempts: 2,
            quiz_pass_rate: 100.0,
            roadmap_completion_rate: 50.0,
            project_submissions: 1,
            verified_projects: 1,
            metric_definitions: {},
            disclaimer: "Evidence-based deterministic analytics only.",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/taxonomy/coverage")) {
        return new Response(
          JSON.stringify({
            total_domains: 10,
            complete_domains: 10,
            total_fields: 26,
            total_disciplines: 88,
            total_careers: 34,
            total_roles: 102,
            total_skills: 84,
            total_certifications: 15,
            domains: [
              {
                domain_slug: "management",
                domain_name: "Management",
                fields_count: 2,
                disciplines_count: 8,
                unmapped_disciplines_count: 0,
                qualifications_count: 10,
                specializations_count: 9,
                careers_count: 3,
                roles_count: 9,
                skills_count: 6,
                quizzes_count: 12,
                lab_projects_count: 1,
                certifications_count: 2,
                is_complete: true,
                missing_areas: [],
              },
            ],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/taxonomy/tree")) {
        return new Response(
          JSON.stringify([
            {
              id: "dom-1",
              slug: "management",
              name: "Management",
              description: "Management studies",
              pathway_type: "academic",
              taxonomy_version: "v1.0",
              fields: [
                {
                  id: "f-1",
                  domain_id: "dom-1",
                  slug: "strategy-ops",
                  name: "Business Administration, Operations & Supply Chain",
                  description: "Ops",
                  sort_order: 1,
                  discipline_slugs: ["business-administration"],
                },
              ],
              disciplines: [
                {
                  id: "disc-1",
                  domain_id: "dom-1",
                  slug: "business-administration",
                  name: "Business Administration",
                  description: "BBA/MBA",
                  qualifications: [{ id: "q1", discipline_id: "disc-1", slug: "bba", name: "BBA", level_type: "undergraduate", duration_years: 3, pathway_type: "academic" }],
                  departments: [],
                },
              ],
            },
          ]),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/careers/business-operations-strategy-analyst")) {
        return new Response(
          JSON.stringify({
            slug: "business-operations-strategy-analyst",
            title: "Business Operations & Strategy Analyst",
            description: "Drives KPI diagnostics.",
            target_role_summary: "Ops Analyst",
            framework_version: "v2.0",
            skill_count: 6,
            domain_name: "Management",
            related_disciplines: ["Business Administration"],
            relevant_qualifications: ["BBA", "MBA"],
            verification_status: "verified",
            jurisdiction: "India / Global",
            tools_technologies: ["SQL", "Excel"],
            internship_expectations: "BizOps internship",
            roles: [
              {
                slug: "junior-bizops",
                title: "Management Trainee / Junior BizOps Analyst",
                seniority_tier: "entry",
                summary: "Tracks KPI metrics.",
                typical_skills: ["spreadsheets-bi"],
                career_progression_note: "Advances to Ops Manager",
              },
            ],
            certifications: [
              {
                slug: "pmi-capm",
                name: "PMI CAPM",
                issuing_body: "PMI",
                jurisdiction: "Global",
                official_url: "https://www.pmi.org/",
                notes: "Project management",
              },
            ],
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/careers") && !url.includes("/compare")) {
        return new Response(
          JSON.stringify([
            {
              slug: "business-operations-strategy-analyst",
              title: "Business Operations & Strategy Analyst",
              description: "Drives KPI diagnostics.",
              target_role_summary: "Ops Analyst",
              skill_count: 6,
              domain_slug: "management",
              domain_name: "Management",
              related_disciplines: ["Business Administration"],
              relevant_qualifications: ["BBA"],
              verification_status: "verified",
              jurisdiction: "India / Global",
              regulated_disclaimer: null,
            },
          ]),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/global-pathways")) {
        return new Response(
          JSON.stringify([
            {
              slug: "de-eu-blue-card-engineering",
              country_code: "DE",
              country_name: "Germany",
              career_slug: "embedded-systems-engineer",
              pathway_title: "EU Blue Card & Engineering Recognition",
              qualification_summary: "Recognized bachelor degree or Anabin equivalence.",
              licensing_body: "BAMF Germany",
              language_requirements: "English or German B1/B2",
              further_education_options: "DAAD MSc programs",
              document_checklist: ["Degree Certificate", "Transcript"],
              is_official_rule: true,
              disclaimer: "Educational guidance only.",
              source_title: "Make it in Germany",
              source_url: "https://www.make-it-in-germany.com/",
              source_type: "official_portal",
              jurisdiction: "Germany / EU",
              verification_status: "verified",
              last_reviewed_at: "2026-12-01T00:00:00Z",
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

  it("switches interface language between English, Tamil, and Hindi on GovernancePage", async () => {
    render(
      <LocaleProvider>
        <AuthProvider>
          <MemoryRouter>
            <GovernancePage />
          </MemoryRouter>
        </AuthProvider>
      </LocaleProvider>
    );

    const heading = await screen.findByRole("heading", { level: 1 });
    expect(heading).toHaveTextContent("Language & Accessibility");

    const selects = screen.getAllByLabelText(/Interface Language/i);
    const select = selects[selects.length - 1];
    fireEvent.change(select, { target: { value: "ta" } });
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      "மொழி மற்றும் அணுகல் அமைப்புகள்"
    );

    fireEvent.change(select, { target: { value: "hi" } });
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      "भाषा और सुगम्यता"
    );
  });

  it("renders Global Pathways tab in EcosystemPage with official source disclaimer", async () => {
    render(
      <LocaleProvider>
        <AuthProvider>
          <MemoryRouter>
            <EcosystemPage />
          </MemoryRouter>
        </AuthProvider>
      </LocaleProvider>
    );

    const globalTab = await screen.findByRole("button", { name: /Global Pathways/i });
    fireEvent.click(globalTab);

    expect(
      await screen.findByText(/EU Blue Card & Engineering Recognition/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/Official Framework/i)).toBeInTheDocument();
  });

  it("renders 10-domain coverage audit and fields in TaxonomyAdminPage", async () => {
    render(
      <LocaleProvider>
        <AuthProvider>
          <MemoryRouter>
            <TaxonomyAdminPage />
          </MemoryRouter>
        </AuthProvider>
      </LocaleProvider>
    );

    expect(
      await screen.findByText(/Business Administration, Operations & Supply Chain/i)
    ).toBeInTheDocument();

    const covBtn = screen.getByRole("button", { name: /Coverage Audit/i });
    fireEvent.click(covBtn);
    expect(await screen.findByText(/Verified Complete/i)).toBeInTheDocument();
  });

  it("opens Roles & Certs modal on CareersExplorerPage", async () => {
    render(
      <LocaleProvider>
        <AuthProvider>
          <MemoryRouter>
            <CareersExplorerPage />
          </MemoryRouter>
        </AuthProvider>
      </LocaleProvider>
    );

    const btn = await screen.findByRole("button", { name: /Roles & Certs/i });
    fireEvent.click(btn);
    expect(await screen.findByText(/Management Trainee \/ Junior BizOps Analyst/i)).toBeInTheDocument();
    expect(screen.getByText(/PMI CAPM/i)).toBeInTheDocument();
  });
});
