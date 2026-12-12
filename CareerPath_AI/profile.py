"""
profile.py - student profile and skill storage (all queries are limited to one user_id).
"""
from database import DatabaseError, get_connection, log_activity, now
from resume_analyzer import normalize_skill

ACADEMIC_YEARS = ["1st Year", "2nd Year", "3rd Year", "4th Year", "Graduated"]
DOMAINS = ["Not sure yet", "Software Development", "Web Development", "Data & Analytics",
           "AI & Machine Learning", "Design", "Security", "Cloud & DevOps"]
SOURCES = ("profile", "resume", "manual")


def parse_list(text):
    """'python, java ; sql' -> ['python', 'java', 'sql'] (no blanks, no duplicates)."""
    items, seen = [], set()
    for part in (text or "").replace(";", ",").replace("\n", ",").split(","):
        part = part.strip()
        if part and part.lower() not in seen:
            seen.add(part.lower())
            items.append(part)
    return items


def get_profile(user_id):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT p.*, u.email FROM student_profiles p JOIN users u ON u.id = p.user_id WHERE p.user_id = ?",
            (user_id,),
        ).fetchone()
    return dict(row) if row else None


def validate_profile(data):
    """Return a list of error messages (empty list means valid)."""
    errors = []
    name = (data.get("full_name") or "").strip()
    if len(name) < 2 or len(name) > 80:
        errors.append("Full name must be between 2 and 80 characters.")
    for field, label in (("college", "College name"), ("degree", "Degree"), ("branch", "Branch")):
        if len((data.get(field) or "")) > 100:
            errors.append(f"{label} is too long (maximum 100 characters).")
    if data.get("academic_year") and data["academic_year"] not in ACADEMIC_YEARS:
        errors.append("Please choose a valid academic year.")
    if data.get("preferred_domain") and data["preferred_domain"] not in DOMAINS:
        errors.append("Please choose a valid career domain.")
    for field, label in (("programming_languages", "Programming languages"), ("interests", "Interests")):
        if len(data.get(field) or "") > 500:
            errors.append(f"{label} text is too long (maximum 500 characters).")
    return errors


def save_profile(user_id, data):
    """Update the profile. Languages typed in the profile are also saved as skills.
    Returns (ok, message)."""
    errors = validate_profile(data)
    if errors:
        return False, " ".join(errors)
    try:
        with get_connection() as conn:
            conn.execute(
                """UPDATE student_profiles SET full_name=?, college=?, degree=?, branch=?, academic_year=?,
                   programming_languages=?, interests=?, preferred_domain=?, updated_at=? WHERE user_id=?""",
                (data["full_name"].strip(), (data.get("college") or "").strip(), (data.get("degree") or "").strip(),
                 (data.get("branch") or "").strip(), data.get("academic_year") or "",
                 ", ".join(parse_list(data.get("programming_languages"))),
                 ", ".join(parse_list(data.get("interests"))),
                 data.get("preferred_domain") or "", now(), user_id),
            )
        # Technical skills + programming languages typed by the student -> skills table
        typed = parse_list(data.get("technical_skills")) + parse_list(data.get("programming_languages"))
        for item in typed:
            canonical = normalize_skill(item)
            if canonical:
                add_skill(user_id, canonical, "profile")
        log_activity(user_id, "update_profile")
        return True, "Profile saved successfully."
    except DatabaseError as exc:
        return False, str(exc)


# ---------- skills ----------
def add_skill(user_id, skill, source="manual"):
    """Add a skill (canonical names only). Returns True if it was newly added."""
    canonical = normalize_skill(skill)
    if canonical is None or source not in SOURCES:
        return False
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO student_skills (user_id, skill, source, created_at) VALUES (?, ?, ?, ?)",
            (user_id, canonical, source, now()),
        )
        return cur.rowcount == 1


def remove_skill(user_id, skill):
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM student_skills WHERE user_id = ? AND skill = ?", (user_id, skill))
        return cur.rowcount == 1


def get_skills(user_id):
    with get_connection() as conn:
        rows = conn.execute("SELECT skill FROM student_skills WHERE user_id = ? ORDER BY skill", (user_id,)).fetchall()
    return [r["skill"] for r in rows]


def set_skills(user_id, skills, source="manual"):
    """Make the stored skill set exactly equal to `skills` (used by the manual editor)."""
    wanted = {normalize_skill(s) for s in skills} - {None}
    current = set(get_skills(user_id))
    for s in current - wanted:
        remove_skill(user_id, s)
    for s in wanted - current:
        add_skill(user_id, s, source)
    return sorted(wanted)
