"""
resume_analyzer.py - PDF resume validation, text extraction and keyword analysis.

How it works (simple and explainable):
1. validate_upload()  - checks extension, size, and that the file really starts with %PDF.
2. extract_text()     - reads every page with pypdf. Scanned (image-only) PDFs have no
                        text layer, so we report that honestly instead of guessing.
3. analyze_resume()   - looks for known skill words (data/skills.json), education words and
                        project words using whole-word regular expressions.
Only things actually present in the text are reported.
"""
import io
import json
import os
import re

from pypdf import PdfReader
from pypdf.errors import PyPdfError

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB

EDUCATION_KEYWORDS = [
    "b.tech", "btech", "b.e.", "bachelor", "m.tech", "master", "diploma", "engineering",
    "computer engineering", "computer science", "information technology", "cgpa", "gpa",
    "university", "college", "institute", "hsc", "ssc", "12th", "10th", "semester",
]
PROJECT_KEYWORDS = [
    "project", "developed", "built", "implemented", "designed", "created", "deployed",
    "internship", "hackathon", "github", "capstone", "application", "website", "system",
]


class ResumeError(Exception):
    """Raised for any problem with the uploaded resume (message is user-friendly)."""


# ---------- skill vocabulary ----------
_VOCAB = None


def load_vocab():
    global _VOCAB
    if _VOCAB is None:
        with open(os.path.join(BASE_DIR, "data", "skills.json"), encoding="utf-8") as f:
            _VOCAB = json.load(f)
    return _VOCAB


def all_skills():
    return sorted(load_vocab().keys())


def normalize_skill(name):
    """Map user text such as 'python', 'ReactJS', 'node js' to the canonical skill name.
    Returns None if the skill is not in our vocabulary."""
    if not name:
        return None
    cleaned = name.strip().lower()
    for canonical, info in load_vocab().items():
        if cleaned == canonical.lower() or cleaned in info["aliases"]:
            return canonical
    return None


def _contains(text, phrase):
    pattern = r"(?<![a-z0-9+#])" + re.escape(phrase) + r"(?![a-z0-9+#])"
    return re.search(pattern, text) is not None


# ---------- upload validation and extraction ----------
def validate_upload(filename, data):
    if not filename or not filename.lower().endswith(".pdf"):
        raise ResumeError("Unsupported file type. Please upload a PDF file (.pdf).")
    if not data:
        raise ResumeError("The uploaded file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ResumeError("File is too large. Maximum size is 5 MB.")
    if not data.lstrip()[:5] == b"%PDF-":
        raise ResumeError("This file is not a valid PDF document.")


def extract_text(data):
    """Return the text of every page. Raises ResumeError with a clear message on failure."""
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try:
                if reader.decrypt("") == 0:
                    raise ResumeError("This PDF is password protected. Please upload an unlocked copy.")
            except ResumeError:
                raise
            except Exception:
                raise ResumeError("This PDF is password protected. Please upload an unlocked copy.")
        pages = [(page.extract_text() or "") for page in reader.pages]
    except ResumeError:
        raise
    except (PyPdfError, ValueError, KeyError, OSError, TypeError, AttributeError):
        raise ResumeError("The PDF could not be read. It may be corrupted.")
    text = "\n".join(pages).strip()
    if len(text) < 20:
        raise ResumeError(
            "No readable text was found. The PDF may be a scanned image. "
            "Please upload a text-based PDF, or add your skills manually."
        )
    return text


# ---------- analysis ----------
def analyze_resume(text):
    """Find skills, languages, education and project keywords actually present in the text."""
    lowered = text.lower()
    vocab = load_vocab()
    found = []
    for canonical, info in vocab.items():
        if any(_contains(lowered, alias) for alias in info["aliases"]):
            found.append(canonical)
    languages = [s for s in found if vocab[s]["category"] == "language"]
    education = [k for k in EDUCATION_KEYWORDS if _contains(lowered, k)]
    projects = [k for k in PROJECT_KEYWORDS if _contains(lowered, k)]
    words = len(re.findall(r"\w+", text))
    return {
        "word_count": words,
        "char_count": len(text),
        "skills": sorted(found),
        "languages": sorted(languages),
        "education_keywords": education,
        "project_keywords": projects,
        "summary": build_summary(words, found, languages, education, projects),
    }


def build_summary(words, skills, languages, education, projects):
    """A factual summary built only from what was detected (no invented content)."""
    parts = [f"The resume contains about {words} words."]
    if skills:
        parts.append(f"{len(skills)} known skills were detected ({', '.join(skills[:8])}{'...' if len(skills) > 8 else ''}).")
    else:
        parts.append("No known technical skills were detected; you can add them manually.")
    if languages:
        parts.append("Programming languages found: " + ", ".join(languages) + ".")
    parts.append("Education-related keywords found." if education else "No education keywords were found.")
    parts.append(
        f"{len(projects)} project or experience keywords were found." if projects
        else "No project or experience keywords were found."
    )
    return " ".join(parts)


def analyze_pdf(filename, data):
    """Validate, extract and analyse in one call."""
    validate_upload(filename, data)
    return analyze_resume(extract_text(data))
