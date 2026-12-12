from flask import Blueprint, request, redirect, url_for
from app.db import get_connection
from app.layout import render_page
from app.status_logic import evaluate_requirement, evaluate_test_case

sprints_bp = Blueprint("sprints", __name__)


@sprints_bp.route("/sprints", methods=["GET", "POST"])
def manage_sprints():
    with get_connection() as conn:
        with conn.cursor() as cur:
            if request.method == "POST":
                action = request.form.get("action", "create")
                if action == "create":
                    name = request.form.get("name", "").strip()
                    if name:
                        cur.execute("INSERT INTO sprints (name, state) VALUES (%s, 'active')", (name,))
                elif action == "state":
                    sid = request.form.get("sprint_id", type=int)
                    state = request.form.get("state", "active")
                    if sid:
                        cur.execute("UPDATE sprints SET state=%s WHERE id=%s", (state, sid))
                conn.commit()
                return redirect(url_for("sprints.manage_sprints"))

            cur.execute("SELECT id, name, state FROM sprints ORDER BY id DESC")
            sprints = cur.fetchall()

    body = """
    <form method="post" class="card p-3 mb-4 shadow-sm d-flex flex-row gap-2">
      <input type="hidden" name="action" value="create">
      <input class="form-control" name="name" placeholder="Sprint Name (e.g., Sprint 1)" required>
      <button class="btn btn-primary">Create Sprint</button>
    </form>
    <div class="list-group shadow-sm">
    """
    for s in sprints:
        body += f"""
        <div class="list-group-item d-flex justify-content-between align-items-center">
          <div><strong>Sprint #{s[0]}: {s[1]}</strong> <span class="badge bg-info text-dark ms-2">{s[2].upper()}</span></div>
          <div class="d-flex gap-2">
            <a class="btn btn-sm btn-primary" href="/sprints/{s[0]}/board">Open Sprint Board</a>
            <form method="post" class="d-flex gap-1 m-0">
              <input type="hidden" name="action" value="state">
              <input type="hidden" name="sprint_id" value="{s[0]}">
              <select class="form-select form-select-sm" name="state">
                <option value="planned" {"selected" if s[2]=="planned" else ""}>planned</option>
                <option value="active" {"selected" if s[2]=="active" else ""}>active</option>
                <option value="completed" {"selected" if s[2]=="completed" else ""}>completed</option>
              </select>
              <button class="btn btn-sm btn-outline-secondary">Set</button>
            </form>
          </div>
        </div>"""
    body += "</div>"
    return render_page("Sprints (FR-14..17)", body)


@sprints_bp.route("/sprints/<int:sprint_id>/board", methods=["GET", "POST"])
def sprint_board(sprint_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            if request.method == "POST":
                action = request.form.get("action")
                req_id = request.form.get("requirement_id", type=int)
                if req_id and action == "add":
                    cur.execute(
                        "INSERT INTO sprint_requirements (sprint_id, requirement_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                        (sprint_id, req_id),
                    )
                elif req_id and action == "remove":
                    cur.execute(
                        "DELETE FROM sprint_requirements WHERE sprint_id=%s AND requirement_id=%s",
                        (sprint_id, req_id),
                    )
                conn.commit()
                return redirect(url_for("sprints.sprint_board", sprint_id=sprint_id))

            cur.execute("SELECT id, title FROM requirements ORDER BY id DESC")
            all_reqs = cur.fetchall()

            cur.execute("""
                SELECT r.id, r.title, r.status
                FROM requirements r
                JOIN sprint_requirements sr ON r.id = sr.requirement_id
                WHERE sr.sprint_id = %s
                ORDER BY r.id ASC
            """, (sprint_id,))
            board_reqs = cur.fetchall()

    body = '<form method="post" class="card p-3 mb-4 shadow-sm d-flex flex-row gap-2"><input type="hidden" name="action" value="add"><select class="form-select" name="requirement_id">'
    for r in all_reqs:
        body += f'<option value="{r[0]}">Req #{r[0]}: {r[1]}</option>'
    body += '</select><button class="btn btn-primary">Add to Sprint</button></form><div class="list-group shadow-sm">'

    for br in board_reqs:
        badge_cls = "bg-success" if br[2] == "verified" else ("bg-danger" if br[2] == "failed" else "bg-warning text-dark")
        body += f"""
        <div class="list-group-item d-flex justify-content-between align-items-center">
          <div>
            <strong>Req #{br[0]}: {br[1]}</strong>
            <span class="badge {badge_cls} ms-2">{br[2].upper()}</span>
          </div>
          <div class="d-flex gap-2">
            <a class="btn btn-sm btn-success" href="/test-cases?req_id={br[0]}">Run Linked Tests</a>
            <form method="post" class="m-0">
              <input type="hidden" name="action" value="remove">
              <input type="hidden" name="requirement_id" value="{br[0]}">
              <button class="btn btn-sm btn-outline-danger">Remove</button>
            </form>
          </div>
        </div>"""
    body += '</div><a class="btn btn-link mt-3" href="/sprints">&larr; Back to Sprints</a>'
    return render_page(f"Sprint #{sprint_id} Live Board (FR-22..23)", body)


@sprints_bp.route("/test-cases/<int:tc_id>/run", methods=["GET", "POST"])
def run_test_case(tc_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            if request.method == "POST":
                cur.execute("SELECT id FROM test_steps WHERE test_case_id=%s", (tc_id,))
                step_ids = [row[0] for row in cur.fetchall()]
                step_results = []
                for sid in step_ids:
                    res = request.form.get(f"step_{sid}", "pending")
                    step_results.append(res)
                    cur.execute("UPDATE test_steps SET result=%s WHERE id=%s", (res, sid))

                new_tc_status = evaluate_test_case(step_results)
                cur.execute("UPDATE test_cases SET status=%s WHERE id=%s RETURNING requirement_id", (new_tc_status, tc_id))
                req_id = cur.fetchone()[0]

                cur.execute("INSERT INTO execution_history (test_case_id, result) VALUES (%s, %s)", (tc_id, new_tc_status))

                cur.execute("SELECT status FROM test_cases WHERE requirement_id=%s", (req_id,))
                all_tc_statuses = [row[0] for row in cur.fetchall()]
                new_req_status = evaluate_requirement(all_tc_statuses)
                cur.execute("UPDATE requirements SET status=%s WHERE id=%s", (new_req_status, req_id))

                conn.commit()
                return redirect(url_for("sprints.run_test_case", tc_id=tc_id))

            cur.execute("SELECT title, status, requirement_id FROM test_cases WHERE id=%s", (tc_id,))
            tc = cur.fetchone()
            cur.execute("SELECT id, step_order, instruction, result FROM test_steps WHERE test_case_id=%s ORDER BY step_order ASC, id ASC", (tc_id,))
            steps = cur.fetchall()
            cur.execute("SELECT result, recorded_at FROM execution_history WHERE test_case_id=%s ORDER BY id DESC LIMIT 10", (tc_id,))
            history = cur.fetchall()

    badge_cls = "bg-success" if tc[1] == "passed" else ("bg-danger" if tc[1] == "failed" else "bg-secondary")
    body = f'<div class="mb-3">Status: <span class="badge {badge_cls}">{tc[1].upper()}</span></div>'
    body += '<form method="post" class="card p-3 mb-4 shadow-sm"><ol class="list-group list-group-numbered mb-3">'
    for s in steps:
        body += f"""
        <li class="list-group-item d-flex justify-content-between align-items-center">
          <span>{s[2]}</span>
          <select class="form-select w-auto" name="step_{s[0]}">
            <option value="pending" {"selected" if s[3]=="pending" else ""}>pending</option>
            <option value="passed" {"selected" if s[3]=="passed" else ""}>passed</option>
            <option value="failed" {"selected" if s[3]=="failed" else ""}>failed</option>
          </select>
        </li>"""
    body += f"""
    </ol>
    <button class="btn btn-primary">Save Execution Results</button>
    </form>
    <div class="mb-4">
      <a class="btn btn-outline-secondary" href="/test-cases?req_id={tc[2]}">Back to Test Cases</a>
      <a class="btn btn-outline-primary" href="/sprints">Open Sprint Board</a>
    </div>
    <h2 class="h5">Execution History (FR-24)</h2>
    <ul class="list-group shadow-sm">
    """
    for h in history:
        body += f'<li class="list-group-item">{h[0].upper()} — <span class="text-muted">{h[1]}</span></li>'
    body += "</ul>"
    return render_page(f"Execute TC #{tc_id}: {tc[0]} (FR-18..21)", body)