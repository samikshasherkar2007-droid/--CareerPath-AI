"""
recommendation_engine.py - explainable career recommendation.

Compatibility score (0-100) = weighted average of up to four components:

    skills      55%  weighted skill coverage (core skill = 2 points, supporting skill = 1 point)
    interests   20%  TF-IDF cosine similarity between the student's interests and the career keywords
    preference  15%  1 if the student's preferred domain equals the career's domain, else 0
    education   10%  1 if the branch/degree matches the career's relevant branches, else 0.4

If the student left a component empty (for example no interests), that component is
dropped and the remaining weights are re-scaled so they still add up to 100%.

IMPORTANT: this is a compatibility score based on the data entered. It is NOT a prediction
of placement, hiring or salary.
"""
import json
import os

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEIGHTS = {"skills": 0.55, "interests": 0.20, "preference": 0.15, "education": 0.10}
CORE_POINTS, SUPPORT_POINTS = 2, 1

ALGORITHM_EXPLANATION = """
**How the recommendation works**

1. **Skill match (55%)** - every career has *core* skills (worth 2 points) and *supporting* skills
   (worth 1 point). Your score is the points you already have divided by the total points.
2. **Interest match (20%)** - your interests are compared with each career's keywords using
   TF-IDF and cosine similarity (a standard text-similarity method from scikit-learn).
3. **Preferred domain (15%)** - full marks if your chosen domain matches the career's domain.
4. **Education (10%)** - full marks if your branch or degree is closely related to the career.

If you leave something empty, that part is skipped and the others are scaled up.
The final number is a **compatibility score**, not a guarantee of getting a job.
"""

_CAREERS = None


def load_careers():
    global _CAREERS
    if _CAREERS is None:
        with open(os.path.join(BASE_DIR, "data", "sample_careers.json"), encoding="utf-8") as f:
            _CAREERS = json.load(f)["careers"]
    return _CAREERS


def get_career(title):
    for career in load_careers():
        if career["title"] == title:
            return career
    return None


def career_titles():
    return [c["title"] for c in load_careers()]


def _skill_component(career, skills):
    have = {s.lower() for s in skills}
    total = CORE_POINTS * len(career["core_skills"]) + SUPPORT_POINTS * len(career["supporting_skills"])
    earned = sum(CORE_POINTS for s in career["core_skills"] if s.lower() in have)
    earned += sum(SUPPORT_POINTS for s in career["supporting_skills"] if s.lower() in have)
    return earned / total if total else 0.0


def _interest_components(interests_text):
    """Cosine similarity of the student's interest text with every career, scaled so the
    best-matching career gets 1.0 (this keeps small texts comparable)."""
    careers = load_careers()
    if not interests_text.strip():
        return None
    docs = [c["interest_keywords"] + " " + c["title"].lower() + " " + c["domain"].lower() for c in careers]
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 1))
    matrix = vectorizer.fit_transform(docs + [interests_text.lower()])
    sims = cosine_similarity(matrix[-1], matrix[:-1]).flatten()
    top = sims.max()
    if top <= 0:
        return [0.0] * len(careers)
    return [float(s / top) for s in sims]


def _education_component(career, degree, branch):
    text = f"{degree} {branch}".lower().strip()
    if not text:
        return None
    return 1.0 if any(b in text for b in career["relevant_branches"]) else 0.4


def recommend_careers(skills, interests="", preferred_domain="", degree="", branch=""):
    """Return all careers ranked by compatibility score (highest first)."""
    careers = load_careers()
    interest_scores = _interest_components(interests or "")
    results = []
    for i, career in enumerate(careers):
        comps = {"skills": _skill_component(career, skills)}
        if interest_scores is not None:
            comps["interests"] = interest_scores[i]
        if preferred_domain and preferred_domain != "Not sure yet":
            comps["preference"] = 1.0 if career["domain"] == preferred_domain else 0.0
        edu = _education_component(career, degree or "", branch or "")
        if edu is not None:
            comps["education"] = edu

        weight_sum = sum(WEIGHTS[k] for k in comps)
        score = 100 * sum(WEIGHTS[k] * v for k, v in comps.items()) / weight_sum

        have = {s.lower() for s in skills}
        required = career["core_skills"] + career["supporting_skills"]
        matching = [s for s in required if s.lower() in have]
        missing = [s for s in required if s.lower() not in have]
        results.append({
            "career": career["title"],
            "domain": career["domain"],
            "score": round(score, 1),
            "components": {k: round(v * 100, 1) for k, v in comps.items()},
            "required_skills": required,
            "matching_skills": matching,
            "missing_skills": missing,
            "reason": build_reason(career, comps, matching, missing),
            "next_steps": career["next_steps"],
            "description": career["description"],
        })
    results.sort(key=lambda r: (-r["score"], r["career"]))
    return results


def build_reason(career, comps, matching, missing):
    parts = [f"You already have {len(matching)} of {len(career['core_skills']) + len(career['supporting_skills'])} skills used in this career"]
    if matching:
        parts[0] += f" ({', '.join(matching[:4])}{'...' if len(matching) > 4 else ''})"
    parts[0] += "."
    if comps.get("preference") == 1.0:
        parts.append("It matches your preferred domain.")
    if comps.get("interests", 0) >= 0.5:
        parts.append("Your interests are similar to the focus of this career.")
    core_missing = [s for s in career["core_skills"] if s in missing]
    if core_missing:
        parts.append(f"Key skills still to learn: {', '.join(core_missing[:3])}.")
    return " ".join(parts)


def save_recommendations(user_id, results, top_n=5):
    """Store the top results in the database (used for dashboard history and admin stats)."""
    from database import get_connection, now
    with get_connection() as conn:
        conn.execute("DELETE FROM career_recommendations WHERE user_id = ?", (user_id,))
        for r in results[:top_n]:
            conn.execute(
                "INSERT INTO career_recommendations (user_id, career, score, created_at) VALUES (?, ?, ?, ?)",
                (user_id, r["career"], r["score"], now()),
            )


def get_saved_recommendations(user_id):
    from database import get_connection
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT career, score FROM career_recommendations WHERE user_id = ? ORDER BY score DESC", (user_id,)
        ).fetchall()
    return [dict(r) for r in rows]
