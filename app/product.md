## Product Summary
ceng413-python-app is a web application for CENG413 (Software Quality Standards) that helps manage projects, requirements, sprints, and test execution in one place.

## Core Features
- *Projects, Epics & Requirements:* Organize work items and requirements (projects.html, epics.html, requirements.html, projects_routes.py).
- *Sprints & Board:* Track sprint progress and workflow status (sprints.html, board.html, sprints_routes.py).
- *Test Management & Execution:* Manage test cases, runs, and steps (test_cases.html, run.html, steps.html, tests_routes.py, status_logic.py).
- *Navigation & Layout:* Shared UI structure across pages (base.html, home.html).

## Quality Focus
- Automated logic verification via pytest in tests/test_status_logic.py.
- Reliable container packaging and deployment verification before release sign-off.
