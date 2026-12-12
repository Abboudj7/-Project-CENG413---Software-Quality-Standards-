from flask import Blueprint, request, redirect, url_for
from app.db import get_connection
from app.layout import render_page

tests_bp = Blueprint("tests", __name__)


@tests_bp.route("/test-cases", methods=["GET", "POST"])
def list_test_cases():
    req_id = request.args.get("req_id", type=int)
    with get_connection() as conn:
        with conn.cursor() as cur:
            if request.method == "POST":
                r_id = request.form.get("requirement_id", type=int)
                title = request.form.get("title", "").strip()
                if r_id and title:
                    cur.execute("INSERT INTO test_cases (requirement_id, title) VALUES (%s, %s)", (r_id, title))
                    conn.commit()
                return redirect(url_for("tests.list_test_cases", req_id=r_id))

            cur.execute("SELECT id, title FROM requirements ORDER BY id DESC")
            requirements = cur.fetchall()

            if req_id:
                cur.execute("SELECT id, requirement_id, title, status FROM test_cases WHERE requirement_id=%s ORDER BY id DESC", (req_id,))
            else:
                cur.execute("SELECT id, requirement_id, title, status FROM test_cases ORDER BY id DESC")
            cases = cur.fetchall()

    body = '<form method="post" class="card p-3 mb-4 shadow-sm row g-2"><div class="col-md-4"><select class="form-select" name="requirement_id" required>'
    for r in requirements:
        sel = "selected" if req_id == r[0] else ""
        body += f'<option value="{r[0]}" {sel}>Req #{r[0]}: {r[1]}</option>'
    body += """
      </select></div>
      <div class="col-md-6"><input class="form-control" name="title" placeholder="Test Case Title" required></div>
      <div class="col-md-2"><button class="btn btn-primary w-100">Add Test</button></div>
    </form>
    <div class="list-group shadow-sm">
    """
    for tc in cases:
        badge_cls = "bg-success" if tc[3] == "passed" else ("bg-danger" if tc[3] == "failed" else "bg-secondary")
        body += f"""
        <div class="list-group-item d-flex justify-content-between align-items-center">
          <div>
            <strong>TC #{tc[0]}</strong> (Req #{tc[1]}): {tc[2]}
            <span class="badge {badge_cls} ms-2">{tc[3].upper()}</span>
          </div>
          <div class="d-flex gap-2">
            <a class="btn btn-sm btn-outline-dark" href="/test-cases/{tc[0]}/steps">Steps</a>
            <a class="btn btn-sm btn-outline-secondary" href="/test-cases/{tc[0]}/copy">Copy</a>
            <a class="btn btn-sm btn-success" href="/test-cases/{tc[0]}/run">Run Test</a>
          </div>
        </div>"""
    body += "</div>"
    return render_page("Test Cases (FR-09..13)", body)


@tests_bp.route("/test-cases/<int:tc_id>/steps", methods=["GET", "POST"])
def manage_steps(tc_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            if request.method == "POST":
                action = request.form.get("action", "create")
                if action == "create":
                    step_order = request.form.get("step_order", type=int) or 1
                    instruction = request.form.get("instruction", "").strip()
                    if instruction:
                        cur.execute(
                            "INSERT INTO test_steps (test_case_id, step_order, instruction) VALUES (%s, %s, %s)",
                            (tc_id, step_order, instruction),
                        )
                elif action == "edit":
                    sid = request.form.get("step_id", type=int)
                    step_order = request.form.get("step_order", type=int) or 1
                    instruction = request.form.get("instruction", "").strip()
                    if sid and instruction:
                        cur.execute("UPDATE test_steps SET step_order=%s, instruction=%s WHERE id=%s", (step_order, instruction, sid))
                elif action == "delete":
                    sid = request.form.get("step_id", type=int)
                    if sid:
                        cur.execute("DELETE FROM test_steps WHERE id=%s", (sid,))
                conn.commit()
                return redirect(url_for("tests.manage_steps", tc_id=tc_id))

            cur.execute("SELECT id, step_order, instruction, result FROM test_steps WHERE test_case_id=%s ORDER BY step_order ASC, id ASC", (tc_id,))
            steps = cur.fetchall()

    body = f"""
    <form method="post" class="card p-3 mb-4 shadow-sm row g-2">
      <input type="hidden" name="action" value="create">
      <div class="col-md-2"><input type="number" class="form-control" name="step_order" value="{len(steps)+1}" min="1" required></div>
      <div class="col-md-8"><input class="form-control" name="instruction" placeholder="Step instruction" required></div>
      <div class="col-md-2"><button class="btn btn-primary w-100">Add Step</button></div>
    </form>
    <div class="list-group shadow-sm">
    """
    for s in steps:
        body += f"""
        <div class="list-group-item">
          <form method="post" class="row g-2 align-items-center">
            <input type="hidden" name="action" value="edit">
            <input type="hidden" name="step_id" value="{s[0]}">
            <div class="col-md-2"><input type="number" class="form-control form-control-sm" name="step_order" value="{s[1]}" required></div>
            <div class="col-md-6"><input class="form-control form-control-sm" name="instruction" value="{s[2]}" required></div>
            <div class="col-md-2"><span class="badge bg-light text-dark border">{s[3]}</span></div>
            <div class="col-md-2 d-flex gap-1">
              <button class="btn btn-sm btn-secondary">Save</button>
              <button class="btn btn-sm btn-outline-danger" name="action" value="delete">Del</button>
            </div>
          </form>
        </div>"""
    body += f'</div><div class="mt-3"><a class="btn btn-success" href="/test-cases/{tc_id}/run">Run This Test</a> <a class="btn btn-link" href="/test-cases">&larr; Back</a></div>'
    return render_page(f"Ordered Steps — Test Case #{tc_id}", body)


@tests_bp.get("/test-cases/<int:tc_id>/copy")
def copy_test_case(tc_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT requirement_id, title FROM test_cases WHERE id=%s", (tc_id,))
            orig = cur.fetchone()
            if orig:
                cur.execute(
                    "INSERT INTO test_cases (requirement_id, title) VALUES (%s, %s) RETURNING id",
                    (orig[0], f"{orig[1]} (Copy)"),
                )
                new_tc_id = cur.fetchone()[0]
                cur.execute("SELECT step_order, instruction FROM test_steps WHERE test_case_id=%s ORDER BY step_order ASC", (tc_id,))
                for step in cur.fetchall():
                    cur.execute(
                        "INSERT INTO test_steps (test_case_id, step_order, instruction) VALUES (%s, %s, %s)",
                        (new_tc_id, step[0], step[1]),
                    )
                conn.commit()
    return redirect(url_for("tests.list_test_cases"))