"""Idempotent seeder for Semi-Final modules: achievements, opportunities, placement sets, companies, planner categories."""

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.achievements import AchievementDefinition
from app.models.lab_and_placement import (
    CompanyProfile,
    PlacementQuestion,
    PlacementQuestionSet,
)
from app.models.opportunities import Opportunity
from app.models.roadmap import TaskCategory

ACHIEVEMENTS_SEED = [
    {
        "slug": "first-assessment",
        "name": "First Assessment Completed",
        "description": "Completed your first skill quiz or discipline assessment on CAMPUS 360.",
        "category": "assessment",
        "criteria_type": "assessments_completed",
        "criteria_threshold": 1,
        "points": 50,
        "badge_icon": "clipboard-check",
    },
    {
        "slug": "quiz-explorer-3",
        "name": "Verified Competency Builder",
        "description": "Passed 3 skill verification quizzes with >= 70% score.",
        "category": "assessment",
        "criteria_type": "quizzes_passed",
        "criteria_threshold": 3,
        "points": 100,
        "badge_icon": "shield-check",
    },
    {
        "slug": "first-project",
        "name": "First Project Submitted",
        "description": "Published your first practical project or lab submission.",
        "category": "projects",
        "criteria_type": "projects_submitted",
        "criteria_threshold": 1,
        "points": 75,
        "badge_icon": "folder-git-2",
    },
    {
        "slug": "verified-builder",
        "name": "Reviewed Project Evidence",
        "description": "Earned reviewer approval on practical project evidence.",
        "category": "projects",
        "criteria_type": "projects_verified",
        "criteria_threshold": 1,
        "points": 150,
        "badge_icon": "badge-check",
    },
    {
        "slug": "first-certificate",
        "name": "First Certificate Added",
        "description": "Added an external credential or certification to your Digital Skill Passport.",
        "category": "passport",
        "criteria_type": "certificates_added",
        "criteria_threshold": 1,
        "points": 50,
        "badge_icon": "award",
    },
    {
        "slug": "milestone-starter",
        "name": "Learning Milestone Completed",
        "description": "Completed your first roadmap or learning goal milestone.",
        "category": "learning",
        "criteria_type": "milestones_completed",
        "criteria_threshold": 1,
        "points": 50,
        "badge_icon": "target",
    },
    {
        "slug": "milestone-five",
        "name": "Momentum Builder",
        "description": "Completed 5 learning milestones across your roadmap and goals.",
        "category": "learning",
        "criteria_type": "milestones_completed",
        "criteria_threshold": 5,
        "points": 120,
        "badge_icon": "compass",
    },
    {
        "slug": "streak-3",
        "name": "3-Day Learning Streak",
        "description": "Maintained active learning progress for 3 consecutive days.",
        "category": "streak",
        "criteria_type": "streak_days",
        "criteria_threshold": 3,
        "points": 60,
        "badge_icon": "flame",
    },
    {
        "slug": "streak-7",
        "name": "7-Day Consistent Streak",
        "description": "Maintained active learning progress for 7 consecutive days.",
        "category": "streak",
        "criteria_type": "streak_days",
        "criteria_threshold": 7,
        "points": 150,
        "badge_icon": "zap",
    },
    {
        "slug": "placement-challenger",
        "name": "Placement Prep Milestone",
        "description": "Completed your first aptitude or technical placement mock test.",
        "category": "placement",
        "criteria_type": "placement_tests_completed",
        "criteria_threshold": 1,
        "points": 80,
        "badge_icon": "briefcase",
    },
    {
        "slug": "team-collaborator",
        "name": "Team Collaborator",
        "description": "Created or joined a student collaboration team.",
        "category": "collaboration",
        "criteria_type": "teams_joined",
        "criteria_threshold": 1,
        "points": 60,
        "badge_icon": "users",
    },
]

TASK_CATEGORIES_SEED = [
    ("assignment", "Assignment"),
    ("exam-prep", "Exam Prep"),
    ("lab-work", "Lab Work"),
    ("skill-practice", "Skill Practice"),
    ("placement-prep", "Placement Prep"),
    ("personal", "Personal"),
]


def _seed_opportunities(db: Session) -> int:
    today = date.today()
    items = [
        {
            "title": "Summer Embedded & IoT Engineering Internship",
            "type": "internship",
            "organizer": "Bosch Global Software Technologies",
            "description": "Hands-on 12-week internship working on automotive microcontroller drivers, CAN diagnostics, and RTOS test automation.",
            "eligibility": "B.E./B.Tech (ECE, EEE, CSE) in 3rd or final year with C/Embedded C fundamentals.",
            "location": "Bengaluru / Hybrid",
            "application_url": "https://careers.bosch.com/",
            "deadline": today + timedelta(days=25),
        },
        {
            "title": "Full-Stack Product Engineering Internship",
            "type": "internship",
            "organizer": "Zoho Corporation",
            "description": "Build scalable web modules with React, TypeScript, REST APIs, and relational databases alongside product mentors.",
            "eligibility": "Pre-final and final year students across CS, IT, and allied engineering branches.",
            "location": "Chennai, India",
            "application_url": "https://www.zoho.com/careers/",
            "deadline": today + timedelta(days=32),
        },
        {
            "title": "Smart India Hackathon 2026 — Campus Qualifier",
            "type": "hackathon",
            "organizer": "Ministry of Education Innovation Cell & AICTE",
            "description": "National 36-hour problem-solving hackathon addressing civic, healthcare, edtech, and sustainability problem statements.",
            "eligibility": "6-member student teams (minimum 1 female member) from AICTE/UGC recognized institutions.",
            "location": "Nodal Centers / India",
            "application_url": "https://www.sih.gov.in/",
            "deadline": today + timedelta(days=18),
        },
        {
            "title": "NSF / AICTE Merit-Cum-Means STEM Scholarship",
            "type": "scholarship",
            "organizer": "Foundation for Excellence & AICTE Pragati",
            "description": "Annual tuition and learning stipend supporting high-potential undergraduate students in engineering, medicine, and sciences.",
            "eligibility": "Full-time undergraduate students with strong academic standing and documented household eligibility.",
            "location": "Pan-India",
            "application_url": "https://scholarships.gov.in/",
            "deadline": today + timedelta(days=40),
        },
        {
            "title": "PostgreSQL Performance & Backend Architecture Workshop",
            "type": "workshop",
            "organizer": "FOSS United & Campus Tech Chapter",
            "description": "Practical 2-day workshop covering indexing, EXPLAIN ANALYZE, transaction isolation, and FastAPI migrations.",
            "eligibility": "Open to all undergraduate and postgraduate students.",
            "location": "Online / Live Interactive",
            "application_url": "https://fossunited.org/",
            "deadline": today + timedelta(days=10),
        },
        {
            "title": "ACM ICPC Asia Regional Programming Contest",
            "type": "technical_competition",
            "organizer": "ICPC Foundation",
            "description": "Premier algorithmic team programming competition testing data structures, graph algorithms, and dynamic programming.",
            "eligibility": "Teams of 3 enrolled university students from the same institution.",
            "location": "Regional Sites / Online Qualifier",
            "application_url": "https://icpc.global/",
            "deadline": today + timedelta(days=28),
        },
        {
            "title": "GitHub Campus Experts Program",
            "type": "student_ambassador",
            "organizer": "GitHub Education",
            "description": "Train as a campus technical leader to run workshops, foster open-source communities, and mentor student builders.",
            "eligibility": "Verified GitHub Student Developer Pack holders aged 18+ with >= 1 year before graduation.",
            "location": "Global / Campus",
            "application_url": "https://education.github.com/experts",
            "deadline": today + timedelta(days=35),
        },
        {
            "title": "IEEE India Student & Young Professionals Congress",
            "type": "conference",
            "organizer": "IEEE India Council",
            "description": "Annual technical conference featuring hardware showcases, research paper presentations, and career roundtables.",
            "eligibility": "Undergraduate and postgraduate IEEE student members and paper presenters.",
            "location": "Hyderabad, India",
            "application_url": "https://www.ieee.org/",
            "deadline": today + timedelta(days=45),
        },
        {
            "title": "NPTEL Certified Cloud & DevOps Foundation Cohort",
            "type": "training_program",
            "organizer": "NPTEL / IIT Madras",
            "description": "8-week structured training covering Linux containers, CI/CD pipelines, and cloud security fundamentals.",
            "eligibility": "Open to students across all domains; optional proctored certification exam.",
            "location": "Online",
            "application_url": "https://nptel.ac.in/",
            "deadline": today + timedelta(days=21),
        },
        {
            "title": "FinTech Quantitative & Financial Modeling Challenge",
            "type": "technical_competition",
            "organizer": "CFA Society India & Campus Finance Guild",
            "description": "Analyze listed financial statements, construct a sensitivity-tested DCF model, and present an equity memo.",
            "eligibility": "Commerce, Management, Economics, and Engineering students interested in corporate finance.",
            "location": "Mumbai / Online",
            "application_url": "https://www.cfainstitute.org/",
            "deadline": today + timedelta(days=30),
        },
    ]

    added = 0
    for data in items:
        existing = db.scalar(select(Opportunity).where(Opportunity.title == data["title"]))
        if existing is None:
            db.add(Opportunity(**data, status="active"))
            added += 1
    return added


PLACEMENT_SETS_SEED = [
    {
        "slug": "quant-aptitude-fundamentals",
        "title": "Quantitative Aptitude — Time, Work, Ratios & Probability",
        "category": "aptitude_quant",
        "difficulty": "intermediate",
        "time_limit_minutes": 15,
        "questions": [
            {
                "question": "A can complete a coding module in 12 hours and B can complete it in 18 hours. Working together, how many hours will they take?",
                "options": ["6.5 hours", "7.2 hours", "7.5 hours", "8.0 hours"],
                "correct_answer": 1,
                "explanation": "Combined rate = 1/12 + 1/18 = 5/36 per hour, so total time = 36/5 = 7.2 hours.",
                "topic": "Time and Work",
            },
            {
                "question": "Two fair six-sided dice are rolled. What is the probability that the sum of the numbers is 8?",
                "options": ["4/36", "5/36", "6/36", "7/36"],
                "correct_answer": 1,
                "explanation": "Favorable outcomes for sum 8: (2,6), (3,5), (4,4), (5,3), (6,2) -> 5 out of 36.",
                "topic": "Probability",
            },
            {
                "question": "If the price of a hardware kit increases by 25% and then decreases by 20%, what is the net percentage change?",
                "options": ["+5%", "0% (No change)", "-5%", "+2.5%"],
                "correct_answer": 1,
                "explanation": "100 -> 125 -> 125 * 0.80 = 100, resulting in 0% net change.",
                "topic": "Percentages",
            },
            {
                "question": "The ratio of backend to frontend developers in a team is 3:2. If 4 frontend developers join, the ratio becomes 3:4. How many backend developers are there?",
                "options": ["6", "9", "12", "15"],
                "correct_answer": 0,
                "explanation": "Let 3x and 2x be initial counts. 3x / (2x + 4) = 3/4 => 12x = 6x + 12 => x = 2, so backend = 6.",
                "topic": "Ratios",
            },
            {
                "question": "A train 180 meters long passes a signal post in 9 seconds. What is its speed in km/h?",
                "options": ["60 km/h", "68 km/h", "72 km/h", "80 km/h"],
                "correct_answer": 2,
                "explanation": "Speed = 180/9 = 20 m/s. Converting to km/h: 20 * 18/5 = 72 km/h.",
                "topic": "Speed and Distance",
            },
        ],
    },
    {
        "slug": "logical-reasoning-patterns",
        "title": "Logical Reasoning — Sequences, Syllogisms & Deduction",
        "category": "aptitude_logical",
        "difficulty": "beginner",
        "time_limit_minutes": 12,
        "questions": [
            {
                "question": "Find the next number in the series: 3, 7, 15, 31, 63, ?",
                "options": ["95", "115", "127", "129"],
                "correct_answer": 2,
                "explanation": "Each term follows 2*prev + 1: 63*2 + 1 = 127.",
                "topic": "Number Series",
            },
            {
                "question": "Statements: All compilers are translators. Some translators are open-source. Which conclusion necessarily follows?",
                "options": [
                    "All compilers are open-source",
                    "Some open-source tools are translators",
                    "No compiler is open-source",
                    "All translators are compilers",
                ],
                "correct_answer": 1,
                "explanation": "From 'Some translators are open-source', its converse 'Some open-source tools are translators' always follows.",
                "topic": "Syllogisms",
            },
            {
                "question": "In a row of 25 students, Priya is 9th from the left. What is her position from the right?",
                "options": ["15th", "16th", "17th", "18th"],
                "correct_answer": 2,
                "explanation": "Position from right = 25 - 9 + 1 = 17th.",
                "topic": "Order and Ranking",
            },
            {
                "question": "If 'CAMPUS' is coded as 'DBNQVT', how is 'SKILL' coded?",
                "options": ["TLJMM", "TLKMM", "ULJMM", "TKJMM"],
                "correct_answer": 0,
                "explanation": "Each letter shifts forward by +1 in the alphabet: S->T, K->L, I->J, L->M, L->M.",
                "topic": "Coding-Decoding",
            },
            {
                "question": "Pointing to a photograph, Arun said, 'She is the daughter of my grandfather's only son.' How is she related to Arun?",
                "options": ["Cousin", "Mother", "Sister", "Aunt"],
                "correct_answer": 2,
                "explanation": "Grandfather's only son is Arun's father; his daughter is Arun's sister.",
                "topic": "Blood Relations",
            },
        ],
    },
    {
        "slug": "verbal-ability-comprehension",
        "title": "Verbal Ability — Grammar, Precision & Critical Reading",
        "category": "aptitude_verbal",
        "difficulty": "beginner",
        "time_limit_minutes": 10,
        "questions": [
            {
                "question": "Choose the grammatically correct sentence:",
                "options": [
                    "Neither the mentor nor the students was late.",
                    "Neither the mentor nor the students were late.",
                    "Neither the mentor or the students were late.",
                    "Neither the mentor nor the students is late.",
                ],
                "correct_answer": 1,
                "explanation": "With 'neither...nor', the verb agrees with the nearer subject ('students' -> plural 'were').",
                "topic": "Subject-Verb Agreement",
            },
            {
                "question": "Select the closest synonym for 'PRAGMATIC':",
                "options": ["Idealistic", "Practical", "Ambiguous", "Theoretical"],
                "correct_answer": 1,
                "explanation": "'Pragmatic' means dealing with things sensibly and realistically in a practical way.",
                "topic": "Vocabulary",
            },
            {
                "question": "Identify the sentence with the clearest professional conciseness:",
                "options": [
                    "Due to the fact that the API was down, we could not deploy.",
                    "Because the API was down, we could not deploy.",
                    "On account of the reason that the API was down, deployment failed.",
                    "The API being down was the reason why we could not deploy.",
                ],
                "correct_answer": 1,
                "explanation": "'Because' replaces wordy phrases like 'due to the fact that' cleanly.",
                "topic": "Sentence Correction",
            },
            {
                "question": "Fill in the blank: 'The team refactored the module _____ introduce regression bugs.'",
                "options": ["so as not to", "for not to", "in order that not", "lest not to"],
                "correct_answer": 0,
                "explanation": "'so as not to' is the standard idiomatic infinitive phrase expressing negative purpose.",
                "topic": "Usage",
            },
            {
                "question": "Select the antonym of 'MITIGATE':",
                "options": ["Alleviate", "Aggravate", "Moderate", "Soften"],
                "correct_answer": 1,
                "explanation": "'Mitigate' means to make less severe; 'aggravate' means to make worse.",
                "topic": "Antonyms",
            },
        ],
    },
    {
        "slug": "dsa-programming-mcqs",
        "title": "Technical Prep — Data Structures, Algorithms & Complexity",
        "category": "technical_programming",
        "difficulty": "intermediate",
        "time_limit_minutes": 15,
        "questions": [
            {
                "question": "What is the worst-case time complexity of binary search on a sorted array of n elements?",
                "options": ["O(1)", "O(log n)", "O(n)", "O(n log n)"],
                "correct_answer": 1,
                "explanation": "Binary search halves the search space each step, yielding O(log n) worst-case time.",
                "topic": "Algorithms",
            },
            {
                "question": "Which data structure is best suited for implementing BFS (Breadth-First Search) on a graph?",
                "options": ["Stack", "Queue", "Min-Heap", "Trie"],
                "correct_answer": 1,
                "explanation": "BFS explores vertices level-by-level using FIFO ordering provided by a Queue.",
                "topic": "Graphs",
            },
            {
                "question": "Which sorting algorithm guarantees O(n log n) worst-case time complexity without randomized pivots?",
                "options": ["Quick Sort", "Insertion Sort", "Merge Sort", "Bubble Sort"],
                "correct_answer": 2,
                "explanation": "Merge Sort always splits evenly and merges in linear time, guaranteeing O(n log n) worst case.",
                "topic": "Sorting",
            },
            {
                "question": "What property must a Directed Graph satisfy to have a valid topological ordering?",
                "options": ["It must be complete", "It must be acyclic (DAG)", "It must be weighted", "It must be bipartite"],
                "correct_answer": 1,
                "explanation": "Only Directed Acyclic Graphs (DAGs) admit a topological sort.",
                "topic": "Graphs",
            },
            {
                "question": "In Python, average-case lookup in a `dict` or `set` has what time complexity?",
                "options": ["O(1)", "O(log n)", "O(n)", "O(n^2)"],
                "correct_answer": 0,
                "explanation": "Hash table lookup in Python `dict` and `set` is O(1) on average.",
                "topic": "Hashing",
            },
        ],
    },
    {
        "slug": "cs-fundamentals-os-dbms-cn",
        "title": "CS Fundamentals — Operating Systems, DBMS & Networking",
        "category": "technical_cs_fundamentals",
        "difficulty": "intermediate",
        "time_limit_minutes": 15,
        "questions": [
            {
                "question": "In relational databases, what does the 'I' in ACID stand for?",
                "options": ["Indexing", "Isolation", "Integrity", "Idempotency"],
                "correct_answer": 1,
                "explanation": "ACID stands for Atomicity, Consistency, Isolation, and Durability.",
                "topic": "DBMS",
            },
            {
                "question": "Which HTTP status code indicates an authenticated user lacks permission to perform an action on a resource?",
                "options": ["401 Unauthorized", "403 Forbidden", "404 Not Found", "409 Conflict"],
                "correct_answer": 1,
                "explanation": "401 indicates missing/invalid authentication; 403 indicates insufficient authorization.",
                "topic": "Web & HTTP",
            },
            {
                "question": "Which of the following is NOT one of the four Coffman conditions required for deadlock?",
                "options": ["Mutual exclusion", "Hold and wait", "Preemptive scheduling", "Circular wait"],
                "correct_answer": 2,
                "explanation": "Deadlock requires NO preemption (alongside mutual exclusion, hold and wait, and circular wait).",
                "topic": "Operating Systems",
            },
            {
                "question": "Which PostgreSQL index type is the default for equality and range queries (`=`, `<`, `>`, `BETWEEN`)?",
                "options": ["GIN", "B-tree", "BRIN", "Hash"],
                "correct_answer": 1,
                "explanation": "B-tree is PostgreSQL's default index supporting equality, ordering, and range scans.",
                "topic": "Databases",
            },
            {
                "question": "Which transport-layer protocol provides reliable, ordered, congestion-controlled byte streams?",
                "options": ["UDP", "ICMP", "TCP", "ARP"],
                "correct_answer": 2,
                "explanation": "TCP provides connection-oriented, reliable, ordered delivery with flow and congestion control.",
                "topic": "Computer Networks",
            },
        ],
    },
]

COMPANY_PROFILES_SEED = [
    {
        "slug": "zoho-corp",
        "name": "Zoho Corporation",
        "industry": "Enterprise SaaS & Cloud Software",
        "eligibility_criteria": "B.E./B.Tech/MCA/M.Sc CS/IT (no active backlogs preferred; strong problem-solving focus over CGPA cutoffs).",
        "selection_process": [
            "Round 1: Written C/Java/Aptitude & Output Tracing",
            "Round 2: Low-level Programming (DSA, Strings, Matrix problems without built-in shortcuts)",
            "Round 3: Advanced System Design / Console Application Build",
            "Round 4: Technical + HR Interview",
        ],
        "prep_checklist": [
            "Practice array, matrix, and string manipulation without library helpers",
            "Build a clean OOP console application (e.g., Railway/Parking management)",
            "Review SQL joins, normalization, and HTTP fundamentals",
            "Prepare 2 deep-dive stories on projects from your Skill Passport",
        ],
        "target_roles": ["Member Technical Staff (MTS)", "Full-Stack Developer Intern"],
    },
    {
        "slug": "bosch-global-software",
        "name": "Bosch Global Software Technologies (BGSW)",
        "industry": "Automotive, Embedded Systems & Mobility",
        "eligibility_criteria": "B.E./B.Tech in ECE, EEE, EIE, Mechatronics, or CSE with >= 70% aggregate.",
        "selection_process": [
            "Round 1: Online Aptitude + Core Electronics/C Assessment",
            "Round 2: Technical Interview (Embedded C, Microcontrollers, UART/SPI/I2C/CAN, RTOS)",
            "Round 3: Managerial & HR Discussion",
        ],
        "prep_checklist": [
            "Master pointers, bitwise operations, volatile, and memory layout in C",
            "Review UART, SPI, I2C, and CAN protocol framing and arbitration",
            "Explain one hardware/firmware project with debugging evidence",
            "Complete Quantitative Aptitude & CS Fundamentals mock sets",
        ],
        "target_roles": ["Associate Software Engineer (Embedded)", "Firmware Intern"],
    },
    {
        "slug": "tcs-digital-prime",
        "name": "TCS Digital / Prime Track",
        "industry": "IT Services, Cloud & Digital Engineering",
        "eligibility_criteria": "B.E./B.Tech/M.E./M.Tech/MCA/M.Sc with >= 60% or 6.0 CGPA across 10th, 12th, and UG.",
        "selection_process": [
            "Round 1: TCS NQT Foundation (Numerical, Verbal, Reasoning)",
            "Round 2: Advanced Quantitative & Coding (2 live coding problems)",
            "Round 3: Technical + Managerial + HR Panel Interview",
        ],
        "prep_checklist": [
            "Time yourself on Quantitative, Logical, and Verbal aptitude sets",
            "Solve 25+ medium array/hashing/DP problems",
            "Review DBMS ACID properties, OOP concepts, and SDLC",
            "Verify resume projects with live GitHub repositories",
        ],
        "target_roles": ["Systems Engineer (Digital)", "Software Engineer (Prime)"],
    },
    {
        "slug": "razorpay-engineering",
        "name": "Razorpay",
        "industry": "FinTech & Payment Infrastructure",
        "eligibility_criteria": "Final/pre-final year CS/IT/ECE students with strong backend, API, and distributed systems fundamentals.",
        "selection_process": [
            "Round 1: Online Coding & SQL Challenge",
            "Round 2: Machine Coding / API Design Round",
            "Round 3: Data Structures, DB Transactions & Idempotency Deep Dive",
            "Round 4: Culture Fit & Engineering Leadership",
        ],
        "prep_checklist": [
            "Understand idempotency keys, database locks, and race-condition prevention",
            "Practice REST API design, authentication, and error handling",
            "Review PostgreSQL indexing and query optimization",
            "Document test coverage on your Skill Passport projects",
        ],
        "target_roles": ["SDE Intern", "Backend Software Engineer"],
    },
]


def seed_semifinal_modules(db: Session) -> dict[str, int]:
    """Seed achievements, opportunities, placement sets/questions, companies, and planner categories."""
    ach_added = 0
    for item in ACHIEVEMENTS_SEED:
        if db.scalar(select(AchievementDefinition).where(AchievementDefinition.slug == item["slug"])) is None:
            db.add(AchievementDefinition(**item))
            ach_added += 1

    cat_added = 0
    for slug, name in TASK_CATEGORIES_SEED:
        if db.scalar(select(TaskCategory).where(TaskCategory.slug == slug)) is None:
            db.add(TaskCategory(slug=slug, name=name))
            cat_added += 1

    opp_added = _seed_opportunities(db)

    set_added = 0
    q_added = 0
    for s_data in PLACEMENT_SETS_SEED:
        qset = db.scalar(
            select(PlacementQuestionSet).where(PlacementQuestionSet.slug == s_data["slug"])
        )
        if qset is None:
            qset = PlacementQuestionSet(
                slug=s_data["slug"],
                title=s_data["title"],
                category=s_data["category"],
                difficulty=s_data["difficulty"],
                time_limit_minutes=s_data["time_limit_minutes"],
                is_active=True,
            )
            db.add(qset)
            db.flush()
            set_added += 1

        for idx, q in enumerate(s_data["questions"], start=1):
            existing_q = db.scalar(
                select(PlacementQuestion).where(
                    PlacementQuestion.set_id == qset.id,
                    PlacementQuestion.order_index == idx,
                )
            )
            if existing_q is None:
                db.add(
                    PlacementQuestion(
                        set_id=qset.id,
                        order_index=idx,
                        question=q["question"],
                        options_json=q["options"],
                        correct_answer=q["correct_answer"],
                        explanation=q["explanation"],
                        topic=q["topic"],
                    )
                )
                q_added += 1

    comp_added = 0
    for c_data in COMPANY_PROFILES_SEED:
        if db.scalar(select(CompanyProfile).where(CompanyProfile.slug == c_data["slug"])) is None:
            db.add(
                CompanyProfile(
                    slug=c_data["slug"],
                    name=c_data["name"],
                    industry=c_data["industry"],
                    eligibility_criteria=c_data["eligibility_criteria"],
                    selection_process_json=c_data["selection_process"],
                    prep_checklist_json=c_data["prep_checklist"],
                    target_roles_json=c_data["target_roles"],
                    is_active=True,
                )
            )
            comp_added += 1

    db.commit()
    return {
        "achievements": ach_added,
        "task_categories": cat_added,
        "opportunities": opp_added,
        "placement_sets": set_added,
        "placement_questions": q_added,
        "company_profiles": comp_added,
    }
