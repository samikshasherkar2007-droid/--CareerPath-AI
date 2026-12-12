"""
admin.py - administrator statistics. Every function re-checks the caller's role.
"""
from authentication import is_admin
from database import get_connection


def _require(user):
    if not is_admin(user):
        raise PermissionError("Administrator access required.")


def total_students(user):
    _require(user)
    with get_connection() as conn:
        return conn.execute("SELECT COUNT(*) FROM users WHERE role = 'student'").fetchone()[0]


def student_list(user):
    """Student details WITHOUT password hashes."""
    _require(user)
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT u.id, p.full_name, u.email, p.college, p.branch, p.academic_year, u.created_at,
                      (SELECT COUNT(*) FROM student_skills s WHERE s.user_id = u.id) AS skills
               FROM users u LEFT JOIN student_profiles p ON p.user_id = u.id
               WHERE u.role = 'student' ORDER BY u.id"""
        ).fetchall()
    return [dict(r) for r in rows]


def recommendation_stats(user):
    """How often each career was the student's TOP recommendation."""
    _require(user)
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT career, COUNT(*) AS students, ROUND(AVG(score), 1) AS avg_score
               FROM career_recommendations cr
               WHERE score = (SELECT MAX(score) FROM career_recommendations WHERE user_id = cr.user_id)
               GROUP BY career ORDER BY students DESC"""
        ).fetchall()
    return [dict(r) for r in rows]


def usage_stats(user):
    _require(user)
    with get_connection() as conn:
        actions = [dict(r) for r in conn.execute(
            "SELECT action, COUNT(*) AS count FROM activity_log GROUP BY action ORDER BY count DESC").fetchall()]
        resumes = conn.execute("SELECT COUNT(*) FROM resume_records").fetchone()[0]
        started = conn.execute("SELECT COUNT(*) FROM learning_roadmaps").fetchone()[0]
    return {"actions": actions, "resumes_uploaded": resumes, "roadmaps_started": started}
