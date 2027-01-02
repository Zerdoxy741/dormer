#!/usr/bin/env python3
"""python3 scripts/test_scheduled_release.py: scheduled_release.py on copies, with a pretend GitHub. Nothing goes online."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Pretend gh: one JSON file. FAIL holds "METHOD path" pieces that must fail.
GH = '''#!/usr/bin/env python3
import json, os, sys
a = sys.argv[2:]; method = a[a.index("-X") + 1]; path = [x for x in a if x == "meta" or x.startswith("repos/")][0].split("?")[0]
f = os.environ["FAKE"]; db = json.load(open(f)); db["calls"].append(method + " " + path)
def save(): json.dump(db, open(f, "w"))
save()
if any(x and x in method + " " + path for x in os.environ.get("FAIL", "").split("|")): sys.exit("boom")
tail = path.split("/releases")[-1].strip("/")
if path == "meta": out = {"ssh_keys": ["ssh-ed25519 AAAA"]}
elif "assets/" in tail and method == "GET": sys.stdout.write(db["patch"]); sys.exit()
elif "assets/" in tail:
    for r in db["releases"]: r["assets"] = [x for x in r["assets"] if str(x["id"]) != tail.split("/")[1]]
    save(); sys.exit()
elif tail == "latest": out = [r for r in db["releases"] if r.get("latest")][0]
elif tail:
    out = [r for r in db["releases"] if str(r["id"]) == tail][0]
    if method == "PATCH":
        body = json.load(sys.stdin)
        if body.pop("make_latest", ""):
            for r in db["releases"]: r["latest"] = r is out
        out.update(body); save()
else: out = db["releases"]
print(json.dumps(out))
'''
NUL = "0" * 64


def git(*args, cwd):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def release(i, tag, name, draft, scheduled=False, patch=False):
    body = f"- **{name}**\n- Essai\n<!-- verify -->\nSHA-256 de Dormer.zip : `{'a' * 64}`\nVirusTotal : https://www.virustotal.com/gui/file/{'a' * 64}\nSHA-256 de Dormer.dmg : `{'b' * 64}`\n<!-- notarisee -->"
    files = [(f"{name.replace(' ', '-')}.zip", "a"), ("Dormer.zip", "a"), ("Dormer.dmg", "b")]
    assets = [{"id": i * 10 + n, "name": f, "state": "uploaded", "digest": "sha256:" + c * 64} for n, (f, c) in enumerate(files)]
    if patch:
        assets.append({"id": i * 10 + 9, "name": "site.patch", "state": "uploaded", "digest": "sha256:" + NUL})
    return {"id": i, "tag_name": tag, "name": name, "draft": draft, "prerelease": False, "latest": not draft, "published_at": None if draft else "2026-12-29T16:37:00Z",
            "body": body + ("\n<!-- scheduled -->" if scheduled else ""), "assets": assets}


class World:
    def __init__(self, folder, real=False):
        self.dir = Path(folder)
        self.site, self.tap = self.dir / "site.git", self.dir / "tap.git"
        for bare in (self.site, self.tap):
            git("init", "-q", "--bare", "-b", "main", bare, cwd=self.dir)
        seed = self.dir / "seed"
        shutil.copytree(ROOT, seed, ignore=shutil.ignore_patterns(".git", "layoutlens_output", *([] if real else ["*.mp4", "*.webp", "*.jpg", "*.png"])))
        if not real:  # the real build is run once, in real()
            for script in ("build.py", "check_site.py"):
                (seed / "scripts" / script).write_text("")
        git("init", "-q", "-b", "main", cwd=seed); git("add", "-A", "-f", cwd=seed); git("commit", "-qm", "seed", cwd=seed)
        git("push", "-q", self.site, "main", cwd=seed)
        cask = self.dir / "cask"; (cask / "Casks").mkdir(parents=True)
        (cask / "Casks/dormer.rb").write_text(f'cask "dormer" do\n  version "1.3,50"\n  sha256 "{NUL}"\n\nend\n')
        git("init", "-q", "-b", "main", cwd=cask); git("add", "-A", cwd=cask); git("commit", "-qm", "seed", cwd=cask); git("push", "-q", self.tap, "main", cwd=cask)
        (seed / "source/app/Stats.swift").write_text("// new\n")
        patch = git("diff", "--binary", cwd=seed)
        self.db = self.dir / "db.json"
        self.save({"patch": patch, "calls": [], "releases": [release(5, "v50", "Dormer 1.3", False), release(4, "v49", "Dormer 1.2.1", True), release(6, "v51", "Dormer 9.9", True, True, True)]})
        (self.dir / "bin").mkdir(); gh = self.dir / "bin/gh"; gh.write_text(GH); gh.chmod(0o755)
        self.work = 0

    def load(self): return json.loads(self.db.read_text())
    def save(self, db): self.db.write_text(json.dumps(db))
    def heads(self): return [git("rev-parse", "main", cwd=x).strip() for x in (self.site, self.tap)]
    def show(self, repo, path): return git("show", f"main:{path}", cwd=repo)

    def go(self, mode, name="v51 9.9", fail="", **env):
        self.work += 1
        work = self.dir / f"work{self.work}"
        git("clone", "-q", "--depth", "1", f"file://{self.site}", work, cwd=self.dir)
        key = hashlib.sha256(name.encode()).hexdigest()[:16]
        p = subprocess.run([sys.executable, "-I", work / "scripts/scheduled_release.py", mode, key], capture_output=True, text=True,
                           env={**os.environ, "PATH": f"{self.dir}/bin:{os.environ['PATH']}", "FAKE": str(self.db), "FAIL": fail, "RELEASE_TAP": str(self.tap), "RELEASE_PAUSE": "0", "TAP_KEY": "secret", **env})
        assert "9.9" not in p.stdout + p.stderr and "v51" not in p.stdout + p.stderr, p.stdout + p.stderr
        return p.returncode, p.stdout + p.stderr


def refusals(w):
    before = w.heads(), w.load()["releases"]
    code, out = w.go("check"); assert code == 0 and "Ready" in out, out
    for name in ("v50 1.3", "v49 1.2.1", "v52 9.9"):  # online, hidden, unknown
        code, out = w.go("check", name); assert code, name
    code, out = w.go("check", TAP_KEY=""); assert code and "TAP_KEY" in out, out
    original = w.load()
    for change in (lambda r: r["assets"][1].update(digest="sha256:" + NUL), lambda r: r["assets"].pop(2), lambda r: r.update(prerelease=True),
                   lambda r: r.update(body=r["body"].replace("<!-- scheduled -->", "")), lambda r: r.update(body=r["body"].replace("notarisee", "x"))):
        db = json.loads(json.dumps(original)); change(db["releases"][2]); w.save(db)
        code, out = w.go("publish"); assert code, out
    db = json.loads(json.dumps(original)); db["releases"].append(release(9, "v60", "Dormer 10", False)); w.save(db)
    code, out = w.go("publish"); assert code and "newer" in out, out
    db = json.loads(json.dumps(original)); db["patch"] = db["patch"].replace("-", "-zz"); w.save(db)
    code, out = w.go("publish"); assert code, out
    w.save(original)
    assert (w.heads(), w.load()["releases"]) == before, "a refusal changed something"


def published(w):
    db = w.load(); r = {x["tag_name"]: x for x in db["releases"]}
    assert not r["v51"]["draft"] and r["v51"]["latest"] and r["v50"]["draft"] and "scheduled" not in r["v51"]["body"]
    assert [a["name"] for a in r["v51"]["assets"]] == ["Dormer-9.9.zip", "Dormer.zip", "Dormer.dmg"]
    history = json.loads(w.show(w.site, "data/releases.json"))
    assert history[0]["version"] == "9.9" and history[1]["build"] == "v50" and history[0]["url"].endswith("/v51") and "scheduled" not in history[0]["notes"]
    assert "/download https://github.com/Zerdoxy741/dormer/releases/download/v51/Dormer.dmg 302" in w.show(w.site, "docs/_redirects")
    assert w.show(w.site, "source/app/Stats.swift") == "// new\n"
    cask = w.show(w.tap, "Casks/dormer.rb"); assert 'version "9.9,51"' in cask and f'sha256 "{"a" * 64}"' in cask


def success(w):
    code, out = w.go("publish"); assert code == 0, out
    published(w); before = w.heads()
    code, out = w.go("publish"); assert code == 0 and w.heads() == before, out  # again: nothing twice


def release_fails(w):
    site = w.show(w.site, "data/releases.json"), w.show(w.site, "docs/_redirects"), w.show(w.site, "source/app/Stats.swift")
    code, out = w.go("publish", fail="PATCH"); assert code and "put back" in out, out
    assert site == (w.show(w.site, "data/releases.json"), w.show(w.site, "docs/_redirects"), w.show(w.site, "source/app/Stats.swift"))
    assert w.load()["releases"][2]["draft"] and not w.load()["releases"][0]["draft"]


def latest_fails(w):
    code, out = w.go("publish", fail="/latest"); assert code, out
    assert not w.load()["releases"][0]["draft"], "the older version stays visible after a problem"
    code, out = w.go("publish"); assert code == 0, out
    published(w)


def locked_tap(w):
    hook = w.tap / "hooks/pre-receive"; hook.write_text("#!/bin/sh\nexit 1\n"); hook.chmod(0o755)
    code, out = w.go("publish"); assert code and "tap was not updated" in out, out
    hook.unlink()
    code, out = w.go("publish"); assert code == 0, out
    published(w)


def real(w):
    code, out = w.go("check"); assert code == 0, out
    code, out = w.go("publish"); assert code == 0, out
    published(w)
    assert "9.9" in w.show(w.site, "docs/changelog/index.html")


if __name__ == "__main__":
    tests = {f.__name__: f for f in (refusals, success, release_fails, latest_fails, locked_tap, real)}
    if len(sys.argv) > 1:
        with tempfile.TemporaryDirectory() as folder:
            tests[sys.argv[1]](World(folder, real=sys.argv[1] == "real"))
    else:
        jobs = {n: subprocess.Popen([sys.executable, "-B", __file__, n], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for n in tests}
        bad = [n for n, j in jobs.items() if (out := j.communicate()[0], j.returncode)[1] and not print(n, out[-1500:])]
        sys.exit(f"{len(bad)} failed: {bad}" if bad else print(f"{len(tests)} scenarios passed"))
