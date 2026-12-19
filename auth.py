"""Рўйхатдан ўтиш, кириш, чиқиш ва ҳуқуқларни текшириш."""
import re
import sqlite3
from datetime import datetime, timedelta, timezone
from functools import wraps
import bcrypt
from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from book_validation import validate_password
from db import get_db, log_action

bp = Blueprint("auth", __name__)
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^\+?\d{9,15}$")
# Мавжуд бўлмаган email учун ҳам bcrypt ишлайди: жавоб вақти бир хил бўлади
DUMMY_HASH = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt())


def hash_password(password):
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())


@bp.before_app_request
def load_user():
    """Ҳар бир сўровда фойдаланувчи ва унинг ролини базадан ўқийди."""
    user_id = session.get("user_id")
    g.user = None
    if user_id is not None:
        g.user = get_db().execute(
            "SELECT id, full_name, email, role FROM users WHERE id = ?", (user_id,)
        ).fetchone()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Аввал тизимга киринг")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if g.user["role"] != "admin":
            abort(403)
        return view(*args, **kwargs)

    return wrapped


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        if not name or len(name) > 100:
            error = "Исм ва фамилияни киритинг"
        elif not EMAIL_RE.match(email):
            error = "Email нотўғри"
        elif not PHONE_RE.match(phone):
            error = "Телефон рақами нотўғри"
        else:
            error = validate_password(password)
        if error is None:
            db = get_db()
            try:
                cursor = db.execute(
                    "INSERT INTO users (full_name, email, phone, password_hash) "
                    "VALUES (?, ?, ?, ?)",
                    (name, email, phone, hash_password(password)),
                )
                db.commit()
            except sqlite3.IntegrityError:
                error = "Бу email аллақачон рўйхатдан ўтган"
            else:
                log_action("register", cursor.lastrowid)
                flash("Рўйхатдан ўтдингиз. Энди тизимга киринг")
                return redirect(url_for("auth.login"))
        flash(error)
    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").encode("utf-8")[:72]
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        now = datetime.now(timezone.utc)
        if user and user["locked_until"] and datetime.fromisoformat(user["locked_until"]) > now:
            flash("Ҳисоб вақтинча блокланган. 15 дақиқадан сўнг уриниб кўринг")
            return render_template("login.html"), 429
        stored = user["password_hash"] if user else DUMMY_HASH
        if bcrypt.checkpw(password, stored) and user:
            db.execute(
                "UPDATE users SET failed_attempts = 0, locked_until = NULL WHERE id = ?",
                (user["id"],),
            )
            db.commit()
            session.clear()  # session fixation'дан ҳимоя
            session["user_id"] = user["id"]
            session.permanent = True
            log_action("login_ok", user["id"])
            return redirect(url_for("shop.index"))
        if user:
            attempts = user["failed_attempts"] + 1
            locked = None
            if attempts >= current_app.config["MAX_LOGIN_ATTEMPTS"]:
                locked = (now + timedelta(minutes=current_app.config["LOCK_MINUTES"])).isoformat()
                attempts = 0
            db.execute(
                "UPDATE users SET failed_attempts = ?, locked_until = ? WHERE id = ?",
                (attempts, locked, user["id"]),
            )
            db.commit()
        log_action("login_failed", user["id"] if user else None)
        flash("Email ёки парол нотўғри")
    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    if g.user:
        log_action("logout")
    session.clear()
    return redirect(url_for("shop.index")) 