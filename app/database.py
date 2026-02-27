import sqlite3
import os
from datetime import datetime, timezone
from app.config import get_settings

settings = get_settings()


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.database_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create tables if they don't exist."""
    with _get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                phone TEXT PRIMARY KEY,
                name TEXT,
                question_count INTEGER DEFAULT 0,
                is_subscribed INTEGER DEFAULT 0,
                sub_expiry TEXT,
                created_at TEXT DEFAULT (datetime('now')),
                last_active TEXT DEFAULT (datetime('now'))
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                phone TEXT NOT NULL,
                filename TEXT,
                uploaded_at TEXT DEFAULT (datetime('now'))
            )
        """)
        conn.commit()


def get_or_create_user(phone: str, name: str = "") -> sqlite3.Row:
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO users (phone, name) VALUES (?, ?)
            """,
            (phone, name),
        )
        conn.execute(
            "UPDATE users SET last_active = datetime('now') WHERE phone = ?",
            (phone,),
        )
        conn.commit()
        return conn.execute("SELECT * FROM users WHERE phone = ?", (phone,)).fetchone()


def check_and_increment_question(phone: str) -> tuple[bool, int]:
    """
    Returns (is_allowed, remaining_free_questions).
    Increments count if within free limit or subscribed.
    """
    user = get_or_create_user(phone)
    limit = settings.free_question_limit

    # Check subscription validity
    is_subscribed = bool(user["is_subscribed"])
    if is_subscribed and user["sub_expiry"]:
        expiry = datetime.fromisoformat(user["sub_expiry"])
        if expiry < datetime.now(timezone.utc):
            # Subscription expired
            with _get_conn() as conn:
                conn.execute(
                    "UPDATE users SET is_subscribed = 0 WHERE phone = ?", (phone,)
                )
                conn.commit()
            is_subscribed = False

    if is_subscribed:
        with _get_conn() as conn:
            conn.execute(
                "UPDATE users SET question_count = question_count + 1 WHERE phone = ?",
                (phone,),
            )
            conn.commit()
        return True, -1  # -1 = unlimited

    count = user["question_count"]
    if count >= limit:
        return False, 0

    with _get_conn() as conn:
        conn.execute(
            "UPDATE users SET question_count = question_count + 1 WHERE phone = ?",
            (phone,),
        )
        conn.commit()
    return True, limit - count - 1


def mark_subscribed(phone: str, months: int = 1):
    """Mark a user as subscribed for N months."""
    from datetime import timedelta

    get_or_create_user(phone)  # ensure user row exists first
    expiry = datetime.now(timezone.utc) + timedelta(days=30 * months)
    with _get_conn() as conn:
        conn.execute(
            "UPDATE users SET is_subscribed = 1, sub_expiry = ? WHERE phone = ?",
            (expiry.isoformat(), phone),
        )
        conn.commit()


def log_document(phone: str, filename: str):
    with _get_conn() as conn:
        conn.execute(
            "INSERT INTO documents (phone, filename) VALUES (?, ?)", (phone, filename)
        )
        conn.commit()


def get_user_stats(phone: str) -> dict:
    user = get_or_create_user(phone)
    limit = settings.free_question_limit
    return {
        "phone": phone,
        "is_subscribed": bool(user["is_subscribed"]),
        "question_count": user["question_count"],
        "remaining": max(0, limit - user["question_count"]) if not user["is_subscribed"] else "∞",
    }
