import os
import sqlite3
from contextlib import closing

from flask import Flask, jsonify, request
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Settings come from environment variables (more are added in Task 3).
DATABASE_PATH = os.environ.get("DATABASE_PATH", "arena.db")

# Test accounts only - these passwords are meant to be in the code (Task 1, step 9).
SEED_PASSWORDS = {
    "nandhini@aadukalam.in": "Staff@2026",   # staff
    "arun@example.com": "Arun@2026",
    "divya@example.com": "Divya@2026",
    "farhan@example.com": "Farhan@2026",
}

app = Flask(__name__)


# AI-assisted (Claude Code)
def get_db():
    """Open the database: rows work like dicts and foreign keys are enforced."""
    db = sqlite3.connect(DATABASE_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


# AI-assisted (Claude Code)
def init_db():
    """Rebuild the database: schema.sql, then seed.sql, then real password hashes."""
    with open(os.path.join(BASE_DIR, "schema.sql"), encoding="utf-8") as f:
        schema_sql = f.read()
    with open(os.path.join(BASE_DIR, "seed.sql"), encoding="utf-8") as f:
        seed_sql = f.read()

    with closing(get_db()) as db:
        db.executescript(schema_sql)
        db.executescript(seed_sql)
        # seed.sql only has the placeholder 'set-by-app'; replace it with real hashes
        for email, password in SEED_PASSWORDS.items():
            db.execute(
                "UPDATE users SET password_hash = ? WHERE email = ?",
                (generate_password_hash(password), email),
            )
        db.commit()


# AI-assisted (Claude Code)
# Every error is JSON - never an HTML error page.
@app.errorhandler(404)
def handle_not_found(error):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(405)
def handle_method_not_allowed(error):
    return jsonify({"error": "Method not allowed"}), 405


@app.errorhandler(500)
def handle_server_error(error):
    return jsonify({"error": "Internal server error"}), 500


# ---- routes ----


@app.route("/api/health")
def health():
    # Task 3 will replace "development" with the APP_ENV setting.
    return jsonify({"status": "ok", "env": "development"})


# AI-assisted (Claude Code)
@app.route("/api/courts")
def list_courts():
    # Active courts only, sorted by id. ?sport= is a whole-value match ignoring case.
    sql = "SELECT id, name, sport, price_per_hour FROM courts WHERE is_active = 1"
    params = []
    sport = request.args.get("sport")
    if sport is not None:
        sql += " AND LOWER(sport) = LOWER(?)"
        params.append(sport)
    sql += " ORDER BY id"
    with closing(get_db()) as db:
        courts = [dict(row) for row in db.execute(sql, params).fetchall()]
    return jsonify({"count": len(courts), "courts": courts})


def get_active_court(db, court_id):
    """Return the active court as a Row, or None (inactive courts count as not found)."""
    return db.execute(
        "SELECT id, name, sport, price_per_hour FROM courts WHERE id = ? AND is_active = 1",
        (court_id,),
    ).fetchone()


@app.route("/api/courts/<int:court_id>")
def get_court(court_id):
    with closing(get_db()) as db:
        court = get_active_court(db, court_id)
    if court is None:
        return jsonify({"error": "Court not found"}), 404
    return jsonify(dict(court))


# Top-level (not inside __main__) so gunicorn on the live host also builds the database.
if not os.path.exists(DATABASE_PATH):
    init_db()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
