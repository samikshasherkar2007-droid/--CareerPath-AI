# CareerPath AI - Smart Career & Internship Recommendation System

A Streamlit + SQLite + scikit-learn web application that helps college students choose a career:
resume analysis, explainable career recommendations (12 careers), skill-gap analysis,
internship suggestions (demo data), learning roadmaps with saved progress, and an admin dashboard.

## Quick start (Windows 11, VS Code)
```powershell
cd CareerPath_AI
py -3.11 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
streamlit run app.py
```
Use Python 3.11 or 3.12 (the pinned library versions are not built for 3.13+).
If PowerShell blocks activation, run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

The database (`data/careerpath.db`) is created automatically on first run, or manually with `python database.py`.

## Run the tests
```powershell
python -m unittest discover -s tests -v
```
Tests use a temporary database, need no internet and do not start Streamlit.

## Project structure
| File | Purpose |
|---|---|
| `app.py` | Entry point: page setup, login gate, sidebar navigation |
| `views.py` | One function per page (UI only) |
| `database.py` | SQLite schema (9 tables), connections, activity log |
| `authentication.py` | Register / login / logout, PBKDF2 password hashing, admin creation |
| `profile.py` | Student profile and skills (CRUD) |
| `resume_analyzer.py` | PDF validation, text extraction (pypdf), keyword analysis |
| `recommendation_engine.py` | Weighted skill match + TF-IDF cosine similarity |
| `skill_gap.py` | Skill gap analysis |
| `internship.py` | Demo internships, filtering, ranking |
| `learning_roadmap.py` | Roadmap content and progress saved in the database |
| `admin.py` | Admin statistics (role checked on every function) |
| `charts.py`, `ui.py` | Plotly charts and HTML/CSS helpers |
| `gemini_helper.py` | Optional Gemini advice (standard library only) |
| `data/sample_careers.json`, `data/skills.json` | Careers, roadmaps and skill vocabulary |
| `assets/styles.css`, `assets/logo.png` | Design system |
| `tests/test_project.py` | 32 automated tests |

## Important honesty notes
* Internship listings are **demonstration data**, not real vacancies. Links go to portal home pages.
* Compatibility scores are guidance based on entered skills and interests, **not** a prediction of getting a job.
* The resume analyzer only reports keywords actually found in the PDF. Scanned (image-only) PDFs are not supported (no OCR).
* Gemini is optional and was not exercised in automated tests (it needs your own API key and internet).
* Resource links in roadmaps point to official learning sites; please verify they still work before your demo.

## Admin access
Set `ADMIN_EMAIL` and `ADMIN_PASSWORD` in your private `.env` file. The admin account is created at start-up.
Nobody can become admin through the public registration form. Never commit `.env`.

## Security summary
PBKDF2-HMAC-SHA256 hashing with per-user salt; parameterised SQL queries; input validation; PDF upload checks
(extension, size, `%PDF` signature); user-specific queries; HTML output escaped; secrets only in environment variables.
