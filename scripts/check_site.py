#!/usr/bin/env python3
"""Local checks of the generated site: hreflang (self-reference, reciprocity, x-default), canonical, <html lang>, sitemap, internal links."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "docs"
SITE = "https://dormernotch.com"
errors = []


def url_of(f: Path) -> str:
    rel = f.relative_to(ROOT).as_posix()
    return SITE + "/" + rel.removesuffix("index.html")


# pages en noindex (retour après achat) : ni canonical, ni hreflang, ni sitemap
pages = {url_of(f): f for f in ROOT.rglob("index.html") if '<meta name="robots" content="noindex">' not in f.read_text()}
alts = {}
for u, f in pages.items():
    s = f.read_text()
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', s)
    if not canon or canon.group(1) != u:
        errors.append(f"{u}: canonical {canon and canon.group(1)}")
    a = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"', s))
    alts[u] = a
    lang = re.search(r'<html lang="([^"]+)"', s).group(1)
    if a.get(lang) != u:
        errors.append(f"{u}: no self hreflang for {lang}")
    if "x-default" not in a:
        errors.append(f"{u}: no x-default")
    for l, h in a.items():
        if h not in pages:
            errors.append(f"{u}: hreflang {l} -> {h} does not exist")
for u, a in alts.items():
    for l, h in a.items():
        if l != "x-default" and h in alts and alts[h] != a:
            errors.append(f"{u}: alternates differ from {h}")
sm = Path(ROOT / "sitemap.xml").read_text()
locs = set(re.findall(r"<loc>([^<]+)</loc>", sm))
for u in pages:
    if u not in locs:
        errors.append(f"{u}: missing from sitemap")
for u in locs - set(pages):
    errors.append(f"sitemap: {u} has no file")
# robots read the same date in the page as in the sitemap
lastmod = dict(re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", sm))
for u, f in pages.items():
    seen = set(re.findall(r'"dateModified": "([^"]+)"', f.read_text()))
    if seen != {lastmod.get(u)}:
        errors.append(f"{u}: dateModified {sorted(seen)}, sitemap {lastmod.get(u)}")
for u, f in pages.items():
    for h in re.findall(r'href="(/[^"#?]*)', f.read_text()):
        p = ROOT / h.lstrip("/")
        if h != "/download" and not (p.exists() or (p / "index.html").exists()):
            errors.append(f"{u}: broken link {h}")
# Boutons d'achat : chacun dit à Polar sa page, son endroit et sa langue. Sur /return/, aucun lien de paiement dans la
# page (onze langues cachées, que les robots suivaient toutes) : le script pose celui du bouton affiché.
BUY = "https://buy.polar.sh/"
for f in ROOT.rglob("*.html"):
    s, rel = f.read_text(), f.relative_to(ROOT).as_posix()
    if rel == "return/index.html":
        if re.search(r'="' + re.escape(BUY), s):
            errors.append(f"/{rel}: lien de paiement écrit dans la page")
        continue
    for h in re.findall(r'<a [^>]*href="(' + re.escape(BUY) + r'[^"]*)"', s):
        if not all(re.search(rf"[?;]{k}=[a-z-]+(&amp;|$)", h) for k in ("utm_source", "utm_medium", "utm_content")):
            errors.append(f"/{rel}: bouton d'achat sans étiquette")
    if s.count(BUY) != len(re.findall(r'<a [^>]*href="' + re.escape(BUY), s)):  # données pour Google, scripts
        errors.append(f"/{rel}: lien de paiement caché, hors d'un bouton")
print(f"{len(pages)} pages, {len(locs)} sitemap URLs")
print("\n".join(sorted(set(errors))) or "OK")
sys.exit(1 if errors else 0)
