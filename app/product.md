## Product Summary
TraceBoard tracks requirements, sprints and tests for CENG413: epic -> requirement -> test case -> step -> result.

## Features
- Projects: create, rename, archive, reopen. Epics: create, edit, priority, archive.
- Requirements: create, edit, filter by status, acceptance criteria, linked tests.
- Test cases: ordered steps, copy, run with optional evidence link.
- Sprints: planned / active / completed, requirement scope, live board.

## Business Rules
- Any failed step fails the test; all steps passed passes it; otherwise it is pending.
- A requirement is verified when all its tests pass, failed when any fails, otherwise waiting for tests.
- Changing or adding a step recalculates the status; a new or changed step is pending.
- Archived projects are hidden from the main list and read-only.
- The scope of a completed sprint cannot change until it is reopened.
- Each run saves a snapshot of its steps. History shows 50 runs per page.
- Evidence links must use http or https.
- The board refreshes every 5 seconds.

## Out of Scope
Sign-in, roles, evidence file upload, AI features.
