# CareerPath AI - Complete Setup Guide (Windows 11 + VS Code)

## 1. Install Python
1. Go to https://www.python.org/downloads/ and download **Python 3.11 or 3.12** (not 3.13+).
2. Run the installer and **tick "Add python.exe to PATH"**, then Install.
3. Open PowerShell and check: `py --version`

## 2. Install and configure VS Code
1. Install VS Code from https://code.visualstudio.com/
2. Open VS Code -> Extensions (Ctrl+Shift+X) -> install **Python** (Microsoft).

## 3. Put the project in a folder
Unzip `CareerPath_AI.zip` (for example to `C:\Projects\CareerPath_AI`). In VS Code: File -> Open Folder -> choose `CareerPath_AI`.
All files are already created; you do not need to type any code.

## 4. Virtual environment and dependencies
Open the VS Code terminal (Ctrl+`), choose PowerShell, and run:
```powershell
py -3.11 -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```
(Use `py -3.12` if you installed 3.12.) If activation is blocked: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then retry.
When VS Code asks, select the interpreter inside `venv`.

## 5. Settings file
```powershell
copy .env.example .env
```
Optional: edit `.env` to add `GEMINI_API_KEY`, and `ADMIN_EMAIL` / `ADMIN_PASSWORD` (password needs 8+ characters with letters and numbers).

## 6. Initialise the database (optional - the app also does this automatically)
```powershell
python database.py
```

## 7. Run the tests
```powershell
python -m unittest discover -s tests -v
```
Expected: `Ran 32 tests ... OK`.

## 8. Run the app
```powershell
streamlit run app.py
```
Your browser opens at http://localhost:8501.

## 9. Check every module manually
1. Home -> Get Started -> Register -> Login.
2. My Profile -> fill details, add languages/skills -> Save.
3. Resume Analyzer -> upload a text-based PDF -> review skills -> Save. Try a .docx or scanned PDF to see the error message.
4. Career Recommendations -> open the algorithm explanation -> open each card.
5. Skill Gap Analysis -> choose a career -> check chart and tips.
6. Internship Finder -> use the three filters (data is demonstration data).
7. Learning Roadmap -> tick tasks -> log out and back in -> progress is kept.
8. Dashboard -> check all cards and charts.
9. Admin: log in with the `ADMIN_EMAIL` account from `.env` -> Admin Dashboard appears in the sidebar.

## 10. Troubleshooting
| Problem | Fix |
|---|---|
| `streamlit` is not recognised | Activate the venv first (`venv\Scripts\activate`) |
| `pip install` fails building numpy/pandas | You are on Python 3.13+; install Python 3.11/3.12 and recreate the venv |
| `ModuleNotFoundError` | Run `pip install -r requirements.txt` inside the activated venv |
| Port already in use | `streamlit run app.py --server.port 8502` |
| "No readable text" for a resume | The PDF is a scanned image; use a text-based PDF or add skills manually |
| Admin menu missing | Check `ADMIN_EMAIL` / `ADMIN_PASSWORD` in `.env`, restart the app, log in with that email |
| Want a clean database | Stop the app, delete `data\careerpath.db`, start again |
| Gemini button missing | No `GEMINI_API_KEY` in `.env` (this is fine; the local engine works) |

## 11. Take screenshots and build the report
Follow `docs/screenshots/README.txt`, edit the `REPORT_INFO` block at the top of `docs/build_report.py` (your name, roll number, college, guide), then:
```powershell
pip install reportlab matplotlib
python docs\build_report.py
```
This also re-runs the tests and writes the real results into `CareerPath_AI_Project_Report.pdf`.

## 12. Google Drive submission
**What to upload:** one ZIP of the project folder containing the source files, `docs/`, the report PDF and your screenshots.
**Do NOT include:** `venv` folder, `.env` (your secrets), `data\careerpath.db`, `__pycache__`.
1. Delete or move out `venv`, `.env`, `__pycache__` and `data\careerpath.db`.
2. Right-click the `CareerPath_AI` folder -> **Send to -> Compressed (zipped) folder**.
3. Open https://drive.google.com -> **New -> File upload** -> choose the ZIP (also upload the report PDF separately if your college asks).
4. Right-click the uploaded file -> **Share** -> under *General access* choose **Anyone with the link** -> role **Viewer** -> **Copy link**.
5. Verify: open the link in an Incognito window (not logged in). You should be able to see/download the file.
6. Submit that link as your college instructs. (Nothing is uploaded automatically by this project.)
