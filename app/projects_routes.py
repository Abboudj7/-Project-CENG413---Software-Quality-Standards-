from flask import Blueprint, request, redirect, url_for, render_template, abort
from app.db import get_connection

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
                elif action == "edit":
                    pid = request.form.get("project_id", type=int)
                    name = request.form.get("name", "").strip()
                    if not name or len(name) > 150:
                        abort(400)
                    cur.execute("SELECT archived FROM projects WHERE id=%s", (pid,))
                    project = cur.fetchone()
                    if not project:
                        abort(404)
                    if project[0]:
                        abort(403, "This project is archived and read-only. Reopen it to make changes.")
                    cur.execute("UPDATE projects SET name=%s WHERE id=%s AND NOT archived", (name, pid))
                elif action == "archive":
                    pid = request.form.get("project_id", type=int)
                    cur.execute("UPDATE projects SET archived = NOT archived WHERE id=%s", (pid,))
                conn.commit()
                return redirect(url_for("projects.list_projects"))

            show_archived = request.args.get("archived") == "1"
            cur.execute("SELECT id, name, archived FROM projects WHERE archived=%s ORDER BY id DESC", (show_archived,))
            projects = cur.fetchall()

    return render_template("projects.html", projects=projects, show_archived=show_archived)


@projects_bp.route("/projects/<int:project_id>/epics", methods=["GET", "POST"])
def manage_epics(project_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM projects WHERE id=%s", (project_id,))
            if not cur.fetchone():
                abort(404)
            if request.method == "POST":
                action = request.form.get("action", "create")
                if request.form.get("priority", "medium") not in ("high", "medium", "low"):
                    abort(400)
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
                        cur.execute("UPDATE epics SET title=%s, priority=%s WHERE id=%s AND project_id=%s", (title, priority, eid, project_id))
                elif action == "archive":
                    eid = request.form.get("epic_id", type=int)
                    cur.execute("UPDATE epics SET archived = NOT archived WHERE id=%s AND project_id=%s", (eid, project_id))
                conn.commit()
                return redirect(url_for("projects.manage_epics", project_id=project_id))

            cur.execute("SELECT id, title, priority, archived FROM epics WHERE project_id=%s ORDER BY id DESC", (project_id,))
            epics = cur.fetchall()

    return render_template("epics.html", project_id=project_id, epics=epics)


@projects_bp.route("/epics/<int:epic_id>/requirements", methods=["GET", "POST"])
def manage_requirements(epic_id):
    status_filter = request.args.get("status", "")
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM epics WHERE id=%s", (epic_id,))
            if not cur.fetchone():
                abort(404)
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
                        cur.execute("UPDATE requirements SET title=%s, acceptance_criteria=%s WHERE id=%s AND epic_id=%s", (title, ac, rid, epic_id))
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

    return render_template("requirements.html", epic_id=epic_id, reqs=reqs)