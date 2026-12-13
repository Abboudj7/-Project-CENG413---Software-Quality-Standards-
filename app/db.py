import os
import psycopg


def get_connection():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError("DATABASE_URL environment variable is not set")
    return psycopg.connect(db_url, connect_timeout=3)


def init_db():
    if not os.getenv("DATABASE_URL"):
        return

    sql = """
    CREATE TABLE IF NOT EXISTS projects (
        id SERIAL PRIMARY KEY,
        name VARCHAR(150) NOT NULL,
        archived BOOLEAN NOT NULL DEFAULT FALSE
    );

    CREATE TABLE IF NOT EXISTS epics (
        id SERIAL PRIMARY KEY,
        project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
        title VARCHAR(200) NOT NULL,
        priority VARCHAR(20) NOT NULL DEFAULT 'medium',
        archived BOOLEAN NOT NULL DEFAULT FALSE
    );

    CREATE TABLE IF NOT EXISTS requirements (
        id SERIAL PRIMARY KEY,
        epic_id INTEGER NOT NULL REFERENCES epics(id) ON DELETE CASCADE,
        title VARCHAR(200) NOT NULL,
        acceptance_criteria TEXT NOT NULL DEFAULT '',
        status VARCHAR(30) NOT NULL DEFAULT 'waiting_for_tests'
    );

    CREATE TABLE IF NOT EXISTS sprints (
        id SERIAL PRIMARY KEY,
        name VARCHAR(150) NOT NULL,
        state VARCHAR(30) NOT NULL DEFAULT 'planned'
    );

    CREATE TABLE IF NOT EXISTS sprint_requirements (
        sprint_id INTEGER NOT NULL REFERENCES sprints(id) ON DELETE CASCADE,
        requirement_id INTEGER NOT NULL REFERENCES requirements(id) ON DELETE CASCADE,
        PRIMARY KEY (sprint_id, requirement_id)
    );

    CREATE TABLE IF NOT EXISTS test_cases (
        id SERIAL PRIMARY KEY,
        requirement_id INTEGER NOT NULL REFERENCES requirements(id) ON DELETE CASCADE,
        title VARCHAR(200) NOT NULL,
        status VARCHAR(20) NOT NULL DEFAULT 'pending'
    );

    CREATE TABLE IF NOT EXISTS test_steps (
        id SERIAL PRIMARY KEY,
        test_case_id INTEGER NOT NULL REFERENCES test_cases(id) ON DELETE CASCADE,
        step_order INTEGER NOT NULL,
        instruction TEXT NOT NULL,
        result VARCHAR(20) NOT NULL DEFAULT 'pending'
    );

    CREATE TABLE IF NOT EXISTS execution_history (
        id SERIAL PRIMARY KEY,
        test_case_id INTEGER NOT NULL REFERENCES test_cases(id) ON DELETE CASCADE,
        result VARCHAR(20) NOT NULL,
        recorded_at TIMESTAMP NOT NULL DEFAULT NOW()
    );

    ALTER TABLE execution_history ADD COLUMN IF NOT EXISTS steps_snapshot JSONB;
    ALTER TABLE execution_history ADD COLUMN IF NOT EXISTS evidence_url TEXT;
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
        conn.commit()