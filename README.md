# CENG413 Term Project — Requirements, Sprints & Test Tracker

## Local Setup & Run
1. Install dependencies:
   `pip install -r requirements-dev.txt`
2. Set `DATABASE_URL` in your environment (never commit `.env` or secrets).
3. Run unit tests:
   `pytest`
   The database tests are skipped unless `TEST_DATABASE_URL` points to a **disposable** PostgreSQL database. They delete all data in it.
4. Start the application:
   `python -m app.main`

## AI Use Log
| Tool | Task | What We Changed | One Mistake AI Made |
| :--- | :--- | :--- | :--- |
| AI Assistant | Full Flask structure, PostgreSQL schema, Dockerfile, and pytest suite | Modularized routes across team members and verified env var usage | Suggested pinning setuptools to pass the image scan, but the flagged copy was bundled inside pip |