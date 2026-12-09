#!/usr/bin/env python3
"""Tell Bing, Yandex and the other IndexNow engines which pages changed (ChatGPT search relies on Bing's index).

Run it AFTER the site is live, never before:
    python3 scripts/indexnow.py            # every URL of docs/sitemap.xml
    python3 scripts/indexnow.py --dry-run  # only list what would be sent
The key is the name of the one .txt file in docs/ whose content equals its name (checked at /<key>.txt).
"""
import json
import re
import sys
import urllib.request
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"
HOST = "dormernotch.com"


def key() -> str:
    for f in DOCS.glob("*.txt"):
        if re.fullmatch(r"[0-9a-f]{32}", f.stem) and f.read_text().strip() == f.stem:
            return f.stem
    sys.exit("no IndexNow key file in docs/")


def main():
    k = key()
    urls = sorted(set(re.findall(r"<loc>([^<]+)</loc>", (DOCS / "sitemap.xml").read_text())))
    body = {"host": HOST, "key": k, "keyLocation": f"https://{HOST}/{k}.txt", "urlList": urls}
    if "--dry-run" in sys.argv:
        print(len(urls), "URLs, key", k)
        return
    req = urllib.request.Request("https://api.indexnow.org/indexnow", json.dumps(body).encode(),
                                 {"Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(req) as r:  # 200 or 202 = accepted
        print(r.status, len(urls), "URLs sent")


if __name__ == "__main__":
    main()
