"""
app.py - entry point.  Run with:   streamlit run app.py

Handles page setup, database start-up, the login gate and sidebar navigation.
"""
import os

import streamlit as st
from dotenv import load_dotenv

load_dotenv()  # reads .env (API key, admin account) - the .env file is never committed to Git

import authentication as auth  # noqa: E402  (must come after load_dotenv)
import database  # noqa: E402
import ui  # noqa: E402
import views  # noqa: E402

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

st.set_page_config(page_title="CareerPath AI", page_icon="🎯", layout="wide", initial_sidebar_state="expanded")


@st.cache_resource
def start_up():
    """Create tables, seed demo data and the admin account - once per server run."""
    database.init_db()
    auth.ensure_admin()
    return True


def sidebar(user):
    with st.sidebar:
        logo = os.path.join(BASE_DIR, "assets", "logo.png")
        if os.path.exists(logo):
            st.image(logo, width=56)
        st.markdown('<div class="cp-brand">CareerPath <span>AI</span></div>', unsafe_allow_html=True)
        if user is None:
            st.caption("Smart Career & Internship Recommendation System")
            return None
        st.markdown(f'<div class="cp-user">Signed in as<br><b>{ui.esc(user["email"])}</b></div>', unsafe_allow_html=True)
        pages = list(views.PAGES) + ([views.ADMIN_PAGE] if auth.is_admin(user) else [])
        if st.session_state.get("nav") not in pages:
            st.session_state["nav"] = pages[1]  # Dashboard
        page = st.radio("Navigation", pages, key="nav", label_visibility="collapsed")
        st.write("")
        if st.button("🚪 Log out"):
            auth.logout_user(st.session_state)
            st.rerun()
        return page


def main():
    try:
        start_up()
    except database.DatabaseError as exc:
        st.error(f"The database could not be started: {exc}")
        st.stop()
    ui.load_css()
    user = st.session_state.get("user")
    page = sidebar(user)

    if user is None:
        views.home_page(None)
        return
    try:
        routes = {
            "🏠 Home": lambda: views.home_page(user),
            "📊 Dashboard": lambda: views.dashboard_page(user),
            "👤 My Profile": lambda: views.profile_page(user),
            "📄 Resume Analyzer": lambda: views.resume_page(user),
            "🎯 Career Recommendations": lambda: views.careers_page(user),
            "🧩 Skill Gap Analysis": lambda: views.skill_gap_page(user),
            "💼 Internship Finder": lambda: views.internship_page(user),
            "🗺️ Learning Roadmap": lambda: views.roadmap_page(user),
            "⚙️ Settings": lambda: views.settings_page(user),
            views.ADMIN_PAGE: lambda: views.admin_page(user),
        }
        routes.get(page, routes["📊 Dashboard"])()
    except database.DatabaseError as exc:
        st.error(f"A database problem occurred: {exc}")


main()
