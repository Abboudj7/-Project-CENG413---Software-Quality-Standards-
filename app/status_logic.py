from typing import Iterable


def evaluate_test_case(step_results: Iterable[str]) -> str:
    results = list(step_results)
    if not results:
        return "pending"
    if any(r == "failed" for r in results):
        return "failed"
    if all(r == "passed" for r in results):
        return "passed"
    return "pending"


def evaluate_requirement(test_statuses: Iterable[str]) -> str:
    statuses = list(test_statuses)
    if not statuses:
        return "waiting_for_tests"
    if any(s == "failed" for s in statuses):
        return "failed"
    if all(s == "passed" for s in statuses):
        return "verified"
    return "waiting_for_tests"