"""Print the text of one JobNet ad, or REMOVED. Usage: jobnet_ad.py <positionid>"""
import html
import re
import sys
import urllib.request


def ad_text(page):
    text = re.sub(r"(?s)<(script|style|select)[^>]*>.*?</\1>", " ", page)
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text)))
    if "המשרה המבוקשת הוסרה" in text:
        return "REMOVED"
    start = re.search("תיאור תפקיד|תאור תפקיד|תיאור המשרה|תאור המשרה|דרישות", text)
    if not start:
        return text[:4000]
    return text[max(0, start.start() - 300): start.start() + 3000]


if __name__ == "__main__":
    pid = sys.argv[1]
    if not pid.isdigit():
        sys.exit("positionid must be digits")
    request = urllib.request.Request(f"https://www.jobnet.co.il/jobs?positionid={pid}",
                                     headers={"User-Agent": "job-seeker"})
    with urllib.request.urlopen(request, timeout=30) as response:
        print(ad_text(response.read().decode("utf-8", "replace")))
