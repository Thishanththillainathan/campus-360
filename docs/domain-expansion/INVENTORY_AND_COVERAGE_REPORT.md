# CAMPUS 360 — Pre-Expansion Catalogue Inventory & Missing-Fields Audit

**Audited Against:** Live PostgreSQL 16 (`campus360_db`, port `5435`, revision `0015_institutions_tenants`) and repository codebase prior to expansion migration `0016`.

## 1. Live Pre-Expansion Database Counts

| Domain Slug | Disciplines | Qualifications | Departments | Specializations | Careers | Linked Skills | Quiz Questions | Learning Tasks | Rubric Templates | Lab Projects | Interview Prompts | Global Pathways |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `engineering-technology` | 13 | 19 | 13 | 26 | 3 | 36 | 73 | 72 | 3 | 3 | 4 | 2 |
| `science` | 11 | 13 | 11 | 11 | 1 | 15 | 30 | 30 | 0 | 0 | 0 | 0 |
| `commerce-finance` | 8 | 10 | 8 | 9 | 1 | 9 | 18 | 18 | 2 | 1 | 1 | 1 |
| `management` | 8 | 9 | 8 | 9 | **0** | **0** | **0** | **0** | **0** | **0** | 1 | **0** |
| `arts-humanities` | 11 | 15 | 11 | 13 | 1 | 7 | 14 | 14 | 3 | 1 | 1 | **0** |
| `medicine-healthcare` | 9 | 10 | 9 | 10 | 1 | 6 | 12 | 12 | 2 | 1 | 1 | 1 |
| `law` | 7 | 8 | 7 | 8 | 1 | 5 | 10 | 10 | 2 | 1 | 1 | 1 |
| `agriculture-environmental` | 7 | 7 | 7 | 7 | 1 | 5 | 10 | 10 | 1 | 1 | **0** | **0** |
| `architecture-design` | 7 | 8 | 7 | 8 | 1 | 7 | 14 | 14 | 2 | 1 | 1 | **0** |
| `polytechnic-vocational` | 7 | 9 | 7 | 7 | 1 | 5 | 11 | 10 | 1 | **0** | **0** | **0** |

**Global totals pre-expansion:** `10` domains, `88` disciplines, `108` qualifications, `88` departments, `108` specializations, `11` careers, `58` unique skills, `61` prerequisite edges, `0` unlinked careers.

## 2. Structural & Schema Missing Fields / Tiers

1. **Missing `Field` Tier (`Domain → Field → Discipline`)**: `disciplines` attach directly to `education_domains` without grouping into recognized academic/industry fields.
2. **Missing Structured `Role` Tier (`Career → Role → Competencies`)**: `career_paths` only held a prose `target_role_summary` string; no normalized entry/mid/emerging `career_roles` rows existed.
3. **Missing `CertificationRecord` (`certifications`)**: Professional qualifications, regulatory exams, and vendor/body certifications lacked structured entities (issuing body, jurisdiction, level, official URL, verification status).
4. **Missing Regional Aliases & International Qualification Non-Equivalence Metadata (`discipline_aliases`, `qualification_equivalences`)**: International qualification names (e.g., US BS, UK BEng/MEng, Germany Diplom/Bachelor, India AICTE/UGC/NMC/BCI/NCVET) lacked explicit localized mapping and statutory non-equivalence notices.
5. **Missing Institution Custom Curriculum Configs (`institution_curriculum_configs`)**: `InstitutionCareerConfig` allowed featuring existing careers, but institutions could not configure custom degree/department names mapped to standardized disciplines/careers.
6. **Severe Depth Gaps by Domain**:
   - `management` had `0` careers, `0` linked skills, `0` quizzes, `0` learning tasks, `0` rubrics, `0` lab projects.
   - `science` had `0` rubric templates, `0` lab projects, `0` interview prompts, and only `1` career (`data-analyst`).
   - `agriculture-environmental` and `polytechnic-vocational` lacked interview prompts, global pathways, and multiple career tracks across sub-disciplines.
   - 7 of 10 domains had only a single career track, leaving the majority of the 88 disciplines unmapped to role/skill/assessment blueprints.
   - `career_paths` lacked dedicated structured `internship_expectations`, `certifications_json`, `progression_pathways_json`, and primary `discipline_slug` fields.
