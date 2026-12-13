## Overview
Guidelines for AI coding agents and contributors working on ceng413-python-app, a Flask and PostgreSQL web application for CENG413 (Software Quality Standards).

## Project Structure
- app/__init__.py and app/main.py: Application initialization and route registration.
- app/db.py: Database connection and schema setup.
- app/projects_routes.py: Projects, epics, and requirements routes.
- app/sprints_routes.py: Sprints and board routes.
- app/tests_routes.py: Test cases, test runs, and test steps routes.
- app/status_logic.py: Status calculation rules and health logic.
- app/templates/: HTML templates (base.html, home.html, projects.html, epics.html, requirements.html, sprints.html, board.html, test_cases.html, run.html, steps.html).
- tests/test_status_logic.py: Automated tests run with pytest.
- Dockerfile and .dockerignore: Container build configuration.
- requirements.txt and README.md: Dependencies and project overview.

## Rules & Guardrails
- Keep changes focused, clean, and scoped to the requested task.
- Preserve database connectivity, health check endpoints, and existing application behavior.
- Keep Dockerfile secure (non-root user) and avoid introducing unapproved dependencies or security scan issues.
- Never commit secrets, credentials, or .env files.
- Run pytest before pushing changes to main.
