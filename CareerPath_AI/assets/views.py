"""
views.py - one function per page of the Streamlit application.
Business logic lives in the other modules; this file only displays things and reads user input.
"""
import pandas as pd
import streamlit as st

import admin
import authentication as auth
import charts
import gemini_helper
import internship
import learning_roadmap as roadmap
import profile as prof
import recommendation_engine as rec
import resume_analyzer as ra
import skill_gap
import ui
from database import DatabaseError, get_connection, log_activity, now
from ui import esc

PAGES = ["🏠 Home", "📊 Dashboard", "👤 My Profile", "📄 Resume Analyzer", "🎯 Career Recommendations",
         "🧩 Skill Gap Analysis", "💼 Internship Finder", "🗺️ Learning Roadmap", "⚙️ Settings"]
ADMIN_PAGE = "🛡️ Admin Dashboard"


def goto(page):
    """Button callback: change the sidebar page (callbacks run before the next rerun)."""
    st.session_state["nav"] = page


def _student_context(user_id):
    """Everything the recommendation engine needs, read fresh from the database."""
    profile = prof.get_profile(user_id) or {}
    skills = prof.get_skills(user_id)
    results = rec.recommend_careers(
        skills, interests=profile.get("interests", ""), preferred_domain=profile.get("preferred_domain", ""),
        degree=profile.get("degree", ""), branch=profile.get("branch", ""))
    return profile, skills, results


def _selected_career(results):
    """The career used by Skill Gap and Roadmap pages (defaults to the top recommendation)."""
    titles = rec.career_titles()
    chosen = st.session_state.get("selected_career")
    if chosen not in titles:
        chosen = results[0]["career"] if results and results[0]["score"] > 0 else titles[0]
        st.session_state["selected_career"] = chosen
    return chosen


# =====================================================================================
# Home / landing page + authentication
# =====================================================================================
def home_page(user=None):
    st.markdown(
        '<div class="cp-hero"><span class="cp-badge">✨ AI-powered career guidance for students</span>'
        '<h1>Find the career that fits your skills.</h1>'
        '<p>CareerPath AI analyses your resume, finds your skill gaps, recommends careers and internships '
        'and builds a personal learning roadmap - all in one dashboard.</p></div>', unsafe_allow_html=True)

    if user is None and not st.session_state.get("auth_open"):
        st.button("🚀 Get Started", on_click=lambda: st.session_state.update(auth_open=True))
    elif user is not None:
        st.button("📊 Open my dashboard", on_click=goto, args=("📊 Dashboard",))

    if user is None and st.session_state.get("auth_open"):
        auth_panel()

    ui.section("Main features")
    features = [("📄", "Resume Analyzer", "Upload a PDF resume and see the skills it actually contains."),
                ("🎯", "Career Recommendations", "12 career paths ranked with a transparent, explainable score."),
                ("🧩", "Skill Gap Analysis", "See what you have, what is missing and what to learn first."),
                ("💼", "Internship Finder", "Filter internships by domain, skills and experience level."),
                ("🗺️", "Learning Roadmap", "Beginner to advanced tasks with progress saved for you."),
                ("📊", "Smart Dashboard", "Charts and progress for your whole career journey.")]
    for row in (features[:3], features[3:]):
        for col, (icon, title, text) in zip(st.columns(3), row):
            with col:
                ui.card(title, text, icon)

    ui.section("How it works")
    steps = [("1", "Create your profile", "Add your branch, skills and interests."),
             ("2", "Upload your resume", "We detect skills; you review and correct them."),
             ("3", "Get recommendations", "See careers, gaps and internships."),
             ("4", "Follow your roadmap", "Tick off tasks and track your progress.")]
    for col, (n, title, text) in zip(st.columns(4), steps):
        with col:
            st.markdown(f'<div class="cp-step"><div class="num">{n}</div><h4>{esc(title)}</h4>'
                        f'<p style="color:#64748b;font-size:0.9rem">{esc(text)}</p></div>', unsafe_allow_html=True)
    ui.footer()


def auth_panel():
    left, mid, right = st.columns([1, 2, 1])
    with mid:
        st.markdown('<div class="cp-card">', unsafe_allow_html=True)
        tab_login, tab_register = st.tabs(["🔑 Login", "📝 Register"])
        with tab_login:
            with st.form("login_form"):
                email = st.text_input("Email", key="login_email")
                password = st.text_input("Password", type="password", key="login_password")
                submitted = st.form_submit_button("Log in")
            if submitted:
                ok, msg, user = auth.login_user(email, password)
                if ok:
                    st.session_state["user"] = user
                    st.session_state["nav"] = "📊 Dashboard"
                    st.session_state.pop("auth_open", None)
                    st.rerun()
                else:
                    st.error(msg)
        with tab_register:
            with st.form("register_form"):
                name = st.text_input("Full name", key="reg_name")
                email = st.text_input("Email", key="reg_email")
                password = st.text_input("Password (min 8 characters, letters and numbers)", type="password", key="reg_pw")
                confirm = st.text_input("Confirm password", type="password", key="reg_pw2")
                submitted = st.form_submit_button("Create account")
            if submitted:
                ok, msg, _ = auth.register_user(name, email, password, confirm)
                (st.success if ok else st.error)(msg)
        st.markdown("</div>", unsafe_allow_html=True)


# =====================================================================================
# Dashboard
# =====================================================================================
def dashboard_page(user):
    profile, skills, results = _student_context(user["id"])
    name = profile.get("full_name") or "Student"
    st.markdown(f"## Welcome back, {esc(name)} 👋")
    st.caption("Here is a summary of your career journey.")

    career = _selected_career(results)
    gap = skill_gap.analyze_gap(skills, career)
    prog = roadmap.progress(user["id"], career)
    top = results[0] if results and results[0]["score"] > 0 else None

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        ui.metric("Skills detected", len(skills), "saved in your profile")
    with c2:
        ui.metric("Top career", top["career"] if top else "-", f'score {top["score"]}/100' if top else "add skills first")
    with c3:
        ui.metric("Skill completion", f'{gap["completion_pct"]:.0f}%', f"for {career}")
    with c4:
        ui.metric("Roadmap progress", f'{prog["overall"]:.0f}%', f'{prog["done"]} of {prog["total"]} tasks')

    if not skills:
        st.write("")
        ui.note("You have no skills saved yet. Fill in your profile or upload your resume to get recommendations.")
        a, b, _ = st.columns([1, 1, 3])
        a.button("👤 Go to profile", on_click=goto, args=("👤 My Profile",))
        b.button("📄 Upload resume", on_click=goto, args=("📄 Resume Analyzer",))

    left, right = st.columns([3, 2])
    with left:
        ui.section("Top career recommendations")
        if top:
            st.plotly_chart(charts.career_bar_chart(results), use_container_width=True)
        else:
            st.info("Recommendations appear once you add skills or interests.")
    with right:
        ui.section(f"Skill gap: {career}")
        st.plotly_chart(charts.completion_gauge(gap["completion_pct"]), use_container_width=True)

    left, right = st.columns(2)
    with left:
        ui.section("Your profile")
        st.markdown(
            f'<div class="cp-card"><b>{esc(name)}</b><br><span style="color:#64748b">{esc(profile.get("email", ""))}</span>'
            f'<p style="margin-top:0.6rem">🎓 {esc(profile.get("degree") or "-")} - {esc(profile.get("branch") or "-")}'
            f' ({esc(profile.get("academic_year") or "-")})<br>🏫 {esc(profile.get("college") or "-")}<br>'
            f'🎯 Preferred domain: {esc(profile.get("preferred_domain") or "-")}</p></div>', unsafe_allow_html=True)
        if skills:
            by_cat = {}
            vocab = ra.load_vocab()
            for s in skills:
                cat = vocab.get(s, {}).get("category", "other").title()
                by_cat[cat] = by_cat.get(cat, 0) + 1
            st.plotly_chart(charts.skill_category_pie(by_cat), use_container_width=True)
    with right:
        ui.section("Internships for you (demo data)")
        for item in internship.recommend_internships(skills, career, limit=3):
            st.markdown(
                f'<div class="cp-card"><h4>{esc(item["title"])}</h4><p>{esc(item["experience_level"])} - '
                f'skill match {item["match_pct"]:.0f}%</p></div>', unsafe_allow_html=True)
        ui.section("Learning roadmap")
        ui.bar(f"{career} roadmap", prog["overall"])
        for stage, pct in prog["per_stage"].items():
            ui.bar(stage, pct)
        st.button("🗺️ Continue roadmap", on_click=goto, args=("🗺️ Learning Roadmap",))
    ui.footer()


# =====================================================================================
# Profile
# =====================================================================================
def profile_page(user):
    st.markdown("## 👤 My Profile")
    profile = prof.get_profile(user["id"]) or {}
    current_skills = prof.get_skills(user["id"])
    with st.form("profile_form"):
        c1, c2 = st.columns(2)
        full_name = c1.text_input("Full name", value=profile.get("full_name", ""))
        c2.text_input("Email (cannot be changed)", value=profile.get("email", ""), disabled=True)
        college = c1.text_input("College name", value=profile.get("college", ""))
        degree = c2.text_input("Degree (e.g. B.E., B.Tech)", value=profile.get("degree", ""))
        branch = c1.text_input("Branch (e.g. Computer Engineering)", value=profile.get("branch", ""))
        years = [""] + prof.ACADEMIC_YEARS
        year_value = profile.get("academic_year", "")
        academic_year = c2.selectbox("Academic year", years, index=years.index(year_value) if year_value in years else 0)
        languages = st.text_input("Programming languages (comma separated)", value=profile.get("programming_languages", ""),
                                  placeholder="Python, Java, JavaScript")
        technical = st.text_input("Other technical skills (comma separated)", placeholder="SQL, Git, Pandas, Figma",
                                  help="Only skills from our vocabulary are saved. You can see all saved skills below.")
        interests = st.text_area("Areas of interest", value=profile.get("interests", ""),
                                 placeholder="artificial intelligence, web development, data analysis")
        domain_value = profile.get("preferred_domain", "")
        preferred = st.selectbox("Preferred career domain", prof.DOMAINS,
                                 index=prof.DOMAINS.index(domain_value) if domain_value in prof.DOMAINS else 0)
        saved = st.form_submit_button("💾 Save profile")
    if saved:
        ok, msg = prof.save_profile(user["id"], {
            "full_name": full_name, "college": college, "degree": degree, "branch": branch,
            "academic_year": academic_year, "programming_languages": languages, "technical_skills": technical,
            "interests": interests, "preferred_domain": preferred})
        (st.success if ok else st.error)(msg)
        if ok:
            st.rerun()
    ui.section("Your saved skills")
    ui.chips(current_skills, "good")
    st.caption("Add or remove skills on the Resume Analyzer page (Manage my skills).")
    ui.footer()


# =====================================================================================
# Resume analyzer
# =====================================================================================
def resume_page(user):
    st.markdown("## 📄 Resume Analyzer")
    ui.note("Upload a text-based PDF (max 5 MB). Only skills that really appear in your resume are reported. "
            "You can review and correct everything before saving.")
    uploaded = st.file_uploader("Upload your resume (PDF)", type=["pdf"], key="resume_upload")

    if uploaded is not None:
        if st.session_state.get("resume_file") != (uploaded.name, uploaded.size):
            try:
                result = ra.analyze_pdf(uploaded.name, uploaded.getvalue())
                st.session_state["resume_result"] = result
                st.session_state["resume_file"] = (uploaded.name, uploaded.size)
            except ra.ResumeError as exc:
                st.session_state.pop("resume_result", None)
                st.session_state.pop("resume_file", None)
                st.error(str(exc))
    else:
        st.session_state.pop("resume_result", None)
        st.session_state.pop("resume_file", None)

    result = st.session_state.get("resume_result")
    if result:
        ui.section("Extracted information")
        st.write(result["summary"])
        c1, c2 = st.columns(2)
        with c1:
            ui.section("Detected skills")
            ui.chips(result["skills"])
            ui.section("Programming languages")
            ui.chips(result["languages"], "good")
        with c2:
            ui.section("Education keywords")
            ui.chips(result["education_keywords"])
            ui.section("Project / experience keywords")
            ui.chips(result["project_keywords"])

        ui.section("Review and save")
        chosen = st.multiselect("Skills to save to your profile (remove wrong ones, add missing ones)",
                                ra.all_skills(), default=result["skills"], key="resume_review")
        if st.button("✅ Save these skills"):
            added = sum(1 for s in chosen if prof.add_skill(user["id"], s, "resume"))
            try:
                with get_connection() as conn:
                    conn.execute(
                        """INSERT INTO resume_records (user_id, filename, extracted_chars, summary, detected_skills,
                           education_keywords, project_keywords, uploaded_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                        (user["id"], st.session_state["resume_file"][0][:200], result["char_count"], result["summary"],
                         ", ".join(result["skills"]), ", ".join(result["education_keywords"]),
                         ", ".join(result["project_keywords"]), now()))
                log_activity(user["id"], "resume_upload")
                st.success(f"Saved. {added} new skill(s) added to your profile.")
            except DatabaseError as exc:
                st.error(str(exc))

    ui.section("Manage my skills")
    current = prof.get_skills(user["id"])
    edited = st.multiselect("Your saved skills (add or remove, then press Update)", ra.all_skills(), default=current,
                            key=f"manage_skills_{len(current)}")
    if st.button("💾 Update my skills"):
        prof.set_skills(user["id"], edited, "manual")
        log_activity(user["id"], "edit_skills")
        st.success("Skills updated.")
        st.rerun()
    ui.footer()


# =====================================================================================
# Career recommendations
# =====================================================================================
def careers_page(user):
    st.markdown("## 🎯 Career Recommendations")
    profile, skills, results = _student_context(user["id"])
    with st.expander("ℹ️ How does the recommendation algorithm work?"):
        st.markdown(rec.ALGORITHM_EXPLANATION)
    ui.note("Scores show how well your entered skills and interests match each career. "
            "They are NOT a prediction of getting a job or internship.")
    if not skills and not profile.get("interests"):
        st.warning("Add skills (Profile or Resume Analyzer) or interests to get meaningful recommendations.")
        st.button("👤 Go to profile", on_click=goto, args=("👤 My Profile",))
        return

    rec.save_recommendations(user["id"], results)
    st.plotly_chart(charts.career_bar_chart(results, 8), use_container_width=True)
    ui.section("Your top matches")
    for i, r in enumerate(results[:5], 1):
        with st.expander(f'#{i}  {r["career"]}  -  {r["score"]}/100', expanded=(i == 1)):
            ui.bar("Compatibility score", r["score"])
            st.write(r["description"])
            st.markdown(f"**Why:** {r['reason']}")
            c1, c2 = st.columns(2)
            with c1:
                st.markdown("**Matching skills**")
                ui.chips(r["matching_skills"], "good")
            with c2:
                st.markdown("**Missing skills**")
                ui.chips(r["missing_skills"], "bad")
            st.markdown("**Required skills:** " + ", ".join(r["required_skills"]))
            st.markdown("**Suggested next steps**")
            for step in r["next_steps"]:
                st.markdown(f"- {step}")
            st.caption("Score parts: " + ", ".join(f"{k} {v:.0f}%" for k, v in r["components"].items()))
            b1, b2, b3 = st.columns(3)
            b1.button("🧩 Analyse skill gap", key=f"gap_{i}", on_click=lambda c=r["career"]: (
                st.session_state.update(selected_career=c), goto("🧩 Skill Gap Analysis")))
            b2.button("🗺️ Open roadmap", key=f"road_{i}", on_click=lambda c=r["career"]: (
                st.session_state.update(selected_career=c), goto("🗺️ Learning Roadmap")))
            if gemini_helper.is_configured():
                if b3.button("🤖 AI career advice", key=f"ai_{i}"):
                    with st.spinner("Asking Gemini..."):
                        text, err = gemini_helper.get_advice(gemini_helper.build_prompt(
                            r["career"], r["score"], r["matching_skills"], r["missing_skills"], profile.get("interests", "")))
                    st.info(text) if text else st.warning(err)
    if not gemini_helper.is_configured():
        st.caption("Optional: add GEMINI_API_KEY to your .env file to enable AI career advice. "
                   "The local engine above works without it.")
    ui.footer()


# =====================================================================================
# Skill gap
# =====================================================================================
def skill_gap_page(user):
    st.markdown("## 🧩 Skill Gap Analysis")
    _, skills, results = _student_context(user["id"])
    titles = rec.career_titles()
    default = _selected_career(results)
    career = st.selectbox("Choose a career", titles, index=titles.index(default))
    st.session_state["selected_career"] = career
    gap = skill_gap.analyze_gap(skills, career)

    c1, c2 = st.columns([2, 3])
    with c1:
        st.plotly_chart(charts.completion_gauge(gap["completion_pct"]), use_container_width=True)
        ui.bar("Skill completion", gap["completion_pct"])
        st.markdown("**Available skills**")
        ui.chips(gap["available"], "good")
        st.markdown("**Missing skills**")
        ui.chips(gap["missing"], "bad")
    with c2:
        st.plotly_chart(charts.skill_comparison_chart(gap["available"], gap["missing"]), use_container_width=True)
    ui.section("Improvement recommendations")
    for tip in gap["recommendations"]:
        st.markdown(f"- {tip}")
    st.button("🗺️ Open learning roadmap for this career", on_click=goto, args=("🗺️ Learning Roadmap",))
    ui.footer()


# =====================================================================================
# Internship finder
# =====================================================================================
def internship_page(user):
    st.markdown("## 💼 Internship Finder")
    ui.note("DEMONSTRATION DATA: these are example listings created for this project. They are not real vacancies. "
            "Use the portal links to search for genuine openings.", demo=True)
    _, skills, results = _student_context(user["id"])

    c1, c2, c3 = st.columns(3)
    domain = c1.selectbox("Career domain", ["All"] + rec.career_titles())
    level = c2.selectbox("Experience level", ["All"] + internship.LEVELS)
    chosen_skills = c3.multiselect("Skills (shows internships needing any)", ra.all_skills())

    ui.section("Best matches for your skills")
    for item in internship.recommend_internships(skills, None if domain == "All" else domain, limit=3):
        st.markdown(f'<div class="cp-card"><h4>⭐ {esc(item["title"])}</h4><p>{esc(item["domain"])} - '
                    f'skill match {item["match_pct"]:.0f}%</p></div>', unsafe_allow_html=True)

    ui.section("All internships")
    items = internship.list_internships(domain, chosen_skills, level)
    st.caption(f"{len(items)} internship(s) found")
    for item in items:
        st.markdown(
            f'<div class="cp-card"><h4>{esc(item["title"])}</h4><p>{esc(item["description"])}</p><br>'
            f'<b>Domain:</b> {esc(item["domain"])} &nbsp; <b>Level:</b> {esc(item["experience_level"])}<br>'
            f'<b>Eligibility:</b> {esc(item["eligibility"])}<br><b>Required skills:</b> '
            f'{ui.chips_html(item["skills_list"])}<br><a href="{esc(item["application_link"])}" target="_blank" '
            f'rel="noopener noreferrer">Browse real internship listings on this portal ↗</a></div>', unsafe_allow_html=True)
    if not items:
        st.info("No internships match these filters. Try removing a filter.")
    ui.footer()


# =====================================================================================
# Learning roadmap
# =====================================================================================
def _toggle_task(user_id, career, key, widget_key):
    roadmap.set_task(user_id, career, key, st.session_state.get(widget_key, False))


def roadmap_page(user):
    st.markdown("## 🗺️ Learning Roadmap")
    _, _, results = _student_context(user["id"])
    titles = rec.career_titles()
    default = _selected_career(results)
    career = st.selectbox("Choose a career roadmap", titles, index=titles.index(default))
    st.session_state["selected_career"] = career

    content = roadmap.get_roadmap_content(career)
    done = roadmap.get_completed(user["id"], career)
    prog = roadmap.progress(user["id"], career)

    ui.bar(f'Overall progress - {prog["done"]} of {prog["total"]} tasks done', prog["overall"])
    tabs = st.tabs(roadmap.STAGES)
    for tab, stage in zip(tabs, roadmap.STAGES):
        with tab:
            ui.bar(f"{stage} stage", prog["per_stage"][stage])
            for task in content["stages"][stage]:
                wkey = f"rm_{career}_{task['key']}"
                st.checkbox(task["task"], value=task["key"] in done, key=wkey,
                            on_change=_toggle_task, args=(user["id"], career, task["key"], wkey))
    left, right = st.columns([3, 2])
    with left:
        ui.section("Recommended resources")
        for r in content["resources"]:
            st.markdown(f"- [{r['name']}]({r['url']})")
        st.caption("Links point to well-known official learning sites. Please check they are still available.")
    with right:
        st.plotly_chart(charts.stage_progress_chart(prog["per_stage"]), use_container_width=True)
    ui.footer()


# =====================================================================================
# Settings
# =====================================================================================
def settings_page(user):
    st.markdown("## ⚙️ Settings")
    st.markdown(f"**Signed in as:** {esc(user['email'])}  \n**Role:** {esc(user['role'])}")
    ui.section("Change password")
    with st.form("password_form"):
        old = st.text_input("Current password", type="password")
        new = st.text_input("New password", type="password")
        confirm = st.text_input("Confirm new password", type="password")
        submitted = st.form_submit_button("Update password")
    if submitted:
        if new != confirm:
            st.error("New passwords do not match.")
        else:
            ok, msg = auth.change_password(user["id"], old, new)
            (st.success if ok else st.error)(msg)
    ui.section("AI integration")
    if gemini_helper.is_configured():
        st.success("Gemini API key found in your environment (optional AI advice is enabled).")
    else:
        st.info("No Gemini API key found. The app uses the local recommendation engine (this is fully supported).")
    with st.expander("About the algorithm"):
        st.markdown(rec.ALGORITHM_EXPLANATION)
    ui.footer()


# =====================================================================================
# Admin
# =====================================================================================
def admin_page(user):
    st.markdown("## 🛡️ Admin Dashboard")
    if not auth.is_admin(user):
        st.error("Administrator access required.")
        return
    total = admin.total_students(user)
    usage = admin.usage_stats(user)
    c1, c2, c3 = st.columns(3)
    with c1:
        ui.metric("Registered students", total)
    with c2:
        ui.metric("Resumes analysed", usage["resumes_uploaded"])
    with c3:
        ui.metric("Roadmaps started", usage["roadmaps_started"])

    tab1, tab2, tab3 = st.tabs(["Students", "Career statistics", "Usage"])
    with tab1:
        rows = admin.student_list(user)
        st.dataframe(pd.DataFrame(rows), use_container_width=True) if rows else st.info("No students yet.")
    with tab2:
        stats = admin.recommendation_stats(user)
        if stats:
            st.plotly_chart(charts.simple_bar([s["career"] for s in stats], [s["students"] for s in stats],
                                              "Students per top-recommended career", "students"), use_container_width=True)
            st.dataframe(pd.DataFrame(stats), use_container_width=True)
        else:
            st.info("No recommendations generated yet.")
    with tab3:
        if usage["actions"]:
            st.plotly_chart(charts.simple_bar([a["action"] for a in usage["actions"]],
                                              [a["count"] for a in usage["actions"]], "Actions performed", "count"),
                            use_container_width=True)
        else:
            st.info("No activity recorded yet.")
