from flask import Blueprint, request, redirect, url_for, render_template, abort
from app.db import get_connection
from app.refresh import refresh_requirement, refresh_test_case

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
                    cur.execute("SELECT 1 FROM requirements WHERE id=%s", (r_id,))
                    if not cur.fetchone():
                        abort(404)
                    cur.execute("INSERT INTO test_cases (requirement_id, title) VALUES (%s, %s)", (r_id, title))
                    refresh_requirement(cur, r_id)
                    conn.commit()
                return redirect(url_for("tests.list_test_cases", req_id=r_id))

            cur.execute("SELECT id, title FROM requirements ORDER BY id DESC")
            requirements = cur.fetchall()

            if req_id:
                cur.execute("SELECT id, requirement_id, title, status FROM test_cases WHERE requirement_id=%s ORDER BY id DESC", (req_id,))
            else:
                cur.execute("SELECT id, requirement_id, title, status FROM test_cases ORDER BY id DESC")
            cases = cur.fetchall()

    return render_template("test_cases.html", req_id=req_id, requirements=requirements, cases=cases)


@tests_bp.route("/test-cases/<int:tc_id>/steps", methods=["GET", "POST"])
def manage_steps(tc_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM test_cases WHERE id=%s", (tc_id,))
            if not cur.fetchone():
                abort(404)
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
                        cur.execute("UPDATE test_steps SET step_order=%s, instruction=%s, result='pending' WHERE id=%s AND test_case_id=%s AND (instruction<>%s OR step_order<>%s)", (step_order, instruction, sid, tc_id, instruction, step_order))
                elif action == "delete":
                    sid = request.form.get("step_id", type=int)
                    if sid:
                        cur.execute("DELETE FROM test_steps WHERE id=%s AND test_case_id=%s", (sid, tc_id))
                refresh_test_case(cur, tc_id)
                conn.commit()
                return redirect(url_for("tests.manage_steps", tc_id=tc_id))

            cur.execute("SELECT id, step_order, instruction, result FROM test_steps WHERE test_case_id=%s ORDER BY step_order ASC, id ASC", (tc_id,))
            steps = cur.fetchall()

    return render_template("steps.html", tc_id=tc_id, steps=steps)


@tests_bp.post("/test-cases/<int:tc_id>/copy")
def copy_test_case(tc_id):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT requirement_id, title FROM test_cases WHERE id=%s", (tc_id,))
            orig = cur.fetchone()
            if not orig:
                abort(404)
            else:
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
                refresh_requirement(cur, orig[0])
                conn.commit()
    return redirect(url_for("tests.list_test_cases"))