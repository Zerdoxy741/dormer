#!/usr/bin/env python3
"""Reprend les notes d'une version, déjà traduites dans l'app, pour la page des versions (data/i18n/<langue>.json).

    python3 scripts/release_notes_i18n.py 1.2 <dépôt de l'app>

Le français et l'anglais viennent de la publication GitHub (releases.py). Les autres langues sont rangées par ligne
française : une ligne changée dans les notes de l'app, et la page repasse en anglais dans ces langues. Relancer alors ce script.
La ligne « Version actuelle » de la page presse, qui contient le numéro, est préparée aussi.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import i18n  # noqa: E402
import i18n_seg as seg  # noqa: E402
import pages  # noqa: E402

version, app = sys.argv[1], Path(sys.argv[2])
# Le texte exact que release.sh publiera
published = subprocess.run([sys.executable, "-I", "tools/release-notes.py", version], cwd=app, check=True,
                           capture_output=True, text=True).stdout


def bare(lines):
    return [re.sub(r"^[-*]\s+", "", l.strip()) for l in lines if l.strip()]


# Page presse : la même phrase que pour la version en ligne, avec le nouveau numéro
press, _ = i18n.segments((pages.ROOT / "press/index.html").read_text(encoding="utf-8"), "press")
current = next(x for x in press.segs if "Current version:" in x.text)
online = re.search(r"</strong> ([\d.]+) ", current.text).group(1)


def press_id(v):
    return seg.seg_id(i18n.page_id("press"), current.kind, current.ctx, current.text.replace(f" {online} ", f" {v} "))


french = bare(pages._split_notes(published)[0])
for lang in i18n.NEW:
    lines = bare((app / f"Resources/ReleaseNotes/{version}/{lang}.md").read_text(encoding="utf-8").splitlines())
    if len(lines) != len(french):
        sys.exit(f"{lang} : {len(lines)} lignes au lieu de {len(french)}, rien d'écrit pour cette langue")
    path = i18n.DATA / f"{lang}.json"
    table = json.loads(path.read_text(encoding="utf-8"))
    for fr, text in zip(french, lines):
        if fr.startswith("**") != text.startswith("**"):
            sys.exit(f"{lang} : titres décalés à « {fr} »")
        table[seg.seg_id("releases", "note", version, fr)] = text
    table[press_id(version)] = table[press_id(online)].replace(f" {online} ", f" {version} ")
    path.write_text(json.dumps(table, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(f"{version} : {len(french)} lignes dans {len(i18n.NEW)} langues")
