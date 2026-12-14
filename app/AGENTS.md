## Overview
Guidelines for AI coding agents and contributors working on ceng413-python-app, a Flask and PostgreSQL web application for CENG413 (Software Quality Standards).

## Project Structure
- app/main.py: app setup, cross-site POST check, /healthz, /readyz, home.
- app/db.py: database connection and schema.
- app/guards.py: archived projects are read-only.
- app/projects_routes.py: projects, epics, requirements.
- app/tests_routes.py: test cases and steps.
- app/sprints_routes.py: sprints, board, test runs and history.
- app/refresh.py: recalculates stored statuses. app/status_logic.py: pure status rules.
- app/templates/: Jinja2 pages.
- tests/: test_status_logic.py, test_pages.py (escaping), test_rules.py (needs TEST_DATABASE_URL; erases it).
- Dockerfile: multi-stage, pinned base, non-root. Business rules: app/product.md.

## Rules & Guardrails
- Keep changes focused, clean, and scoped to the requested task.
- Preserve database connectivity, health check endpoints, and existing application behavior.
- Keep Dockerfile secure (non-root user) and avoid introducing unapproved dependencies or security scan issues.
- Never commit secrets, credentials, or .env files.
- Run pytest before pushing changes to main.
