"""
skill_gap.py - compare a student's skills with the skills needed for one career.
"""
from recommendation_engine import get_career


def analyze_gap(skills, career_title):
    """Return available / missing skills, completion percentage and advice. None if unknown career."""
    career = get_career(career_title)
    if career is None:
        return None
    have = {s.lower() for s in skills}
    required = career["core_skills"] + career["supporting_skills"]
    available = [s for s in required if s.lower() in have]
    missing = [s for s in required if s.lower() not in have]
    core_missing = [s for s in career["core_skills"] if s in missing]
    pct = round(100 * len(available) / len(required), 1) if required else 0.0
    return {
        "career": career_title,
        "required": required,
        "available": available,
        "missing": missing,
        "core_missing": core_missing,
        "completion_pct": pct,
        "recommendations": improvement_tips(career, core_missing, missing),
    }


def improvement_tips(career, core_missing, missing):
    tips = []
    for skill in core_missing:
        tips.append(f"Priority: learn **{skill}** (core skill for {career['title']}) and use it in a small project.")
    others = [s for s in missing if s not in core_missing]
    for skill in others[:3]:
        tips.append(f"Later: add **{skill}** to strengthen your profile.")
    if not missing:
        tips.append("You have every listed skill. Focus on projects, internships and interview practice.")
    elif career["resources"]:
        r = career["resources"][0]
        tips.append(f"Start with: {r['name']} ({r['url']}).")
    return tips
