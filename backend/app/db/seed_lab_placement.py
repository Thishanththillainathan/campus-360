"""Idempotent seeder for M17 cross-disciplinary Lab Projects and M18 Interview Prompts."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.lab_and_placement import InterviewPrompt, LabProject
from app.models.taxonomy import EducationDomain

LAB_PROJECTS_SEED = [
    {
        "slug": "stm32-uart-ring-buffer",
        "domain_slug": "engineering-technology",
        "discipline_name": "Electronics and Communication Engineering",
        "title": "Interrupt-Driven UART Ring Buffer & Telemetry Parser",
        "project_type": "hardware",
        "difficulty": "intermediate",
        "objectives": ["Configure UART RX interrupt", "Prevent buffer overrun with static FIFO"],
        "instructions": "Build a non-blocking UART ring buffer in C without malloc and decode framed telemetry packets.",
        "deliverables": ["C header + source repository", "Logic analyzer capture or unit test log"],
        "rubric": [{"criterion": "Zero dynamic allocation", "max_points": 40}, {"criterion": "ISR safety & wrap-around", "max_points": 60}],
        "required_skills": ["c-programming", "embedded-c", "uart-spi-i2c"],
        "prerequisites": ["c-programming"],
        "evidence_requirements": "Attach a public Git repository or documentation URL showing source and test output.",
        "estimated_hours": 14,
    },
    {
        "slug": "fastapi-react-task-portal",
        "domain_slug": "engineering-technology",
        "discipline_name": "Computer Science",
        "title": "Authenticated Full-Stack Task & Analytics Service",
        "project_type": "software",
        "difficulty": "intermediate",
        "objectives": ["Implement JWT auth", "Write PostgreSQL migrations and Pytest isolation tests"],
        "instructions": "Ship a React + TypeScript + FastAPI service with strict user ownership checks.",
        "deliverables": ["GitHub repo", "Deployed URL or test report screenshot"],
        "rubric": [{"criterion": "Auth & IDOR protection", "max_points": 50}, {"criterion": "Automated tests", "max_points": 50}],
        "required_skills": ["react-frontend", "backend-fastapi-node", "auth-web-security"],
        "prerequisites": ["javascript-es6", "sql-modeling"],
        "evidence_requirements": "Attach repository URL and test summary.",
        "estimated_hours": 16,
    },
    {
        "slug": "nse-company-dcf-valuation",
        "domain_slug": "commerce-finance",
        "discipline_name": "Finance",
        "title": "Three-Statement Financial Analysis & DCF Valuation Model",
        "project_type": "financial_analysis",
        "difficulty": "intermediate",
        "objectives": ["Reconcile 3 years of statements", "Run WACC/growth sensitivity table"],
        "instructions": "Analyze a publicly listed company's annual filings and build a documented DCF model.",
        "deliverables": ["Spreadsheet/notebook URL", "1-page valuation memo with explicit assumptions"],
        "rubric": [{"criterion": "Accounting reconciliation", "max_points": 50}, {"criterion": "Sensitivity & risk caveats", "max_points": 50}],
        "required_skills": ["financial-accounting", "corporate-valuation", "spreadsheets-modeling"],
        "prerequisites": ["financial-accounting"],
        "evidence_requirements": "Attach read-only spreadsheet/GitHub link and methodology notes.",
        "estimated_hours": 12,
    },
    {
        "slug": "psychology-survey-reliability-study",
        "domain_slug": "arts-humanities",
        "discipline_name": "Psychology",
        "title": "Study-Stress Psychometric Survey & Ethics Protocol",
        "project_type": "research",
        "difficulty": "intermediate",
        "objectives": ["Draft informed consent form", "Measure internal consistency and limitations"],
        "instructions": "Design a non-clinical academic stress survey with anonymized scoring and bias caveats.",
        "deliverables": ["Research protocol PDF/repo", "Descriptive statistics summary"],
        "rubric": [{"criterion": "Informed consent & ethics", "max_points": 50}, {"criterion": "Statistical rigor", "max_points": 50}],
        "required_skills": ["quantitative-research", "descriptive-statistics", "critical-thinking-ethics"],
        "prerequisites": ["quantitative-research"],
        "evidence_requirements": "Attach study protocol link (educational research only; no clinical diagnosis).",
        "estimated_hours": 10,
    },
    {
        "slug": "gdt-fixture-bracket-cad",
        "domain_slug": "engineering-technology",
        "discipline_name": "Mechanical Engineering",
        "title": "GD&T Dimensioned Mounting Bracket & Tolerance Stack",
        "project_type": "engineering_prototype",
        "difficulty": "intermediate",
        "objectives": ["Apply 3-2-1 datum scheme", "Analyze worst-case clearance fit"],
        "instructions": "Model a sensor mounting bracket in FreeCAD/CAD and produce a manufacturing drawing.",
        "deliverables": ["CAD STEP/repo link", "2D drawing with GD&T callouts"],
        "rubric": [{"criterion": "Datum & tolerance validity", "max_points": 60}, {"criterion": "Manufacturability", "max_points": 40}],
        "required_skills": ["cad-cam-gdt", "lean-manufacturing"],
        "prerequisites": [],
        "evidence_requirements": "Attach CAD repository or drawing PDF link.",
        "estimated_hours": 12,
    },
    {
        "slug": "community-hygiene-audit-simulation",
        "domain_slug": "medicine-healthcare",
        "discipline_name": "Nursing",
        "title": "Simulated Ward Hand Hygiene & SBAR Handoff Case Lab",
        "project_type": "healthcare_activity",
        "difficulty": "beginner",
        "objectives": ["Apply WHO 5 Moments", "Write SBAR shift-change communication"],
        "instructions": "Complete a structured educational simulation log for infection prevention and SBAR handoffs.",
        "deliverables": ["Anonymized simulation checklist URL", "Reflection summary"],
        "rubric": [{"criterion": "WHO IPC accuracy", "max_points": 50}, {"criterion": "SBAR completeness", "max_points": 50}],
        "required_skills": ["clinical-patient-safety", "infection-control-epidemiology"],
        "prerequisites": ["clinical-patient-safety"],
        "evidence_requirements": "Educational simulation artifact only — no real patient identifiers.",
        "estimated_hours": 8,
    },
    {
        "slug": "saas-nda-redline-memo",
        "domain_slug": "law",
        "discipline_name": "Corporate Law",
        "title": "Commercial SaaS Mutual NDA Redline & IRAC Risk Memo",
        "project_type": "legal_research",
        "difficulty": "intermediate",
        "objectives": ["Audit IP, confidentiality & liability clauses", "Summarize risks via IRAC"],
        "instructions": "Review a sample mutual NDA and prepare a structured redline rationale memo.",
        "deliverables": ["Redlined clauses document link", "IRAC risk memo"],
        "rubric": [{"criterion": "Clause risk identification", "max_points": 50}, {"criterion": "Statutory & IRAC clarity", "max_points": 50}],
        "required_skills": ["statutory-legal-research", "contract-drafting-compliance"],
        "prerequisites": ["statutory-legal-research"],
        "evidence_requirements": "Attach educational memo link (not formal legal advice).",
        "estimated_hours": 10,
    },
    {
        "slug": "accessible-campus-flow-redesign",
        "domain_slug": "architecture-design",
        "discipline_name": "UX/UI Design",
        "title": "WCAG AA Mobile Onboarding Redesign & Usability Test",
        "project_type": "design_portfolio",
        "difficulty": "intermediate",
        "objectives": ["Run 3 moderated usability tests", "Ship tokenized multi-state prototype"],
        "instructions": "Redesign an academic registration flow with keyboard focus, empty/error states, and AA contrast.",
        "deliverables": ["Prototype link", "Usability synthesis report"],
        "rubric": [{"criterion": "Usability evidence", "max_points": 50}, {"criterion": "WCAG AA & edge states", "max_points": 50}],
        "required_skills": ["user-research-usability", "wireframing-prototyping", "html-css"],
        "prerequisites": ["user-research-usability"],
        "evidence_requirements": "Attach Figma/portfolio URL and usability test notes.",
        "estimated_hours": 14,
    },
    {
        "slug": "drip-irrigation-soil-schedule",
        "domain_slug": "agriculture-environmental",
        "discipline_name": "Agronomy",
        "title": "Soil Health Card & Drip Irrigation Scheduling Plan",
        "project_type": "agricultural_experiment",
        "difficulty": "beginner",
        "objectives": ["Balance NPK inputs", "Model crop water requirement"],
        "instructions": "Create a seasonal crop rotation and water-saving drip plan from sample soil test data.",
        "deliverables": ["Schedule spreadsheet/doc link"],
        "rubric": [{"criterion": "Nutrient & pH balance", "max_points": 50}, {"criterion": "Water efficiency math", "max_points": 50}],
        "required_skills": ["agronomy-soil-management", "spreadsheets-modeling"],
        "prerequisites": [],
        "evidence_requirements": "Attach calculation sheet URL.",
        "estimated_hours": 8,
    },
]

INTERVIEW_PROMPTS_SEED = [
    ("engineering-technology", "Electronics and Communication Engineering", "technical", "Explain how volatile, ISR flags, and ring buffers prevent data loss in UART drivers.", "Highlight compiler optimization prevention, atomic index updates, and avoiding blocking calls inside ISRs.", ["Mentions volatile", "ISR minimalism", "Buffer wrap-around"]),
    ("engineering-technology", "Computer Science", "technical", "How do you design an API endpoint so User B can never read or modify User A's records?", "Discuss server-side JWT extraction, filtering queries by current_user.id, and automated isolation tests.", ["Never trusts client user_id", "Server-side ownership filter", "Returns 404/403"]),
    ("engineering-technology", "Mechanical Engineering", "technical", "Walk through how you choose GD&T datums (A, B, C) for a machined housing.", "Connect 3-2-1 kinematic constraint to functional mating surfaces and inspection.", ["3-2-1 datum logic", "Functional mating", "Cost vs tolerance"]),
    ("commerce-finance", "Finance", "case_study", "A company reports rising net profit but negative operating cash flow for two consecutive years. What could explain this?", "Trace working capital build-up (receivables, inventory), aggressive revenue recognition, or non-cash gains.", ["Working capital items", "Cash vs accrual", "Red-flag checks"]),
    ("management", "Business Analytics", "case_study", "Product signups rose 20% after a landing redesign, but 7-day retention fell 15%. How do you diagnose it?", "Check funnel quality, guardrail metrics, cohort segmentation, and onboarding friction.", ["Guardrail metrics", "Funnel segmentation", "Experimentation"]),
    ("arts-humanities", "Psychology", "domain_specific", "How do you maintain confidentiality and escalation boundaries during an intake interview?", "Explain informed consent, objective note-taking, and immediate referral triggers for safety risks.", ["Informed consent", "Objective observation", "Safety escalation"]),
    ("medicine-healthcare", "Nursing", "domain_specific", "Use SBAR to escalate a patient whose oxygen saturation dropped from 97% to 90%.", "Structure Situation, Background, Assessment, and clear Recommendation concisely.", ["All 4 SBAR parts", "Accurate vitals", "Clear ask"]),
    ("law", "Corporate Law", "case_study", "What three clauses do you inspect first when redlining a vendor SaaS agreement?", "Focus on Limitation of Liability, IP ownership/indemnity, and Data Protection / Termination.", ["Liability cap", "IP & indemnity", "Termination & data"]),
    ("architecture-design", "UX/UI Design", "portfolio", "Walk through one usability issue you uncovered in testing and how your redesign fixed it.", "Present hypothesis, test metric/quote, iteration, and validation outcome.", ["User quote/data", "Design trade-off", "Validation"]),
    ("engineering-technology", "All Disciplines", "aptitude", "A 12-hour weekly study budget splits 60% into practical labs and 40% into theory/revision. How many minutes go to labs?", "Compute 12 * 60 * 0.60 = 432 minutes (7.2 hours).", ["Accurate unit conversion", "Clear step-by-step math"]),
]


def seed_lab_and_placement(db: Session) -> dict[str, int]:
    domains_by_slug = {d.slug: d for d in db.scalars(select(EducationDomain)).all()}
    proj_count = 0
    for p_data in LAB_PROJECTS_SEED:
        existing = db.scalar(select(LabProject).where(LabProject.slug == p_data["slug"]))
        dom = domains_by_slug.get(p_data["domain_slug"])
        if existing is None:
            db.add(
                LabProject(
                    slug=p_data["slug"],
                    domain_id=dom.id if dom else None,
                    discipline_name=p_data["discipline_name"],
                    title=p_data["title"],
                    project_type=p_data["project_type"],
                    difficulty=p_data["difficulty"],
                    objectives_json=p_data["objectives"],
                    instructions=p_data["instructions"],
                    deliverables_json=p_data["deliverables"],
                    rubric_json=p_data["rubric"],
                    required_skills_json=p_data["required_skills"],
                    prerequisites_json=p_data["prerequisites"],
                    evidence_requirements=p_data["evidence_requirements"],
                    estimated_hours=p_data["estimated_hours"],
                    is_active=True,
                )
            )
            proj_count += 1

    prompt_count = 0
    for dom_slug, disc_name, p_type, prompt_txt, guidance_txt, rubric_pts in INTERVIEW_PROMPTS_SEED:
        existing_p = db.scalar(
            select(InterviewPrompt).where(InterviewPrompt.prompt == prompt_txt)
        )
        if existing_p is None:
            db.add(
                InterviewPrompt(
                    domain_slug=dom_slug,
                    discipline_name=disc_name,
                    prompt_type=p_type,
                    prompt=prompt_txt,
                    guidance=guidance_txt,
                    rubric_points_json=rubric_pts,
                )
            )
            prompt_count += 1

    db.commit()
    return {"lab_projects": proj_count, "interview_prompts": prompt_count}
