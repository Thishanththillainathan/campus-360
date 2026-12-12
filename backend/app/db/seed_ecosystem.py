"""Idempotent seeder for M20 community starter groups and M21 verified global pathways."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ecosystem import CommunityGroup, GlobalPathway

COMMUNITY_GROUPS_SEED = [
    {
        "slug": "embedded-systems-circle",
        "name": "Embedded Systems & Firmware Circle",
        "group_type": "study_group",
        "domain_slug": "engineering-technology",
        "description": "Peer code reviews on Embedded C, RTOS scheduling, UART/SPI/I2C drivers, and logic analyzer debugging.",
    },
    {
        "slug": "finance-commerce-guild",
        "name": "Accounting, Finance & Analytics Guild",
        "group_type": "study_group",
        "domain_slug": "commerce-finance",
        "description": "Discuss financial statement reconciliation, DCF case studies, SQL queries, and valuation assumptions.",
    },
    {
        "slug": "cross-domain-ux-research-lab",
        "name": "UX Design & Behavioral Research Lab",
        "group_type": "project_team",
        "domain_slug": "architecture-design",
        "description": "Collaborate on usability testing, WCAG accessibility reviews, and survey design ethics.",
    },
]

GLOBAL_PATHWAYS_SEED = [
    {
        "slug": "de-embedded-engineering",
        "country_code": "DE",
        "country_name": "Germany",
        "career_slug": "embedded-systems-engineer",
        "pathway_title": "Germany · Embedded & Automotive Engineering Higher Education / Work Pathway",
        "qualification_summary": "Recognized 4-year B.Tech/B.E. checked via ANABIN database; regulated engineering title requires state recognition.",
        "licensing_body": "ZAB / ANABIN & Ingenieurkammer (for regulated 'Ingenieur' title)",
        "language_requirements": "English (IELTS 6.5 / TOEFL) for international M.Sc.; German B1–B2 strongly recommended for industry",
        "further_education_options": "TU9 M.Sc. Embedded Systems / Automotive Software Engineering",
        "document_checklist": ["Official degree transcripts", "APS certificate (India)", "ANABIN institution check", "Statement of Purpose"],
        "is_official_rule": True,
        "disclaimer": "Educational pathway guidance only. Visa, APS, and work authorization rules are governed exclusively by official German diplomatic and federal authorities.",
        "source_title": "Make it in Germany — Official Skilled Workers Portal",
        "source_url": "https://www.make-it-in-germany.com/en/",
        "source_type": "government_database",
        "jurisdiction": "Germany",
    },
    {
        "slug": "uk-clinical-nursing-osce",
        "country_code": "UK",
        "country_name": "United Kingdom",
        "career_slug": "clinical-public-health-nurse",
        "pathway_title": "United Kingdom · International Nurse Registration Pathway (NMC)",
        "qualification_summary": "Requires recognized nursing qualification, English proficiency, CBT exam, and in-person OSCE under the Nursing & Midwifery Council.",
        "licensing_body": "Nursing and Midwifery Council (NMC UK)",
        "language_requirements": "IELTS Academic 7.0 (min 6.5 writing) or OET Grade B",
        "further_education_options": "Postgraduate Clinical Practice / Public Health M.Sc.",
        "document_checklist": ["NMC eligibility verification", "Home-country Nursing Council good standing", "IELTS/OET scorecard", "CBT & OSCE preparation"],
        "is_official_rule": True,
        "disclaimer": "Educational guidance only. Only the NMC UK determines nurse registration eligibility and licensing decisions.",
        "source_title": "NMC UK — Educated Outside the UK Guidance",
        "source_url": "https://www.nmc.org.uk/registration/joining-the-register/register-nurse-midwife/trained-outside-uk/",
        "source_type": "licensing_body",
        "jurisdiction": "United Kingdom",
    },
    {
        "slug": "in-corporate-law-bci",
        "country_code": "IN",
        "country_name": "India",
        "career_slug": "corporate-legal-research-associate",
        "pathway_title": "India · Law Practice & Corporate Compliance Pathway (BCI)",
        "qualification_summary": "3-year LL.B. or 5-year integrated B.A./B.B.A. LL.B. from a BCI-recognized university plus All India Bar Examination (AIBE) for advocate enrollment.",
        "licensing_body": "Bar Council of India (BCI) & State Bar Councils",
        "language_requirements": "English / Regional court language proficiency",
        "further_education_options": "LL.M. Corporate Law / Company Secretary (ICSI)",
        "document_checklist": ["BCI-recognized LL.B. degree", "State Bar Council enrollment", "AIBE Certificate of Practice (for litigation)"],
        "is_official_rule": True,
        "disclaimer": "Educational guidance only. Does not constitute legal advice or substitute for Bar Council enrollment rules.",
        "source_title": "Bar Council of India Official Portal",
        "source_url": "https://www.barcouncilofindia.org/",
        "source_type": "licensing_body",
        "jurisdiction": "India",
    },
    {
        "slug": "sg-software-data-tech",
        "country_code": "SG",
        "country_name": "Singapore",
        "career_slug": "full-stack-web-developer",
        "pathway_title": "Singapore · Software & Data Postgraduate / Tech Pathway",
        "qualification_summary": "Accredited CS/Engineering undergraduate degree plus verified portfolio; Employment Pass eligibility is governed by MOM COMPASS framework.",
        "licensing_body": "Ministry of Manpower (MOM) — Employment Pass COMPASS",
        "language_requirements": "English professional fluency",
        "further_education_options": "NUS / NTU M.Comp or M.Sc. Computer Science",
        "document_checklist": ["Verified degree transcripts", "Portfolio / GitHub evidence", "Employer sponsorship (MOM COMPASS)"],
        "is_official_rule": False,
        "disclaimer": "Educational and career exploration guidance only. Immigration and Employment Pass decisions rest solely with MOM Singapore.",
        "source_title": "MOM Singapore — COMPASS Framework",
        "source_url": "https://www.mom.gov.sg/passes-and-permits/employment-pass/eligibility",
        "source_type": "government_database",
        "jurisdiction": "Singapore",
    },
    {
        "slug": "us-cfa-finance-pathway",
        "country_code": "US",
        "country_name": "United States",
        "career_slug": "financial-analyst",
        "pathway_title": "United States & Global · Financial Analysis & CFA Credential Pathway",
        "qualification_summary": "Bachelor's degree (or final-year enrollment) plus 3 levels of CFA exams and qualified work experience for CFA Charter.",
        "licensing_body": "CFA Institute / FINRA (for regulated US broker-dealer roles)",
        "language_requirements": "English (GRE/GMAT + TOEFL/IELTS for MS Finance)",
        "further_education_options": "MS Quantitative Finance / MBA",
        "document_checklist": ["Undergraduate transcripts", "CFA Level I–III exam readiness", "Documented financial modeling portfolio"],
        "is_official_rule": True,
        "disclaimer": "Educational guidance only. Regulated investment advisory in the US/India requires statutory licensing.",
        "source_title": "CFA Institute Program Requirements",
        "source_url": "https://www.cfainstitute.org/programs/cfa-program",
        "source_type": "professional_association",
        "jurisdiction": "Global / USA",
    },
]


def seed_ecosystem(db: Session) -> dict[str, int]:
    now = datetime.now(timezone.utc)
    next_rev = now + timedelta(days=180)
    g_count = 0
    for g in COMMUNITY_GROUPS_SEED:
        if db.scalar(select(CommunityGroup).where(CommunityGroup.slug == g["slug"])) is None:
            db.add(CommunityGroup(**g, is_active=True))
            g_count += 1

    p_count = 0
    for gp in GLOBAL_PATHWAYS_SEED:
        if db.scalar(select(GlobalPathway).where(GlobalPathway.slug == gp["slug"])) is None:
            db.add(
                GlobalPathway(
                    slug=gp["slug"],
                    country_code=gp["country_code"],
                    country_name=gp["country_name"],
                    career_slug=gp["career_slug"],
                    pathway_title=gp["pathway_title"],
                    qualification_summary=gp["qualification_summary"],
                    licensing_body=gp["licensing_body"],
                    language_requirements=gp["language_requirements"],
                    further_education_options=gp["further_education_options"],
                    document_checklist_json=gp["document_checklist"],
                    is_official_rule=gp["is_official_rule"],
                    disclaimer=gp["disclaimer"],
                    source_title=gp["source_title"],
                    source_url=gp["source_url"],
                    source_type=gp["source_type"],
                    jurisdiction=gp["jurisdiction"],
                    verification_status="verified",
                    last_reviewed_at=now,
                    next_review_at=next_rev,
                )
            )
            p_count += 1

    db.commit()
    return {"community_groups": g_count, "global_pathways": p_count}
