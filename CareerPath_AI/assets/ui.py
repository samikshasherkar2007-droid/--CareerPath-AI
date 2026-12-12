"""
ui.py - small reusable UI helpers (HTML cards, chips, progress bars).
All user-provided text is escaped with html.escape() before it is placed in HTML.
"""
import html
import os

import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def esc(value):
    return html.escape(str(value if value is not None else ""))


def load_css():
    path = os.path.join(BASE_DIR, "assets", "styles.css")
    try:
        with open(path, encoding="utf-8") as f:
            st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    except OSError:
        pass  # the app still works (with default Streamlit styling) if the CSS file is missing


def section(title):
    st.markdown(f'<div class="cp-section">{esc(title)}</div>', unsafe_allow_html=True)


def card(title, body, icon=""):
    icon_html = f'<div class="cp-icon">{esc(icon)}</div>' if icon else ""
    st.markdown(f'<div class="cp-card">{icon_html}<h4>{esc(title)}</h4><p>{esc(body)}</p></div>', unsafe_allow_html=True)


def metric(label, value, sub=""):
    st.markdown(
        f'<div class="cp-metric"><div class="label">{esc(label)}</div><div class="value">{esc(value)}</div>'
        f'<div class="sub">{esc(sub)}</div></div>', unsafe_allow_html=True)


def chips_html(items, kind=""):
    if not items:
        return '<span class="cp-note" style="padding:0.2rem 0.6rem">None</span>'
    return "".join(f'<span class="cp-chip {kind}">{esc(i)}</span>' for i in items)


def chips(items, kind=""):
    st.markdown(chips_html(items, kind), unsafe_allow_html=True)


def bar(label, pct):
    pct = max(0, min(100, float(pct)))
    st.markdown(
        f'<div class="cp-bar-label"><span>{esc(label)}</span><span>{pct:.0f}%</span></div>'
        f'<div class="cp-bar"><div style="width:{pct}%"></div></div>', unsafe_allow_html=True)


def note(text, demo=False):
    css = "cp-demo" if demo else "cp-note"
    st.markdown(f'<div class="{css}">{esc(text)}</div>', unsafe_allow_html=True)


def footer():
    st.markdown('<div class="cp-footer">CareerPath AI - Smart Career &amp; Internship Recommendation System '
                '&middot; Major Project &middot; Scores are guidance only, not a guarantee of employment.</div>',
                unsafe_allow_html=True)
