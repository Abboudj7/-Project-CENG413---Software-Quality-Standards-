from flask import Blueprint, request, redirect, url_for, render_template, abort
from app.db import get_connection
from app.refresh import refresh_test_case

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
                    if state not in ("planned", "active", "completed"):
                        abort(400)
                    if sid:
                        cur.execute("UPDATE sprints SET state=%s WHERE id=%s", (state, sid))
                conn.commit()
                return redirect(url_for("sprints.manage_sprints"))

            cur.execute("SELECT id, name, state FROM sprints ORDER BY id DESC")
            sprints = cur.fetchall()

    return render_template("sprints.html", sprints=sprints)


@sprints_bp.route("/sprints/<int:sprint_id>/board", methods=["GET", "POST"])
def sprint_board(sprint_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            if request.method == "POST":
                action = request.form.get("action")
                req_id = request.form.get("requirement_id", type=int)
                cur.execute("SELECT state FROM sprints WHERE id=%s FOR UPDATE", (sprint_id,))
                sprint = cur.fetchone()
                if not sprint:
                    abort(404)
                if sprint[0] == "completed":
                    abort(403, "This sprint is closed. Reopen it to change its scope.")
                if req_id and action == "add":
                    cur.execute("SELECT 1 FROM requirements WHERE id=%s", (req_id,))
                    if not cur.fetchone():
                        abort(404)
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

            cur.execute("SELECT state FROM sprints WHERE id=%s", (sprint_id,))
            sprint = cur.fetchone()
            if not sprint:
                abort(404)
            closed = sprint[0] == "completed"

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

    return render_template("board.html", sprint_id=sprint_id, all_reqs=all_reqs, board_reqs=board_reqs, closed=closed)


@sprints_bp.route("/test-cases/<int:tc_id>/run", methods=["GET", "POST"])
def run_test_case(tc_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            if request.method == "POST":
                cur.execute("SELECT id FROM test_cases WHERE id=%s", (tc_id,))
                if not cur.fetchone():
                    abort(404)
                evidence = request.form.get("evidence_url", "").strip()
                if evidence and not evidence.lower().startswith(("http://", "https://")):
                    abort(400, "The evidence link must start with http:// or https://")
                cur.execute("SELECT id FROM test_steps WHERE test_case_id=%s", (tc_id,))
                for (sid,) in cur.fetchall():
                    res = request.form.get(f"step_{sid}", "pending")
                    if res not in ("pending", "passed", "failed"):
                        abort(400)
                    cur.execute("UPDATE test_steps SET result=%s WHERE id=%s", (res, sid))
                status = refresh_test_case(cur, tc_id)
                cur.execute("""
                    INSERT INTO execution_history (test_case_id, result, evidence_url, steps_snapshot)
                    SELECT %s, %s, %s, COALESCE(jsonb_agg(jsonb_build_object(
                        'order', step_order, 'instruction', instruction, 'result', result)
                        ORDER BY step_order, id), '[]'::jsonb)
                    FROM test_steps WHERE test_case_id=%s
                """, (tc_id, status, evidence or None, tc_id))
                conn.commit()
                return redirect(url_for("sprints.run_test_case", tc_id=tc_id))

            cur.execute("SELECT title, status, requirement_id FROM test_cases WHERE id=%s", (tc_id,))
            tc = cur.fetchone()
            if not tc:
                abort(404)
            cur.execute("SELECT id, step_order, instruction, result FROM test_steps WHERE test_case_id=%s ORDER BY step_order ASC, id ASC", (tc_id,))
            steps = cur.fetchall()
            page = max(request.args.get("page", 1, type=int), 1)
            cur.execute("SELECT result, recorded_at, evidence_url, steps_snapshot FROM execution_history WHERE test_case_id=%s ORDER BY id DESC LIMIT 51 OFFSET %s", (tc_id, (page - 1) * 50))
            history = cur.fetchall()
            has_next = len(history) > 50
            history = history[:50]

    return render_template("run.html", tc_id=tc_id, tc=tc, steps=steps, history=history, page=page, has_next=has_next)