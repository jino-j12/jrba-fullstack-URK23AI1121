import os
import re
import sqlite3
from contextlib import closing
from datetime import datetime
from functools import wraps

from flask import Flask, g, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

import pricing

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# AI-assisted (Claude Code)
# Settings come from environment variables.
APP_ENV = os.environ.get("APP_ENV", "development")
DEFAULT_SECRET_KEY = "dev-only-secret"
# An empty SECRET_KEY counts as missing.
SECRET_KEY = os.environ.get("SECRET_KEY") or DEFAULT_SECRET_KEY
DATABASE_PATH = os.environ.get("DATABASE_PATH", "arena.db")

# Production refuses to start with a missing or default secret.
if APP_ENV == "production" and SECRET_KEY == DEFAULT_SECRET_KEY:
    raise RuntimeError("SECRET_KEY must be set in production")

# Test accounts only - these passwords are meant to be in the code (Task 1, step 9).
SEED_PASSWORDS = {
    "nandhini@aadukalam.in": "Staff@2026",   # staff
    "arun@example.com": "Arun@2026",
    "divya@example.com": "Divya@2026",
    "farhan@example.com": "Farhan@2026",
}

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
if APP_ENV == "production":
    app.config["SESSION_COOKIE_SECURE"] = True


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
    return jsonify({"status": "ok", "env": APP_ENV})


@app.route("/")
def home():
    # The booking page (static/index.html).
    return app.send_static_file("index.html")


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


# AI-assisted (Claude Code)
def validate_date(value):
    """Return an error message, or None if value is a real YYYY-MM-DD calendar date."""
    if value is None or value == "":
        return "date is required (YYYY-MM-DD)"
    # strptime alone also accepts '2026-2-3' and Unicode digits, so check the shape first.
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        return "date must be in YYYY-MM-DD format"
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError:
        return "date is not a real calendar date"
    return None


@app.route("/api/courts/<int:court_id>")
def get_court(court_id):
    with closing(get_db()) as db:
        court = get_active_court(db, court_id)
    if court is None:
        return jsonify({"error": "Court not found"}), 404
    return jsonify(dict(court))


# AI-assisted (Claude Code)
@app.route("/api/courts/<int:court_id>/slots")
def get_slots(court_id):
    # One item per hour 6..21. Every hour covered by a 'booked' booking is unavailable.
    with closing(get_db()) as db:
        court = get_active_court(db, court_id)
        if court is None:
            return jsonify({"error": "Court not found"}), 404

        date = request.args.get("date")
        problem = validate_date(date)
        if problem:
            return jsonify({"error": "Validation failed", "details": {"date": problem}}), 400

        booked = db.execute(
            "SELECT start_hour, hours FROM bookings "
            "WHERE court_id = ? AND play_date = ? AND status = 'booked'",
            (court_id, date),
        ).fetchall()

    taken = set()
    for row in booked:
        taken.update(range(row["start_hour"], row["start_hour"] + row["hours"]))
    slots = [{"hour": h, "available": h not in taken} for h in range(6, 22)]
    return jsonify({"court_id": court_id, "date": date, "slots": slots})


# ---- login helpers (Task 2) ----


# AI-assisted (Claude Code)
def json_body():
    """Return the request body as a dict, or None if it is not a JSON object."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


def body_not_json():
    return jsonify({"error": "Request body must be JSON"}), 400


def validation_failed(details):
    return jsonify({"error": "Validation failed", "details": details}), 400


def user_json(row):
    """The only user fields the API ever returns - never password_hash."""
    return {"id": row["id"], "name": row["name"], "email": row["email"], "role": row["role"]}


# AI-assisted (Claude Code)
def load_current_user():
    """Return the logged-in user's row, or None. A session for a deleted user is cleared."""
    user_id = session.get("user_id")
    if user_id is None:
        return None
    with closing(get_db()) as db:
        user = db.execute(
            "SELECT id, name, email, role FROM users WHERE id = ?", (user_id,)
        ).fetchone()
    if user is None:
        session.clear()
    return user


# AI-assisted (Claude Code)
def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        user = load_current_user()
        if user is None:
            return jsonify({"error": "Login required"}), 401
        g.user = user
        return view(*args, **kwargs)

    return wrapper


# AI-assisted (Claude Code)
def staff_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        user = load_current_user()
        if user is None:
            return jsonify({"error": "Login required"}), 401
        if user["role"] != "staff":
            return jsonify({"error": "Staff only"}), 403
        g.user = user
        return view(*args, **kwargs)

    return wrapper


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# AI-assisted (Claude Code)
@app.route("/api/auth/register", methods=["POST"])
def register():
    data = json_body()
    if data is None:
        return body_not_json()

    details = {}
    name = data.get("name")
    if not isinstance(name, str) or not 2 <= len(name.strip()) <= 60:
        details["name"] = "name must be 2 to 60 characters"
    email = data.get("email")
    if not isinstance(email, str) or not EMAIL_PATTERN.match(email.strip()):
        details["email"] = "email must be a valid email address"
    password = data.get("password")
    if (
        not isinstance(password, str)
        or len(password) < 8
        or not re.search(r"[A-Za-z]", password)
        or not re.search(r"[0-9]", password)
    ):
        details["password"] = "password must be 8+ characters with a letter and a digit"
    if details:
        return validation_failed(details)

    name = name.strip()
    email = email.strip().lower()
    # The role is always 'customer' - any "role" in the body is ignored.
    with closing(get_db()) as db:
        try:
            cursor = db.execute(
                "INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, 'customer')",
                (name, email, generate_password_hash(password)),
            )
            db.commit()
        except sqlite3.IntegrityError:  # UNIQUE(email), also safe when two requests race
            return jsonify({"error": "Email already registered"}), 409
        user = db.execute(
            "SELECT id, name, email, role FROM users WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()

    session.clear()
    session["user_id"] = user["id"]
    return jsonify({"user": user_json(user)}), 201


# Checked when the email is unknown, so a wrong email takes as long as a wrong password.
DUMMY_PASSWORD_HASH = generate_password_hash("not-a-real-password")


# AI-assisted (Claude Code)
@app.route("/api/auth/login", methods=["POST"])
def login():
    data = json_body()
    if data is None:
        return body_not_json()

    email = data.get("email")
    password = data.get("password")
    details = {}
    if not isinstance(email, str) or not email.strip():
        details["email"] = "email is required"
    if not isinstance(password, str) or not password:
        details["password"] = "password is required"
    if details:
        return validation_failed(details)

    with closing(get_db()) as db:
        user = db.execute(
            "SELECT id, name, email, role, password_hash FROM users WHERE email = ?",
            (email.strip().lower(),),
        ).fetchone()

    password_ok = check_password_hash(
        user["password_hash"] if user is not None else DUMMY_PASSWORD_HASH, password
    )
    if user is None or not password_ok:
        # The same message for a wrong email and a wrong password.
        return jsonify({"error": "Invalid email or password"}), 401

    session.clear()
    session["user_id"] = user["id"]
    return jsonify({"user": user_json(user)})


@app.route("/api/auth/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"status": "logged out"})


@app.route("/api/auth/me")
@login_required
def me():
    return jsonify({"user": user_json(g.user)})


# AI-assisted (Claude Code)
BOOKING_SELECT = (
    "SELECT b.id, b.user_id, b.court_id, c.name AS court_name, b.play_date, "
    "b.start_hour, b.hours, b.amount, b.status "
    "FROM bookings b JOIN courts c ON c.id = b.court_id"
)


def is_json_number(value):
    """True for a JSON whole number. Text and true/false do not count."""
    return isinstance(value, int) and not isinstance(value, bool)


# AI-assisted (Claude Code)
@app.route("/api/bookings", methods=["POST"])
@login_required
def create_booking():
    data = json_body()
    if data is None:
        return body_not_json()

    # 1. Check every field's type and range. One entry in details per wrong field.
    court_id = data.get("court_id")
    date = data.get("date")
    start_hour = data.get("start_hour")
    hours = data.get("hours")
    details = {}
    if not is_json_number(court_id):
        details["court_id"] = "court_id must be a number"
    if not isinstance(date, str):
        details["date"] = "date is required (YYYY-MM-DD)"
    else:
        problem = validate_date(date)
        if problem:
            details["date"] = problem
    if not is_json_number(start_hour) or not 6 <= start_hour <= 21:
        details["start_hour"] = "start_hour must be a number from 6 to 21"
    if not is_json_number(hours) or not 1 <= hours <= 3:
        details["hours"] = "hours must be a number from 1 to 3"
    if details:
        return validation_failed(details)

    with closing(get_db()) as db:
        court = get_active_court(db, court_id)
        if court is None:
            return jsonify({"error": "Court not found"}), 404

        slot_problem = pricing.check_slot(start_hour, hours)
        if slot_problem:
            return validation_failed({"slot": slot_problem})

        # The browser never sends the price: the server calculates it.
        amount = pricing.quote(court["price_per_hour"], date, start_hour, hours)["total"]

        # BEGIN IMMEDIATE takes the write lock before the overlap check, so two requests
        # for the same slot cannot both pass the check and both insert.
        db.execute("BEGIN IMMEDIATE")
        try:
            clash = db.execute(
                "SELECT 1 FROM bookings WHERE court_id = ? AND play_date = ? "
                "AND status = 'booked' AND start_hour < ? AND start_hour + hours > ?",
                (court_id, date, start_hour + hours, start_hour),
            ).fetchone()
            if clash:
                db.rollback()
                return jsonify({"error": "Slot already booked"}), 409
            cursor = db.execute(
                "INSERT INTO bookings (user_id, court_id, play_date, start_hour, hours, amount) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (g.user["id"], court_id, date, start_hour, hours, amount),
            )
            db.commit()
        except Exception:
            db.rollback()
            raise
        booking = db.execute(BOOKING_SELECT + " WHERE b.id = ?", (cursor.lastrowid,)).fetchone()
    return jsonify(dict(booking)), 201


# AI-assisted (Claude Code)
@app.route("/api/bookings/mine")
@login_required
def my_bookings():
    # Only the logged-in user's bookings (all statuses).
    with closing(get_db()) as db:
        rows = db.execute(
            BOOKING_SELECT + " WHERE b.user_id = ? ORDER BY b.play_date, b.start_hour, b.id",
            (g.user["id"],),
        ).fetchall()
    bookings = [dict(row) for row in rows]
    return jsonify({"count": len(bookings), "bookings": bookings})


# AI-assisted (Claude Code)
@app.route("/api/bookings/<int:booking_id>/cancel", methods=["POST"])
@login_required
def cancel_booking(booking_id):
    with closing(get_db()) as db:
        booking = db.execute(BOOKING_SELECT + " WHERE b.id = ?", (booking_id,)).fetchone()
        if booking is None:
            return jsonify({"error": "Booking not found"}), 404
        # Only the owner or a staff user may cancel.
        if booking["user_id"] != g.user["id"] and g.user["role"] != "staff":
            return jsonify({"error": "Not your booking"}), 403
        # The status test is in the UPDATE too, so two cancels at once cannot both succeed.
        cursor = db.execute(
            "UPDATE bookings SET status = 'cancelled' WHERE id = ? AND status = 'booked'",
            (booking_id,),
        )
        db.commit()
        if cursor.rowcount == 0:
            return jsonify({"error": "Booking already cancelled"}), 409
        booking = db.execute(BOOKING_SELECT + " WHERE b.id = ?", (booking_id,)).fetchone()
    return jsonify(dict(booking))


# AI-assisted (Claude Code)
@app.route("/api/admin/bookings")
@staff_required
def admin_bookings():
    date = request.args.get("date")
    problem = validate_date(date)
    if problem:
        return validation_failed({"date": problem})
    with closing(get_db()) as db:
        rows = db.execute(
            "SELECT b.id, b.user_id, u.name AS customer_name, b.court_id, c.name AS court_name, "
            "b.play_date, b.start_hour, b.hours, b.amount, b.status "
            "FROM bookings b JOIN courts c ON c.id = b.court_id JOIN users u ON u.id = b.user_id "
            "WHERE b.play_date = ? ORDER BY b.court_id, b.start_hour, b.id",
            (date,),
        ).fetchall()
    bookings = [dict(row) for row in rows]
    return jsonify({"count": len(bookings), "bookings": bookings})


# ---- price quote (Task 4) ----


def query_int(value, low, high):
    """A whole number written with 1 to 9 digits and between low and high, else None."""
    if value is None or not re.fullmatch(r"[0-9]{1,9}", value):
        return None   # also stops huge numbers from reaching SQLite
    number = int(value)
    return number if low <= number <= high else None


# AI-assisted (Claude Code)
@app.route("/api/quote")
def get_quote():
    # Public. The same rules as POST /api/bookings, but the values arrive as text.
    court_id = query_int(request.args.get("court_id"), 1, 999999999)
    start_hour = query_int(request.args.get("start_hour"), 6, 21)
    hours = query_int(request.args.get("hours"), 1, 3)
    date = request.args.get("date")

    details = {}
    if court_id is None:
        details["court_id"] = "court_id must be a whole number"
    date_problem = validate_date(date)
    if date_problem:
        details["date"] = date_problem
    if start_hour is None:
        details["start_hour"] = "start_hour must be a number from 6 to 21"
    if hours is None:
        details["hours"] = "hours must be a number from 1 to 3"
    if details:
        return validation_failed(details)

    with closing(get_db()) as db:
        court = get_active_court(db, court_id)
    if court is None:
        return jsonify({"error": "Court not found"}), 404

    slot_problem = pricing.check_slot(start_hour, hours)
    if slot_problem:
        return validation_failed({"slot": slot_problem})

    quote = pricing.quote(court["price_per_hour"], date, start_hour, hours)
    return jsonify({
        "court_id": court_id,
        "date": date,
        "start_hour": start_hour,
        "hours": hours,
        "lines": quote["lines"],
        "subtotal": quote["subtotal"],
        "gst": quote["gst"],
        "total": quote["total"],
    })


# Top-level (not inside __main__) so gunicorn on the live host also builds the database.
if not os.path.exists(DATABASE_PATH):
    init_db()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
