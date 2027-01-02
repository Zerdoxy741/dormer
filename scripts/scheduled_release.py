#!/usr/bin/env python3
"""Puts a prepared version online (.github/workflows/release.yml).

    scheduled_release.py check|publish <key>

The version waits as a draft release marked <!-- scheduled -->, with an optional site.patch asset. key is the start of
the SHA-256 of "tag version": the wrong draft is never published. Order: site built and checked, tap ready, both pushes
tried, then site, release, tap, and older versions hidden. Anything wrong before the site push leaves everything as it was.
Running it again after a failure finishes what is missing. The log is public: it never names the version.
"""
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "Zerdoxy741/dormer"
TAP = "git@github.com:Zerdoxy741/homebrew-dormer.git"
MARK, NOTARIZED, PATCH = "<!-- scheduled -->", "<!-- notarisee -->", "site.patch"
BOT = ["-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com"]
PAUSE = float(os.environ.get("RELEASE_PAUSE", "5"))


class Stop(Exception):
    """Refused; the message is public."""


def need(ok, why):
    if not ok:
        raise Stop(why)


def run(*args, cwd=ROOT, data=None, env=None, ok=False):
    p = subprocess.run([str(a) for a in args], cwd=cwd, input=data, capture_output=True, env=env)
    if p.returncode and not ok:
        raise Stop(f"{Path(str(args[0])).name} {next((a for a in args[1:] if not str(a).startswith('-')), '')}: failed")
    return p


def api(path, method="GET", body=None, accept="application/vnd.github+json"):
    args = ["gh", "api", "-X", method, "-H", f"Accept: {accept}", path]
    data = None
    if body is not None:
        args, data = args + ["--input", "-"], json.dumps(body).encode()
    return run(*args, data=data).stdout


def retry(action, tries=5):
    for left in range(tries - 1, -1, -1):
        try:
            return action()
        except Stop:
            if not left:
                raise
            time.sleep(PAUSE)


def releases():
    return json.loads(retry(lambda: api(f"repos/{REPO}/releases?per_page=100")))


def shown(release):
    return (release.get("name") or "").removeprefix("Dormer ").strip()


def key_of(release):
    return hashlib.sha256(f"{release['tag_name']} {shown(release)}".encode()).hexdigest()[:16]


def number(release):
    return int(release["tag_name"][1:]) if re.fullmatch(r"v\d+", release["tag_name"]) else -1


def choose(everything, key):
    """The one release to put online, or a refusal."""
    found = [r for r in everything if key_of(r) == key and (not r["draft"] or MARK in (r.get("body") or ""))]
    need(len(found) == 1, f"{len(found)} scheduled draft(s) for this key")
    release = found[0]
    body = release.get("body") or ""
    need(re.fullmatch(r"\d+(\.\d+){1,3}", shown(release)) and number(release) > 0, "unexpected name or tag")
    need(NOTARIZED in body and not release["prerelease"], "not a normal notarized version")
    need(all(number(r) < number(release) for r in everything if not r["draft"] and r is not release), "an equal or newer version is online")
    sums = {ext: re.search(rf"(?im)^SHA-256[^\n]*?\bDormer\.{ext}\s*:\s*`?([0-9a-f]{{64}})\b", body) for ext in ("zip", "dmg")}
    files = {a["name"]: a for a in release["assets"]}
    for name, ext in ((f"Dormer-{shown(release)}.zip", "zip"), ("Dormer.zip", "zip"), ("Dormer.dmg", "dmg")):
        file = files.get(name)
        need(file and file.get("state") == "uploaded" and sums[ext], "a file or its checksum is missing")
        need(file.get("digest") == f"sha256:{sums[ext].group(1).lower()}", "a file does not match its checksum")
    return release, sums["zip"].group(1).lower()


def site_has(release):
    return json.loads((ROOT / "data/releases.json").read_text())[0]["build"] == release["tag_name"]


def build_site(release, patch, now):
    """One commit on top of the live site; False if it is already there."""
    run("git", "fetch", "-q", "origin", "main")
    run("git", "reset", "-q", "--hard", "origin/main")
    if site_has(release):
        return False
    if patch:
        need(run("git", "apply", "--3way", "--index", "-", data=patch, ok=True).returncode == 0, "the site changes no longer apply")
    tag = release["tag_name"]
    entry = {**release, "draft": False, "body": release["body"].replace(MARK, ""),
             "published_at": release.get("published_at") or now, "html_url": f"https://github.com/{REPO}/releases/tag/{tag}"}
    python = [sys.executable, "-B"]
    history = run(*python, "scripts/releases.py", data=json.dumps(entry).encode()).stdout
    (ROOT / "data/releases.json").write_bytes(history)
    redirects = ROOT / "docs/_redirects"
    lines = [x for x in redirects.read_text().splitlines() if not x.startswith("/download ")]
    redirects.write_text("\n".join(lines + [f"/download https://github.com/{REPO}/releases/download/{tag}/Dormer.dmg 302"]) + "\n")
    for script in ("notarisee.py", "build.py", "check_site.py"):
        run(*python, f"scripts/{script}")
    run("git", "add", "-A", "docs", "data", "source", "scripts", "README.md", "README.fr.md")
    need(run("git", "grep", "--cached", "-qE", r"^(<<<<<<<|>>>>>>>) ", "--", "docs", "data", "source", "scripts", ok=True).returncode == 1, "conflict left in the site")
    run("git", *BOT, "commit", "-qm", f"Dormer {shown(release)}: changelog and checksum")
    return True


def prepare_tap(folder, release, checksum, key):
    """A commit in a fresh clone of the tap; returns the clone and the environment that can push it."""
    need(key, "TAP_KEY is missing")
    secret, hosts = folder / "key", folder / "hosts"
    secret.touch(mode=stat.S_IRUSR | stat.S_IWUSR)
    secret.write_text(key.strip() + "\n")
    hosts.write_text("".join(f"github.com {k}\n" for k in json.loads(api("meta"))["ssh_keys"]))
    env = {**os.environ, "GIT_SSH_COMMAND": f"ssh -i {secret} -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile={hosts}"}
    tap = folder / "tap"
    run("git", "clone", "-q", "--depth", "1", os.environ.get("RELEASE_TAP", TAP), tap, env=env)
    cask = tap / "Casks/dormer.rb"
    text = cask.read_text()
    for field, value in (("version", f"{shown(release)},{number(release)}"), ("sha256", checksum)):
        text, count = re.subn(rf'(?m)^  {field} ".*"$', f'  {field} "{value}"', text)
        need(count == 1, "unexpected cask")
    if text != cask.read_text():
        cask.write_text(text)
        run("git", *BOT, "commit", "-qam", f"Dormer {shown(release)}", cwd=tap)
    return tap, env


def push(*options, cwd=ROOT, env=None):
    return run("git", "push", "-q", *options, "origin", "HEAD:main", cwd=cwd, env=env, ok=True).returncode == 0


def publish_release(release):
    for asset in release["assets"]:
        if asset["name"] == PATCH:
            try:
                api(f"repos/{REPO}/releases/assets/{asset['id']}", "DELETE")
            except Stop:  # already gone, its answer was lost
                left = json.loads(api(f"repos/{REPO}/releases/{release['id']}"))["assets"]
                need(all(a["name"] != PATCH for a in left), "site.patch is still there")
            release["assets"].remove(asset)
            break
    body = release["body"].replace(MARK, "").rstrip()
    done = json.loads(api(f"repos/{REPO}/releases/{release['id']}", "PATCH", {"draft": False, "make_latest": "true", "body": body}))
    need(not done["draft"] and done["tag_name"] == release["tag_name"], "the release is still a draft")


def main(mode, key):
    need(mode in ("check", "publish") and re.fullmatch(r"[0-9a-f]{16}", key), "check|publish <key>")
    tap_key = os.environ.pop("TAP_KEY", "")
    everything = releases()
    release, checksum = choose(everything, key)
    need(mode == "publish" or release["draft"], "this version is already online")
    asset = next((a for a in release["assets"] if a["name"] == PATCH), None)
    patch = retry(lambda: api(f"repos/{REPO}/releases/assets/{asset['id']}", accept="application/octet-stream")) if asset else None
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with tempfile.TemporaryDirectory() as folder:
        tap, env = prepare_tap(Path(folder), release, checksum, tap_key)
        need(push("--dry-run", cwd=tap, env=env), "the tap refuses the key")
        # The site changes every day: start again from the live one if somebody pushed in between
        for _ in range(4):
            changed = build_site(release, patch, now)
            if not changed or push(*(["--dry-run"] if mode == "check" else [])):
                break
            time.sleep(PAUSE)
        else:
            raise Stop("the site refuses the push")
        if mode == "check":
            print("Ready: nothing was published.")
            return
        print("Site: done")
        if release["draft"]:
            try:
                retry(lambda: publish_release(release))
            except Stop:
                # Never a site that announces a version nobody can download
                if changed:
                    run("git", *BOT, "revert", "--no-edit", "HEAD")
                    run("git", *BOT, "commit", "-q", "--amend", "-m", "Undo the changelog")
                    print("Site: " + ("put back" if push() else "NOT put back, /download is broken"))
                raise
        print("Release: done")
        need(any(push(cwd=tap, env=env) or time.sleep(PAUSE) for _ in range(3)), "online, but the tap was not updated")
        print("Homebrew: done")
    latest = json.loads(retry(lambda: api(f"repos/{REPO}/releases/latest")))["tag_name"]
    need(latest == release["tag_name"], "online, but it is not the latest release")
    for old in everything:
        if not old["draft"] and old["id"] != release["id"]:
            retry(lambda: api(f"repos/{REPO}/releases/{old['id']}", "PATCH", {"draft": True}))
    print("Older versions: hidden")
    if changed and "RELEASE_TAP" not in os.environ:
        run(sys.executable, "-B", "scripts/indexnow.py", "--base", "HEAD~1", "--send", ok=True)


if __name__ == "__main__":
    try:
        main(*sys.argv[1:3]) if len(sys.argv) == 3 else main("", "")
    except Stop as why:
        sys.exit(f"Stopped: {why}")
