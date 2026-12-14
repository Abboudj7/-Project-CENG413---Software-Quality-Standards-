# TraceBoard — CENG413 Software Quality Standards

**TraceBoard** is a full-stack requirements, sprint, and test execution tracker built with **Python, Flask, and PostgreSQL** for **CENG413 (Software Quality Standards)**. It provides end-to-end software quality traceability from high-level project planning down to step-by-step test verification and live sprint boards.

---

## Table of Contents

1. [Core Workflow & Features](#core-workflow--features)
2. [Business Rules & Automated Status Logic](#business-rules--automated-status-logic)
3. [Security & Data Integrity Guardrails](#security--data-integrity-guardrails)
4. [Database Schema](#database-schema)
5. [Routes & Endpoints Reference](#routes--endpoints-reference)
6. [Project Structure](#project-structure)
7. [Local Setup & Running](#local-setup--running)
8. [Automated Testing (`pytest`)](#automated-testing-pytest)
9. [Docker & Production Deployment](#docker--production-deployment)
10. [AI Use Log](#ai-use-log)

---

## Core Workflow & Features

TraceBoard connects product planning, quality assurance, and sprint delivery in three connected stages:

1. **Plan Work & Requirements (`/projects`):**
   - Create and manage **Projects**, organize work into prioritized **Epics** (`high`, `medium`, `low`), and define **Requirements** with explicit **Acceptance Criteria**.
   - Filter requirements by verification status (`All`, `Verified`, `Failed`, `Waiting`) and archive/reopen completed projects.
2. **Author & Execute Test Cases (`/test-cases`):**
   - Link **Test Cases** to specific requirements, author ordered verification **Test Steps**, and duplicate existing suites with one click (`Copy`).
   - Run interactive execution checklists (`Pending`, `Passed`, `Failed`) with optional `http://` or `https://` artifact/CI evidence links.
   - Automatically record immutable step-by-step snapshots in **Execution History** (paginated at **50 runs per page**) so editing test steps later never alters historical audit records.
3. **Track Live Sprints (`/sprints`):**
   - Create **Sprints** and manage their lifecycle (`planned`, `active`, `completed`).
   - Assign requirements to a **Sprint Board** organized into **Waiting for Tests**, **Verified**, and **Failed** columns with a **5-second live auto-refresh** that updates statuses without resetting user dropdown selections.

---

## Business Rules & Automated Status Logic

Status evaluation is implemented as pure functions in `app/status_logic.py` and automatically cascaded upward by `app/refresh.py` whenever steps are added, edited, deleted, or executed.

### Test Case Evaluation (`evaluate_test_case`)

| Step Results Condition | Resulting Test Case Status |
| :--- | :--- |
| No steps defined (`[]`) | `pending` |
| At least one step is `failed` | `failed` |
| Every step is `passed` | `passed` |
| Mix of `passed` and `pending` (no failures) | `pending` |

### Requirement Evaluation (`evaluate_requirement`)

| Linked Test Cases Condition | Resulting Requirement Status |
| :--- | :--- |
| No test cases linked (`[]`) | `waiting_for_tests` |
| At least one linked test case is `failed` | `failed` |
| Every linked test case is `passed` | `verified` |
| At least one test case is `pending` (no failures) | `waiting_for_tests` |

### Additional Domain Rules

- **Step Edit Reset:** Modifying a step's `instruction` or `step_order` resets that step's `result` to `pending` and recalculates the parent test case and requirement statuses.
- **Test Case Cloning:** `POST /test-cases/<tc_id>/copy` creates `"<Original Title> (Copy)"` and duplicates all ordered steps in the `pending` state.
- **Sprint Scope Lock:** When a sprint's state is set to `completed`, adding or removing requirements on its board is blocked (`403 Forbidden`) until the sprint is reopened (`planned` or `active`).

---

## Security & Data Integrity Guardrails

- **Archived Project Read-Only Enforcement (`app/guards.py`):** A `before_request` hook checks `project_id`, `epic_id`, `requirement_id`, and `tc_id` across route parameters and form payloads on every `POST` request. Any write targeting an archived project returns `403 Forbidden` until the project is reopened via `POST /projects`.
- **Cross-Entity Ownership Validation:** Updates and archive actions validate parent ownership (`WHERE id=%s AND project_id=%s` and `WHERE id=%s AND epic_id=%s`), preventing forged form submissions from modifying items across projects or epics.
- **CSRF Protection (`app/main.py`):** Rejects `POST` requests carrying `Sec-Fetch-Site: cross-site` or `same-site` headers with `403 Forbidden`.
- **XSS Prevention:** All user-supplied text rendered in Jinja2 templates (`app/templates/`) is HTML-escaped automatically.
- **Evidence URL Validation:** Optional `evidence_url` submissions are validated to ensure they start with `http://` or `https://`, rejecting unsafe schemes (such as `javascript:`) with `400 Bad Request`.

---

## Database Schema

`app/db.py` initializes 8 PostgreSQL tables automatically at startup via `init_db()` when `DATABASE_URL` is configured:

| Table | Key Columns & Constraints | Purpose |
| :--- | :--- | :--- |
| `projects` | `id` (PK), `name` (`VARCHAR(150)`), `archived` (`BOOLEAN`) | Top-level product workspaces |
| `epics` | `id` (PK), `project_id` (FK -> `projects` `ON DELETE CASCADE`), `title`, `priority`, `archived` | Prioritized feature groupings |
| `requirements` | `id` (PK), `epic_id` (FK -> `epics` `ON DELETE CASCADE`), `title`, `acceptance_criteria`, `status` | Verifiable functional requirements |
| `sprints` | `id` (PK), `name` (`VARCHAR(150)`), `state` (`planned` / `active` / `completed`) | Iteration tracking containers |
| `sprint_requirements` | `sprint_id` (FK -> `sprints`), `requirement_id` (FK -> `requirements`), Composite PK | Many-to-many sprint scope mapping |
| `test_cases` | `id` (PK), `requirement_id` (FK -> `requirements` `ON DELETE CASCADE`), `title`, `status` | Executable verification suites |
| `test_steps` | `id` (PK), `test_case_id` (FK -> `test_cases` `ON DELETE CASCADE`), `step_order`, `instruction`, `result` | Ordered actions and expected results |
| `execution_history` | `id` (PK), `test_case_id` (FK -> `test_cases` `ON DELETE CASCADE`), `result`, `recorded_at`, `steps_snapshot` (`JSONB`), `evidence_url` (`TEXT`) | Immutable audit trail of test runs |

---

## Routes & Endpoints Reference

### Application & Health Endpoints (`app/main.py`)

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Overview dashboard with workflow guide and quick navigation cards |
| `GET` | `/healthz` | Liveness probe — returns `{"status": "ok"}` (`200`) |
| `GET` | `/readyz` | Readiness probe — executes `SELECT 1` on PostgreSQL (`200` if connected, `503` if unavailable) |

### Projects, Epics & Requirements (`app/projects_routes.py`)

| Method | Path | Actions / Query Params |
| :--- | :--- | :--- |
| `GET`, `POST` | `/projects` | Query: `?archived=1` \| Form `action`: `create` (`name`), `edit` (`project_id`, `name`), `archive` (`project_id`) |
| `GET`, `POST` | `/projects/<int:project_id>/epics` | Form `action`: `create` (`title`, `priority`), `edit` (`epic_id`, `title`, `priority`), `archive` (`epic_id`) |
| `GET`, `POST` | `/epics/<int:epic_id>/requirements` | Query: `?status=verified\|failed\|waiting_for_tests` \| Form `action`: `create`, `edit` (`req_id`, `title`, `acceptance_criteria`) |

### Test Cases & Steps (`app/tests_routes.py`)

| Method | Path | Actions / Query Params |
| :--- | :--- | :--- |
| `GET`, `POST` | `/test-cases` | Query: `?req_id=<id>` \| Form: `requirement_id`, `title` |
| `GET`, `POST` | `/test-cases/<int:tc_id>/steps` | Form `action`: `create` (`step_order`, `instruction`), `edit` (`step_id`, `step_order`, `instruction`), `delete` (`step_id`) |
| `POST` | `/test-cases/<int:tc_id>/copy` | Clones test case and all ordered steps |

### Sprints, Board & Execution Runs (`app/sprints_routes.py`)

| Method | Path | Actions / Query Params |
| :--- | :--- | :--- |
| `GET`, `POST` | `/sprints` | Form `action`: `create` (`name`), `state` (`sprint_id`, `state`) |
| `GET`, `POST` | `/sprints/<int:sprint_id>/board` | Form `action`: `add` (`requirement_id`), `remove` (`requirement_id`) |
| `GET`, `POST` | `/test-cases/<int:tc_id>/run` | Query: `?page=<n>` \| Form: `step_<step_id>` (`pending\|passed\|failed`), `evidence_url` |

---

## Project Structure

```text
├── app/
│   ├── __init__.py
│   ├── main.py                # Flask app initialization, CSRF guard, health probes, home route
│   ├── db.py                  # PostgreSQL connection helper and schema DDL
│   ├── guards.py              # Read-only enforcement for archived projects
│   ├── projects_routes.py     # Projects, epics, and requirements blueprint
│   ├── tests_routes.py        # Test cases, steps, and cloning blueprint
│   ├── sprints_routes.py      # Sprints, live board, and test execution blueprint
│   ├── refresh.py             # Cascading status recalculation helpers
│   ├── status_logic.py        # Pure status evaluation logic
│   ├── AGENTS.md              # Engineering rules and guardrails
│   ├── cloud.md               # Container deployment and verification notes
│   ├── product.md             # Product summary and quality focus
│   └── templates/             # Bootstrap 5.3 + Inter SaaS UI templates
│       ├── base.html          # Shared sticky navbar, breadcrumbs, badges, and layout shell
│       ├── home.html          # Workflow overview banner and 3 module cards
│       ├── projects.html      # Project workspace table and archive toggle
│       ├── epics.html         # Epic table with priority pills and collapsible inline edit
│       ├── requirements.html  # Requirement cards, acceptance criteria, and status filters
│       ├── test_cases.html    # Requirement-filtered test case suite table
│       ├── steps.html         # Ordered step editor with inline save/delete controls
│       ├── sprints.html       # Sprint lifecycle management table
│       ├── board.html         # 3-column live verification Kanban board (5s auto-refresh)
│       └── run.html           # Step checklist radio toggles, evidence URL, and run history
├── tests/
│   ├── test_status_logic.py   # Unit tests for test case & requirement status rules
│   ├── test_pages.py          # Template XSS auto-escaping verification
│   └── test_rules.py          # End-to-end PostgreSQL integration & security rule tests
├── Dockerfile                 # Multi-stage, pinned Python 3.12 image, non-root user
├── requirements.txt           # Production dependencies (Flask 3.1.3, psycopg 3.2.3, gunicorn 23.0.0)
├── requirements-dev.txt       # Development dependencies (-r requirements.txt, pytest 9.0.3)
├── .dockerignore
├── .gitignore
└── README.md
```

---

## Team

| Student number | Name | GitHub |
| :--- | :--- | :--- |
| 210218322 | Abdalla Hamdi Fathi Mohamed | `Abboudj7` |
| 220218359 | See contributors below | |
| 22028438 | See contributors below | |
| 230212322 | See contributors below | |

Other team members' GitHub accounts: `ahmedanwar2025`, `benmalekkais7-beep` and `MOMEN1212` (Momen Abueed).

---

## Local Setup & Running

Needs Python 3.12 and PostgreSQL.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
export DATABASE_URL="postgresql://USER:PASSWORD@localhost:5432/traceboard"
python -m app.main                 # http://localhost:8080
```

In PowerShell, set the variable with `$env:DATABASE_URL="..."`. Never commit real passwords.

## Automated Testing (`pytest`)

```bash
python -m pytest
```

The database tests are skipped unless `TEST_DATABASE_URL` points to a **disposable** PostgreSQL database. **They delete all data in it.**

## Docker & Production Deployment

```bash
docker build -t traceboard .
docker run -p 8080:8080 -e DATABASE_URL="postgresql://USER:PASSWORD@HOST:5432/traceboard" traceboard
```

Inside a container, `localhost` is the container itself. For a database on your computer with Docker Desktop, use `host.docker.internal` as `HOST`.

VibeHub builds the `main` branch. The linked PostgreSQL component supplies `DATABASE_URL`. Probes: `/healthz` and `/readyz`. There is no sign-in, so keep public access off unless the course requires it.

## AI Use Log

| Tool | Task | What the team did | Mistake the AI made and the fix |
| :--- | :--- | :--- | :--- |
| Claude (Anthropic) | Code review and security fixes | Reviewed the proposed changes, then committed and pushed them | Its first archived-project guard let a forged form sent through an active project edit archived epics and requirements. A later review caught it; the queries now check the parent ID, with a test |
| Claude (Anthropic) | Missing IDs and business rules | Applied the patches and chose to keep the reset-on-step-edit rule | Adding items under a missing ID returned a 500 error; it now returns 404, with tests |
| Claude (Anthropic) | Docker image scan failure | Edited the Dockerfile on GitHub | It first suggested adding `setuptools` to `requirements.txt`, but the flagged copy was bundled inside `pip`; removing `pip` fixed it |
| Claude (Sonnet) | UI redesign (commit `f7503f8`) | Reviewed the result as part of the checks below | None recorded for this task |

**Manual verification by the team:** we ran all 16 `pytest` cases locally with PostgreSQL, rehearsed the end-to-end demo flow, reviewed and verified the archive-bypass and 404 fixes, and configured the VibeHub deployment and database.
