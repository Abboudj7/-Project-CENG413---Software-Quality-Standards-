from flask import abort, request

from app.db import get_connection

_TC = "SELECT p.archived FROM projects p JOIN epics e ON e.project_id=p.id JOIN requirements r ON r.epic_id=e.id"
QUERIES = {
    "project_id": "SELECT archived FROM projects WHERE id=%s",
    "epic_id": "SELECT p.archived FROM projects p JOIN epics e ON e.project_id=p.id WHERE e.id=%s",
    "requirement_id": _TC + " WHERE r.id=%s",
    "tc_id": _TC + " JOIN test_cases t ON t.requirement_id=r.id WHERE t.id=%s",
}


def block_archived_writes():
    """An archived project is read-only. Reopening it is posted to /projects, which has no id."""
    if request.method != "POST":
        return
    ids = dict(request.view_args or {})
    if "requirement_id" in request.form:
        ids["requirement_id"] = request.form.get("requirement_id", type=int)
    checks = [(QUERIES[k], v) for k, v in ids.items() if k in QUERIES]
    if not checks:
        return
    with get_connection() as conn:
        for query, value in checks:
            row = conn.execute(query, (value,)).fetchone()
            if row and row[0]:
                abort(403, "This project is archived and read-only. Reopen it to make changes.")
