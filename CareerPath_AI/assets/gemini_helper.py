"""
gemini_helper.py - OPTIONAL Gemini integration (uses only the Python standard library).

The app works fully without it. If GEMINI_API_KEY is set in .env, the Career Recommendations
page shows an extra "AI career advice" button. The key is read from the environment, is sent in a
request header and is never printed, logged or stored.
"""
import json
import os
import urllib.error
import urllib.request

DEFAULT_MODEL = "gemini-2.0-flash"  # change with GEMINI_MODEL in .env if Google renames models


def is_configured():
    return bool(os.environ.get("GEMINI_API_KEY", "").strip())


def build_prompt(career, score, matching, missing, interests):
    return (
        "You are a friendly career mentor for an engineering student. In under 120 words, give 3 short, practical "
        f"tips for becoming a {career}. The student already knows: {', '.join(matching) or 'nothing listed'}. "
        f"Skills still missing: {', '.join(missing[:6]) or 'none'}. Interests: {interests or 'not given'}. "
        f"Their compatibility score was {score}/100 (guidance only). Do not promise jobs or salaries."
    )


def get_advice(prompt):
    """Return (text, error). Exactly one of them is None."""
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        return None, "Gemini is not configured. The local recommendation engine is being used."
    model = os.environ.get("GEMINI_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    request = urllib.request.Request(url, data=body, method="POST",
                                     headers={"Content-Type": "application/json", "x-goog-api-key": key})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.loads(response.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        return (text, None) if text else (None, "Gemini returned an empty answer.")
    except urllib.error.HTTPError as exc:
        return None, f"Gemini request failed (HTTP {exc.code}). Check your API key and model name."
    except (urllib.error.URLError, TimeoutError):
        return None, "Could not reach Gemini (network problem). The local engine still works."
    except (KeyError, IndexError, ValueError):
        return None, "Gemini returned an unexpected response."
