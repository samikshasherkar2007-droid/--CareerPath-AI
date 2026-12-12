"""
authentication.py - registration, login and password security.

Passwords are hashed with PBKDF2-HMAC-SHA256 (Python standard library) using a
random salt per user and 200,000 iterations. Plain-text passwords are never stored.
The stored string looks like:  pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>

Admin account: created from ADMIN_EMAIL and ADMIN_PASSWORD in the .env file.
Nobody can register as admin through the public form.
"""
import hashlib
import hmac
import os
import re
import secrets

from database import DatabaseError, get_connection, log_activity, now

ITERATIONS = 200_000
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


# ---------- validation ----------
def validate_email(email):
    email = (email or "").strip().lower()
    if not EMAIL_RE.match(email) or len(email) > 120:
        return False, "Please enter a valid email address."
    return True, ""


def validate_password(password):
    if not password or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if len(password) > 128:
        return False, "Password is too long (maximum 128 characters)."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return False, "Password must contain at least one letter and one number."
    return True, ""


def validate_name(name):
    name = (name or "").strip()
    if len(name) < 2 or len(name) > 80:
        return False, "Full name must be between 2 and 80 characters."
    if not re.match(r"^[A-Za-z .'\-]+$", name):
        return False, "Full name may contain only letters, spaces, dots, apostrophes and hyphens."
    return True, ""


# ---------- hashing ----------
def hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt}${digest.hex()}"


def verify_password(password, stored):
    try:
        _, iterations, salt, digest = stored.split("$")
        new = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), int(iterations))
        return hmac.compare_digest(new.hex(), digest)
    except (ValueError, AttributeError):
        return False


# ---------- register / login ----------
def register_user(full_name, email, password, confirm_password=None):
    """Create a student account. Returns (ok, message, user_id)."""
    ok, msg = validate_name(full_name)
    if not ok:
        return False, msg, None
    ok, msg = validate_email(email)
    if not ok:
        return False, msg, None
    ok, msg = validate_password(password)
    if not ok:
        return False, msg, None
    if confirm_password is not None and password != confirm_password:
        return False, "Passwords do not match.", None

    email = email.strip().lower()
    try:
        with get_connection() as conn:
            if conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
                return False, "An account with this email already exists.", None
            cur = conn.execute(
                "INSERT INTO users (email, password_hash, role, created_at) VALUES (?, ?, 'student', ?)",
                (email, hash_password(password), now()),
            )
            user_id = cur.lastrowid
            conn.execute(
                "INSERT INTO student_profiles (user_id, full_name, updated_at) VALUES (?, ?, ?)",
                (user_id, full_name.strip(), now()),
            )
        log_activity(user_id, "register")
        return True, "Account created successfully. Please log in.", user_id
    except DatabaseError as exc:
        return False, str(exc), None


def login_user(email, password):
    """Check credentials. Returns (ok, message, user_dict_or_None)."""
    generic = "Invalid email or password."
    ok, _ = validate_email(email)
    if not ok or not password:
        return False, generic, None
    try:
        with get_connection() as conn:
            row = conn.execute(
                "SELECT id, email, password_hash, role FROM users WHERE email = ?",
                (email.strip().lower(),),
            ).fetchone()
    except DatabaseError as exc:
        return False, str(exc), None
    if row is None or not verify_password(password, row["password_hash"]):
        return False, generic, None  # same message for both cases: no user enumeration
    log_activity(row["id"], "login")
    return True, "Login successful.", {"id": row["id"], "email": row["email"], "role": row["role"]}


def logout_user(session_state):
    """Clear everything stored for the logged-in user in the session."""
    if session_state.get("user"):
        log_activity(session_state["user"]["id"], "logout")
    for key in list(session_state.keys()):
        del session_state[key]


def change_password(user_id, old_password, new_password):
    ok, msg = validate_password(new_password)
    if not ok:
        return False, msg
    try:
        with get_connection() as conn:
            row = conn.execute("SELECT password_hash FROM users WHERE id = ?", (user_id,)).fetchone()
            if row is None or not verify_password(old_password, row["password_hash"]):
                return False, "Current password is incorrect."
            conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(new_password), user_id))
        log_activity(user_id, "change_password")
        return True, "Password updated."
    except DatabaseError as exc:
        return False, str(exc)


def ensure_admin():
    """Create the admin account from environment variables (if configured)."""
    email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    password = os.environ.get("ADMIN_PASSWORD", "")
    if not email or not password:
        return False
    if not validate_email(email)[0] or not validate_password(password)[0]:
        return False
    try:
        with get_connection() as conn:
            row = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
            if row is None:
                cur = conn.execute(
                    "INSERT INTO users (email, password_hash, role, created_at) VALUES (?, ?, 'admin', ?)",
                    (email, hash_password(password), now()),
                )
                conn.execute(
                    "INSERT INTO student_profiles (user_id, full_name, updated_at) VALUES (?, 'Administrator', ?)",
                    (cur.lastrowid, now()),
                )
        return True
    except DatabaseError:
        return False


def is_admin(user):
    return bool(user) and user.get("role") == "admin"
