"""SQLite билан ишлаш: уланиш, схема, аудит журнали."""
import sqlite3
from flask import current_app, g, request, session


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"], timeout=10)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
        # SQLite'нинг lower() функцияси кириллни ўзгартирмайди
        g.db.create_function("casefold", 1, lambda s: (s or "").casefold(), deterministic=True)
    return g.db


def close_db(_error=None):
    database = g.pop("db", None)
    if database is not None:
        database.close()


def init_db():
    with current_app.open_resource("schema.sql") as schema:
        get_db().executescript(schema.read().decode("utf-8"))


def log_action(action, user_id=None):
    """Рад этиб бўлмаслик (non-repudiation) учун амални журналга ёзади."""
    db = get_db()
    db.execute(
        "INSERT INTO audit_log (user_id, action, ip) VALUES (?, ?, ?)",
        (user_id or session.get("user_id"), action, request.remote_addr),
    )
    db.commit()


