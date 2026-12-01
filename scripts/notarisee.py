#!/usr/bin/env python3
"""Textes du site propres aux versions notarisées : image disque, plus d'avertissement à l'ouverture.

Lancé par release.sh à la publication notarisée, avant build.py. Peut être relancé sans effet.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def both(en, fr):
    return f'<span lang="en">{en}</span><span lang="fr">{fr}</span>'


CHANGES = [
    ("docs/index.html",
     both("Your download has started. Dormer.zip will be in your Downloads folder in a few seconds, then follow these three steps.",
          "Ton téléchargement a commencé. Dormer.zip sera dans ton dossier Téléchargements dans quelques secondes, puis suis ces trois étapes."),
     both("Your download has started. Dormer.dmg will be in your Downloads folder in a few seconds, then follow these three steps.",
          "Ton téléchargement a commencé. Dormer.dmg sera dans ton dossier Téléchargements dans quelques secondes, puis suis ces trois étapes.")),
    ("docs/index.html",
     both("Download &amp; unzip", "Télécharge et décompresse") + "</h3><p>"
     + both("Drag <b>Dormer.app</b> into your Applications folder.", "Glisse <b>Dormer.app</b> dans le dossier Applications."),
     both("Download &amp; open", "Télécharge et ouvre") + "</h3><p>"
     + both("Open <b>Dormer.dmg</b>, then drag <b>Dormer</b> onto the Applications folder.",
            "Ouvre <b>Dormer.dmg</b>, puis glisse <b>Dormer</b> sur le dossier Applications.")),
    ("docs/index.html",
     both("Open it once", "Ouvre-le une fois") + "</h3><p>"
     + both("Dormer is made by one independent developer and isn't on the App Store or notarized by Apple yet, so macOS asks first. Open it once, then go to System Settings › Privacy &amp; Security and click <b>Open Anyway</b>. <a href=\"/changelog/\">Check your download</a> if you like.",
            "Dormer est fait par un développeur indépendant et n'est pas encore sur l'App Store ni notarisé par Apple, macOS demande donc d'abord. Ouvre-le une fois, puis va dans Réglages Système › Confidentialité et sécurité et clique sur <b>Ouvrir quand même</b>. Tu peux aussi <a href=\"/fr/versions/\">vérifier ton téléchargement</a>."),
     both("Open it", "Ouvre-le") + "</h3><p>"
     + both("Dormer is made by one independent developer and notarized by Apple. If macOS asks to confirm, click <b>Open</b>. <a href=\"/changelog/\">Check your download</a> if you like.",
            "Dormer est fait par un développeur indépendant et notarisé par Apple. Si macOS demande de confirmer, clique sur <b>Ouvrir</b>. Tu peux aussi <a href=\"/fr/versions/\">vérifier ton téléchargement</a>.")),
    ("docs/llms.txt",
     "It is downloaded from GitHub or with Homebrew (`brew install --cask zerdoxy741/dormer/dormer`). It is signed but not notarized by Apple, so macOS shows a warning on first launch; the versions page explains how to check the download.",
     "It is downloaded as a disk image from https://dormernotch.com/download or installed with Homebrew (`brew install --cask zerdoxy741/dormer/dormer`). It is signed and notarized by Apple; the versions page explains how to check the download."),
    ("scripts/pages.py",
     "<p>Dormer n'est pas notarisé par Apple : c'est pour ça que macOS affiche un avertissement à la première ouverture. Voici comment vérifier que ton fichier vient bien de son créateur et n'a pas été modifié.</p>",
     "<p>Dormer est signé et notarisé par Apple. Voici comment vérifier que ton fichier vient bien de son créateur et n'a pas été modifié.</p>"),
    ("scripts/pages.py",
     "<p>Dans le Terminal, dans le dossier où se trouve le fichier :</p>\n<pre>shasum -a 256 Dormer.zip</pre>",
     "<p>Dans le Terminal, dans le dossier où se trouve le fichier :</p>\n<pre>shasum -a 256 Dormer.dmg</pre>"),
    ("scripts/pages.py",
     """<h3>2. Le certificat de signature</h3>
<p>Toutes les versions sont signées avec le même certificat, <strong>{CERT_NAME}</strong>. Son empreinte SHA-256 :</p>
<p><code>{CERT_SHA256}</code></p>
<p>Pour la comparer :</p>
<pre>codesign -d --extract-certificates=/tmp/dormer /Applications/Dormer.app
openssl x509 -inform der -in /tmp/dormer0 -noout -fingerprint -sha256</pre>
<p>Dormer fait lui-même cette vérification à chaque mise à jour : il refuse toute nouvelle version qui n'est pas signée avec ce certificat.</p>""",
     """<h3>2. La signature et la notarisation</h3>
<p>Dormer est signé avec un certificat « Developer ID » d'Apple (équipe <strong>Y7327TVJK6</strong>) et notarisé. Pour le vérifier :</p>
<pre>spctl --assess --type execute --verbose=2 /Applications/Dormer.app
codesign -dv --verbose=2 /Applications/Dormer.app</pre>
<p>La première commande doit répondre « accepted » avec « Notarized Developer ID ». Dormer refuse toute mise à jour qui n'est pas signée par cette équipe ou par le certificat de l'app installée.</p>"""),
    ("scripts/pages.py",
     "<p>Homebrew vérifie l'empreinte du fichier pour toi. L'avertissement de macOS apparaît quand même à la première ouverture.</p>",
     "<p>Homebrew vérifie l'empreinte du fichier pour toi.</p>"),
    ("scripts/pages.py",
     "<p>Dormer isn't notarized by Apple: that's why macOS shows a warning the first time you open it. Here's how to check that your file comes from its creator and hasn't been changed.</p>",
     "<p>Dormer is signed and notarized by Apple. Here's how to check that your file comes from its creator and hasn't been changed.</p>"),
    ("scripts/pages.py",
     "<p>In Terminal, in the folder that holds the file:</p>\n<pre>shasum -a 256 Dormer.zip</pre>",
     "<p>In Terminal, in the folder that holds the file:</p>\n<pre>shasum -a 256 Dormer.dmg</pre>"),
    ("scripts/pages.py",
     """<h3>2. The signing certificate</h3>
<p>Every version is signed with the same certificate, <strong>{CERT_NAME}</strong>. Its SHA-256 fingerprint:</p>
<p><code>{CERT_SHA256}</code></p>
<p>To compare it:</p>
<pre>codesign -d --extract-certificates=/tmp/dormer /Applications/Dormer.app
openssl x509 -inform der -in /tmp/dormer0 -noout -fingerprint -sha256</pre>
<p>Dormer runs this check itself on every update: it refuses any new version not signed with this certificate.</p>""",
     """<h3>2. Signature and notarization</h3>
<p>Dormer is signed with an Apple "Developer ID" certificate (team <strong>Y7327TVJK6</strong>) and notarized. To check:</p>
<pre>spctl --assess --type execute --verbose=2 /Applications/Dormer.app
codesign -dv --verbose=2 /Applications/Dormer.app</pre>
<p>The first command must answer "accepted" with "Notarized Developer ID". Dormer refuses any update not signed by this team or by the installed app's certificate.</p>"""),
    ("scripts/pages.py",
     "<p>Homebrew checks the file's fingerprint for you. macOS still shows its warning the first time you open it.</p>",
     "<p>Homebrew checks the file's fingerprint for you.</p>"),
    ('scripts/blog/mac-volume-mixer.html',
     '<li><strong>Open it the first time.</strong> Dormer is made by an independent developer and is not notarized by Apple yet, so macOS asks first. Drag Dormer to Applications, open it once, then go to System Settings &gt; Privacy &amp; Security and click Open Anyway. Accept the permissions Dormer asks for as they come.</li>',
     '<li><strong>Open it the first time.</strong> Dormer is notarized by Apple. Drag Dormer to Applications and open it; if macOS asks to confirm, click Open. Accept the permissions Dormer asks for as they come.</li>'),
    ('docs/llms.txt',
     '- [Latest release on GitHub](https://github.com/Zerdoxy741/dormer/releases/latest): Dormer.zip',
     '- [Download Dormer](https://dormernotch.com/download): Dormer.dmg, signed and notarized by Apple'),
    ('README.md',
     '<a href="https://github.com/Zerdoxy741/dormer/releases/latest"><img',
     '<a href="https://dormernotch.com/download"><img'),
    ("README.md",
     "1. **[Download the latest version](https://github.com/Zerdoxy741/dormer/releases/latest)** (`Dormer-….zip`), unzip it and drag **Dormer.app** into **Applications**.\n2. Open Dormer. It isn't on the App Store, so macOS blocks it the first time: go to **System Settings › Privacy & Security** and click **Open Anyway**. If the button isn't there, run this in Terminal, then open Dormer again:\n   ```bash\n   xattr -dr com.apple.quarantine /Applications/Dormer.app\n   ```\n",
     "1. **[Download Dormer](https://dormernotch.com/download)** (`Dormer.dmg`), open it and drag **Dormer** onto **Applications**.\n2. Open Dormer. It's notarized by Apple: if macOS asks to confirm, click **Open**.\n"),
    ("README.md",
     '1. [Télécharge la dernière version](https://github.com/Zerdoxy741/dormer/releases/latest), décompresse et glisse **Dormer.app** dans **Applications**.\n2. Ouvre Dormer. macOS le bloque la première fois : **Réglages Système › Confidentialité et sécurité › Ouvrir quand même**. Sinon, colle ceci dans Terminal puis rouvre Dormer :\n   ```bash\n   xattr -dr com.apple.quarantine /Applications/Dormer.app\n   ```\n',
     "1. [Télécharge Dormer](https://dormernotch.com/download) (`Dormer.dmg`), ouvre l'image et glisse **Dormer** sur **Applications**.\n2. Ouvre Dormer. Il est notarisé par Apple : si macOS demande de confirmer, clique sur **Ouvrir**.\n"),
]


def main():
    for name, old, new in CHANGES:
        path = ROOT / name
        text = path.read_text(encoding="utf-8")
        if new in text:
            continue
        if text.count(old) != 1:
            raise SystemExit(f"❌ Texte introuvable dans {name} : {old[:70]}")
        path.write_text(text.replace(old, new), encoding="utf-8")
    print("Textes de la version notarisée appliqués")


if __name__ == "__main__":
    main()
