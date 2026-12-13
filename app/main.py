import os
from flask import Flask, abort, jsonify, render_template, request
from app.db import get_connection, init_db
from app.guards import block_archived_writes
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


@app.before_request
def block_cross_site_posts():
    """CSRF protection: browsers label requests that come from another site."""
    if request.method == "POST" and request.headers.get("Sec-Fetch-Site") in ("cross-site", "same-site"):
        abort(403)


app.before_request(block_archived_writes)


@app.get("/healthz")
def healthz():
    return jsonify({"status": "ok"}), 200


@app.get("/readyz")
def readyz():
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")
    except Exception:
        app.logger.exception("Readiness check failed")
        return jsonify({"status": "error", "db": "unavailable"}), 503
    return jsonify({"status": "ok", "db": "connected"}), 200


@app.get("/")
def home():
    return render_template("home.html"), 200


if __name__ == "__main__":
    port = int(os.getenv("PORT", "8080"))
    app.run(host="0.0.0.0", port=port)
