# CENG413 Term Project — Requirements, Sprints & Test Tracker

A full-stack web application built for the **Software Quality Standards (CENG413)** course to manage software projects, epics, requirements, sprints, and test executions with automated quality status propagation and PostgreSQL persistence.

---

## Key Features
- **Projects, Epics & Requirements:** Create projects and prioritized epics, define requirements with acceptance criteria, and filter requirement statuses (`All`, `Verified`, `Failed`, `Missing`).
- **Test Cases, Steps & Executions:** Build structured test cases with step-by-step checks, run tests, attach optional evidence links, and track full `Execution History`.
- **Automated Status Logic:** Real-time quality rules automatically propagate test step results to test cases and linked requirements (failing a single step immediately flags the test case and requirement).
- **Sprints & Sprint Board:** Manage sprint lifecycles (`planned`, `active`, `completed`), assign requirements to sprints, and update progress on the board.
- **Health Monitoring & Security:** Exposes `/healthz` for runtime and database health checks and runs inside a hardened non-root Docker container on port `8080`.

---

## Tech Stack
- **Backend:** Python 3, Flask, Gunicorn
- **Database:** PostgreSQL (`DATABASE_URL`)
- **Frontend:** HTML5, Jinja2 Templates, Bootstrap 5
- **Testing:** Pytest
- **Container & Deployment:** Docker, VibeHub

---

## Project Structure

```text
├── app/
│   ├── templates/          # Jinja2 HTML templates (base, home, projects, epics, requirements, sprints, board, test_cases, run, steps)
│   ├── __init__.py         # Flask app initialization and blueprint registration
│   ├── db.py               # PostgreSQL connection and schema initialization
│   ├── guards.py           # Validation and access/state guards
│   ├── main.py             # Application entrypoint
│   ├── projects_routes.py  # Routes for projects, epics, and requirements
│   ├── refresh.py          # State/view refresh helpers
│   ├── sprints_routes.py   # Routes for sprints and sprint board workflows
│   ├── status_logic.py     # Automated status calculation and /healthz logic
│   └── tests_routes.py     # Routes for test cases, steps, and test runs
├── tests/                  # Automated unit and integration tests (pytest)
├── Dockerfile              # Non-root production container image (port 8080)
├── requirements.txt        # Production dependencies
├── requirements-dev.txt    # Development & testing dependencies
├── AGENTS.md               # Agent and contributor guidelines
├── cloud.md                # Cloud deployment and verification documentation
├── product.md              # Product scope and quality standards
└── README.md               # Project documentation
