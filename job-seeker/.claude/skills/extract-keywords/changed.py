"""Print the role files that are new or changed since keywords.json was written."""
import json
import sys


def changed(keywords, files):
    old = {f["title"]: (f["id"], f["modifiedTime"]) for f in keywords.get("sources", [])}
    new = {f["title"]: (f["id"], f["modifiedTime"]) for f in files}
    return [t for t in new if old.get(t) != new[t]] + [f"removed: {t}" for t in old if t not in new]


if __name__ == "__main__":
    try:
        with open(sys.argv[1], encoding="utf-8") as fh:
            keywords = json.load(fh)
    except FileNotFoundError:
        keywords = {}
    with open(sys.argv[2], encoding="utf-8") as fh:
        print("\n".join(changed(keywords, json.load(fh))), end="")
