from flask import Blueprint, request, redirect, url_for
from app.db import get_connection
from app.layout import render_page

projects_bp = Blueprint("projects", __name__)


@projects_bp.route("/projects", methods=["GET", "POST"])
def list_projects():
    with get_connection() as conn:
        with conn.cursor() as cur:
            if request.method == "POST":
                action = request.form.get("action", "create")
                if action == "create":
                    name = request.form.get("name", "").strip()
                    if name:
                        cur.execute("INSERT INTO projects (name) VALUES (%s)", (name,))
                elif action == "archive":
                    pid = request.form.get("project_id", type=int)
                    cur.execute("UPDATE projects SET archived = NOT archived WHERE id=%s", (pid,))
                conn.commit()
                return redirect(url_for("projects.list_projects"))

            cur.execute("SELECT id, name, archived FROM projects ORDER BY id DESC")
            projects = cur.fetchall()

    body = """
    <form method="post" class="card p-3 mb-4 shadow-sm d-flex flex-row gap-2">
      <input type="hidden" name="action" value="create">
      <input class="form-control" name="name" placeholder="New Project Name" required>
      <button class="btn btn-primary">Create Project</button>
    </form>
    <div class="list-group shadow-sm">
    """
    for p in projects:
        badge = '<span class="badge bg-secondary ms-2">Archived</span>' if p[2] else ''
        body += f"""
        <div class="list-group-item d-flex justify-content-between align-items-center">
          <div><strong>#{p[0]} {p[1]}</strong>{badge}</div>
          <div class="d-flex gap-2">
            <a class="btn btn-sm btn-outline-primary" href="/projects/{p[0]}/epics">Open Epics</a>
            <form method="post" class="m-0">
              <input type="hidden" name="action" value="archive">
              <input type="hidden" name="project_id" value="{p[0]}">
              <button class="btn btn-sm btn-outline-secondary">Toggle Archive</button>
            </form>
          </div>
        </div>"""
    body += "</div>"
    return render_page("Projects (FR-01..04)", body)


@projects_bp.route("/projects/<int:project_id>/epics", methods=["GET", "POST"])
def manage_epics(project_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            if request.method == "POST":
                action = request.form.get("action", "create")
                if action == "create":
                    title = request.form.get("title", "").strip()
                    priority = request.form.get("priority", "medium")
                    if title:
                        cur.execute(
                            "INSERT INTO epics (project_id, title, priority) VALUES (%s, %s, %s)",
                            (project_id, title, priority),
                        )
                elif action == "edit":
                    eid = request.form.get("epic_id", type=int)
                    title = request.form.get("title", "").strip()
                    priority = request.form.get("priority", "medium")
                    if eid and title:
                        cur.execute("UPDATE epics SET title=%s, priority=%s WHERE id=%s", (title, priority, eid))
                elif action == "archive":
                    eid = request.form.get("epic_id", type=int)
                    cur.execute("UPDATE epics SET archived = NOT archived WHERE id=%s", (eid,))
                conn.commit()
                return redirect(url_for("projects.manage_epics", project_id=project_id))

            cur.execute("SELECT id, title, priority, archived FROM epics WHERE project_id=%s ORDER BY id DESC", (project_id,))
            epics = cur.fetchall()

    body = """
    <form method="post" class="card p-3 mb-4 shadow-sm row g-2">
      <input type="hidden" name="action" value="create">
      <div class="col-md-7"><input class="form-control" name="title" placeholder="Epic Title" required></div>
      <div class="col-md-3">
        <select class="form-select" name="priority">
          <option value="high">High Priority</option>
          <option value="medium" selected>Medium Priority</option>
          <option value="low">Low Priority</option>
        </select>
      </div>
      <div class="col-md-2"><button class="btn btn-primary w-100">Add Epic</button></div>
    </form>
    <div class="list-group shadow-sm">
    """
    for e in epics:
        arch = '<span class="badge bg-secondary ms-1">Archived</span>' if e[3] else ''
        body += f"""
        <div class="list-group-item d-flex justify-content-between align-items-center">
          <div>
            <span class="badge bg-info text-dark me-2">{e[2].upper()}</span>
            <strong>#{e[0]} {e[1]}</strong>{arch}
          </div>
          <div class="d-flex gap-2">
            <a class="btn btn-sm btn-primary" href="/epics/{e[0]}/requirements">Requirements</a>
            <form method="post" class="m-0">
              <input type="hidden" name="action" value="archive">
              <input type="hidden" name="epic_id" value="{e[0]}">
              <button class="btn btn-sm btn-outline-secondary">Archive</button>
            </form>
          </div>
        </div>"""
    body += '</div><a class="btn btn-link mt-3" href="/projects">&larr; Back to Projects</a>'
    return render_page(f"Epics — Project #{project_id}", body)


@projects_bp.route("/epics/<int:epic_id>/requirements", methods=["GET", "POST"])
def manage_requirements(epic_id):
    status_filter = request.args.get("status", "")
    with get_connection() as conn:
        with conn.cursor() as cur:
            if request.method == "POST":
                action = request.form.get("action", "create")
                if action == "create":
                    title = request.form.get("title", "").strip()
                    ac = request.form.get("acceptance_criteria", "").strip()
                    if title:
                        cur.execute(
                            "INSERT INTO requirements (epic_id, title, acceptance_criteria) VALUES (%s, %s, %s)",
                            (epic_id, title, ac),
                        )
                elif action == "edit":
                    rid = request.form.get("req_id", type=int)
                    title = request.form.get("title", "").strip()
                    ac = request.form.get("acceptance_criteria", "").strip()
                    if rid and title:
                        cur.execute("UPDATE requirements SET title=%s, acceptance_criteria=%s WHERE id=%s", (title, ac, rid))
                conn.commit()
                return redirect(url_for("projects.manage_requirements", epic_id=epic_id))

            if status_filter:
                cur.execute(
                    "SELECT id, title, acceptance_criteria, status FROM requirements WHERE epic_id=%s AND status=%s ORDER BY id DESC",
                    (epic_id, status_filter),
                )
            else:
                cur.execute(
                    "SELECT id, title, acceptance_criteria, status FROM requirements WHERE epic_id=%s ORDER BY id DESC",
                    (epic_id,),
                )
            reqs = cur.fetchall()

    body = """
    <form method="post" class="card p-3 mb-3 shadow-sm row g-2">
      <input type="hidden" name="action" value="create">
      <div class="col-md-5"><input class="form-control" name="title" placeholder="Requirement Title" required></div>
      <div class="col-md-5"><input class="form-control" name="acceptance_criteria" placeholder="Acceptance Criteria"></div>
      <div class="col-md-2"><button class="btn btn-primary w-100">Add Req</button></div>
    </form>
    <div class="mb-3">
      Filter:
      <a class="btn btn-sm btn-outline-dark" href="?">All</a>
      <a class="btn btn-sm btn-outline-success" href="?status=verified">Verified</a>
      <a class="btn btn-sm btn-outline-danger" href="?status=failed">Failed</a>
      <a class="btn btn-sm btn-outline-warning" href="?status=waiting_for_tests">Waiting</a>
    </div>
    <div class="list-group shadow-sm">
    """
    for r in reqs:
        badge_cls = "bg-success" if r[3] == "verified" else ("bg-danger" if r[3] == "failed" else "bg-warning text-dark")
        body += f"""
        <div class="list-group-item">
          <div class="d-flex justify-content-between align-items-center mb-2">
            <div>
              <strong>#{r[0]} {r[1]}</strong>
              <span class="badge {badge_cls} ms-2">{r[3].upper()}</span>
              <div class="text-muted small">Acceptance Criteria: {r[2] or '-'}</div>
            </div>
            <a class="btn btn-sm btn-outline-primary" href="/test-cases?req_id={r[0]}">Linked Tests</a>
          </div>
          <form method="post" class="row g-2">
            <input type="hidden" name="action" value="edit">
            <input type="hidden" name="req_id" value="{r[0]}">
            <div class="col-md-4"><input class="form-control form-control-sm" name="title" value="{r[1]}" required></div>
            <div class="col-md-6"><input class="form-control form-control-sm" name="acceptance_criteria" value="{r[2]}"></div>
            <div class="col-md-2"><button class="btn btn-sm btn-secondary w-100">Update</button></div>
          </form>
        </div>"""
    body += '</div><a class="btn btn-link mt-3" href="/projects">&larr; Back to Projects</a>'
    return render_page(f"Requirements — Epic #{epic_id} (FR-05..08)", body)