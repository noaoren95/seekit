"""Score, filter and rank board results for all roles.

Usage: merge.py <work dir> <seen_jobs.json> <YYYY-MM-DD>
"""
import html
import json
import sys
import unicodedata
from datetime import date as Date
from pathlib import Path

WEIGHTS = {"tools": 50, "years": 25, "title": 15, "soft_skills": 10}
THRESHOLD = 70
BOARDS = {"jobnet": "JobNet", "alljobs": "AllJobs"}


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
        for board in BOARDS:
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


def failed_boards(work):
    """Return {board: [roles]} for searches that left no result file."""
    failed = {}
    for kw_file in sorted(work.glob("*/keywords.json")):
        for board in BOARDS:
            if not (kw_file.parent / f"{board}.json").exists():
                failed.setdefault(board, []).append(kw_file.parent.name)
    return failed


def role_name(role):
    words = " ".join("AI" if w == "ai" else w for w in role.split("_"))
    return words[:1].upper() + words[1:]


def warning(board, roles):
    names = ", ".join(role_name(r) for r in roles)
    return f"{BOARDS[board]} search failed today ({names}). Results may be incomplete."


def bidi(text):
    """Escape job text and set its direction from its first letter: Outlook ignores dir="auto"."""
    strong = (unicodedata.bidirectional(c) for c in text)
    first = next((d for d in strong if d in ("L", "R", "AL")), "L")
    direction = "ltr" if first == "L" else "rtl"
    return f'<span dir="{direction}" style="unicode-bidi:isolate;">{html.escape(text)}</span>'


def day(value, long=False):
    try:
        d = Date.fromisoformat(value)
    except ValueError:
        return value
    return f"{d:%A}, {d.day} {d:%B %Y}" if long else f"{d.day}.{d.month}"


def card(j):
    fg, bg = ("#0b6b3a", "#dcf3e6") if j["score"] >= 85 else \
        ("#1d4f9c", "#e1ecfb") if j["score"] >= 75 else ("#7a5200", "#fbefd0")
    meta = " &middot; ".join([
        bidi(j["company"]) if j.get("company") else "company not stated",
        html.escape(BOARDS.get(j["board"], j["board"])),
        f"posted {html.escape(day(j['posted']))}" if j.get("posted") else "date unknown",
    ])
    if j.get("partial"):
        meta += ' <span style="background:#eeeeee;color:#555555;font-size:11px;padding:1px 6px;' \
                'border-radius:3px;white-space:nowrap;">partial text</span>'
    if j["missing"]:
        gap = '<span style="font-size:12px;color:#6b7383;margin-right:6px;">Missing</span>' + " ".join(
            '<span style="display:inline-block;background:#f1f2f5;border-radius:10px;padding:2px 9px;'
            f'margin:0 2px 4px 0;font-size:12px;">{bidi(m)}</span>' for m in j["missing"])
    else:
        gap = '<span style="font-size:12px;color:#0b6b3a;">Nothing missing &#10003;</span>'
    button = ""
    if j["url"].startswith("https://"):
        button = f'<a href="{html.escape(j["url"])}" style="display:inline-block;background:#1f4fd1;' \
                 'color:#ffffff;text-decoration:none;font-size:13px;font-weight:bold;padding:8px 16px;' \
                 'border-radius:6px;">Open job &rarr;</a>'
    return (
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#ffffff;'
        'border:1px solid #e1e4ea;border-radius:10px;border-collapse:separate;margin-bottom:10px;"><tr>'
        '<td width="44" valign="top" style="padding:14px 0 14px 14px;">'
        f'<div style="width:44px;line-height:44px;border-radius:8px;text-align:center;font-weight:bold;'
        f'font-size:18px;background:{bg};color:{fg};">{j["score"]}</div></td>'
        '<td valign="top" style="padding:14px;">'
        f'<div style="font-size:16px;font-weight:bold;line-height:1.35;">{bidi(j.get("title") or "Untitled")}</div>'
        f'<div style="font-size:13px;color:#6b7383;margin:4px 0 8px;">{meta}</div>'
        f'<div style="margin-bottom:8px;">{gap}</div>{button}</td></tr></table>'
    )


def render(matches, date, failed=None):
    count = sum(len(j) for j in matches.values())
    heading = f"{count} new match{'' if count == 1 else 'es'}" if count else "No new matches today"
    md = [f"# Job matches {date} ({count} new)"]
    page = ['<div style="background:#f4f5f8;padding:16px;">'
            '<div dir="ltr" style="font-family:Arial,Helvetica,sans-serif;color:#1c2330;'
            'text-align:left;max-width:600px;margin:0 auto;">']
    for board, roles in (failed or {}).items():
        text = warning(board, roles)
        md.insert(0, f"WARNING: {text}")
        page.append('<div style="background:#fdecea;border-left:4px solid #c0392b;padding:10px 12px;'
                    'margin-bottom:14px;font-size:14px;font-weight:bold;color:#8a1f14;">'
                    f'&#9888; {html.escape(text)}</div>')
    page.append(f'<div style="font-size:22px;font-weight:bold;">{heading}</div>'
                f'<div style="color:#6b7383;font-size:13px;margin-bottom:6px;">{html.escape(day(date, long=True))}</div>')
    if not count:
        md.append("No new matches today.")
        page.append('<div style="background:#ffffff;border:1px solid #e1e4ea;border-radius:10px;padding:28px;'
                    'margin-top:12px;text-align:center;font-size:14px;color:#6b7383;">'
                    f'Nothing new scored {THRESHOLD} or higher.</div>')
    for role, jobs in matches.items():
        md.append(f"\n## {role}")
        page.append('<div style="font-size:13px;font-weight:bold;color:#6b7383;text-transform:uppercase;'
                    f'margin:20px 0 8px;">{html.escape(role_name(role))} &middot; {len(jobs)}</div>')
        for j in jobs:
            head = f"{j['score']} · {j.get('title') or 'Untitled'} · {j.get('company') or 'company not stated'}"
            note = f"{j['board']}, posted {j.get('posted') or 'date unknown'}"
            if j.get("partial"):
                note += ", scored on partial text"
            gap = ", ".join(j["missing"]) or "none"
            md.append(f"- {head}\n  {note}\n  Missing: {gap}\n  {j['url']}")
            page.append(card(j))
    page.append("</div></div>")
    return "\n".join(md) + "\n", "\n".join(page) + "\n"


if __name__ == "__main__":
    work, seen_path, date = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    seen = json.loads(seen_path.read_text(encoding="utf-8"))
    md, page = render(merge(work, seen, date), date, failed_boards(work))
    (work / "matches.md").write_text(md, encoding="utf-8")
    (work / "email.html").write_text(page, encoding="utf-8")
    seen_path.write_text(json.dumps(seen, ensure_ascii=False, indent=1), encoding="utf-8")
    print(md)
