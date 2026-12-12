"""
build_report.py - builds CareerPath_AI_Project_Report.pdf

Run from the project folder:   python docs/build_report.py        (needs: pip install reportlab matplotlib)

* Fill in the REPORT_INFO block below with your own details before the final build.
* Put real screenshots (PNG) of YOUR running app into docs/screenshots/ using the file names listed in
  SCREENSHOTS. Missing screenshots are shown as clearly marked placeholder boxes.
* The test results in the report are produced by really running tests/test_project.py when this script runs.
"""
import glob
import io
import os
import platform
import sys
import tempfile
import unittest
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle, KeepTogether)

DOCS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(DOCS)
sys.path.insert(0, ROOT)
sys.path.insert(0, DOCS)
import diagrams  # noqa: E402

# ------------------------------------------------------------------ EDIT THIS BLOCK ---------
REPORT_INFO = {
    "student_name": "[Student Name]",
    "roll_no": "[Roll Number]",
    "college": "[College Name]",
    "department": "Department of Computer Engineering",
    "university": "[University Name]",
    "guide": "[Guide Name]",
    "academic_year": "[Academic Year]",
}
# --------------------------------------------------------------------------------------------
SCREENSHOTS = [
    ("01_home.png", "Home / landing page"), ("02_login_register.png", "Login and registration"),
    ("03_dashboard.png", "Student dashboard"), ("04_profile.png", "My Profile page"),
    ("05_resume.png", "Resume Analyzer with detected skills"), ("06_recommendations.png", "Career Recommendations"),
    ("07_skill_gap.png", "Skill Gap Analysis"), ("08_internships.png", "Internship Finder (demo data)"),
    ("09_roadmap.png", "Learning Roadmap with progress"), ("10_admin.png", "Admin Dashboard"),
]
OUT_PDF = os.path.join(ROOT, "CareerPath_AI_Project_Report.pdf")

ss = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=ss["BodyText"], fontName="Helvetica", fontSize=10.5, leading=15, alignment=TA_JUSTIFY, spaceAfter=6)
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontName="Helvetica-Bold", fontSize=16, textColor=colors.HexColor("#1e1b4b"), spaceBefore=6, spaceAfter=10)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=12, textColor=colors.HexColor("#5b21b6"), spaceBefore=8, spaceAfter=4)
CENTER = ParagraphStyle("center", parent=BODY, alignment=TA_CENTER)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.5, leading=11, alignment=0)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8.5, leading=11, alignment=0, spaceAfter=0)
CAPTION = ParagraphStyle("cap", parent=BODY, fontSize=9, alignment=TA_CENTER, textColor=colors.HexColor("#475569"))
COVER_T = ParagraphStyle("covt", parent=CENTER, fontName="Helvetica-Bold", fontSize=24, leading=30, textColor=colors.HexColor("#1e1b4b"))


def P(text, style=BODY):
    return Paragraph(escape(text), style)


def bullets(items):
    return [Paragraph("&bull;&nbsp;&nbsp;" + escape(i), ParagraphStyle("b", parent=BODY, leftIndent=16, firstLineIndent=-10, spaceAfter=3)) for i in items]


def table(rows, widths, header=True):
    data = [[Paragraph(escape(str(c)), CELL) for c in r] for r in rows]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#ede9fe"))]
    t.setStyle(TableStyle(style))
    return t


def figure(path, caption, width=15.5 * cm):
    from PIL import Image as PILImage
    w, h = PILImage.open(path).size
    img = Image(path, width=width, height=width * h / w)
    return KeepTogether([img, Spacer(1, 3), Paragraph(escape(caption), CAPTION), Spacer(1, 8)])


def placeholder(filename, caption):
    path = os.path.join(DOCS, "screenshots", filename)
    if os.path.exists(path):
        return figure(path, caption, 15 * cm)
    t = Table([[Paragraph(f"<b>SCREENSHOT TO BE INSERTED</b><br/>Save a screenshot of your running app as<br/>"
                          f"<font face='Courier'>docs/screenshots/{escape(filename)}</font><br/>then run build_report.py again.<br/><br/>{escape(caption)}", CENTER)]],
              colWidths=[15 * cm], rowHeights=[4 * cm])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#7c3aed")), ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#faf5ff")),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    return KeepTogether([t, Spacer(1, 3), Paragraph(escape(caption), CAPTION), Spacer(1, 8)])


# ------------------------------------------------------------------ real test run -----------
def run_tests():
    tmp_db = tempfile.mktemp(suffix=".db")
    os.environ["CAREERPATH_DB"] = tmp_db
    suite = unittest.defaultTestLoader.discover(os.path.join(ROOT, "tests"), top_level_dir=os.path.join(ROOT, "tests"))
    rows = []

    def walk(s):
        for t in s:
            if isinstance(t, unittest.TestSuite):
                walk(t)
            else:
                rows.append(t)
    walk(suite)  # collect the tests BEFORE running (unittest empties the suite while running)
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    failed = {t.id() for t, _ in result.failures + result.errors}
    return result, rows, failed


TEST_EXPECTED = {  # test name -> (what it checks, expected result)
    "test_01": ("Student registration (valid)", "Account and empty profile created"),
    "test_02": ("Duplicate email registration", "Rejected: email already exists"),
    "test_03": ("Invalid name / email / password / confirm", "Every invalid input rejected"),
    "test_04": ("Password storage", "Only a salted PBKDF2 hash is stored, never the password"),
    "test_05": ("Login with right / wrong password / unknown user", "Only the correct credentials succeed"),
    "test_06": ("Logout", "Session data completely cleared"),
    "test_07": ("SQL injection attempts on login", "Login fails, no error or bypass"),
    "test_08": ("Profile update", "Fields saved; typed skills stored in canonical form"),
    "test_09": ("Invalid profile", "Rejected with validation message"),
    "test_10": ("Manual skill editing", "Unknown skills ignored; removed skills deleted"),
    "test_11": ("User data isolation", "One user cannot see another user's skills"),
    "test_12": ("PDF upload, text extraction, skill extraction", "Present skills found; absent skills not reported"),
    "test_13": ("Java vs JavaScript / C++ / C# detection", "Whole-word matching avoids false matches"),
    "test_14": ("Unsupported, empty, fake and oversized files", "Each raises a clear ResumeError"),
    "test_15": ("Corrupted and text-less PDF", "Clear error, no crash"),
    "test_16": ("Resume summary honesty", "Summary states only detected facts"),
    "test_17": ("Career ranking for a data-science profile", "Data Scientist ranked first; 12 careers; scores 0-100"),
    "test_18": ("Recommendation with no data", "All scores 0, no crash"),
    "test_19": ("Preference / education effect", "Preferred domain raises the matching career score"),
    "test_20": ("Dataset consistency", "Every career skill exists in the skill vocabulary"),
    "test_21": ("Saving recommendations", "Top 5 stored and read back in order"),
    "test_22": ("Skill gap calculation", "Correct available / missing lists and percentage"),
    "test_23": ("Complete skills; unknown career", "100% and no missing; unknown career returns None"),
    "test_24": ("Internship seeding", "Seeded once; all labelled demo"),
    "test_25": ("Internship filters", "Domain, level and skill filters return correct rows"),
    "test_26": ("Internship ranking", "Best skill match listed first"),
    "test_27": ("Roadmap progress persistence", "Tick/untick saved; percentages correct"),
    "test_28": ("Invalid roadmap task / career", "Rejected"),
    "test_29": ("Database tables", "All 9 tables created"),
    "test_30": ("Foreign keys and cascade delete", "Orphan insert fails; deleting a user removes skills"),
    "test_31": ("Admin access control", "Student gets PermissionError; admin sees data without password hashes"),
    "test_32": ("Admin cannot be created by registration", "Admin email cannot be registered publicly"),
}


def loc_table():
    rows = [["File", "Lines of code"]]
    total = 0
    files = sorted(glob.glob(os.path.join(ROOT, "*.py")) + [os.path.join(ROOT, "assets", "styles.css"), os.path.join(ROOT, "tests", "test_project.py")])
    for f in files:
        n = sum(1 for line in open(f, encoding="utf-8") if line.strip())
        total += n
        rows.append([os.path.relpath(f, ROOT).replace("\\", "/"), str(n)])
    rows.append(["Total (non-blank lines)", str(total)])
    return rows


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#64748b"))
    canvas.drawString(2 * cm, 1.2 * cm, "CareerPath AI - Major Project Report")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build():
    info = REPORT_INFO
    d = diagrams.build_all()
    result, tests, failed = run_tests()
    n_run, n_fail = result.testsRun, len(result.failures) + len(result.errors)
    run_time = datetime.now().strftime("%d %B %Y, %H:%M")
    S = []

    # 1. Cover
    S += [Spacer(1, 2.5 * cm), P("MAJOR PROJECT REPORT", CENTER), Spacer(1, 0.6 * cm),
          P("CareerPath AI", COVER_T), P("Smart Career &amp; Internship Recommendation System".replace("&amp;", "&"), CENTER), Spacer(1, 1.2 * cm),
          P("Submitted in partial fulfilment of the requirements of the Bachelor of Engineering (Computer Engineering)", CENTER), Spacer(1, 1.2 * cm),
          P(f"Submitted by: {info['student_name']}", CENTER), P(f"Roll No.: {info['roll_no']}", CENTER), Spacer(1, 0.6 * cm),
          P(f"Under the guidance of: {info['guide']}", CENTER), Spacer(1, 1.2 * cm),
          P(info["department"], CENTER), P(info["college"], CENTER), P(info["university"], CENTER), P(f"Academic Year: {info['academic_year']}", CENTER), PageBreak()]

    # 2. Certificate placeholder
    S += [P("CERTIFICATE", H1),
          P("(Placeholder - to be completed and signed by the college. This page has not been approved or signed by anyone.)", SMALL), Spacer(1, 0.5 * cm),
          P(f"This is to certify that the project entitled \"CareerPath AI - Smart Career & Internship Recommendation System\" is the "
            f"work of {info['student_name']} (Roll No. {info['roll_no']}) and is submitted under the guidance of {info['guide']}. "
            "[Wording to be confirmed with your college format.]"), Spacer(1, 2 * cm),
          table([["Project Guide", "Head of Department", "Examiner"], ["\n\n(Signature)", "\n\n(Signature)", "\n\n(Signature)"]], [5.3 * cm] * 3), PageBreak()]

    # 3. Acknowledgement
    S += [P("ACKNOWLEDGEMENT", H1),
          P("(Template - rewrite in your own words and name the people who actually helped you.)", SMALL),
          P(f"I would like to express my sincere gratitude to my project guide, {info['guide']}, for guidance during this project. "
            f"I also thank the Head of the {info['department']}, the faculty members and my family and friends for their support. "
            "I acknowledge the open-source communities behind Python, Streamlit, scikit-learn, SQLite, Plotly and pypdf, whose "
            "documentation made this project possible."),
          P(f"{info['student_name']}"), PageBreak()]

    # 4. Abstract
    S += [P("1. ABSTRACT", H1),
          P("Choosing a suitable career is difficult for engineering students who often lack personalised guidance. CareerPath AI is a web "
            "application that helps students understand their current skills and plan their next steps. A student registers, completes a profile "
            "and optionally uploads a PDF resume. The system extracts skills that are actually present in the resume, lets the student correct them, "
            "and then ranks twelve career paths using an explainable scoring method that combines weighted skill matching with TF-IDF cosine "
            "similarity of interests. For any selected career it shows the skill gap, suggests internships from clearly labelled demonstration data, "
            "and generates a three-stage learning roadmap whose progress is stored in a database. An administrator dashboard provides usage statistics."),
          P("The application is written in Python using Streamlit, SQLite, scikit-learn, pandas, Plotly and pypdf. It works completely offline "
            "without any paid API; an optional Gemini integration can add short advice text. Passwords are stored as salted PBKDF2 hashes. "
            f"The project includes {n_run} automated tests."),
          P("Keywords: career recommendation, resume analysis, skill gap, TF-IDF, cosine similarity, Streamlit, SQLite."), PageBreak()]

    # 5-7
    S += [P("2. INTRODUCTION", H1),
          P("Students in the second and third year of engineering usually know many technologies by name but are unsure which career they fit, "
            "which skills are still missing and what to learn first. College placement cells cannot give each student detailed individual advice. "
            "A software tool that analyses a student's profile and presents clear, explainable suggestions can fill part of this gap."),
          P("CareerPath AI is designed as a single dashboard where a student can manage the whole career-planning journey: profile, resume, "
            "career options, skill gaps, internships and learning progress."),
          P("3. PROBLEM STATEMENT", H1),
          P("Students lack a simple, free and transparent tool that (a) reads their resume, (b) tells them which careers match their skills and "
            "interests, (c) shows exactly which skills are missing and (d) gives a practical step-by-step plan. Existing tools are often paid, "
            "opaque about how scores are produced, or limited to job listings."),
          P("4. OBJECTIVES", H1)]
    S += bullets(["Help students identify suitable career options among 12 common engineering and IT careers.",
                  "Analyse uploaded PDF resumes and detect skills that are really present.",
                  "Detect skill gaps for a chosen career and show them visually.",
                  "Recommend careers using an explainable AI/ML method that works without internet or paid services.",
                  "Suggest relevant internships (demonstration data, clearly labelled).",
                  "Generate personalised learning roadmaps and store progress in a database.",
                  "Provide a professional, easy-to-use interface, with secure authentication and an admin view."])
    S += [P("5. EXISTING SYSTEM", H1),
          P("Students currently depend on online job portals, generic career blogs, video roadmaps and advice from seniors or teachers. "
            "Job portals list vacancies but do not analyse a student's own skills. Roadmap websites show generic paths but do not compare them "
            "with the student's resume. Commercial resume scanners are mostly paid and do not explain how scores are calculated. "
            "None of these combine resume analysis, recommendation, skill gaps, internships and tracked progress in one place."),
          P("6. PROPOSED SYSTEM", H1),
          P("CareerPath AI combines these functions in one Streamlit application with an SQLite database. Every score is explainable: the "
            "student can see the matching and missing skills and the weights used. The resume analyser reports only keywords found in the file "
            "and the internship module is honest that its data is for demonstration. The application runs locally on an ordinary laptop."),
          P("7. LITERATURE REVIEW / BACKGROUND", H1),
          P("Recommendation by content matching compares a user profile with item descriptions. Term Frequency-Inverse Document Frequency "
            "(TF-IDF) weights a word by how often it appears in a document and how rare it is across documents (Spärck Jones, 1972; "
            "Salton and Buckley, 1988). Cosine similarity measures the angle between two TF-IDF vectors and is a standard way to compare short texts. "
            "In this project the TF-IDF method compares a student's interests with each career's keywords."),
          P("For skills, a transparent weighted coverage measure is used instead of a black-box model, because a student-sized project has no "
            "large labelled dataset of students and outcomes, and because explainability is important for guidance tools. "
            "For password protection, key-derivation functions such as PBKDF2 with a random salt are recommended by NIST (SP 800-132) "
            "and OWASP guidance. These ideas are applied directly in the implementation."), PageBreak()]

    # 8-9 requirements
    S += [P("8. HARDWARE REQUIREMENTS", H1),
          table([["Component", "Minimum", "Recommended"], ["Processor", "Dual-core, 2 GHz", "Quad-core or better"], ["RAM", "4 GB", "8 GB"],
                 ["Storage", "1 GB free", "2 GB free"], ["Display", "1366 x 768", "1920 x 1080"], ["Network", "Only for installing packages and optional Gemini", "-"]],
                [4.5 * cm, 6 * cm, 6 * cm]), Spacer(1, 6),
          P("9. SOFTWARE REQUIREMENTS", H1),
          table([["Software", "Version / purpose"], ["Operating system", "Windows 11 (also runs on Linux/macOS)"], ["Python", "3.11 or 3.12"],
                 ["Streamlit 1.39.0", "Web interface"], ["pandas 2.2.2, NumPy 1.26.4", "Data handling"], ["scikit-learn 1.5.2", "TF-IDF and cosine similarity"],
                 ["Plotly 5.24.1, Matplotlib 3.9.2", "Charts"], ["pypdf 5.1.0", "PDF text extraction"], ["python-dotenv 1.0.1", "Reads the .env file"],
                 ["SQLite (built into Python)", "Database"], ["VS Code", "Development environment"], ["Web browser", "Chrome / Edge / Firefox"]], [6 * cm, 10.5 * cm]), PageBreak()]

    # 10 architecture / DFD / use case / ER
    S += [P("10. SYSTEM ARCHITECTURE", H1),
          P("The application has three layers. The presentation layer (Streamlit with custom CSS) only displays pages and collects input. "
            "The business-logic layer contains one Python module per feature. The data layer is an SQLite database plus two JSON files "
            "(careers and skill vocabulary). Uploaded PDFs are processed in memory and are not stored on disk."),
          figure(d["architecture"], "Figure 1: System architecture"),
          PageBreak(), P("11. DATA FLOW DIAGRAM", H1), figure(d["dfd"], "Figure 2: Level-1 data flow diagram"), PageBreak(),
          P("12. USE CASE DIAGRAM", H1), figure(d["usecase"], "Figure 3: Use case diagram", 13 * cm),
          P("13. ER DIAGRAM AND DATABASE DESIGN", H1), figure(d["er"], "Figure 4: Entity-relationship diagram"),
          table([["Table", "Purpose", "Relationship"],
                 ["users", "Login account: email, password hash, role", "Parent of most tables"],
                 ["student_profiles", "Name, college, degree, branch, year, interests, preferred domain", "1:1 with users"],
                 ["student_skills", "Skills with source (profile, resume, manual)", "N:1 with users; UNIQUE(user, skill)"],
                 ["resume_records", "History of analysed resumes (no file stored)", "N:1 with users"],
                 ["career_recommendations", "Latest top-5 results with score", "N:1 with users"],
                 ["internships", "Demonstration internship data", "Independent table"],
                 ["learning_roadmaps", "One roadmap per user and career", "N:1 with users; UNIQUE(user, career)"],
                 ["learning_progress", "Completed tasks of a roadmap", "N:1 with learning_roadmaps"],
                 ["activity_log", "Usage events for admin statistics", "N:1 with users (nullable)"]], [4.2 * cm, 7.3 * cm, 5 * cm]),
          P("Foreign keys are enabled on every connection (PRAGMA foreign_keys = ON). Deleting a user deletes the dependent rows (ON DELETE CASCADE); "
            "this is verified by an automated test."), PageBreak()]

    # 14 modules
    S += [P("14. MODULE DESCRIPTION", H1),
          table([["Module (file)", "Description"],
                 ["Landing page (views.py)", "Hero section, features, how it works, Get Started button, login/register panel, footer."],
                 ["Authentication (authentication.py)", "Validation, PBKDF2-SHA256 hashing with 16-byte random salt and 200,000 iterations, constant-time comparison, generic error messages, session cleared on logout."],
                 ["Profile (profile.py)", "Stores profile fields and skills; validates every input; skills limited to a known vocabulary."],
                 ["Resume Analyzer (resume_analyzer.py)", "Checks extension, size (5 MB) and the %PDF signature; extracts text with pypdf; finds skills, languages, education and project keywords with whole-word regular expressions; reports scanned/encrypted/corrupt PDFs honestly."],
                 ["Recommendation Engine (recommendation_engine.py)", "Ranks 12 careers with an explainable weighted score (see section 15)."],
                 ["Skill Gap (skill_gap.py)", "Available vs missing skills, completion percentage and improvement tips."],
                 ["Internships (internship.py)", "14 demonstration internships; filters by domain, skills, level; ranking by skill match. Not real vacancies."],
                 ["Learning Roadmap (learning_roadmap.py)", "Beginner / Intermediate / Advanced tasks per career; progress stored per user."],
                 ["Dashboard (views.py, charts.py)", "Metrics, charts, top careers, skill gap, internships, roadmap progress."],
                 ["Admin (admin.py)", "Student count and list, career statistics, usage statistics; role re-checked in every function; admin created from .env."]],
                [5 * cm, 11.5 * cm]), PageBreak()]

    # 15 algorithms
    S += [P("15. ALGORITHMS AND METHODOLOGY", H1), P("15.1 Compatibility score", H2),
          P("For each career the score (0-100) is the weighted average of up to four components. If a component has no data (for example the student "
            "entered no interests), it is left out and the remaining weights are rescaled to add up to 100%."),
          table([["Component", "Weight", "How it is calculated"],
                 ["Skills", "55%", "Core skill = 2 points, supporting skill = 1 point. Score = points the student has / total points."],
                 ["Interests", "20%", "TF-IDF vectors of the student's interest text and each career's keywords; cosine similarity; divided by the highest similarity among all careers so the best match is 1.0."],
                 ["Preferred domain", "15%", "1 if the chosen domain equals the career's domain, otherwise 0."],
                 ["Education", "10%", "1 if the degree/branch text contains a relevant branch keyword, otherwise 0.4."]], [3.2 * cm, 2 * cm, 11.3 * cm]),
          P("Example: a student with Python, Pandas, NumPy, Statistics, Machine Learning, Scikit-learn and Data Visualization and an interest in data "
            "science obtains Data Scientist as the top result; this is checked by automated test 17."),
          P("The score is a measure of match between the entered data and the career requirements. It is not a probability of being hired."),
          P("15.2 Skill gap and completion", H2),
          P("Completion % = skills the student has / skills required for the career x 100. Missing core skills are shown as priorities."),
          P("15.3 Resume analysis", H2),
          P("Text is lower-cased and each alias of each skill is searched as a whole word using a regular expression with boundaries that treat letters, "
            "digits, + and # as word characters. This prevents Java from matching JavaScript and keeps C++ and C# separate. Only skills found in the text are reported."),
          P("15.4 Password security", H2),
          P("hash = PBKDF2-HMAC-SHA256(password, random salt, 200,000 iterations). The stored value contains the algorithm, iteration count, salt and hash. "
            "Verification uses hmac.compare_digest to avoid timing leaks. Login errors never reveal whether the email exists."), PageBreak()]

    # 16 implementation
    S += [P("16. IMPLEMENTATION", H1),
          P("The project was implemented in Python with the structure shown below. All SQL statements use parameters (no string concatenation), "
            "all HTML that contains user text is escaped, and secrets are read from environment variables loaded from a private .env file."),
          table(loc_table(), [11 * cm, 5.5 * cm]), Spacer(1, 6),
          P("Security measures", H2)]
    S += bullets(["Password hashing with per-user salt (PBKDF2-HMAC-SHA256).", "Input validation for names, emails, passwords and profile fields.",
                  "PDF upload validation: extension, size limit, file signature, encrypted and corrupted file handling.",
                  "User-specific queries: every data query is filtered by the logged-in user's id.",
                  "Admin access: account created from .env; role checked inside every admin function; public registration can never create an admin.",
                  "API key kept in environment variables, sent only in a request header, never logged.",
                  "SQLite errors caught and shown as friendly messages."])
    S += [P("Known implementation limits", H2)]
    S += bullets(["The Streamlit user interface could not be started in the build environment used to create the code package (no internet to install Streamlit). "
                  "The interface code was checked by compiling it and by running every page function against a stub of Streamlit, but it must be run on your own computer "
                  "with 'streamlit run app.py' and the screenshots in section 19 must be taken from that real run.",
                  "The optional Gemini integration was not tested against the live service.",
                  "Login has no account-lockout after repeated failures (future work)."])
    S += [PageBreak()]

    # 17-18 testing
    S += [P("17. TESTING", H1),
          P(f"The automated test suite (tests/test_project.py) was executed by this report script on {run_time} with Python {platform.python_version()} "
            f"on {platform.system()}. Result: {n_run} tests run, {n_run - n_fail} passed, {n_fail} failed."),
          P("Each test uses a fresh temporary SQLite database. The table below lists every test with its expected result and the actual outcome of this run.")]
    rows = [["ID", "What is tested", "Expected result", "Actual"]]
    for t in tests:
        tid = t.id()
        key = t._testMethodName[:7]
        what, exp = TEST_EXPECTED.get(key, (t._testMethodName, "Pass"))
        rows.append([key.replace("test_", "T"), what, exp, "FAIL" if tid in failed else "PASS"])
    S += [table(rows, [1.2 * cm, 6 * cm, 7.3 * cm, 2 * cm]), Spacer(1, 8),
          P("Manual test checklist (to be performed on the running app)", H2)]
    S += bullets(["Register a new student, then log in and log out.", "Fill and save the profile; reload the page and check the data remains.",
                  "Upload a text-based PDF resume; check that only skills present in it are listed; correct the list and save.",
                  "Upload a .docx file and a scanned PDF; check that clear error messages appear.",
                  "Open Career Recommendations, Skill Gap and Internship Finder; apply each filter.",
                  "Tick roadmap tasks, log out, log in again and check that progress is kept.",
                  "Log in as the admin account from .env and check the admin pages; confirm a student account cannot see them."])
    S += [PageBreak()]

    # 19 results & screenshots
    S += [P("18. RESULTS AND SCREENSHOTS", H1),
          P("The screenshots below must come from the real running application. Boxes marked 'SCREENSHOT TO BE INSERTED' show where your own images "
            "will appear after you save them in docs/screenshots/ and rebuild this report.")]
    for fn, cap in SCREENSHOTS:
        S.append(placeholder(fn, f"Figure: {cap}"))
    S += [PageBreak(), P("19. ADVANTAGES", H1)]
    S += bullets(["Completely free and runs locally; works without any API key.", "Explainable scores: students see why a career was recommended.",
                  "Honest by design: resume results only contain what is present; internships are labelled as demonstration data.",
                  "All features in one place with saved progress.", "Modular code that a student can understand and explain."])
    S += [P("20. LIMITATIONS", H1)]
    S += bullets(["Skills are detected by keyword matching with a fixed vocabulary of about 60 skills; unusual wording or skills outside the vocabulary are missed.",
                  "Scanned (image-only) PDFs are not supported because OCR is not included.",
                  "The scoring weights are chosen by design, not learned from real placement data, so scores are guidance only.",
                  "Internship data is demonstration data; no live vacancies are fetched.",
                  "SQLite and a single Streamlit process suit a college demo, not thousands of simultaneous users.",
                  "No email verification, password reset or lockout after failed logins."])
    S += [P("21. FUTURE SCOPE", H1)]
    S += bullets(["Add OCR for scanned resumes.", "Fetch verified internships from an official API or a reviewed partner source.",
                  "Learn scoring weights from real, consented student outcome data.", "Email verification and password reset; account lockout.",
                  "Export the roadmap and skill-gap report as PDF.", "Deploy on a cloud platform with PostgreSQL for many users."])
    S += [P("22. CONCLUSION", H1),
          P("CareerPath AI shows how a student-level project can combine a database, a web interface, text processing and a transparent machine-learning "
            "method into a useful tool. The system analyses resumes, recommends careers, shows skill gaps, suggests internships and tracks learning progress, "
            "while being clear about the limits of its data. The automated tests verify the core logic, and the modular design allows future extension."),
          P("23. REFERENCES", H1)]
    S += bullets(["Python Software Foundation. Python 3 documentation (sqlite3, hashlib, re, unittest). https://docs.python.org/3/",
                  "Streamlit documentation. https://docs.streamlit.io/",
                  "scikit-learn documentation: TfidfVectorizer and cosine_similarity. https://scikit-learn.org/stable/",
                  "SQLite documentation: Foreign Key Support. https://www.sqlite.org/foreignkeys.html",
                  "pypdf documentation. https://pypdf.readthedocs.io/",
                  "Plotly Python documentation. https://plotly.com/python/",
                  "Spärck Jones, K. (1972). A statistical interpretation of term specificity and its application in retrieval. Journal of Documentation, 28(1), 11-21.",
                  "Salton, G. and Buckley, C. (1988). Term-weighting approaches in automatic text retrieval. Information Processing & Management, 24(5), 513-523.",
                  "NIST Special Publication 800-132: Recommendation for Password-Based Key Derivation.",
                  "OWASP Password Storage Cheat Sheet. https://cheatsheetseries.owasp.org/"])
    doc = SimpleDocTemplate(OUT_PDF, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=2 * cm, bottomMargin=2 * cm,
                            title="CareerPath AI - Major Project Report", author=info["student_name"])
    doc.build(S, onFirstPage=lambda c, d: None, onLaterPages=footer)
    print(f"Report written: {OUT_PDF}  | tests run={n_run} failed={n_fail}")


if __name__ == "__main__":
    build()
