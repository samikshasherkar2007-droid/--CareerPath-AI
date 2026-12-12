"""
learning_roadmap.py - staged learning roadmap with progress saved in SQLite.
"""
import re

from database import DatabaseError, get_connection, log_activity, now
from recommendation_engine import get_career

STAGES = ["Beginner", "Intermediate", "Advanced"]


def task_key(stage, task):
    slug = re.sub(r"[^a-z0-9]+", "-", task.lower()).strip("-")
    return f"{stage.lower()}::{slug}"


def get_roadmap_content(career_title):
    """Return {'stages': {stage: [{'key','task'}]}, 'resources': [...]} or None."""
    career = get_career(career_title)
    if career is None:
        return None
    stages = {s: [{"key": task_key(s, t), "task": t} for t in career["roadmap"][s]] for s in STAGES}
    return {"stages": stages, "resources": career["resources"]}


def get_or_create_roadmap(user_id, career_title):
    """Return the roadmap id for this user and career (creating it on first use)."""
    if get_career(career_title) is None:
        raise ValueError("Unknown career.")
    with get_connection() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO learning_roadmaps (user_id, career, created_at) VALUES (?, ?, ?)",
            (user_id, career_title, now()),
        )
        row = conn.execute(
            "SELECT id FROM learning_roadmaps WHERE user_id = ? AND career = ?", (user_id, career_title)
        ).fetchone()
    return row["id"]


def get_completed(user_id, career_title):
    """Set of task keys the student has ticked."""
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT lp.task_key FROM learning_progress lp
               JOIN learning_roadmaps lr ON lr.id = lp.roadmap_id
               WHERE lr.user_id = ? AND lr.career = ? AND lp.completed = 1""",
            (user_id, career_title),
        ).fetchall()
    return {r["task_key"] for r in rows}


def set_task(user_id, career_title, key, completed):
    """Tick or untick one task. Only keys that exist in this career's roadmap are accepted."""
    content = get_roadmap_content(career_title)
    valid = {t["key"] for tasks in content["stages"].values() for t in tasks} if content else set()
    if key not in valid:
        return False
    roadmap_id = get_or_create_roadmap(user_id, career_title)
    try:
        with get_connection() as conn:
            conn.execute(
                """INSERT INTO learning_progress (roadmap_id, task_key, completed, updated_at)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(roadmap_id, task_key) DO UPDATE SET completed = excluded.completed,
                   updated_at = excluded.updated_at""",
                (roadmap_id, key, 1 if completed else 0, now()),
            )
        log_activity(user_id, "roadmap_update")
        return True
    except DatabaseError:
        return False


def progress(user_id, career_title):
    """Overall and per-stage completion percentage."""
    content = get_roadmap_content(career_title)
    if content is None:
        return None
    done = get_completed(user_id, career_title)
    per_stage, total, total_done = {}, 0, 0
    for stage, tasks in content["stages"].items():
        n_done = sum(1 for t in tasks if t["key"] in done)
        per_stage[stage] = round(100 * n_done / len(tasks), 1) if tasks else 0.0
        total += len(tasks)
        total_done += n_done
    return {"overall": round(100 * total_done / total, 1) if total else 0.0,
            "per_stage": per_stage, "done": total_done, "total": total}


def all_roadmap_progress(user_id):
    """Progress for every roadmap the user has started (for the dashboard)."""
    with get_connection() as conn:
        careers = [r["career"] for r in conn.execute(
            "SELECT career FROM learning_roadmaps WHERE user_id = ?", (user_id,)).fetchall()]
    return {c: progress(user_id, c) for c in careers}
