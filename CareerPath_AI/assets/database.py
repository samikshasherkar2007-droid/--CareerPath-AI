"""
database.py - SQLite database layer for CareerPath AI.

Responsibilities
* create the 9 tables (8 core tables + activity_log) with primary / foreign keys
* give every other module one safe way to open a connection
* seed the demo internship data
* small helper functions for activity logging

The database file location is read from the environment variable
CAREERPATH_DB (default: data/careerpath.db). Tests set it to a temp file.
"""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB = os.path.join(BASE_DIR, "data", "careerpath.db")


class DatabaseError(Exception):
    """Raised when a database operation fails."""


def get_db_path():
    return os.environ.get("CAREERPATH_DB", DEFAULT_DB)


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def get_connection():
    """Open a connection, commit on success, roll back on error, always close."""
    path = get_db_path()
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")  # SQLite needs this for every connection
    try:
        yield conn
        conn.commit()
    except sqlite3.Error as exc:
        conn.rollback()
        raise DatabaseError(f"Database error: {exc}") from exc
    finally:
        conn.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'student' CHECK (role IN ('student', 'admin')),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS student_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    full_name TEXT NOT NULL,
    college TEXT DEFAULT '',
    degree TEXT DEFAULT '',
    branch TEXT DEFAULT '',
    academic_year TEXT DEFAULT '',
    programming_languages TEXT DEFAULT '',
    interests TEXT DEFAULT '',
    preferred_domain TEXT DEFAULT '',
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS student_skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    skill TEXT NOT NULL,
    source TEXT NOT NULL DEFAULT 'manual' CHECK (source IN ('profile', 'resume', 'manual')),
    created_at TEXT NOT NULL,
    UNIQUE (user_id, skill),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS resume_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    filename TEXT NOT NULL,
    extracted_chars INTEGER NOT NULL DEFAULT 0,
    summary TEXT DEFAULT '',
    detected_skills TEXT DEFAULT '',
    education_keywords TEXT DEFAULT '',
    project_keywords TEXT DEFAULT '',
    uploaded_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS career_recommendations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    career TEXT NOT NULL,
    score REAL NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS internships (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    domain TEXT NOT NULL,
    required_skills TEXT NOT NULL,
    eligibility TEXT NOT NULL,
    experience_level TEXT NOT NULL,
    description TEXT NOT NULL,
    application_link TEXT DEFAULT '',
    is_demo INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS learning_roadmaps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    career TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (user_id, career),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS learning_progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    roadmap_id INTEGER NOT NULL,
    task_key TEXT NOT NULL,
    completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
    updated_at TEXT NOT NULL,
    UNIQUE (roadmap_id, task_key),
    FOREIGN KEY (roadmap_id) REFERENCES learning_roadmaps(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS activity_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    action TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);
"""


def init_db():
    """Create all tables and seed demo internships. Safe to call many times."""
    with get_connection() as conn:
        conn.executescript(SCHEMA)
    # imported here to avoid a circular import at module load time
    from internship import seed_internships
    seed_internships()


def log_activity(user_id, action):
    """Record a usage event for the admin statistics. Never breaks the app."""
    try:
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO activity_log (user_id, action, created_at) VALUES (?, ?, ?)",
                (user_id, action, now()),
            )
    except DatabaseError:
        pass


if __name__ == "__main__":
    init_db()
    print(f"Database initialised at: {get_db_path()}")
