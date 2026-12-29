import json
import sys
import tempfile
import unittest
from pathlib import Path

SKILLS = Path(__file__).parent.parent / ".claude" / "skills"
sys.path[:0] = [str(SKILLS / "extract-keywords"), str(SKILLS / "ats-match")]

from changed import changed  # noqa: E402
from merge import merge, render, score  # noqa: E402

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


if __name__ == "__main__":
    unittest.main()
