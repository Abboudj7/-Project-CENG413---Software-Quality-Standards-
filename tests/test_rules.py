"""Tests for the TraceBoard rules. They ERASE the database in TEST_DATABASE_URL."""
import os

import pytest

from app.db import get_connection, init_db
from app.main import app

TEST_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not TEST_URL, reason="TEST_DATABASE_URL is not set")


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", TEST_URL)
    init_db()
    with get_connection() as conn:
        conn.execute("TRUNCATE projects, sprints RESTART IDENTITY CASCADE")
    client = app.test_client()
    post(client, "/projects", name="Alpha")
    post(client, "/projects/1/epics", title="Epic", priority="high")
    post(client, "/epics/1/requirements", title="Requirement")
    post(client, "/test-cases", requirement_id=1, title="Case")
    post(client, "/test-cases/1/steps", step_order=1, instruction="old step")
    post(client, "/sprints", name="Sprint")
    post(client, "/sprints/1/board", action="add", requirement_id=1)
    return client


def post(client, url, expected=302, **data):
    assert client.post(url, data=data).status_code == expected, url


def page(client, url):
    response = client.get(url)
    assert response.status_code == 200, url
    return response.get_data(as_text=True)


def value(query):
    with get_connection() as conn:
        return conn.execute(query).fetchone()[0]


def test_live_board_refreshes_and_shows_new_status(client):
    assert "}, 5000);" in page(client, "/sprints/1/board")
    post(client, "/test-cases/1/run", step_1="passed")
    assert "VERIFIED" in page(client, "/sprints/1/board")


def test_history_keeps_old_steps_and_pages_by_50(client):
    post(client, "/test-cases/1/run", step_1="passed")
    post(client, "/test-cases/1/steps", action="edit", step_id=1, step_order=1, instruction="new step")
    assert "old step: passed" in page(client, "/test-cases/1/run")
    for _ in range(50):
        post(client, "/test-cases/1/run", step_1="passed")
    first, second = page(client, "/test-cases/1/run"), page(client, "/test-cases/1/run?page=2")
    assert first.count("Steps at this run") == 50 and "Older" in first
    assert second.count("Steps at this run") == 1 and "old step: passed" in second


def test_archived_project_is_hidden_read_only_and_can_be_reopened(client):
    post(client, "/projects", name="Beta")
    post(client, "/projects/2/epics", title="Other")
    post(client, "/projects", action="archive", project_id=1)
    assert "Alpha" not in page(client, "/projects")
    assert "Alpha" in page(client, "/projects?archived=1")
    post(client, "/projects/1/epics", 403, title="x")
    post(client, "/epics/1/requirements", 403, title="x")
    post(client, "/test-cases", 403, requirement_id=1, title="x")
    post(client, "/test-cases/1/steps", 403, instruction="x")
    post(client, "/test-cases/1/copy", 403)
    post(client, "/test-cases/1/run", 403, step_1="failed")
    post(client, "/sprints/1/board", 403, action="remove", requirement_id=1)
    # Forged forms sent through an active project must change nothing
    post(client, "/projects/2/epics", action="edit", epic_id=1, title="HACK")
    post(client, "/projects/2/epics", action="archive", epic_id=1)
    post(client, "/epics/2/requirements", action="edit", req_id=1, title="HACK")
    assert value("SELECT title FROM epics WHERE id=1") == "Epic"
    assert value("SELECT archived FROM epics WHERE id=1") is False
    assert value("SELECT title FROM requirements WHERE id=1") == "Requirement"
    post(client, "/projects", action="archive", project_id=1)
    post(client, "/projects/1/epics", title="Again")


def test_closed_sprint_scope_cannot_change_until_reopened(client):
    post(client, "/sprints", action="state", sprint_id=1, state="completed")
    post(client, "/sprints/1/board", 403, action="remove", requirement_id=1)
    post(client, "/sprints/1/board", 403, action="add", requirement_id=1)
    post(client, "/sprints", action="state", sprint_id=1, state="active")
    post(client, "/sprints/1/board", action="remove", requirement_id=1)


def test_evidence_link_is_saved_and_must_be_http(client):
    post(client, "/test-cases/1/run", 400, step_1="passed", evidence_url="javascript:alert(1)")
    post(client, "/test-cases/1/run", step_1="passed", evidence_url="https://example.com/proof")
    assert 'href="https://example.com/proof"' in page(client, "/test-cases/1/run")


@pytest.mark.parametrize("url, data", [
    ("/projects/99/epics", {"title": "x"}),
    ("/epics/99/requirements", {"title": "x"}),
    ("/test-cases", {"requirement_id": 99, "title": "x"}),
    ("/sprints/1/board", {"action": "add", "requirement_id": 99}),
])
def test_missing_ids_return_404(client, url, data):
    post(client, url, 404, **data)


def test_project_name_can_be_edited_unless_archived(client):
    post(client, "/projects", action="edit", project_id=1, name="Renamed")
    assert "Renamed" in page(client, "/projects")
    post(client, "/projects", 400, action="edit", project_id=1, name="  ")
    post(client, "/projects", 404, action="edit", project_id=99, name="x")
    post(client, "/projects", action="archive", project_id=1)
    post(client, "/projects", 403, action="edit", project_id=1, name="HACK")
    assert value("SELECT name FROM projects WHERE id=1") == "Renamed"
