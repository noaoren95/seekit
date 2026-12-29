import json
import sys
import tempfile
import unittest
from pathlib import Path

SKILLS = Path(__file__).parent.parent / ".claude" / "skills"
sys.path[:0] = [str(SKILLS / "extract-keywords"), str(SKILLS / "ats-match")]

from changed import changed  # noqa: E402
from merge import failed_boards, merge, render, score  # noqa: E402

CV = {"years": 2, "tools": ["Python", "SQL"], "soft_skills": ["teamwork"]}


def job(url, **extra):
    return {"board": "jobnet", "url": url, "title": "Data Analyst", "company": "Acme",
            "years": 2, "tools": ["sql"], "soft_skills": [], **extra}


class Tests(unittest.TestCase):
    def test_changed(self):
        a = {"title": "cv.pdf", "id": "1", "modifiedTime": "t1"}
        self.assertEqual(changed({}, [a]), ["cv.pdf"])
        self.assertEqual(changed({"sources": [a]}, [a]), [])
        self.assertEqual(changed({"sources": [a]}, []), ["removed: cv.pdf"])

    def test_score(self):
        self.assertEqual(score(CV, job("u"), {"data analyst"}), (100, []))
        self.assertEqual(score(CV, job("u", tools=["Java"]), {"data analyst"})[1], ["Java"])
        self.assertIsNone(score(CV, job("u", tools=[]), set())[0])

    def test_merge_dedupes_and_skips_seen(self):
        with tempfile.TemporaryDirectory() as tmp:
            role = Path(tmp) / "role1"
            role.mkdir()
            (role / "keywords.json").write_text(json.dumps({"cv": CV, "jds": [{"titles": ["Data Analyst"]}]}))
            (role / "jobnet.json").write_text(json.dumps(
                [job("https://a"), job("https://b"), job("https://old", company="Other")]))
            seen = {"seen": [{"url": "https://old", "date": "2026-01-01"}]}
            matches = merge(Path(tmp), seen, "2026-01-02")
            self.assertEqual([j["url"] for j in matches["role1"]], ["https://a"])
            self.assertEqual(len(seen["seen"]), 3)

    def test_render_escapes_and_handles_empty(self):
        self.assertIn("No new matches", render({}, "d")[0])
        bad = {**job("javascript:x", title="<script>"), "score": 90, "missing": []}
        page = render({"role1": [bad]}, "d")[1]
        self.assertNotIn("<script>", page)
        self.assertNotIn("href", page)

    def test_failed_board_is_named_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            role = Path(tmp) / "data_analyst"
            role.mkdir()
            (role / "keywords.json").write_text("{}")
            (role / "jobnet.json").write_text("[]")
            failed = failed_boards(Path(tmp))
        self.assertEqual(failed, {"alljobs": ["data_analyst"]})
        md, page = render({}, "2026-01-02", failed)
        self.assertTrue(md.startswith("WARNING: AllJobs search failed today (Data analyst)"))
        self.assertLess(page.index("AllJobs search failed"), page.index("No new matches"))

    def test_render_sets_direction_of_job_text(self):
        hebrew = {**job("https://a?x=1&y=2", title="מפתח/ת Python", company=None),
                  "score": 90, "missing": ["n8n"]}
        page = render({"role1": [hebrew]}, "2026-01-02")[1]
        self.assertIn('<span dir="rtl" style="unicode-bidi:isolate;">מפתח/ת Python</span>', page)
        self.assertIn('<span dir="ltr" style="unicode-bidi:isolate;">n8n</span>', page)
        self.assertIn('href="https://a?x=1&amp;y=2"', page)
        self.assertIn("company not stated", page)


if __name__ == "__main__":
    unittest.main()
