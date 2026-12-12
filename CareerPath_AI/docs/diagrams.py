"""Draws the architecture, ER, DFD and use-case diagrams used in the report (matplotlib only)."""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Ellipse, FancyArrowPatch

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagrams")
NAVY, PURPLE, LIGHT, GREY = "#1e1b4b", "#7c3aed", "#ede9fe", "#475569"


def _canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w); ax.set_ylim(0, h); ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, fc=LIGHT, ec=PURPLE, size=8, bold=False, tc=NAVY, va="center"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.4))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va=va, fontsize=size, color=tc,
            fontweight="bold" if bold else "normal", wrap=True)


def arrow(ax, p1, p2, text="", both=False, rad=0.0, size=7):
    style = "<|-|>" if both else "-|>"
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=11, color=GREY, lw=1.1,
                                 connectionstyle=f"arc3,rad={rad}"))
    if text:
        ax.text((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2 + 0.1, text, fontsize=size, ha="center", color=GREY,
                bbox=dict(fc="white", ec="none", pad=0.6))


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def architecture():
    fig, ax = _canvas(9, 6.2)
    ax.text(4.5, 5.95, "Three-layer architecture of CareerPath AI", ha="center", fontsize=11, fontweight="bold", color=NAVY)
    box(ax, 0.3, 4.2, 8.4, 1.5, "", fc="#f5f3ff")
    ax.text(0.5, 5.5, "PRESENTATION LAYER  (Streamlit + custom CSS)", fontsize=8.5, fontweight="bold", color=PURPLE)
    for i, t in enumerate(["app.py\nrouting, login gate", "views.py\n9 pages + admin", "ui.py\nHTML cards, chips", "charts.py\nPlotly charts", "styles.css\nlogo.png"]):
        box(ax, 0.5 + i * 1.65, 4.35, 1.5, 0.85, t, fc="white", size=7)
    box(ax, 0.3, 1.9, 8.4, 2.0, "", fc="#f5f3ff")
    ax.text(0.5, 3.7, "BUSINESS LOGIC LAYER  (Python modules)", fontsize=8.5, fontweight="bold", color=PURPLE)
    mods = ["authentication.py", "profile.py", "resume_analyzer.py", "recommendation_engine.py", "skill_gap.py",
            "internship.py", "learning_roadmap.py", "admin.py", "gemini_helper.py\n(optional)"]
    for i, t in enumerate(mods):
        r, c = divmod(i, 5)
        box(ax, 0.5 + c * 1.65, 2.75 - r * 0.7, 1.5, 0.55, t, fc="white", size=6.5)
    box(ax, 0.3, 0.2, 8.4, 1.4, "", fc="#f5f3ff")
    ax.text(0.5, 1.4, "DATA LAYER", fontsize=8.5, fontweight="bold", color=PURPLE)
    box(ax, 0.6, 0.35, 3.0, 0.85, "database.py  ->  SQLite\n(9 tables, foreign keys)", fc="white", size=7.5)
    box(ax, 3.9, 0.35, 2.3, 0.85, "data/sample_careers.json\ndata/skills.json", fc="white", size=7.5)
    box(ax, 6.5, 0.35, 2.0, 0.85, "Uploaded PDF\n(in memory only)", fc="white", size=7.5)
    arrow(ax, (4.5, 4.2), (4.5, 3.9), both=True); arrow(ax, (4.5, 1.9), (4.5, 1.6), both=True)
    return save(fig, "architecture.png")


def er_diagram():
    fig, ax = _canvas(10, 7.4)
    ax.text(5, 7.2, "Entity-Relationship diagram", ha="center", fontsize=11, fontweight="bold", color=NAVY)
    ents = {
        "users": (3.7, 3.0, "users\nPK id\nemail (unique)\npassword_hash\nrole\ncreated_at"),
        "student_profiles": (0.2, 5.2, "student_profiles\nPK id\nFK user_id (unique)\nfull_name, college\ndegree, branch\nacademic_year\ninterests, preferred_domain"),
        "student_skills": (3.7, 5.2, "student_skills\nPK id\nFK user_id\nskill, source\nUNIQUE(user_id, skill)"),
        "resume_records": (7.2, 5.2, "resume_records\nPK id\nFK user_id\nfilename, summary\ndetected_skills\nuploaded_at"),
        "career_recommendations": (0.2, 0.5, "career_recommendations\nPK id\nFK user_id\ncareer, score\ncreated_at"),
        "learning_roadmaps": (3.7, 0.5, "learning_roadmaps\nPK id\nFK user_id\ncareer\nUNIQUE(user_id, career)"),
        "learning_progress": (7.2, 0.5, "learning_progress\nPK id\nFK roadmap_id\ntask_key, completed\nUNIQUE(roadmap_id, task_key)"),
        "activity_log": (7.2, 3.0, "activity_log\nPK id\nFK user_id (nullable)\naction, created_at"),
        "internships": (0.2, 3.0, "internships (demo data)\nPK id\ntitle, domain\nrequired_skills\nexperience_level\napplication_link, is_demo"),
    }
    W, H = 2.6, 1.55
    for name, (x, y, txt) in ents.items():
        lines = txt.split("\n")
        ax.add_patch(FancyBboxPatch((x, y), W, H, boxstyle="round,pad=0.02,rounding_size=0.06", fc="white", ec=PURPLE, lw=1.4))
        ax.add_patch(FancyBboxPatch((x, y + H - 0.32), W, 0.32, boxstyle="round,pad=0.02,rounding_size=0.06", fc=PURPLE, ec=PURPLE))
        ax.text(x + W / 2, y + H - 0.16, lines[0], ha="center", va="center", fontsize=7.5, color="white", fontweight="bold")
        ax.text(x + 0.1, y + H - 0.4, "\n".join(lines[1:]), ha="left", va="top", fontsize=6.4, color=NAVY, linespacing=1.25)
    mid = lambda n, dx, dy: (ents[n][0] + dx, ents[n][1] + dy)
    rels = [("student_profiles", (2.8, 5.4), (3.7, 4.2), "1 : 1"),
            ("student_skills", (3.7 + 1.3, 5.2), (3.7 + 1.3, 4.55), "1 : N"),
            ("resume_records", (7.2 + 1.3, 5.2), (3.7 + 2.6, 3.9), "1 : N"),
            ("career_recommendations", (0.2 + 1.3, 2.05), (3.7, 3.3), "1 : N"),
            ("learning_roadmaps", (3.7 + 1.3, 2.05), (3.7 + 1.3, 3.0), "1 : N"),
            ("activity_log", (7.2, 3.8), (3.7 + 2.6, 3.8), "1 : N")]
    for n, p1, p2, t in rels:
        arrow(ax, p1, p2, t, both=False)
    arrow(ax, (3.7 + 2.6, 1.3), (7.2, 1.3), "1 : N")
    return save(fig, "er_diagram.png")


def dfd():
    fig, ax = _canvas(11, 6.6)
    ax.text(5.5, 6.4, "Data Flow Diagram (Level 1)", ha="center", fontsize=11, fontweight="bold", color=NAVY)
    box(ax, 0.1, 2.85, 1.3, 0.8, "Student", fc=NAVY, ec=NAVY, tc="white", size=9, bold=True)
    box(ax, 9.5, 0.75, 1.3, 0.8, "Admin", fc=NAVY, ec=NAVY, tc="white", size=9, bold=True)
    box(ax, 9.5, 4.95, 1.3, 0.8, "Gemini API\n(optional)", fc="#cbd5e1", ec=GREY, size=8)
    top = [("1.0 Register /\nLogin", 2.9), ("2.0 Manage\nProfile", 4.6), ("3.0 Analyse\nResume", 6.3), ("4.0 Recommend\nCareers", 8.0)]
    bottom = [("5.0 Skill Gap\nAnalysis", 2.9), ("6.0 Internship\nMatching", 4.6), ("7.0 Learning\nRoadmap", 6.3), ("8.0 Admin\nStatistics", 8.0)]
    for row, cy in ((top, 5.35), (bottom, 1.15)):
        for t, cx in row:
            ax.add_patch(Ellipse((cx, cy), 1.55, 0.95, fc=LIGHT, ec=PURPLE, lw=1.4))
            ax.text(cx, cy, t, ha="center", va="center", fontsize=7, color=NAVY)
    ax.add_patch(plt.Rectangle((2.0, 3.0), 7.0, 0.8, fc="#f1f5f9", ec=GREY, lw=1.4))
    ax.text(5.5, 3.4, "D1  SQLite database  (users, profiles, skills, resumes, recommendations,\nroadmaps, progress, internships, activity log)",
            ha="center", va="center", fontsize=7, color=NAVY)
    for _, cx in top:
        arrow(ax, (cx, 4.88), (cx, 3.8), both=True)
    for _, cx in bottom:
        arrow(ax, (cx, 1.63), (cx, 3.0), both=True)
    arrow(ax, (1.4, 3.5), (2.2, 5.1), "login, profile,\nresume (PDF)", size=6.5)
    arrow(ax, (1.4, 3.0), (2.2, 1.4), "requests", size=6.5)
    arrow(ax, (8.8, 5.35), (9.5, 5.35), "", both=True)
    arrow(ax, (8.8, 1.15), (9.5, 1.15), "reports")
    ax.text(10.15, 4.55, "advice request /\ntext (optional)", ha="center", fontsize=6.3, color=GREY)
    ax.text(5.5, 0.15, "Results (recommendations, gaps, roadmap, internships, dashboard) are returned to the Student by the same processes.",
            ha="center", fontsize=6.8, color=GREY)
    return save(fig, "dfd.png")


def use_case():
    fig, ax = _canvas(9, 6.8)
    ax.text(4.5, 6.6, "Use Case Diagram", ha="center", fontsize=11, fontweight="bold", color=NAVY)
    ax.add_patch(plt.Rectangle((2.0, 0.2), 5.0, 6.1, fc="#faf5ff", ec=PURPLE, lw=1.5))
    ax.text(4.5, 6.1, "CareerPath AI System", ha="center", fontsize=8.5, color=PURPLE, fontweight="bold")
    cases = ["Register / Login", "Manage profile", "Upload and analyse resume", "Edit detected skills", "View career recommendations",
             "Analyse skill gap", "Find internships (demo data)", "Follow learning roadmap", "View dashboard", "View admin statistics"]
    ys = [5.6 - i * 0.55 for i in range(len(cases))]
    for t, y in zip(cases, ys):
        ax.add_patch(Ellipse((4.5, y), 3.7, 0.46, fc="white", ec=PURPLE, lw=1.2))
        ax.text(4.5, y, t, ha="center", va="center", fontsize=7.3, color=NAVY)
    def stick(x, y, label):
        ax.add_patch(Ellipse((x, y + 0.45), 0.4, 0.4, fc="white", ec=NAVY))
        ax.plot([x, x], [y + 0.25, y - 0.35], color=NAVY); ax.plot([x - 0.3, x + 0.3], [y + 0.05, y + 0.05], color=NAVY)
        ax.plot([x, x - 0.25], [y - 0.35, y - 0.7], color=NAVY); ax.plot([x, x + 0.25], [y - 0.35, y - 0.7], color=NAVY)
        ax.text(x, y - 1.0, label, ha="center", fontsize=9, fontweight="bold", color=NAVY)
    stick(0.8, 3.4, "Student")
    stick(8.2, 1.6, "Administrator")
    for y in ys[:9]:
        ax.plot([1.1, 2.65], [3.5, y], color=GREY, lw=0.7)
    ax.plot([8.0, 6.35], [1.8, ys[9]], color=GREY, lw=0.7)
    ax.plot([8.0, 6.35], [1.8, ys[0]], color=GREY, lw=0.7)
    return save(fig, "use_case.png")


def build_all():
    return {"architecture": architecture(), "er": er_diagram(), "dfd": dfd(), "usecase": use_case()}


if __name__ == "__main__":
    print(build_all())
