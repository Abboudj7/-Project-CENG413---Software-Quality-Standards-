from app.status_logic import evaluate_requirement, evaluate_test_case


def test_single_failed_step_fails_test_case():
    assert evaluate_test_case(["passed", "failed", "passed"]) == "failed"


def test_all_steps_passed_passes_test_case():
    assert evaluate_test_case(["passed", "passed"]) == "passed"


def test_all_tests_passed_verifies_requirement():
    assert evaluate_requirement(["passed", "passed"]) == "verified"


def test_any_failed_test_fails_requirement():
    assert evaluate_requirement(["passed", "failed"]) == "failed"


def test_unrun_tests_keep_requirement_waiting():
    assert evaluate_requirement(["passed", "pending"]) == "waiting_for_tests"