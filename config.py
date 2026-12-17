"""Илова конфигурацияси. Махфий қийматлар муҳит ўзгарувчиларидан олинади."""
import os
import secrets
from datetime import timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    DATABASE = os.environ.get("DATABASE", os.path.join(BASE_DIR, "bookstore.db"))
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("COOKIE_SECURE") == "1"  # HTTPS'да 1
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)
    MAX_CONTENT_LENGTH = 1024 * 1024
    MAX_LOGIN_ATTEMPTS = 5
    LOCK_MINUTES = 15
