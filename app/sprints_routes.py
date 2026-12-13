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

    return render_template("board.html", sprint_id=sprint_id, all_reqs=all_reqs, board_reqs=board_reqs)


@sprints_bp.route("/test-cases/<int:tc_id>/run", methods=["GET", "POST"])
def run_test_case(tc_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            if request.method == "POST":
                cur.execute("SELECT id FROM test_cases WHERE id=%s", (tc_id,))
                if not cur.fetchone():
                    abort(404)
                cur.execute("SELECT id FROM test_steps WHERE test_case_id=%s", (tc_id,))
                for (sid,) in cur.fetchall():
                    res = request.form.get(f"step_{sid}", "pending")
                    if res not in ("pending", "passed", "failed"):
                        abort(400)
                    cur.execute("UPDATE test_steps SET result=%s WHERE id=%s", (res, sid))
                status = refresh_test_case(cur, tc_id)
                cur.execute("INSERT INTO execution_history (test_case_id, result) VALUES (%s, %s)", (tc_id, status))
                conn.commit()
                return redirect(url_for("sprints.run_test_case", tc_id=tc_id))

            cur.execute("SELECT title, status, requirement_id FROM test_cases WHERE id=%s", (tc_id,))
            tc = cur.fetchone()
            if not tc:
                abort(404)
            cur.execute("SELECT id, step_order, instruction, result FROM test_steps WHERE test_case_id=%s ORDER BY step_order ASC, id ASC", (tc_id,))
            steps = cur.fetchall()
            cur.execute("SELECT result, recorded_at FROM execution_history WHERE test_case_id=%s ORDER BY id DESC LIMIT 10", (tc_id,))
            history = cur.fetchall()

    return render_template("run.html", tc_id=tc_id, tc=tc, steps=steps, history=history)