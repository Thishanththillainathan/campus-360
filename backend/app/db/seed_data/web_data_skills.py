"""Full-Stack Web Developer and Data Analyst specific competencies, tasks, and quizzes."""

WEB_AND_DATA_SKILLS = [
    # --- Full-Stack Web Developer ---
    {
        "slug": "html-css",
        "name": "Semantic HTML & Modern CSS",
        "category": "Frontend",
        "description": "Accessible landmarks, forms, Flexbox/Grid layouts, and responsive design.",
        "tasks": [
            {
                "title": "Study semantic HTML landmarks and WCAG form labeling",
                "task_type": "reading",
                "description": "Ensure keyboard navigation, `<label for>` bindings, and responsive Flexbox/Grid layouts.",
                "resource_url": "https://developer.mozilla.org/en-US/docs/Learn/Accessibility/HTML",
                "estimated_hours": 3,
            },
            {
                "title": "Build a responsive multi-column card layout without fixed pixel widths",
                "task_type": "practice",
                "description": "Use CSS Grid `minmax()` and focus-visible rings verified across mobile and desktop viewports.",
                "resource_url": "https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_grid_layout",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "Why should interactive actions use `<button>` rather than a clickable `<div>`?",
                "options": [
                    "Buttons receive keyboard focus, Enter/Space activation, and screen-reader semantics automatically",
                    "`<div>` elements cannot have CSS classes",
                    "`<button>` disables CORS checks",
                    "`<div>` cannot trigger JavaScript events",
                ],
                "correct_index": 0,
                "explanation": "Native `<button>` elements provide built-in accessibility roles and keyboard interaction.",
            },
            {
                "prompt": "What is the minimum WCAG AA contrast ratio for normal-sized body text?",
                "options": ["2.0:1", "3.0:1", "4.5:1", "10.0:1"],
                "correct_index": 2,
                "explanation": "WCAG 2.1 AA requires at least 4.5:1 contrast for normal text and 3:1 for large text.",
            },
        ],
    },
    {
        "slug": "javascript-es6",
        "name": "Modern JavaScript (ES6+)",
        "category": "Frontend",
        "description": "Promises, async/await, closures, array methods, and event loop execution.",
        "tasks": [
            {
                "title": "Master async/await, Fetch error handling, and closures",
                "task_type": "reading",
                "description": "Understand microtasks vs macrotasks and why `fetch` does not reject on HTTP 4xx/5xx.",
                "resource_url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide",
                "estimated_hours": 4,
            },
            {
                "title": "Implement a debounced search filter with AbortController",
                "task_type": "practice",
                "description": "Cancel stale in-flight requests cleanly when input changes rapidly.",
                "resource_url": "https://developer.mozilla.org/en-US/docs/Web/API/AbortController",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "When using `fetch()`, how do you handle an HTTP 404 or 500 server response?",
                "options": [
                    "`fetch()` automatically throws an error on 404/500",
                    "Check `response.ok` explicitly because `fetch()` only rejects on network failures",
                    "Use `JSON.stringify(response)`",
                    "Add `mode: 'no-cors'`",
                ],
                "correct_index": 1,
                "explanation": "`fetch()` resolves normally for HTTP error statuses; you must inspect `response.ok` or `response.status`.",
            },
            {
                "prompt": "What does `Array.prototype.reduce` return?",
                "options": [
                    "Always a new array of the same length",
                    "A single accumulated value produced by running the reducer across all elements",
                    "Only boolean values",
                    "A mutated copy of the original object keys",
                ],
                "correct_index": 1,
                "explanation": "`reduce` folds an array into a single result such as a sum, map, or grouped object.",
            },
        ],
    },
    {
        "slug": "typescript",
        "name": "TypeScript Strict Typing",
        "category": "Frontend",
        "description": "Interfaces, union narrowing, generics, and strict null safety.",
        "tasks": [
            {
                "title": "Read TypeScript Handbook on Narrowing and Generics",
                "task_type": "reading",
                "description": "Replace `any` with `unknown`, discriminated unions, and typed API responses.",
                "resource_url": "https://www.typescriptlang.org/docs/handbook/2/narrowing.html",
                "estimated_hours": 4,
            },
            {
                "title": "Type a generic REST client wrapper with strict error classes",
                "task_type": "practice",
                "description": "Compile with `strict: true` and `noUnusedLocals: true` cleanly.",
                "resource_url": "https://www.typescriptlang.org/docs/handbook/2/generics.html",
                "estimated_hours": 3,
            },
        ],
        "questions": [
            {
                "prompt": "Why is `unknown` safer than `any` in TypeScript?",
                "options": [
                    "`unknown` forces type narrowing before accessing properties or calling methods",
                    "`unknown` is compiled into faster machine code",
                    "`any` is forbidden in browsers",
                    "`unknown` automatically validates JSON at runtime",
                ],
                "correct_index": 0,
                "explanation": "Using `unknown` prevents unchecked property access until you narrow the runtime type.",
            },
            {
                "prompt": "What does a discriminated union enable in TypeScript?",
                "options": [
                    "Exhaustive type narrowing based on a shared literal tag field",
                    "Automatic SQL schema generation",
                    "Bypassing `tsconfig` strict mode",
                    "Multi-threaded JS execution",
                ],
                "correct_index": 0,
                "explanation": "Switching on a literal property like `status: 'ok' | 'error'` narrows the payload type safely.",
            },
        ],
    },
    {
        "slug": "react-frontend",
        "name": "React & Component State",
        "category": "Frontend",
        "description": "Hooks, controlled forms, React Router, loading/error states, and derived state.",
        "tasks": [
            {
                "title": "Study React docs on Thinking in React and Effects",
                "task_type": "reading",
                "description": "Avoid redundant state and handle async cleanup inside `useEffect`.",
                "resource_url": "https://react.dev/learn/thinking-in-react",
                "estimated_hours": 4,
            },
            {
                "title": "Build a multi-step form with optimistic feedback and route protection",
                "task_type": "mini_project",
                "description": "Implement loading skeletons, error banners, and protected routes with React Router.",
                "resource_url": "https://reactrouter.com/en/main",
                "estimated_hours": 5,
            },
        ],
        "questions": [
            {
                "prompt": "Why should list items in React use a stable unique `key` rather than the array index when items can reorder?",
                "options": [
                    "Index keys can bind stale component state to the wrong item after insertions or sorting",
                    "React throws a syntax error for numeric keys",
                    "Unique keys encrypt DOM attributes",
                    "Index keys disable CSS styles",
                ],
                "correct_index": 0,
                "explanation": "Stable IDs let React reconcile DOM nodes and local state accurately when lists mutate.",
            },
            {
                "prompt": "When is `useEffect` unnecessary in React?",
                "options": [
                    "When synchronizing with a network fetch",
                    "When computing a value directly from existing props or state during render",
                    "When registering a window resize listener",
                    "When subscribing to an external store",
                ],
                "correct_index": 1,
                "explanation": "Derived values should be computed directly during render to avoid extra re-renders and stale state.",
            },
        ],
    },
    {
        "slug": "http-rest-apis",
        "name": "HTTP & RESTful API Design",
        "category": "Backend",
        "description": "Status codes, idempotency, pagination, content negotiation, and OpenAPI contracts.",
        "tasks": [
            {
                "title": "Review HTTP semantics, methods, and status codes",
                "task_type": "reading",
                "description": "Differentiate 401 vs 403, 409 conflict, 422 validation, and PUT vs PATCH.",
                "resource_url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Overview",
                "estimated_hours": 3,
            },
            {
                "title": "Design consistent JSON error schemas and pagination endpoints",
                "task_type": "practice",
                "description": "Document request/response models and status codes for a multi-resource API.",
                "resource_url": "https://swagger.io/specification/",
                "estimated_hours": 3,
            },
        ],
        "questions": [
            {
                "prompt": "What is the semantic difference between HTTP `401 Unauthorized` and `403 Forbidden`?",
                "options": [
                    "401 means missing/invalid authentication; 403 means authenticated but lacking permission",
                    "401 is for POST requests and 403 is for GET requests",
                    "403 triggers a browser password prompt automatically",
                    "They are identical",
                ],
                "correct_index": 0,
                "explanation": "401 challenges identity; 403 denies access to a known identity.",
            },
            {
                "prompt": "Which HTTP method is designed to be idempotent when replacing a resource?",
                "options": ["POST", "PUT", "CONNECT", "TRACE"],
                "correct_index": 1,
                "explanation": "Repeating an identical PUT request produces the same server state as sending it once.",
            },
        ],
    },
    {
        "slug": "sql-modeling",
        "name": "SQL & Relational Data Modeling",
        "category": "Data",
        "description": "Joins, aggregations, window functions, foreign keys, constraints, and indexes.",
        "tasks": [
            {
                "title": "Master PostgreSQL joins, CTEs, and window functions",
                "task_type": "reading",
                "description": "Practice GROUP BY, HAVING, ROW_NUMBER(), and LEFT JOIN filtering.",
                "resource_url": "https://www.postgresql.org/docs/current/tutorial.html",
                "estimated_hours": 5,
            },
            {
                "title": "Design a normalized schema with composite unique constraints and indexes",
                "task_type": "practice",
                "description": "Inspect query plans with `EXPLAIN ANALYZE` on indexed vs unindexed lookups.",
                "resource_url": "https://www.postgresql.org/docs/current/indexes.html",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "What happens when you filter the right-hand table of a `LEFT JOIN` inside the `WHERE` clause instead of the `ON` clause?",
                "options": [
                    "Rows with NULL right-hand matches are eliminated, turning it effectively into an INNER JOIN",
                    "PostgreSQL doubles the row count",
                    "Indexes are ignored forever",
                    "It converts NULLs into empty strings",
                ],
                "correct_index": 0,
                "explanation": "Predicates in `WHERE` execute after the join and discard NULL-extended rows unless `IS NULL` is allowed.",
            },
            {
                "prompt": "Why do foreign keys and unique constraints belong in the database rather than only in application code?",
                "options": [
                    "They guarantee integrity even under concurrent requests or multiple writers",
                    "They eliminate the need for backups",
                    "They encrypt column values",
                    "They speed up JSON serialization",
                ],
                "correct_index": 0,
                "explanation": "Database constraints enforce atomic invariants across concurrent transactions.",
            },
        ],
    },
    {
        "slug": "backend-fastapi-node",
        "name": "Backend Services (FastAPI & ORMs)",
        "category": "Backend",
        "description": "Dependency injection, Pydantic validation, ORM transactions, and migrations.",
        "tasks": [
            {
                "title": "Complete FastAPI tutorial on dependencies, Pydantic, and SQL databases",
                "task_type": "reading",
                "description": "Separate router handlers, schemas, and transactional database sessions.",
                "resource_url": "https://fastapi.tiangolo.com/tutorial/",
                "estimated_hours": 5,
            },
            {
                "title": "Write Alembic migrations and transactional CRUD endpoints",
                "task_type": "mini_project",
                "description": "Implement input validation, rollback handling, and parameterized SQLAlchemy queries.",
                "resource_url": "https://alembic.sqlalchemy.org/en/latest/tutorial.html",
                "estimated_hours": 5,
            },
        ],
        "questions": [
            {
                "prompt": "Why should SQLAlchemy queries bind parameters rather than interpolating f-strings into SQL?",
                "options": [
                    "Parameterized queries prevent SQL injection and allow query plan reuse",
                    "f-strings are invalid Python syntax inside functions",
                    "SQLAlchemy cannot return lists from raw SQL",
                    "Binding parameters compresses network packets",
                ],
                "correct_index": 0,
                "explanation": "Bound parameters keep user input strictly as data, preventing SQL injection.",
            },
            {
                "prompt": "What does `Depends(get_db)` achieve in FastAPI?",
                "options": [
                    "Per-request session creation and guaranteed cleanup in a `finally` block",
                    "Automatic database sharding",
                    "Client-side caching in localStorage",
                    "Password hashing",
                ],
                "correct_index": 0,
                "explanation": "Yield dependencies open a clean session per request and close it once the response finishes.",
            },
        ],
    },
    {
        "slug": "auth-web-security",
        "name": "Authentication & Web Security",
        "category": "Security",
        "description": "Password hashing, JWT tradeoffs, CORS, rate limiting, and IDOR prevention.",
        "tasks": [
            {
                "title": "Review OWASP Top 10 and Broken Object Level Authorization (IDOR)",
                "task_type": "reading",
                "description": "Verify server-side ownership checks, bcrypt/argon2 hashing, and strict CORS allow-lists.",
                "resource_url": "https://owasp.org/www-project-top-ten/",
                "estimated_hours": 4,
            },
            {
                "title": "Implement Bearer JWT auth with per-user ownership tests",
                "task_type": "practice",
                "description": "Verify User A cannot read or mutate User B's records and test expired tokens.",
                "resource_url": "https://fastapi.tiangolo.com/tutorial/security/",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "How do you prevent IDOR (Insecure Direct Object Reference) in a `/tasks/{task_id}` endpoint?",
                "options": [
                    "Filter the query by BOTH `task_id` AND `user_id == current_user.id` server-side",
                    "Use UUIDs and skip checking ownership",
                    "Send `user_id` in a hidden form field",
                    "Enable CORS wildcard `*`",
                ],
                "correct_index": 0,
                "explanation": "Every object lookup must verify ownership against the authenticated user on the server.",
            },
            {
                "prompt": "Why is bcrypt or Argon2 preferred over SHA-256 for storing passwords?",
                "options": [
                    "They are intentionally slow, salted, and memory/work-factor tuned against GPU brute-force attacks",
                    "SHA-256 cannot hash strings longer than 8 characters",
                    "bcrypt allows decrypting passwords back to plaintext",
                    "SHA-256 is only for integers",
                ],
                "correct_index": 0,
                "explanation": "Adaptive password-hashing functions resist parallel cracking hardware.",
            },
        ],
    },
    {
        "slug": "testing-automated",
        "name": "Automated Testing (Pytest & Vitest)",
        "category": "Quality",
        "description": "Unit tests, API integration tests, fixtures, and frontend component assertions.",
        "tasks": [
            {
                "title": "Study Pytest fixtures and FastAPI TestClient patterns",
                "task_type": "reading",
                "description": "Write isolated test suites covering happy paths, validation errors, and auth boundaries.",
                "resource_url": "https://docs.pytest.org/en/stable/getting-started.html",
                "estimated_hours": 4,
            },
            {
                "title": "Add React Testing Library tests for protected routes and forms",
                "task_type": "practice",
                "description": "Assert accessible roles, redirect behavior, and state updates in Vitest.",
                "resource_url": "https://vitest.dev/guide/",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "Why should pure business logic (like a scoring engine) be unit-tested without HTTP or database dependencies?",
                "options": [
                    "Pure unit tests run in milliseconds, isolate edge cases cleanly, and prove determinism",
                    "HTTP tests cannot check numbers",
                    "Databases do not support assertions",
                    "Pytest forbids importing SQLAlchemy",
                ],
                "correct_index": 0,
                "explanation": "Decoupled pure logic lets you exhaustively verify edge cases fast and reliably.",
            },
            {
                "prompt": "What does `TestClient` in FastAPI allow you to test?",
                "options": [
                    "Full routing, Pydantic validation, dependencies, and status codes in-process",
                    "CSS Flexbox rendering in Chrome",
                    "Docker daemon startup",
                    "DNS TTL propagation",
                ],
                "correct_index": 0,
                "explanation": "TestClient exercises the full ASGI request/response pipeline.",
            },
        ],
    },
    {
        "slug": "docker-containers",
        "name": "Docker & Local Containers",
        "category": "DevOps",
        "description": "Dockerfiles, multi-stage builds, Compose networking, volumes, and healthchecks.",
        "tasks": [
            {
                "title": "Learn Dockerfile best practices and layer caching",
                "task_type": "reading",
                "description": "Order dependency installs before source copies and use non-root container users.",
                "resource_url": "https://docs.docker.com/build/building/best-practices/",
                "estimated_hours": 3,
            },
            {
                "title": "Run PostgreSQL and an API service together via Docker Compose",
                "task_type": "practice",
                "description": "Configure named volumes, `pg_isready` healthchecks, and environment files.",
                "resource_url": "https://docs.docker.com/compose/",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "Why do Dockerfiles copy `package.json` or `pyproject.toml` before copying the rest of `src/`?",
                "options": [
                    "To cache installed dependencies across code edits and avoid reinstalling every build",
                    "Because Docker cannot copy folders larger than 1 MB",
                    "To strip comments from source code",
                    "To expose container ports automatically",
                ],
                "correct_index": 0,
                "explanation": "Layer caching skips re-downloading dependencies when only application source changes.",
            },
            {
                "prompt": "Why should Postgres containers mount a named Docker volume?",
                "options": [
                    "So database data persists across container restarts and recreations",
                    "To disable SQL constraints",
                    "To expose port 5432 publicly on the internet",
                    "To reduce image size",
                ],
                "correct_index": 0,
                "explanation": "Container filesystems are ephemeral; named volumes persist database state safely.",
            },
        ],
    },
    {
        "slug": "ci-cd-deployment",
        "name": "CI/CD & Cloud Deployment",
        "category": "DevOps",
        "description": "Automated test pipelines, environment separation, TLS, and zero-downtime deploys.",
        "tasks": [
            {
                "title": "Configure automated build & test workflows in GitHub Actions",
                "task_type": "reading",
                "description": "Run backend tests, frontend typecheck, and production builds on every push.",
                "resource_url": "https://docs.github.com/en/actions/use-cases-and-examples/building-and-testing",
                "estimated_hours": 3,
            },
            {
                "title": "Deploy a React SPA + FastAPI + Managed Postgres stack",
                "task_type": "mini_project",
                "description": "Configure production CORS, SSL DB connection strings, and health checks.",
                "resource_url": "https://vercel.com/docs",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "What happens if you deploy a React Router SPA without an index.html rewrite rule?",
                "options": [
                    "Refreshing nested routes like `/dashboard` returns a 404 from the static host",
                    "CSS fonts disappear",
                    "JWT tokens expire immediately",
                    "Vite bundles fail to minify",
                ],
                "correct_index": 0,
                "explanation": "Static hosts need a fallback rewrite to `/index.html` so client-side routing handles nested paths.",
            },
            {
                "prompt": "Why should `--proxy-headers` be enabled when running Uvicorn behind Vercel/Fly/Render?",
                "options": [
                    "So the app and rate limiter see the real client IP/protocol from `X-Forwarded-For`",
                    "To bypass HTTPS encryption",
                    "To disable Alembic migrations",
                    "To run SQL queries without a pool",
                ],
                "correct_index": 0,
                "explanation": "Reverse proxies terminate TLS and forward client metadata via forwarded headers.",
            },
        ],
    },
    {
        "slug": "system-design-caching",
        "name": "Performance, Caching & Observability",
        "category": "Architecture",
        "description": "Indexing, N+1 query avoidance, structured logging, and rate-limiting patterns.",
        "tasks": [
            {
                "title": "Identify and eliminate N+1 ORM queries",
                "task_type": "reading",
                "description": "Use eager loading (`joinedload` / `selectinload`) and inspect query counts.",
                "resource_url": "https://docs.sqlalchemy.org/en/20/orm/queryguide/relationships.html",
                "estimated_hours": 3,
            },
            {
                "title": "Add structured request logging without leaking sensitive headers",
                "task_type": "practice",
                "description": "Log method, path, status, and latency while redacting Authorization and secrets.",
                "resource_url": "https://docs.python.org/3/library/logging.html",
                "estimated_hours": 3,
            },
        ],
        "questions": [
            {
                "prompt": "What is an N+1 query problem in an ORM?",
                "options": [
                    "Executing 1 query for parent rows plus N separate queries inside a loop for child relations",
                    "Creating 1 extra index on a table",
                    "Using more than 1 database migration",
                    "Returning HTTP 201 instead of 200",
                ],
                "correct_index": 0,
                "explanation": "Eager loading (`selectinload`) fetches related records in a constant number of queries.",
            },
            {
                "prompt": "Which values must NEVER be written to application logs?",
                "options": [
                    "HTTP status codes",
                    "Passwords, raw JWT tokens, and database credentials",
                    "Endpoint paths",
                    "Request durations",
                ],
                "correct_index": 1,
                "explanation": "Logging credentials or bearer tokens turns log files into security breaches.",
            },
        ],
    },
    # --- Data Analyst ---
    {
        "slug": "spreadsheets-modeling",
        "name": "Spreadsheet Modeling & Pivot Analysis",
        "category": "Analytics",
        "description": "Lookup formulas, pivot tables, cohort summaries, and error-free financial/KPI sheets.",
        "tasks": [
            {
                "title": "Practice multi-criteria aggregations (`SUMIFS`, `XLOOKUP`, Pivot Tables)",
                "task_type": "reading",
                "description": "Structure raw data vs summary tabs cleanly without hardcoded magic numbers.",
                "resource_url": "https://support.google.com/docs/topic/9054603",
                "estimated_hours": 3,
            },
            {
                "title": "Build a clean cohort retention summary sheet from sample CSV data",
                "task_type": "practice",
                "description": "Validate totals with cross-checks and clear unit labels.",
                "resource_url": "https://support.google.com/docs/answer/1272900",
                "estimated_hours": 3,
            },
        ],
        "questions": [
            {
                "prompt": "Why should raw source data be kept on a separate tab from pivot summaries and KPI formulas?",
                "options": [
                    "To keep raw records auditable and prevent accidental overwrites when formulas update",
                    "Spreadsheets forbid formulas on the first tab",
                    "Pivot tables only work across separate files",
                    "It doubles calculation speed automatically",
                ],
                "correct_index": 0,
                "explanation": "Separating raw data, staging transforms, and presentation keeps models reproducible.",
            },
            {
                "prompt": "Which function aggregates values across multiple conditions in a spreadsheet?",
                "options": ["VLOOKUP", "SUMIFS", "CONCAT", "TRIM"],
                "correct_index": 1,
                "explanation": "`SUMIFS` sums a range where multiple criteria ranges match.",
            },
        ],
    },
    {
        "slug": "descriptive-statistics",
        "name": "Descriptive Statistics & Distributions",
        "category": "Statistics",
        "description": "Mean vs median, IQR, variance, percentiles, skewness, and outlier robustness.",
        "tasks": [
            {
                "title": "Review measures of center, spread, and skewed distributions",
                "task_type": "reading",
                "description": "Understand when median/IQR outperforms mean/standard deviation.",
                "resource_url": "https://www.itl.nist.gov/div898/handbook/eda/section3/eda35.htm",
                "estimated_hours": 4,
            },
            {
                "title": "Compute percentiles and outlier flags on skewed latency/salary data",
                "task_type": "practice",
                "description": "Compare p50, p90, p99 and mean on right-skewed distributions.",
                "resource_url": "https://docs.scipy.org/doc/scipy/reference/stats.html",
                "estimated_hours": 3,
            },
        ],
        "questions": [
            {
                "prompt": "When analyzing right-skewed Indian graduate salary data with a few extreme outliers, which metric best represents the typical student?",
                "options": ["Mean", "Median (p50)", "Range (max - min)", "Variance"],
                "correct_index": 1,
                "explanation": "The median is robust against extreme high-end outliers that pull the mean upward.",
            },
            {
                "prompt": "What does the Interquartile Range (IQR = Q3 - Q1) measure?",
                "options": [
                    "The spread of the middle 50% of observations",
                    "The difference between the maximum and minimum",
                    "The correlation between two variables",
                    "The sample size",
                ],
                "correct_index": 0,
                "explanation": "IQR captures dispersion of the central 50% without sensitivity to tails.",
            },
        ],
    },
    {
        "slug": "probability-hypothesis",
        "name": "Probability & Hypothesis Testing",
        "category": "Statistics",
        "description": "Conditional probability, Bayes' theorem, p-values, confidence intervals, and power.",
        "tasks": [
            {
                "title": "Review hypothesis testing, Type I/II errors, and confidence intervals",
                "task_type": "reading",
                "description": "Distinguish statistical significance from practical effect size.",
                "resource_url": "https://www.itl.nist.gov/div898/handbook/prc/section1/prc13.htm",
                "estimated_hours": 4,
            },
            {
                "title": "Run t-tests and chi-square independence checks in SciPy",
                "task_type": "practice",
                "description": "Check test assumptions before interpreting p-values and confidence intervals.",
                "resource_url": "https://docs.scipy.org/doc/scipy/tutorial/stats.html",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "What does a p-value of 0.03 mean when alpha = 0.05?",
                "options": [
                    "There is a 97% chance the alternative hypothesis is proven true forever",
                    "Assuming the null hypothesis is true, observing data at least this extreme has 3% probability",
                    "The effect size is 3%",
                    "The sample data contains 3% errors",
                ],
                "correct_index": 1,
                "explanation": "A p-value is the conditional probability of the observed extremeness under the null hypothesis.",
            },
            {
                "prompt": "Why does running 20 independent significance tests at alpha=0.05 create false positives?",
                "options": [
                    "Multiple comparisons inflate the family-wise Type I error rate unless corrected",
                    "p-values cannot be computed more than 10 times",
                    "Confidence intervals become negative",
                    "Sample variance drops to zero",
                ],
                "correct_index": 0,
                "explanation": "With 20 tests under true null hypotheses, ~1 false positive is expected by chance alone.",
            },
        ],
    },
    {
        "slug": "pandas-wrangling",
        "name": "Data Wrangling with pandas",
        "category": "Analytics",
        "description": "GroupBy, merges, datetime resampling, missing values, and vectorized transforms.",
        "tasks": [
            {
                "title": "Complete pandas 10-minute guide and GroupBy split-apply-combine",
                "task_type": "reading",
                "description": "Replace slow row loops with vectorized column operations and `.loc` indexing.",
                "resource_url": "https://pandas.pydata.org/docs/user_guide/10min.html",
                "estimated_hours": 4,
            },
            {
                "title": "Join multi-table order/user datasets and handle duplicate keys",
                "task_type": "practice",
                "description": "Use `merge(..., validate='many_to_one')` to catch unexpected fan-out joins.",
                "resource_url": "https://pandas.pydata.org/docs/user_guide/merging.html",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "Why is `pd.merge(..., validate='many_to_one')` valuable in data pipelines?",
                "options": [
                    "It fails loudly if duplicate keys in the lookup table would silently multiply rows",
                    "It converts strings to floats",
                    "It automatically draws a bar chart",
                    "It drops all NaN rows",
                ],
                "correct_index": 0,
                "explanation": "Join cardinality assertions catch silent row-multiplication bugs early.",
            },
            {
                "prompt": "Why should you prefer vectorized pandas operations over `df.iterrows()`?",
                "options": [
                    "Vectorized C/NumPy operations are orders of magnitude faster and cleaner",
                    "`iterrows()` deletes columns",
                    "`iterrows()` only works on integer indexes",
                    "Vectorized ops ignore memory limits",
                ],
                "correct_index": 0,
                "explanation": "`iterrows()` creates Series objects per row in Python, whereas vectorized calls run in compiled loops.",
            },
        ],
    },
    {
        "slug": "numpy-numerical",
        "name": "Numerical Computing with NumPy",
        "category": "Analytics",
        "description": "N-dimensional arrays, broadcasting, masking, and linear algebra basics.",
        "tasks": [
            {
                "title": "Study NumPy broadcasting rules and boolean masking",
                "task_type": "reading",
                "description": "Master array shapes, axis reductions, and avoiding unintended copies.",
                "resource_url": "https://numpy.org/doc/stable/user/absolute_beginners.html",
                "estimated_hours": 3,
            },
            {
                "title": "Implement z-score normalization and cosine similarity in NumPy",
                "task_type": "practice",
                "description": "Compute column-wise statistics using `axis=0` without Python loops.",
                "resource_url": "https://numpy.org/doc/stable/user/basics.broadcasting.html",
                "estimated_hours": 3,
            },
        ],
        "questions": [
            {
                "prompt": "Given `arr = np.array([[1, 2], [3, 4]])`, what does `arr.mean(axis=0)` compute?",
                "options": [
                    "Row means `[1.5, 3.5]`",
                    "Column means `[2.0, 3.0]`",
                    "Scalar global mean `2.5`",
                    "It raises a ShapeError",
                ],
                "correct_index": 1,
                "explanation": "`axis=0` collapses across rows, returning one mean per column.",
            },
            {
                "prompt": "What does NumPy broadcasting allow?",
                "options": [
                    "Element-wise operations between arrays of compatible shapes without duplicating memory",
                    "Sending arrays over HTTP",
                    "Converting CSV files to SQL",
                    "Sorting dictionaries",
                ],
                "correct_index": 0,
                "explanation": "Broadcasting virtually expands unit/missing leading dimensions during array arithmetic.",
            },
        ],
    },
    {
        "slug": "data-cleaning-eda",
        "name": "Data Cleaning & Exploratory Analysis",
        "category": "Analytics",
        "description": "Schema validation, missingness diagnostics, deduplication, and sanity checks.",
        "tasks": [
            {
                "title": "Run a structured EDA checklist on messy tabular datasets",
                "task_type": "reading",
                "description": "Audit nulls, impossible ranges, date timezones, and category typos.",
                "resource_url": "https://pandas.pydata.org/docs/user_guide/missing_data.html",
                "estimated_hours": 4,
            },
            {
                "title": "Build a reproducible cleaning script with automated assertions",
                "task_type": "mini_project",
                "description": "Verify row counts, unique IDs, and non-negative metrics before and after cleaning.",
                "resource_url": "https://www.itl.nist.gov/div898/handbook/eda/eda.htm",
                "estimated_hours": 5,
            },
        ],
        "questions": [
            {
                "prompt": "Before dropping rows with missing values (`dropna()`), what should a data analyst check first?",
                "options": [
                    "Whether missingness is systematic (MNAR/MAR) and would bias the analysis if dropped",
                    "Whether the CSV file name is uppercase",
                    "Whether matplotlib is imported",
                    "Always drop all rows with any null immediately",
                ],
                "correct_index": 0,
                "explanation": "Blindly dropping missing records can severely bias conclusions if missingness correlates with an outcome.",
            },
            {
                "prompt": "Why is Simpson's paradox critical during exploratory analysis?",
                "options": [
                    "An aggregate trend can reverse when data is disaggregated by a confounding subgroup",
                    "It prevents division by zero",
                    "It replaces SQL joins",
                    "It only applies to time-series clocks",
                ],
                "correct_index": 0,
                "explanation": "Lurking confounders can invert overall averages compared to subgroup trends.",
            },
        ],
    },
    {
        "slug": "data-visualization",
        "name": "Data Visualization & Chart Literacy",
        "category": "Visualization",
        "description": "Choosing honest encodings, clear labels, colorblind-safe palettes, and zero clutter.",
        "tasks": [
            {
                "title": "Practice Matplotlib & Seaborn publication-grade plots",
                "task_type": "reading",
                "description": "Choose bar/line/scatter/box plots appropriately with direct labels and zero-based bar axes.",
                "resource_url": "https://matplotlib.org/stable/tutorials/index.html",
                "estimated_hours": 4,
            },
            {
                "title": "Redesign a cluttered chart into a clear comparative visual",
                "task_type": "practice",
                "description": "Remove 3D effects, dual axes where misleading, and annotate key takeaways.",
                "resource_url": "https://seaborn.pydata.org/tutorial.html",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "Why must bar charts encoding quantities almost always start their value axis at zero?",
                "options": [
                    "Bar length encodes magnitude visually; a truncated axis exaggerates small differences",
                    "Matplotlib refuses to render non-zero axes",
                    "Zero axes hide missing values",
                    "Pie charts require it",
                ],
                "correct_index": 0,
                "explanation": "Truncated bar baselines distort visual proportions between categories.",
            },
            {
                "prompt": "Why should color never be the sole channel conveying status in a chart?",
                "options": [
                    "Color-vision deficiency and grayscale printing make color-only distinctions unreadable",
                    "Browsers only support 16 colors",
                    "CSS gradients fail on mobile",
                    "Legends cannot show colors",
                ],
                "correct_index": 0,
                "explanation": "Pair color with labels, patterns, or icons for accessibility.",
            },
        ],
    },
    {
        "slug": "bi-dashboards",
        "name": "KPI Design & BI Dashboards",
        "category": "Visualization",
        "description": "Metric trees, denominator clarity, drill-down filters, and refresh cadence.",
        "tasks": [
            {
                "title": "Design a North-Star metric tree with leading and guardrail metrics",
                "task_type": "reading",
                "description": "Define exact metric formulas, time grains, and exclusion rules.",
                "resource_url": "https://support.google.com/looker-studio/answer/6283323",
                "estimated_hours": 3,
            },
            {
                "title": "Prototype an interactive KPI dashboard backed by SQL views",
                "task_type": "mini_project",
                "description": "Ensure every chart answers a concrete decision question with explicit units.",
                "resource_url": "https://www.postgresql.org/docs/current/sql-createview.html",
                "estimated_hours": 5,
            },
        ],
        "questions": [
            {
                "prompt": "Why should KPI dashboards pair a growth metric with a guardrail metric?",
                "options": [
                    "To ensure optimizing one number (e.g., clicks) does not silently degrade quality or retention",
                    "To make the dashboard have twice as many colors",
                    "To avoid writing SQL WHERE clauses",
                    "To satisfy CSV formatting rules",
                ],
                "correct_index": 0,
                "explanation": "Guardrail metrics expose unintended regressions caused by narrow metric gaming.",
            },
            {
                "prompt": "What must every KPI card display to prevent misinterpretation?",
                "options": [
                    "Exact time window, unit/percentage basis, and comparison baseline",
                    "A 3D pie animation",
                    "Raw SQL table names",
                    "User passwords",
                ],
                "correct_index": 0,
                "explanation": "Without scope, window, and denominator, percentages are ambiguous.",
            },
        ],
    },
    {
        "slug": "ab-testing",
        "name": "A/B Testing & Experimentation",
        "category": "Statistics",
        "description": "Randomization units, sample size estimation, peeking pitfalls, and SRM checks.",
        "tasks": [
            {
                "title": "Study online A/B experimentation pitfalls (peeking & SRM)",
                "task_type": "reading",
                "description": "Understand fixed-horizon testing, Sample Ratio Mismatch, and novelty effects.",
                "resource_url": "https://www.itl.nist.gov/div898/handbook/pmd/section3/pmd33.htm",
                "estimated_hours": 4,
            },
            {
                "title": "Compute required sample size and analyze a mock experiment result",
                "task_type": "practice",
                "description": "Verify randomization split with a chi-square test before evaluating conversion lift.",
                "resource_url": "https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.chisquare.html",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "What is 'peeking' in an A/B test, and why is it dangerous?",
                "options": [
                    "Stopping early as soon as p < 0.05 inflates false positives well above the nominal alpha",
                    "Checking SQL logs during deployment",
                    "Using stratified sampling",
                    "Testing on mobile browsers",
                ],
                "correct_index": 0,
                "explanation": "Repeatedly testing interim results without sequential correction breaks Type I error guarantees.",
            },
            {
                "prompt": "What does a Sample Ratio Mismatch (SRM) indicate?",
                "options": [
                    "The observed control/treatment traffic split differs significantly from the intended ratio due to a bug",
                    "The treatment won by a huge margin",
                    "The dataset is normally distributed",
                    "The database index is missing",
                ],
                "correct_index": 0,
                "explanation": "SRM invalidates causal comparisons until the logging or assignment bug is fixed.",
            },
        ],
    },
    {
        "slug": "regression-modeling",
        "name": "Regression & Predictive Modeling",
        "category": "Analytics",
        "description": "Linear/logistic regression, train/test splits, residual diagnostics, and R2/RMSE.",
        "tasks": [
            {
                "title": "Complete scikit-learn supervised linear & logistic modeling guide",
                "task_type": "reading",
                "description": "Prevent data leakage with `Pipeline` and evaluate held-out test metrics.",
                "resource_url": "https://scikit-learn.org/stable/modules/linear_model.html",
                "estimated_hours": 4,
            },
            {
                "title": "Fit a baseline regression model and inspect residual plots",
                "task_type": "practice",
                "description": "Compare RMSE/MAE against a dummy baseline and check heteroscedasticity.",
                "resource_url": "https://scikit-learn.org/stable/modules/model_evaluation.html",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "Why must feature scaling (`StandardScaler`) be fit ONLY on the training split inside a pipeline?",
                "options": [
                    "Fitting on the full dataset leaks test-set distribution statistics into training",
                    "`StandardScaler` deletes test rows",
                    "scikit-learn raises an error on test data",
                    "Test sets do not have numeric columns",
                ],
                "correct_index": 0,
                "explanation": "Data leakage produces overly optimistic validation scores that fail in production.",
            },
            {
                "prompt": "Which metric is most appropriate for evaluating a regression model in the target's original units?",
                "options": ["Accuracy", "RMSE or MAE", "ROC-AUC", "F1-score"],
                "correct_index": 1,
                "explanation": "MAE and RMSE measure prediction error magnitude in the target variable's units.",
            },
        ],
    },
    {
        "slug": "etl-pipelines",
        "name": "Automated ETL & Data Pipelines",
        "category": "Data",
        "description": "Idempotent ingestion, incremental loads, schema checks, and scheduling.",
        "tasks": [
            {
                "title": "Design idempotent batch ingestion workflows",
                "task_type": "reading",
                "description": "Use upserts, watermarks, and dead-letter validation so reruns never duplicate data.",
                "resource_url": "https://www.postgresql.org/docs/current/sql-insert.html",
                "estimated_hours": 4,
            },
            {
                "title": "Build a scheduled Python + Postgres upsert script",
                "task_type": "practice",
                "description": "Load CSV snapshots idempotently using `ON CONFLICT DO UPDATE`.",
                "resource_url": "https://www.psycopg.org/psycopg3/docs/",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "What does it mean for an ETL pipeline job to be idempotent?",
                "options": [
                    "Re-running the job for the same window produces the exact same target state without duplicates",
                    "The job runs in under 1 second",
                    "The job deletes the entire database first",
                    "It ignores failed rows silently",
                ],
                "correct_index": 0,
                "explanation": "Idempotency makes retries and backfills safe.",
            },
            {
                "prompt": "Why should schema validation run at ingestion time?",
                "options": [
                    "To catch upstream column renames or type shifts before corrupting downstream tables",
                    "To compress PNGs",
                    "To bypass PostgreSQL foreign keys",
                    "To increase query latency",
                ],
                "correct_index": 0,
                "explanation": "Failing early on contract breaks protects downstream analytics.",
            },
        ],
    },
    {
        "slug": "stakeholder-storytelling",
        "name": "Analytical Storytelling & Recommendations",
        "category": "Communication",
        "description": "Framing business questions, stating limitations honestly, and actionable briefs.",
        "tasks": [
            {
                "title": "Structure an executive insight memo (Question -> Evidence -> Action)",
                "task_type": "reading",
                "description": "Lead with the decision recommendation, backed by quantified uncertainty and caveats.",
                "resource_url": "https://www.itl.nist.gov/div898/handbook/eda/section1/eda11.htm",
                "estimated_hours": 3,
            },
            {
                "title": "Write a 1-page decision brief from your EDA notebook",
                "task_type": "practice",
                "description": "Translate statistical findings into concrete next actions and explicit limitations.",
                "resource_url": "https://matplotlib.org/stable/users/explain/quick_start.html",
                "estimated_hours": 3,
            },
        ],
        "questions": [
            {
                "prompt": "When presenting an observational correlation to stakeholders, what must an analyst state explicitly?",
                "options": [
                    "Correlation alone does not prove causation, plus key confounders or data limits",
                    "That the model is 100% certain",
                    "Only show positive metrics and omit caveats",
                    "Replace numbers with vague adjectives",
                ],
                "correct_index": 0,
                "explanation": "Honest scope and confounding caveats prevent flawed business decisions.",
            },
            {
                "prompt": "What is the most effective order for a stakeholder analytics brief?",
                "options": [
                    "20 slides of SQL code followed by the conclusion",
                    "Core takeaway & recommendation first, then supporting evidence and assumptions",
                    "Random charts without titles",
                    "Raw log dumps",
                ],
                "correct_index": 1,
                "explanation": "Decision-makers benefit from an executive takeaway upfront followed by verifiable evidence.",
            },
        ],
    },
]
