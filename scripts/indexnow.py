#!/usr/bin/env python3
"""Tell Bing and the other IndexNow search engines which pages changed (https://www.indexnow.org).

    python3 scripts/indexnow.py --base <commit>        pages whose sitemap date changed since that commit
    python3 scripts/indexnow.py --since 2026-12-15     pages changed on or after that day
    … --send                                           really send (without it, only the list is shown)

The key is public by design: it is the name of the .txt file at the root of the site.
With --send, the script first waits until the site online has these pages (or newer ones).
"""
import argparse
import json
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST = "dormernotch.com"
API = "https://api.indexnow.org/indexnow"


def dates(xml: str) -> dict:
    return dict(re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", xml))


def changed(now: dict, before: dict) -> list:
    return [u for u, d in now.items() if before.get(u) != d]


def key() -> str:
    keys = [f.stem for f in (ROOT / "docs").glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", f.stem) and f.read_text().strip() == f.stem]
    assert len(keys) == 1, "one IndexNow key file expected in docs/"
    return keys[0]


def fetch(req):
    return urllib.request.urlopen(req, timeout=20)


def wait_online(want: dict, tries: int = 20, pause: int = 15) -> bool:
    for n in range(tries):
        try:
            req = urllib.request.Request(f"https://{HOST}/sitemap.xml", headers={"User-Agent": "DormerSiteBot/1.0", "Cache-Control": "no-cache"})
            online = dates(fetch(req).read().decode())
            if all(online.get(u, "") >= d for u, d in want.items()):  # newer is fine: another push may have followed
                return True
        except OSError as e:
            print("sitemap:", e)
        if n < tries - 1:
            time.sleep(pause)
    return False


def main() -> int:
    a = argparse.ArgumentParser()
    how = a.add_mutually_exclusive_group(required=True)
    how.add_argument("--base")
    how.add_argument("--since")
    a.add_argument("--send", action="store_true")
    a = a.parse_args()
    now = dates((ROOT / "docs" / "sitemap.xml").read_text())
    if a.since:
        urls = [u for u, d in now.items() if d >= a.since]
    else:
        urls = changed(now, dates(subprocess.run(["git", "show", f"{a.base}:docs/sitemap.xml"], cwd=ROOT, check=True,
                                                 capture_output=True, text=True).stdout))
    print(f"{len(urls)} page(s) changed out of {len(now)}")
    print("\n".join(urls))
    if not urls or not a.send:
        return 0
    if not wait_online({u: now[u] for u in urls}):
        print("The site online does not have these pages yet: nothing sent.")
        return 1
    k = key()
    body = json.dumps({"host": HOST, "key": k, "keyLocation": f"https://{HOST}/{k}.txt", "urlList": urls}).encode()
    with fetch(urllib.request.Request(API, body, {"Content-Type": "application/json; charset=utf-8"})) as r:
        print("IndexNow:", r.status)  # 200 or 202 = accepted; urllib raises on the others
    return 0


if __name__ == "__main__":
    sys.exit(main())
