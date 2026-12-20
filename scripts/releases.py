#!/usr/bin/env python3
"""Merge a GitHub release object from stdin with the archived notes."""
import json
import re
import sys
from pathlib import Path

out = []
for r in [json.load(sys.stdin)]:
    if r.get("draft") or r.get("prerelease"):
        continue
    body = r.get("body") or ""
    notes, _, verify = body.partition("<!-- verify -->")
    # Match the file name, never the order of hashes or a VirusTotal URL.
    checksums = {}
    for ext in ("dmg", "zip"):
        match = re.search(rf"(?im)^SHA-256[^\n]*?\bDormer\.{ext}\s*:\s*`?([0-9a-f]{{64}})\b", verify)
        if match:
            checksums[f"sha256_{ext}"] = match.group(1).lower()
    vt = re.search(r"https://www\.virustotal\.com/gui/file/[0-9a-f]{64}", verify)
    out.append({
        "version": (r.get("name") or "").replace("Dormer", "").strip() or r["tag_name"],
        "build": r["tag_name"],
        "date": (r.get("published_at") or "")[:10],
        "notes": notes.strip(),
        **checksums,
        "virustotal": vt.group(0) if vt else None,
        "url": r.get("html_url"),
    })
if not out:
    sys.exit("Release stable attendue")
archive = Path(__file__).resolve().parents[1] / "data/releases.json"
for previous in json.loads(archive.read_text()):
    if previous["build"] != out[0]["build"]:
        previous.pop("url", None)
        previous.pop("virustotal", None)
        out.append(previous)
print(json.dumps(out, ensure_ascii=False, indent=1))
