"""
internship.py - internship recommendation using clearly labelled DEMONSTRATION data.

These listings are NOT real vacancies. No company names or fake application links are used.
The 'application_link' field points to well-known internship search portals (home pages only)
so students know where to look for genuine openings.
"""
from database import get_connection

PORTALS = {
    "Internshala": "https://internshala.com",
    "LinkedIn Jobs": "https://www.linkedin.com/jobs/",
}
LEVELS = ["Beginner", "Intermediate"]
_P = "https://internshala.com"

DEMO_INTERNSHIPS = [
    ("Python Development Intern (Demo)", "Python Developer", "Python;Git;SQL", "Beginner",
     "Practise Python scripting and small API tasks under mentor guidance."),
    ("Backend API Intern (Demo)", "Backend Developer", "SQL;REST APIs;Git", "Intermediate",
     "Build and document simple REST endpoints connected to a database."),
    ("Java Development Intern (Demo)", "Java Developer", "Java;OOP;SQL", "Beginner",
     "Work on core Java modules and basic database connectivity."),
    ("Web Development Intern (Demo)", "Full Stack Developer", "HTML;CSS;JavaScript;Git", "Beginner",
     "Create responsive pages and connect them to simple back-end services."),
    ("React Frontend Intern (Demo)", "Frontend Developer", "HTML;CSS;JavaScript;React", "Intermediate",
     "Develop reusable user-interface components in React."),
    ("Full Stack Intern (Demo)", "Full Stack Developer", "JavaScript;React;Node.js;SQL", "Intermediate",
     "Contribute to a small full stack application from database to interface."),
    ("Data Analysis Intern (Demo)", "Data Analyst", "Excel;SQL;Python;Pandas", "Beginner",
     "Clean datasets and prepare simple reports and charts."),
    ("Business Intelligence Intern (Demo)", "Data Analyst", "SQL;Power BI;Data Visualization", "Intermediate",
     "Build dashboards that summarise business metrics."),
    ("Data Science Intern (Demo)", "Data Scientist", "Python;Pandas;Statistics;Scikit-learn", "Intermediate",
     "Explore data, train baseline models and report findings."),
    ("Machine Learning Intern (Demo)", "Machine Learning Engineer", "Python;Machine Learning;Scikit-learn", "Intermediate",
     "Train and evaluate models and help prepare them for deployment."),
    ("AI Application Intern (Demo)", "AI Engineer", "Python;NLP;REST APIs;Streamlit", "Beginner",
     "Prototype small AI-powered apps such as question-answering tools."),
    ("UI/UX Design Intern (Demo)", "UI/UX Designer", "Figma;UI Design;Wireframing", "Beginner",
     "Create wireframes and clickable prototypes and test them with users."),
    ("Security Analyst Intern (Demo)", "Cybersecurity Analyst", "Networking;Cybersecurity;Linux", "Beginner",
     "Assist with log review and vulnerability checks in a lab environment."),
    ("Cloud Support Intern (Demo)", "Cloud Engineer", "Linux;Cloud Computing;AWS;Docker", "Intermediate",
     "Help deploy and monitor small applications on cloud infrastructure."),
]


def seed_internships():
    """Insert the demo data once (does nothing if the table already has rows)."""
    with get_connection() as conn:
        if conn.execute("SELECT COUNT(*) FROM internships").fetchone()[0] > 0:
            return
        for title, domain, skills, level, desc in DEMO_INTERNSHIPS:
            eligibility = ("Students of Computer Engineering / IT / related branches, 2nd year or above. "
                           "Demo listing - not a real vacancy.")
            conn.execute(
                """INSERT INTO internships (title, domain, required_skills, eligibility, experience_level,
                   description, application_link, is_demo) VALUES (?, ?, ?, ?, ?, ?, ?, 1)""",
                (title, domain, skills, eligibility, level, desc, _P),
            )


def list_internships(domain=None, skills=None, level=None):
    """Filter demo internships. `skills` = list; an internship is kept if it needs ANY of them."""
    query, params = "SELECT * FROM internships WHERE 1=1", []
    if domain and domain != "All":
        query += " AND domain = ?"
        params.append(domain)
    if level and level != "All":
        query += " AND experience_level = ?"
        params.append(level)
    with get_connection() as conn:
        rows = [dict(r) for r in conn.execute(query + " ORDER BY id", params).fetchall()]
    for r in rows:
        r["skills_list"] = [s for s in r["required_skills"].split(";") if s]
    if skills:
        wanted = {s.lower() for s in skills}
        rows = [r for r in rows if wanted & {s.lower() for s in r["skills_list"]}]
    return rows


def recommend_internships(student_skills, career=None, limit=5):
    """Rank internships by the share of required skills the student already has."""
    have = {s.lower() for s in student_skills}
    ranked = []
    for r in list_internships(domain=career):
        req = r["skills_list"]
        matched = [s for s in req if s.lower() in have]
        r["match_pct"] = round(100 * len(matched) / len(req), 1) if req else 0.0
        r["matching_skills"] = matched
        r["missing_skills"] = [s for s in req if s.lower() not in have]
        ranked.append(r)
    ranked.sort(key=lambda r: (-r["match_pct"], r["title"]))
    return ranked[:limit]
