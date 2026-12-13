from app.status_logic import evaluate_requirement, evaluate_test_case


def refresh_test_case(cur, tc_id):
    """Recalculate a test case from its steps, then its requirement."""
    cur.execute("SELECT result FROM test_steps WHERE test_case_id=%s", (tc_id,))
    status = evaluate_test_case([row[0] for row in cur.fetchall()])
    cur.execute("UPDATE test_cases SET status=%s WHERE id=%s RETURNING requirement_id", (status, tc_id))
    req_id = cur.fetchone()[0]
    refresh_requirement(cur, req_id)
    return status


def refresh_requirement(cur, req_id):
    cur.execute("SELECT status FROM test_cases WHERE requirement_id=%s", (req_id,))
    status = evaluate_requirement([row[0] for row in cur.fetchall()])
    cur.execute("UPDATE requirements SET status=%s WHERE id=%s", (status, req_id))
