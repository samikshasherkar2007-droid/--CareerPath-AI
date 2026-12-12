"""
Automated tests for CareerPath AI  (run from the project folder with:  python -m unittest -v)

Every test uses its own temporary SQLite database, so your real data is never touched.
No Streamlit or internet connection is required to run these tests.
"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import admin
import authentication as auth
import database
import internship
import learning_roadmap as roadmap
import profile as prof
import recommendation_engine as rec
import resume_analyzer as ra
import skill_gap


def make_pdf(lines):
    """Build a tiny valid text PDF (so tests need no extra libraries)."""
    stream = "BT /F1 12 Tf 50 750 Td 14 TL " + " ".join(
        "(" + l.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ") Tj T*" for l in lines
    ) + " ET"
    objs = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        "/Resources << /Font << /F1 5 0 R >> >> >>",
        f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = "%PDF-1.4\n", []
    for i, body in enumerate(objs, 1):
        offsets.append(len(out))
        out += f"{i} 0 obj\n{body}\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n"
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets)
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF"
    return out.encode("latin-1")


class BaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        os.environ["CAREERPATH_DB"] = self.tmp.name
        database.init_db()
        ok, _, self.uid = auth.register_user("Asha Patil", "asha@example.com", "Secret123", "Secret123")
        assert ok

    def tearDown(self):
        os.environ.pop("CAREERPATH_DB", None)
        os.environ.pop("ADMIN_EMAIL", None)
        os.environ.pop("ADMIN_PASSWORD", None)
        os.unlink(self.tmp.name)


class TestRegistrationAndLogin(BaseTest):  # Tests 1, 2, 12
    def test_01_registration_success(self):
        ok, msg, uid = auth.register_user("Ravi Kumar", "ravi@example.com", "Passw0rdX", "Passw0rdX")
        self.assertTrue(ok, msg)
        self.assertIsNotNone(uid)

    def test_02_duplicate_email_rejected(self):
        ok, msg, _ = auth.register_user("Asha Two", "ASHA@example.com", "Secret123")
        self.assertFalse(ok)
        self.assertIn("already exists", msg)

    def test_03_invalid_inputs_rejected(self):
        self.assertFalse(auth.register_user("A", "x@example.com", "Secret123")[0])          # short name
        self.assertFalse(auth.register_user("Valid Name", "not-an-email", "Secret123")[0])   # bad email
        self.assertFalse(auth.register_user("Valid Name", "v@example.com", "short1")[0])     # short password
        self.assertFalse(auth.register_user("Valid Name", "v@example.com", "onlyletters")[0])  # no digit
        self.assertFalse(auth.register_user("Valid Name", "v@example.com", "Secret123", "Different1")[0])

    def test_04_password_is_hashed(self):
        with database.get_connection() as conn:
            stored = conn.execute("SELECT password_hash FROM users WHERE id=?", (self.uid,)).fetchone()[0]
        self.assertNotIn("Secret123", stored)
        self.assertTrue(stored.startswith("pbkdf2_sha256$"))

    def test_05_login_and_wrong_password(self):
        ok, _, user = auth.login_user("asha@example.com", "Secret123")
        self.assertTrue(ok)
        self.assertEqual(user["role"], "student")
        self.assertFalse(auth.login_user("asha@example.com", "WrongPass9")[0])
        self.assertFalse(auth.login_user("nobody@example.com", "Secret123")[0])

    def test_06_logout_clears_session(self):
        session = {"user": {"id": self.uid}, "page": "Dashboard"}
        auth.logout_user(session)
        self.assertEqual(session, {})

    def test_07_sql_injection_attempt_fails(self):
        self.assertFalse(auth.login_user("' OR '1'='1", "x")[0])
        self.assertFalse(auth.login_user("asha@example.com' --", "x")[0])


class TestProfile(BaseTest):  # Test 3
    def test_08_profile_update(self):
        ok, msg = prof.save_profile(self.uid, {
            "full_name": "Asha Patil", "college": "ABC College", "degree": "B.E.", "branch": "Computer Engineering",
            "academic_year": "2nd Year", "programming_languages": "python, java", "interests": "AI, web",
            "preferred_domain": "AI & Machine Learning", "technical_skills": "SQL, git"})
        self.assertTrue(ok, msg)
        p = prof.get_profile(self.uid)
        self.assertEqual(p["college"], "ABC College")
        self.assertEqual(p["preferred_domain"], "AI & Machine Learning")
        self.assertEqual(prof.get_skills(self.uid), ["Git", "Java", "Python", "SQL"])

    def test_09_invalid_profile_rejected(self):
        ok, _ = prof.save_profile(self.uid, {"full_name": "", "academic_year": "9th Year"})
        self.assertFalse(ok)

    def test_10_manual_skill_edit(self):
        prof.set_skills(self.uid, ["python", "ReactJS", "not-a-skill"])
        self.assertEqual(prof.get_skills(self.uid), ["Python", "React"])
        prof.set_skills(self.uid, ["python"])
        self.assertEqual(prof.get_skills(self.uid), ["Python"])

    def test_11_user_data_isolation(self):
        _, _, other = auth.register_user("Other Student", "other@example.com", "Secret123")
        prof.add_skill(self.uid, "Python")
        self.assertEqual(prof.get_skills(other), [])


class TestResume(BaseTest):  # Tests 4, 5, 6, 12
    def test_12_extract_and_analyse(self):
        data = make_pdf(["Asha Patil - B.E. Computer Engineering, CGPA 8.4",
                         "Skills: Python, Java, SQL, HTML, CSS, JavaScript, Git, Machine Learning",
                         "Project: Developed a student marks analyzer using Streamlit and Pandas"])
        ra.validate_upload("resume.pdf", data)
        result = ra.analyze_pdf("resume.pdf", data)
        for skill in ["Python", "Java", "SQL", "Git", "Machine Learning", "Streamlit", "Pandas"]:
            self.assertIn(skill, result["skills"])
        self.assertIn("Python", result["languages"])
        self.assertNotIn("Docker", result["skills"])          # not present -> not reported
        self.assertNotIn("C", result["skills"])
        self.assertIn("cgpa", result["education_keywords"])
        self.assertIn("developed", result["project_keywords"])

    def test_13_java_is_not_javascript(self):
        found = ra.analyze_resume("I know JavaScript and also C++ and C#. Nothing else is listed here.")["skills"]
        self.assertIn("JavaScript", found)
        self.assertIn("C++", found)
        self.assertIn("C#", found)
        self.assertNotIn("Java", found)

    def test_14_unsupported_empty_and_fake_files(self):
        with self.assertRaises(ra.ResumeError):
            ra.validate_upload("resume.docx", b"data")
        with self.assertRaises(ra.ResumeError):
            ra.validate_upload("resume.pdf", b"")
        with self.assertRaises(ra.ResumeError):
            ra.validate_upload("resume.pdf", b"this is not a pdf at all")
        with self.assertRaises(ra.ResumeError):
            ra.validate_upload("big.pdf", b"%PDF-" + b"0" * (ra.MAX_UPLOAD_BYTES + 1))

    def test_15_corrupted_and_blank_pdf(self):
        with self.assertRaises(ra.ResumeError):
            ra.extract_text(b"%PDF-1.4\nthis is broken")
        with self.assertRaises(ra.ResumeError):
            ra.extract_text(make_pdf([" "]))                   # no readable text

    def test_16_resume_summary_only_states_facts(self):
        result = ra.analyze_resume("Plain sentence without any technical words in it at all today.")
        self.assertEqual(result["skills"], [])
        self.assertIn("No known technical skills", result["summary"])


class TestRecommendation(BaseTest):  # Test 7
    def test_17_ranking_makes_sense(self):
        skills = ["Python", "Pandas", "NumPy", "Statistics", "Machine Learning", "Scikit-learn", "Data Visualization"]
        results = rec.recommend_careers(skills, interests="data science and prediction")
        self.assertEqual(results[0]["career"], "Data Scientist")
        self.assertEqual(len(results), 12)
        for r in results:
            self.assertTrue(0 <= r["score"] <= 100)
        top = results[0]
        for key in ("reason", "required_skills", "matching_skills", "missing_skills", "next_steps"):
            self.assertTrue(top[key] is not None)

    def test_18_no_data_gives_zero_scores_not_crash(self):
        results = rec.recommend_careers([])
        self.assertTrue(all(r["score"] == 0 for r in results))

    def test_19_preference_and_education_change_scores(self):
        a = rec.recommend_careers(["Python"], preferred_domain="Design")
        ux = next(r for r in a if r["career"] == "UI/UX Designer")
        base = rec.recommend_careers(["Python"])
        ux_base = next(r for r in base if r["career"] == "UI/UX Designer")
        self.assertGreater(ux["score"], ux_base["score"])

    def test_20_every_career_skill_is_in_vocabulary(self):
        vocab = set(ra.all_skills())
        for c in rec.load_careers():
            for s in c["core_skills"] + c["supporting_skills"]:
                self.assertIn(s, vocab, f"{s} missing from skills.json")

    def test_21_save_and_read_recommendations(self):
        results = rec.recommend_careers(["Python", "SQL"])
        rec.save_recommendations(self.uid, results)
        saved = rec.get_saved_recommendations(self.uid)
        self.assertEqual(len(saved), 5)
        self.assertEqual(saved[0]["career"], results[0]["career"])


class TestSkillGap(BaseTest):  # Test 8
    def test_22_gap_analysis(self):
        gap = skill_gap.analyze_gap(["Python", "Git"], "Python Developer")
        self.assertEqual(gap["available"], ["Python", "Git"])
        self.assertIn("SQL", gap["missing"])
        self.assertAlmostEqual(gap["completion_pct"], round(100 * 2 / 11, 1))
        self.assertTrue(gap["recommendations"])

    def test_23_complete_skills_and_unknown_career(self):
        c = rec.get_career("UI/UX Designer")
        gap = skill_gap.analyze_gap(c["core_skills"] + c["supporting_skills"], "UI/UX Designer")
        self.assertEqual(gap["completion_pct"], 100.0)
        self.assertEqual(gap["missing"], [])
        self.assertIsNone(skill_gap.analyze_gap([], "Astronaut"))


class TestInternships(BaseTest):  # Test 9
    def test_24_seeded_once_and_labelled_demo(self):
        before = len(internship.list_internships())
        internship.seed_internships()
        self.assertEqual(before, len(internship.list_internships()))
        self.assertTrue(all("(Demo)" in r["title"] and r["is_demo"] == 1 for r in internship.list_internships()))

    def test_25_filters(self):
        self.assertTrue(all(r["domain"] == "Data Analyst" for r in internship.list_internships(domain="Data Analyst")))
        self.assertTrue(all(r["experience_level"] == "Beginner" for r in internship.list_internships(level="Beginner")))
        by_skill = internship.list_internships(skills=["Figma"])
        self.assertTrue(by_skill and all("Figma" in r["skills_list"] for r in by_skill))
        self.assertEqual(internship.list_internships(domain="Nonexistent"), [])

    def test_26_recommendation_ranking(self):
        ranked = internship.recommend_internships(["Python", "Git", "SQL"], limit=3)
        self.assertEqual(ranked[0]["match_pct"], 100.0)
        self.assertEqual(len(ranked), 3)


class TestRoadmap(BaseTest):  # Test 10
    def test_27_progress_tracking_persists(self):
        content = roadmap.get_roadmap_content("Python Developer")
        self.assertEqual(set(content["stages"]), {"Beginner", "Intermediate", "Advanced"})
        self.assertEqual(roadmap.progress(self.uid, "Python Developer")["overall"], 0.0)
        first = content["stages"]["Beginner"][0]["key"]
        self.assertTrue(roadmap.set_task(self.uid, "Python Developer", first, True))
        p = roadmap.progress(self.uid, "Python Developer")
        self.assertEqual(p["done"], 1)
        self.assertEqual(p["total"], 15)
        self.assertEqual(p["overall"], round(100 / 15, 1))
        self.assertTrue(roadmap.set_task(self.uid, "Python Developer", first, False))
        self.assertEqual(roadmap.progress(self.uid, "Python Developer")["done"], 0)

    def test_28_invalid_task_rejected(self):
        self.assertFalse(roadmap.set_task(self.uid, "Python Developer", "beginner::fake-task", True))
        self.assertFalse(roadmap.set_task(self.uid, "Astronaut", "x", True))


class TestDatabaseAndAdmin(BaseTest):  # Tests 11, 12
    def test_29_all_tables_exist(self):
        with database.get_connection() as conn:
            names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        for t in ["users", "student_profiles", "student_skills", "resume_records", "career_recommendations",
                  "internships", "learning_roadmaps", "learning_progress", "activity_log"]:
            self.assertIn(t, names)

    def test_30_foreign_keys_enforced_and_cascade(self):
        with self.assertRaises(database.DatabaseError):
            with database.get_connection() as conn:
                conn.execute("INSERT INTO student_skills (user_id, skill, source, created_at) VALUES (999,'Python','manual','x')")
        prof.add_skill(self.uid, "Python")
        with database.get_connection() as conn:
            conn.execute("DELETE FROM users WHERE id=?", (self.uid,))
        with database.get_connection() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM student_skills").fetchone()[0], 0)

    def test_31_admin_access_control(self):
        student = {"id": self.uid, "email": "asha@example.com", "role": "student"}
        with self.assertRaises(PermissionError):
            admin.student_list(student)
        os.environ["ADMIN_EMAIL"] = "boss@example.com"
        os.environ["ADMIN_PASSWORD"] = "AdminPass99"
        self.assertTrue(auth.ensure_admin())
        ok, _, boss = auth.login_user("boss@example.com", "AdminPass99")
        self.assertTrue(ok and auth.is_admin(boss))
        self.assertEqual(admin.total_students(boss), 1)
        rows = admin.student_list(boss)
        self.assertEqual(rows[0]["email"], "asha@example.com")
        self.assertNotIn("password_hash", rows[0])
        self.assertIn("actions", admin.usage_stats(boss))

    def test_32_public_registration_cannot_create_admin(self):
        os.environ["ADMIN_EMAIL"] = "boss@example.com"
        os.environ["ADMIN_PASSWORD"] = "AdminPass99"
        auth.ensure_admin()
        ok, _, _ = auth.register_user("Fake Admin", "boss@example.com", "Hacker123")
        self.assertFalse(ok)
        _, _, uid = auth.register_user("Normal User", "normal@example.com", "Secret123")
        with database.get_connection() as conn:
            role = conn.execute("SELECT role FROM users WHERE id=?", (uid,)).fetchone()[0]
        self.assertEqual(role, "student")


if __name__ == "__main__":
    unittest.main(verbosity=2)
