"""Score, filter and rank board results for all roles.

Usage: merge.py <work dir> <seen_jobs.json> <YYYY-MM-DD>
"""
import html
import json
import sys
from pathlib import Path

WEIGHTS = {"tools": 50, "years": 25, "title": 15, "soft_skills": 10}
THRESHOLD = 70


def norm(items):
    return {str(i).strip().lower() for i in items or []}


def score(cv, job, titles):
    """Return (score, missing). Without tools there is too little to judge: score is None."""
    if not job.get("tools"):
        return None, []
    parts, missing = {}, []
    for key in ("tools", "soft_skills"):
        have, need = norm(cv.get(key)), job.get(key) or []
        if need:
            lacking = [n for n in need if n.strip().lower() not in have]
            parts[key] = 1 - len(lacking) / len(need)
            missing += lacking
    if job.get("years") is not None:
        need, have = job["years"], cv.get("years") or 0
        parts["years"] = 1 if have >= need else have / need
    title = (job.get("title") or "").lower()
    if title and titles:
        parts["title"] = 1 if any(t in title for t in titles) else 0
    total = sum(WEIGHTS[k] for k in parts)
    return round(100 * sum(WEIGHTS[k] * v for k, v in parts.items()) / total), missing


def merge(work, seen, date):
    matches, seen_urls, keys = {}, {s["url"] for s in seen["seen"]}, set()
    new_seen = {}
    for kw_file in sorted(work.glob("*/keywords.json")):
        role = kw_file.parent.name
        kw = json.loads(kw_file.read_text(encoding="utf-8"))
        titles = norm(kw["cv"].get("titles"))
        for jd in kw["jds"]:
            titles |= norm(jd.get("titles"))
        for board in ("jobnet", "alljobs"):
            result = kw_file.parent / f"{board}.json"
            if not result.exists():
                continue
            for job in json.loads(result.read_text(encoding="utf-8")):
                url = job["url"]
                if url in seen_urls:
                    continue
                points, missing = score(kw["cv"], job, titles)
                new_seen[url] = {"url": url, "date": date}
                company = (job.get("company") or "").strip().lower()
                key = (role, company, (job.get("title") or "").strip().lower()) if company else (role, url)
                if points is None or points < THRESHOLD or key in keys:
                    continue
                keys.add(key)
                matches.setdefault(role, []).append({**job, "score": points, "missing": missing})
    for jobs in matches.values():
        jobs.sort(key=lambda j: -j["score"])
    seen["seen"] += new_seen.values()
    return matches


def render(matches, date):
    count = sum(len(j) for j in matches.values())
    md = [f"# Job matches {date} ({count} new)"]
    page = [f"<h2>Job matches {date} ({count} new)</h2>"]
    if not count:
        md.append("No new matches today.")
        page.append("<p>No new matches today.</p>")
    for role, jobs in matches.items():
        md.append(f"\n## {role}")
        page.append(f"<h3>{html.escape(role)}</h3><ul>")
        for j in jobs:
            head = f"{j['score']} · {j.get('title') or 'Untitled'} · {j.get('company') or 'company not stated'}"
            note = f"{j['board']}, posted {j.get('posted') or 'date unknown'}"
            if j.get("partial"):
                note += ", scored on partial text"
            gap = ", ".join(j["missing"]) or "none"
            md.append(f"- {head}\n  {note}\n  Missing: {gap}\n  {j['url']}")
            link = f'<a href="{html.escape(j["url"])}">{html.escape(head)}</a>' \
                if j["url"].startswith("https://") else html.escape(head)
            page.append(f"<li>{link}<br>{html.escape(note)}<br>Missing: {html.escape(gap)}</li>")
        page.append("</ul>")
    return "\n".join(md) + "\n", "\n".join(page) + "\n"


if __name__ == "__main__":
    work, seen_path, date = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    seen = json.loads(seen_path.read_text(encoding="utf-8"))
    md, page = render(merge(work, seen, date), date)
    (work / "matches.md").write_text(md, encoding="utf-8")
    (work / "email.html").write_text(page, encoding="utf-8")
    seen_path.write_text(json.dumps(seen, ensure_ascii=False, indent=1), encoding="utf-8")
    print(md)
