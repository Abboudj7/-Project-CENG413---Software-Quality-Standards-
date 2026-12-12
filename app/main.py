import os
from flask import Flask, jsonify
from app.db import get_connection, init_db
from app.layout import render_page
from app.projects_routes import projects_bp
from app.tests_routes import tests_bp
from app.sprints_routes import sprints_bp

app = Flask(__name__)

app.register_blueprint(projects_bp)
app.register_blueprint(tests_bp)
app.register_blueprint(sprints_bp)

try:
    init_db()
except Exception as exc:
    print(f"DB init skipped: {exc}")


@app.get("/healthz")
def healthz():
    if not os.getenv("DATABASE_URL"):
        return jsonify({"status": "ok", "db": "not_configured"}), 200
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        return jsonify({"status": "ok", "db": "connected"}), 200
    except Exception as exc:
        return jsonify({"status": "error", "db": str(exc)}), 503


@app.get("/")
def home():
    body = """
    <div class="card p-4 shadow-sm">
      <p class="mb-3">Requirements, Sprints, and Test Cases Tracker (Stateless + PostgreSQL on VibeHub).</p>
      <div class="d-flex flex-wrap gap-2">
        <a class="btn btn-primary" href="/projects">Projects & Epics (FR-01..08)</a>
        <a class="btn btn-secondary" href="/test-cases">Test Cases (FR-09..13)</a>
        <a class="btn btn-success" href="/sprints">Sprints & Live Board (FR-14..24)</a>
      </div>
    </div>
    """
    return render_page("CENG413 Term Project", body), 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8080"))
    app.run(host="0.0.0.0", port=port)