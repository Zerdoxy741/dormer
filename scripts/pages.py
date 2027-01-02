"""Pages Confidentialité, Mentions légales, Conditions d'utilisation et Versions (FR et EN), générées par build.py.

Le texte se modifie ici ; les fichiers de docs/ sont réécrits à chaque `python3 scripts/build.py`.
Le journal des versions vient de data/releases.json (mis à jour par release.sh dans le dépôt de l'app).
"""
import html
import json
import i18n
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "docs"
SITE = "https://dormernotch.com"
UPDATED = {"en": "Updated November 26, 2026", "fr": "Mis à jour le 26 novembre 2026"}
UPDATED_PRIVACY = {"en": "Updated January 1, 2027", "fr": "Mis à jour le 1er janvier 2027"}
UPDATED_TERMS = {"en": "Updated December 23, 2026", "fr": "Mis à jour le 23 décembre 2026"}
CHANGELOG_CSS = ".rel .sum code{color:var(--ink);display:block;width:fit-content;max-width:100%;box-sizing:border-box;margin-top:4px;user-select:all}"
PRESS_CSS = """.shots{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:16px;margin-top:16px}
.shots figure{margin:0}.shots img{width:100%;height:auto;border-radius:10px;border:1px solid var(--line);display:block}
.shots figcaption{font-size:14px;margin-top:6px;color:var(--faint)}
.facts{list-style:none;margin:10px 0 0!important}.facts li{margin-top:8px}
"""
UPDATED_PRESS = {"en": "Updated December 20, 2026", "fr": "Mis à jour le 20 décembre 2026"}
UPDATED_LEGAL = {"en": "Updated December 8, 2026", "fr": "Mis à jour le 8 décembre 2026"}
CONTACT = '<a href="mailto:info@dormernotch.com">info@dormernotch.com</a>'
# Polices hébergées sur le site (docs/fonts/), déclarées en ligne : rien ne bloque l'affichage.
FONT_HEAD = ('<link rel="preload" href="/fonts/young-serif-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>\n'
             '<link rel="preload" href="/fonts/figtree-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>\n'
             '<link rel="preload" href="/fonts/figtree-latin-600-normal.woff2" as="font" type="font/woff2" crossorigin>\n'
             '<style>' + (Path(__file__).resolve().parent / "fonts.css").read_text().strip() + '</style>')
CERT_SHA256 = "01:19:CA:20:48:E5:6E:A9:2A:A3:A7:BF:A0:16:26:B9:9C:23:57:00:12:7B:69:78:B7:00:5A:7C:EC:6F:76:8C"
CERT_NAME = "Notchy Local Signing"
BREW = "brew install --cask zerdoxy741/dormer/dormer"
SOURCE = "https://github.com/Zerdoxy741/dormer/tree/main/source"
LICENSE_URL = "https://github.com/Zerdoxy741/dormer/blob/main/LICENSE"
_PRO = json.loads((ROOT.parent / "data" / "prices.json").read_text())["apps"]["Dormer"]
REGULAR = {"en": f"€{_PRO['regular']:.2f}".replace(".00", ""), "fr": f"{_PRO['regular']:.2f}".replace(".00", "").replace(".", ",") + "\u00a0€"} if _PRO.get("regular") else None
PRICE = {"en": f"€{_PRO['lifetime']:.2f}".replace(".00", ""), "fr": f"{_PRO['lifetime']:.2f}".replace(".00", "").replace(".", ",") + "\u00a0€"}
PRICE_NOTE = ({"en": f" VAT included (launch price, then {REGULAR['en']})", "fr": f" TVA comprise (prix de lancement, puis {REGULAR['fr']})"}
              if REGULAR else {"en": " VAT included", "fr": " TVA comprise"})

PATHS = {
    "privacy": {"en": "/privacy/", "fr": "/fr/confidentialite/"},
    "legal": {"en": "/legal/", "fr": "/fr/mentions-legales/"},
    "terms": {"en": "/terms/", "fr": "/fr/conditions/"},
    "changelog": {"en": "/changelog/", "fr": "/fr/versions/"},
    "press": {"en": "/press/", "fr": "/fr/presse/"},
}
# La page presse n'est pas ajoutée au pied des autres pages : leurs textes (et leurs traductions) ne changent pas.
FOOTER_KEYS = ("privacy", "legal", "terms", "changelog")

LABELS = {
    "privacy": {"en": "Privacy", "fr": "Confidentialité"},
    "legal": {"en": "Legal notice", "fr": "Mentions légales"},
    "terms": {"en": "Terms of use", "fr": "Conditions d'utilisation"},
    "changelog": {"en": "Versions", "fr": "Versions"},
    "press": {"en": "Press kit", "fr": "Espace presse"},
}


def _css() -> str:
    src = (ROOT / "fr" / "compare" / "index.html").read_text()
    base = src[src.index(":root{"):src.index("/* the matrix */")]
    foot = src[src.index("footer{"):src.index("@media")]
    return base + foot + """.doc h2{margin-top:44px}.doc h2:first-child{margin-top:0}.doc h3{font-size:18px;font-weight:600;margin-top:22px}
.doc p,.doc li{color:var(--mist);max-width:68ch}.doc p+p{margin-top:12px}.doc ul{margin:10px 0 0 22px}.doc li{margin-top:6px}
.doc strong{color:var(--ink);font-weight:600}.doc a{text-decoration:underline;text-underline-offset:3px}.doc a:hover{color:var(--ink)}
.doc code{font-size:14px;background:rgba(243,234,216,.08);border-radius:6px;padding:2px 6px;word-break:break-all}
.doc pre{background:rgba(243,234,216,.06);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin-top:10px;overflow-x:auto;font-size:14px;color:var(--ink)}
.updated{color:var(--faint);font-size:14px;margin-top:14px}
.rel{border-top:1px solid var(--line);padding-top:22px;margin-top:26px}.rel:first-of-type{border-top:0;margin-top:0;padding-top:0}
.rel h3{margin-top:0;font-family:var(--serif);font-weight:400;font-size:24px}.rel .when{color:var(--faint);font-size:14px;margin-top:2px}
.rel h4{margin:18px 0 6px;font-size:16px;font-weight:600;color:var(--lamp)}
.rel .sum{color:var(--faint);font-size:13.5px;margin-top:10px}
@media (max-width:640px){header{padding-top:56px}.wrap{padding:0 18px}.brand span{display:none}nav .wrap{gap:12px}}
"""


SAME_AS = ["https://github.com/Zerdoxy741/dormer", "https://github.com/Zerdoxy741/homebrew-dormer"]  # profiles that really exist
ORG = {"@type": "Organization", "name": "Dormer", "url": SITE + "/", "logo": SITE + "/icon.png", "sameAs": SAME_AS,
       "email": "info@dormernotch.com"}


def og_tags(title: str, desc: str, url: str, locale: str) -> str:
    """Link-preview tags (the same title and description as the page, so the translations are reused)."""
    # og:title / og:description are left out on purpose: link previews fall back to <title> and the description, and
    # new og texts would each need a translation in the 9 other languages (data/i18n).
    return (f'<meta property="og:image" content="{SITE}/banner.png?v=3">\n<meta property="og:url" content="{url}">\n'
            f'<meta property="og:type" content="website">\n<meta property="og:site_name" content="Dormer">\n'
            f'<meta property="og:locale" content="{locale}">\n<meta name="twitter:card" content="summary_large_image">')


def ld_page(name: str, desc: str, url: str, lang: str, kind: str = "WebPage", **more) -> str:
    """Données structurées d'une page ; i18n._ld traduit name, description, url et inLanguage."""
    d = {"@context": "https://schema.org", "@type": kind, "name": name, "description": desc, "url": url, "inLanguage": lang,
         "isPartOf": {"@type": "WebSite", "name": "Dormer", "url": SITE + "/"}, "publisher": ORG, **more}
    return f'<script type="application/ld+json">{json.dumps(d, ensure_ascii=False)}</script>'


def _page(key: str, lang: str, title: str, desc: str, h1: str, lead: str, body: str) -> str:
    other = "fr" if lang == "en" else "en"
    home = "/" if lang == "en" else "/fr/"
    p = PATHS[key]
    if len(title) <= 51:  # « · Dormer » seulement s'il tient dans les 60 caractères
        title += " · Dormer"
    footer = "".join(f'\n  <a href="{PATHS[k][lang]}">{LABELS[k][lang]}</a>' for k in FOOTER_KEYS if k != key)
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title, quote=False)}</title>
<meta name="description" content="{html.escape(desc)}">
<meta name="theme-color" content="#1b2147">
<link rel="icon" href="/favicon.ico?v=3" sizes="48x48">
<link rel="icon" href="/favicon-96.png?v=3" type="image/png" sizes="96x96">
<link rel="icon" href="/logo.svg?v=3" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png?v=3">
<link rel="canonical" href="{SITE}{p[lang]}">
{i18n.alternates(key)}
{og_tags(title, desc, SITE + p[lang], "fr_FR" if lang == "fr" else "en_US")}
{ld_page(title, desc, SITE + p[lang], lang)}
{FONT_HEAD}
<style>
{_css()}{PRESS_CSS if key == "press" else CHANGELOG_CSS if key == "changelog" else ""}</style>
</head>
<body>
<nav><div class="wrap">
  <a class="brand" href="{home}" aria-label="Dormer"><img src="/icon-64.png?v=2" alt="Dormer" width="32" height="32"><span>Dormer</span></a>
  <span class="sp"></span>
  {i18n.menu(key, lang)}
  <a class="navlink" href="{home}">{"Home" if lang == "en" else "Accueil"}</a>
</div></nav>
<header><div class="wrap narrow">
  <h1>{h1}</h1>
  <p class="lead">{lead}</p>
  <p class="updated">{(UPDATED_PRIVACY if key == "privacy" else UPDATED_TERMS if key == "terms" else UPDATED_LEGAL if key == "legal" else UPDATED_PRESS if key == "press" else UPDATED)[lang]}</p>
</div></header>
<main class="wrap narrow doc">
<section>
{body}
</section>
</main>
<footer><div class="wrap">
  <span>© 2026 Dormer</span>
  <a href="{home}">{"Back to Dormer" if lang == "en" else "Retour à Dormer"}</a>{footer}
  <a href="https://github.com/Zerdoxy741/dormer">GitHub</a>
</div></footer>
</body>
</html>
"""


# ---------------------------------------------------------------- Confidentialité

PRIVACY = {
"fr": f"""<h2>L'essentiel</h2>
<p>Pour toute question sur tes données : {CONTACT}.</p>
<p>Dormer n'a pas de compte et pas de publicité. Il ne te suit pas : chaque installation est <a href="#statistiques">comptée une seule fois</a>, sans identifiant. Seulement si tu es d'accord, il envoie aussi d'autres compteurs anonymes (« une mise à jour de plus », « un Mac de plus a utilisé Dormer aujourd'hui »), que tu peux couper à tout moment. Presque tout reste sur ton Mac. Quand une fonction a besoin d'Internet, elle n'envoie que le strict nécessaire. La <a href="#internet">liste complète</a> est plus bas.</p>

<h2>Les autorisations demandées</h2>
<p>macOS te demande chaque autorisation au moment où une fonction en a besoin. Tu peux en refuser : seules les fonctions concernées ne marcheront pas.</p>
<ul>
<li><strong>Accessibilité :</strong> pour afficher le volume et la luminosité dans la notch à la place des fenêtres de macOS, montrer tes notifications, suivre les appels et ChatGPT, ranger tes fenêtres, faire marcher le sélecteur de fenêtres et proposer des actions sur le texte que tu sélectionnes. Dormer n'enregistre pas ce que tu tapes ; le sélecteur ne lit les touches que lorsqu'il est affiché. Elle sert aussi à voir quand Gemini ou Perplexity répond dans ton navigateur : Dormer ne lit que l'adresse de l'onglet (ou le titre de la fenêtre) et les libellés des boutons, pas la page. À partir de la version 1.3, si tu allumes les sons de clavier, Dormer remarque chaque appui pour jouer un son. Il n'en garde rien et n'envoie rien.</li>
<li><strong>Son du Mac :</strong> pour animer l'égaliseur au rythme de la musique. Le son est analysé en direct, rien n'est enregistré, sauf pendant les notes de réunion que tu lances toi-même (Dormer Pro).</li>
<li><strong>Musique et Spotify :</strong> pour afficher et contrôler le morceau en cours.</li>
<li><strong>Calendrier et Rappels :</strong> pour tes prochains événements et pour reporter un rappel depuis la notch. Rien ne quitte ton Mac.</li>
<li><strong>Micro (facultatif) :</strong> pour Shazam, quelques secondes quand tu le demandes, et pour la dictée et les notes de réunion (Dormer Pro) pendant que tu enregistres. La parole est transcrite sur ton Mac, rien n'est envoyé.</li>
<li><strong>Reconnaissance vocale (facultatif) :</strong> pour la dictée et les notes de réunion, faites sur ton Mac.</li>
<li><strong>Automatisation (facultatif) :</strong> pour envoyer une réponse dans Messages et pour lire et contrôler la musique d'un navigateur. À partir de la version 1.3, aussi pour chercher dans tes onglets ouverts depuis la palette de commandes. Leur liste reste sur ton Mac.</li>
<li><strong>Position (facultatif) :</strong> pour la météo et les horaires de prière, arrondie à environ 1 km. Les horaires sont calculés sur ton Mac.</li>
<li><strong>Caméra (facultatif) :</strong> pour le miroir, allumée seulement tant qu'il est ouvert.</li>
<li><strong>Contacts (facultatif) :</strong> pour la photo de la personne qui t'appelle, seulement pendant l'appel, et pour les noms dans tes discussions iMessage. À partir de la version 1.3, la palette de commandes les cherche aussi quand tu tapes un nom, pour appeler cette personne ou lui écrire. Ils restent sur ton Mac.</li>
<li><strong>Photos (facultatif) :</strong> pour montrer l'album que tu choisis dans le widget Photo. Rien ne quitte ton Mac.</li>
<li><strong>Dossiers Bureau et Documents (facultatif) :</strong> pour repérer tes nouvelles captures d'écran, seulement si tu actives l'option.</li>
<li><strong>Accès complet au disque (facultatif) :</strong> pour que le Ménage (Dormer Pro) voie plus de dossiers : il y lit seulement les noms et les tailles. Et pour montrer tous tes messages iMessage et WhatsApp, si tu allumes cette option.</li>
<li><strong>Bluetooth et réseau local :</strong> pour l'animation de tes AirPods et pour trouver les Mac proches qui ont Dormer (Écouter ensemble). À partir de la version 1.3, aussi pour trouver les appareils de ton réseau, si tu allumes LocalSend.</li>
<li><strong>Enregistrement de l'écran (facultatif) :</strong> seulement pour joindre une capture à une question, pour les aperçus des fenêtres dans le sélecteur et le Dock (gardés en mémoire), pour enregistrer ton écran (la vidéo est enregistrée sur ton Mac), ou avec « Il regarde ton écran » pour le compagnon. Dans ce dernier cas, l'image est décrite par l'IA d'Apple directement sur ton Mac, puis oubliée : rien n'est envoyé. Les aperçus et le regard du compagnon sont désactivés par défaut.</li>
</ul>

<h2>Le presse-papiers</h2>
<p>Par défaut, l'historique du presse-papiers reste en mémoire : il disparaît quand tu quittes Dormer. Avec Dormer Pro, tu peux activer « Garder l'historique après redémarrage » (désactivé au départ). L'historique est alors enregistré sur ton Mac, chiffré, avec la clé dans le Trousseau, pendant 1, 7 ou 30 jours. Les informations sensibles ne sont jamais gardées.</p>
<p>Dormer n'envoie pas ce que tu copies. Il y a une chose à savoir sur les liens : quand tu copies un lien web, Dormer demande la page au site pour afficher son titre, son image et son icône. Le site voit donc ton adresse IP, comme si tu ouvrais la page. Les liens vers ton réseau local et les copies repérées comme sensibles ne sont pas demandés.</p>
<p>L'historique ignore les mots de passe : les copies que les gestionnaires de mots de passe marquent comme confidentielles, et tout ce qui est copié depuis le Trousseau, l'app Mots de passe, 1Password, Bitwarden, KeePassXC, Dashlane, LastPass, Proton Pass et quelques autres. Tu peux désactiver l'historique dans les réglages.</p>

<h2>Notifications, fenêtres et fichiers joints à l'IA</h2>
<ul>
<li><strong>Historique des notifications (Dormer Pro, activé par défaut) :</strong> les notifications affichées dans la notch sont gardées 7 jours sur ton Mac, lisibles par ton compte seulement, hors des sauvegardes Time Machine, et jamais envoyées. Les appels, les apps décochées et les codes de vérification ne sont pas enregistrés ; sans « Afficher le contenu », le texte des messages ne l'est pas non plus. Tu peux supprimer une entrée, tout effacer ou désactiver l'historique.</li>
<li><strong>Sélecteur de fenêtres (désactivé par défaut) :</strong> les titres et les aperçus des fenêtres restent en mémoire. Un raccourci direct vers une fenêtre retient sur ton Mac son application, son titre et le document ouvert. Les aperçus du Dock (Dormer Pro) restent eux aussi en mémoire.</li>
<li><strong>Fichiers joints à l'IA :</strong> ils ne partent vers le service choisi que lorsque tu valides. Si Dormer doit faire une copie d'un contenu déposé, il l'efface après l'envoi ou le retrait, sauf si un agent de code doit l'ouvrir : elle reste alors sur ton Mac.</li>
<li><strong>Utilisation de l'IA :</strong> Dormer lit les chiffres de consommation dans les fichiers que Claude Code et Codex gardent sur ton Mac, sans afficher tes conversations ni lire tes identifiants. Pour les limites de Claude, il peut ajouter une ligne d'état aux réglages de Claude Code, uniquement si tu cliques sur « Installer ».</li>
<li><strong>Agents de code :</strong> pour suivre Claude Code, Codex, Gemini CLI, Copilot CLI, Cursor ou Antigravity et répondre à leurs demandes depuis la notch, Dormer ajoute ses propres entrées dans les réglages de crochets (hooks) de l'outil, sur ton Mac (par exemple <code>~/.claude/settings.json</code> ou <code>~/.codex/hooks.json</code>), seulement après que tu as validé la modification qu'il te montre. Il ne touche pas aux autres entrées et retire les siennes quand tu coupes la fonction. Rien n'est envoyé.</li>
</ul>

<h2>Codes, clés et enregistrements</h2>
<ul>
<li><strong>Codes 2FA (Dormer Pro) :</strong> ils sont gardés sur ton Mac, chiffrés avec une clé créée dans sa Secure Enclave et qui ne peut pas en sortir : un fichier copié ou une sauvegarde ne s'ouvre pas sur un autre Mac. Ils ne sont jamais envoyés et n'entrent pas dans la sauvegarde des réglages. Pendant un partage d'écran, ils sont masqués ; quand ils s'affichent, Dormer demande à macOS de garder la notch hors des captures et des enregistrements (certains outils de capture passent outre). Un code copié s'efface du presse-papiers après 30 secondes.</li>
<li><strong>Clés de services :</strong> tes clés GitLab, Vercel, Todoist, Twelve Data et Finnhub sont gardées dans le Trousseau de ce Mac. Dormer ne les synchronise jamais, ne les met jamais dans la sauvegarde des réglages, ne les écrit jamais dans une adresse web ni dans un journal, et ne les envoie qu'à leur propre service. C'est pareil pour les clés Polar et Stripe du widget Ventes du jour, à partir de la version 1.3.</li>
<li><strong>Notes de réunion et dictée (Dormer Pro) :</strong> elles sont transcrites sur ton Mac, et une réunion est résumée par le modèle d'Apple sur l'appareil quand il est disponible. Rien n'est envoyé. L'audio d'une réunion est effacé après la transcription, sauf si tu choisis de le garder. Les enregistrements d'écran sont enregistrés sur ton Mac.</li>
<li><strong>Sauvegarde des réglages et profils de disposition :</strong> ce sont des fichiers que tu ranges où tu veux. Un profil ne contient que la disposition de la notch. La sauvegarde ne contient jamais tes comptes 2FA, tes clés, ton portefeuille Bourse ni tes enregistrements de réunion.</li>
</ul>

<h2>Le diagnostic</h2>
<p>Quand tu cliques sur <strong>Réglages › À propos › Signaler un problème…</strong>, puis sur <strong>Envoyer</strong>, Dormer envoie un diagnostic à son créateur. Rien ne part sans ce clic, et tu peux relire tout le contenu avant l'envoi.</p>
<p><strong>Ce qui part :</strong></p>
<ul>
<li>ce que tu écris, ton e-mail (pour pouvoir te répondre), et ton prénom si tu le donnes (c'est facultatif) ;</li>
<li>les captures ou images que tu ajoutes toi-même (10 au plus), réduites avant l'envoi ;</li>
<li>les versions de Dormer et de macOS, le modèle du Mac, la langue ;</li>
<li>les autorisations accordées à Dormer (Accessibilité, Calendrier) ;</li>
<li>les réglages de Dormer : nombres, interrupteurs et petits mots-clés seulement ;</li>
<li>les derniers journaux de Dormer et le résumé de son dernier plantage, s'il y en a un.</li>
</ul>
<p><strong>Ce qui est retiré avant l'envoi :</strong> les noms de fichiers, les chemins, ton nom d'utilisateur et ton nom complet, les autres adresses e-mail, les liens, les adresses Bluetooth et IP, les prénoms dans les noms d'appareils (« AirPods de… »), le contenu de tes images et du texte lu à l'écran, le contenu du presse-papiers, et les textes libres des réglages (ville, morceau, nom du compagnon…). <a href="{SOURCE}">Le code qui fait ce nettoyage est public.</a></p>
<p><strong>La signature :</strong> chaque diagnostic porte une signature comme <code>D-7F3A-91C2</code>. Elle est tirée au hasard sur ton Mac et sert seulement à regrouper tes diagnostics. Elle n'a aucun lien avec ton Mac ni avec toi.</p>
<p><strong>Où il va :</strong> le diagnostic passe par <code>diag.dormernotch.com</code>, un petit service hébergé chez Cloudflare qui ne garde rien et ne journalise pas le contenu. Il est ensuite rangé dans un dépôt privé sur GitHub (GitHub, Inc., États-Unis), que seul le créateur de Dormer peut lire. Ton adresse IP sert seulement à limiter le nombre d'envois par minute, contre le spam. Elle n'est pas enregistrée avec le diagnostic.</p>
<p><strong>Les réponses :</strong> si tu laisses cochée la case « Recevoir la réponse dans Dormer », le service donne à ton Mac un code secret lié à ton diagnostic. Toutes les heures, pendant 14 jours après le dernier message, Dormer s'en sert pour demander s'il y a une réponse. Seuls les messages du créateur de Dormer et les tiens reviennent. Le service ne garde qu'une empreinte de ce code, qui ne sert à rien d'autre.</p>
<p><strong>Combien de temps :</strong> chaque diagnostic est effacé automatiquement un an après son envoi, avec ses images et ses réponses, ou plus tôt si tu le demandes.</p>
<p><strong>Pourquoi :</strong> pour comprendre et corriger le problème que tu signales, et te répondre. C'est la seule utilisation, avec ton accord, que tu donnes en cliquant sur Envoyer. Ton e-mail ne sert qu'à ça : jamais de publicité ni de liste de diffusion.</p>

<h2 id="statistiques">Statistiques anonymes</h2>
<p><strong>Les installations :</strong> depuis la version 1.4, chaque installation est comptée une seule fois, même sans ton accord pour le reste. L'app envoie à <code>diag.dormernotch.com</code> « installé », ou « déjà là » si ton Dormer n'avait jamais été compté, avec la version de Dormer et de macOS. Ce compteur ne se coupe pas dans les réglages.</p>
<p><strong>Le reste est éteint tant que tu n'as pas dit oui.</strong> Ces compteurs disent combien de personnes utilisent Dormer. Si tu les allumes, l'app envoie aussi :</p>
<ul>
<li>au premier lancement après une mise à jour : « mis à jour », avec la nouvelle version ;</li>
<li>au plus une fois par jour où tu utilises Dormer : « actif aujourd'hui », avec les mêmes versions ;</li>
<li>si tu réponds à la question « Tout marche bien ? » posée une seule fois après ton premier jour : 👍 ou 👎, avec la version de Dormer.</li>
</ul>
<p><strong>Rien d'autre :</strong> pas d'identifiant, pas de numéro de série, pas de nom, pas de réglages. Le service ne fait qu'ajouter 1 à un compteur du jour (par exemple « 26 novembre : 12 Mac actifs »). Ton adresse IP sert seulement à limiter les envois contre le spam et n'est pas enregistrée. Il est donc impossible de savoir qui a envoyé quoi, ni de relier deux jours entre eux. <a href="https://github.com/Zerdoxy741/dormer/tree/main/source">Le code est public.</a></p>
<p><strong>Pour couper :</strong> <strong>Réglages › À propos › Aide › Envoyer des statistiques anonymes</strong>.</p>

<h2 id="messages">Messages : iMessage et WhatsApp</h2>
<ul>
<li><strong>Au départ :</strong> l'onglet Messages montre les messages reçus en notification. Ils sont gardés 7 jours sur ton Mac, chiffrés, avec la clé dans le Trousseau.</li>
<li><strong>Tous tes messages (option) :</strong> Dormer lit ce que les apps Messages et WhatsApp gardent sur ton Mac, sans jamais y écrire. Tu l'allumes séparément pour chacune.</li>
<li><strong>Personne derrière Dormer ne voit tes messages, en aucun cas.</strong> Ni son créateur, ni personne d'autre. Tes messages, tes contacts et tes fichiers ne passent par aucun serveur de Dormer, et les journaux de Dormer n'en gardent aucun texte. Tes réponses partent par Messages ou par WhatsApp. Le créateur de Dormer ne voit que ce que tu lui envoies toi-même, comme une capture jointe à un signalement.</li>
<li><strong>Répondre à un message, réagir, modifier ou annuler l'envoi dans iMessage :</strong> Dormer le fait à ta place dans l'app Messages de ton Mac, gardée en arrière-plan, grâce à l'accès Accessibilité. Il ne regarde la conversation affichée que pour retrouver le bon message.</li>
<li><strong>WhatsApp Web (option) :</strong> Dormer charge web.whatsapp.com, comme un navigateur. WhatsApp voit donc ton adresse IP, et ton Mac apparaît dans tes appareils connectés. La session reste sur ton Mac ; tu peux l'effacer dans Réglages › Messages.</li>
<li><strong>Envoyer par WhatsApp Web (option, éteinte au départ) :</strong> Dormer ouvre la discussion dans une page cachée, écrit, réagit, modifie et envoie à ta place. Il ne lit cette page que pour ça. WhatsApp ne l'autorise pas : les risques sont dans les conditions d'utilisation.</li>
</ul>

<h2 id="icloud">La synchronisation iCloud (option)</h2>
<p>Elle est éteinte au départ. Si tu l'allumes, ce que tu choisis passe par ton iCloud privé pour que tes autres Mac le retrouvent : notes, minuteur, tâches et statistiques, modèles de texte, compagnon, profils de fenêtres, automatisations et réglages. Le créateur de Dormer n'y a pas accès.</p>
<p>Le contenu est chiffré sur ton Mac avant de partir, puis chez Apple. Il ne l'est de bout en bout que si tu as activé la protection avancée des données d'iCloud. Apple peut voir la sorte de chaque élément et la date de ses changements.</p>
<p>Mots de passe, codes, licences, conversations avec l'IA, messages et fichiers ne partent jamais. L'historique du presse-papiers non plus, sauf les textes que tu as épinglés, si tu le demandes. Tu peux tout effacer d'iCloud dans Réglages › Général.</p>

<h2 id="village">Le village (facultatif)</h2>
<p>Rien ne part tant que tu ne rejoins pas le village. Ta progression se calcule sur ton Mac, et tu peux en profiter sans t'inscrire.</p>
<ul>
<li><strong>Ce que tes voisins voient :</strong> ta maison, ses décorations et ton compagnon. Ton niveau aussi, sauf si tu le masques. Ton pseudo, ta collection et tes succès mis en avant n'apparaissent que si tu le choisis.</li>
<li><strong>Ce qui n'est jamais envoyé en clair :</strong> tes heures, tes séances, tes fichiers, tes apps, tes titres de musique et ton presse-papiers. Pour le projet du village, ton Mac envoie seulement 0, 1 ou 2 étoiles par jour. Une seule exception, à partir de la version 1.3 : le <a href="#village-direct">village en direct</a> montre le morceau en cours ou ton focus, seulement si tu l'allumes.</li>
<li><strong>Les gestes :</strong> le serveur garde qui a aimé, arrosé ou écrit à qui. Le détail par jour s'efface après une dizaine de jours, les cartes postales après 60 jours. Un voisin que tu bloques n'en est pas averti.</li>
<li><strong>Tes visites :</strong> le serveur garde la date de ta dernière visite, pour libérer ta place après 7 jours. Personne d'autre ne la voit.</li>
<li><strong>Les favoris :</strong> ils restent sur ton Mac. Quand Dormer demande de leurs nouvelles, il ne dit pas qui les demande.</li>
<li><strong>La sauvegarde :</strong> ta progression est chiffrée sur ton Mac avant d'être envoyée. Le serveur ne garde pas la clé. Tu peux la supprimer dans Mon profil.</li>
<li><strong>iCloud (facultatif) :</strong> seule la clé de ton profil passe par ton iCloud, pour retrouver ta maison sur tes autres Mac. Garde ton code de récupération pour toi : il ouvre ton profil.</li>
<li><strong>Quitter le village :</strong> ta maison, ta fiche et ton courrier sont effacés aussitôt. La sauvegarde reste jusqu'à ce que tu la supprimes.</li>
<li><strong>Où :</strong> un service hébergé par Cloudflare. Ton adresse IP sert seulement à limiter le nombre de demandes par minute. Elle n'est pas enregistrée.</li>
</ul>

<h2 id="village-direct">Le village en direct (facultatif, à partir de la version 1.3)</h2>
<p>Tout est éteint au départ. Tu allumes chaque partage toi-même dans Ma maison › Visibilité, et tu peux l'éteindre quand tu veux.</p>
<ul>
<li><strong>Te montrer en direct :</strong> tes voisins voient ton compagnon là où il se promène. Tes déplacements ne sont pas gardés dans un historique. En « Discret », tu n'apparais pas dans le village.</li>
<li><strong>Ce que tu fais :</strong> si tu l'allumes, tes voisins voient le morceau que tu écoutes, que tu es concentré ou que tu suis un match. Le morceau disparaît quand la lecture s'arrête. Si des voisins écoutent avec toi, Dormer te dit combien ils sont, pas qui. À partir de la version 1.4, tu peux aussi accepter «&nbsp;Même village fermé&nbsp;» : tes voisins le voient alors tant que Dormer tourne sur ton Mac, sans que tu ouvres le village, et ta maison y reste comme si tu l'avais visité. En mode privé ou quand ton Mac est verrouillé, rien ne se montre. Rien n'est gardé dans un historique.</li>
<li><strong>La bibliothèque :</strong> pendant un focus, ton village voit ton pseudo, ton compagnon et le temps qu'il te reste. Jamais le nom de ta tâche. Si tu te promènes dans la salle, tes voisins voient où va ton compagnon tant que tu es assis à la bibliothèque ou que tu te montres en direct. Cet endroit n'est pas gardé.</li>
<li><strong>Tes phrases :</strong> une IA les vérifie avant qu'elles s'affichent. Elles sont ensuite gardées 24 heures, au cas où quelqu'un les signale. Une phrase signalée reste jusqu'à la décision du créateur de Dormer.</li>
<li><strong>Le livre d'or :</strong> ton mot est vérifié par l'IA, traduit, puis visible par le village jusqu'à ce que toi ou ton hôte l'effaciez.</li>
<li><strong>Les saluts :</strong> ceux que tu laisses à un voisin absent s'effacent quand il les a vus, sinon après 60 jours environ.</li>
<li><strong>Les amis et « J'ai fini » :</strong> le serveur garde la liste de tes amis. « J'ai fini » leur dit seulement qu'un minuteur ou un téléchargement est terminé. Jamais le nom de la tâche ni du fichier. Le message s'efface après une heure environ.</li>
<li><strong>Les dates communes :</strong> ton ami voit le nom, l'emoji et la date que tu partages. Rien d'autre de ton calendrier.</li>
<li><strong>Bloquer et signaler :</strong> un voisin bloqué ne te voit plus et n'en est pas averti. Le motif d'un signalement est transmis au créateur de Dormer. L'autre personne ne sait pas qui a signalé.</li>
<li><strong>Quitter le village :</strong> tes mots, tes amis, tes saluts et tes dates partagées sont effacés du serveur eux aussi. Seule une interdiction d'écrire encore en cours est gardée jusqu'à sa fin.</li>
<li><strong>Où :</strong> chez Cloudflare, comme le reste du village. L'IA qui vérifie et traduit tourne aussi chez Cloudflare.</li>
</ul>

<h2 id="sondages">Les sondages des Actualités</h2>
<p>Rien ne part tant que tu ne votes pas. Quand tu votes, ton Mac envoie ton choix et une clé tirée au hasard, différente pour chaque sondage. Elle sert seulement à remplacer ton vote si tu changes d'avis. Le serveur garde ton choix avec cette clé, sans ton nom ni ton adresse IP. Dormer ne montre que les totaux.</p>

<h2 id="idees">Tes idées et commentaires (facultatif)</h2>
<p>Si tu proposes une idée ou écris un commentaire dans les Actualités, ton texte, ton pseudo et ton compagnon sont visibles par tout le monde une fois acceptés. Un filtre automatique chez Cloudflare les lit d'abord. S'il hésite, le créateur de Dormer décide.</p>
<p><strong>De l'aide pour relire et répondre :</strong> Claude (Anthropic) peut aider le créateur de Dormer. Il reçoit ton texte et ton pseudo, parfois avant leur publication, jamais ton adresse e-mail ni ton adresse IP. Le créateur de Dormer valide chaque décision et chaque réponse préparées avec lui.</p>
<p><strong>Retirer un texte :</strong> si tu retires une idée ou un commentaire, il disparaît tout de suite pour tout le monde. Le serveur en garde une copie privée 30 jours au plus, puis l'efface. Un texte refusé est effacé dans le même délai.</p>

<h2 id="atelier">L'Atelier (facultatif)</h2>
<p>Ce que tu fabriques dans l'Atelier reste sur ton Mac tant que tu ne le partages pas.</p>
<ul>
<li><strong>Ce qui part si tu partages :</strong> le contenu de l'élément (un dessin et ses images, une règle, une extension ou une commande), son nom, sa phrase, son symbole et ton pseudo.</li>
<li><strong>La relecture :</strong> le créateur de Dormer lit chaque élément avant qu'il soit visible. Un envoi qui n'est pas relu est effacé après 30 jours. Un nouveau pseudo passe aussi par un filtre automatique chez Cloudflare.</li>
<li><strong>Ce que les autres voient :</strong> l'élément, son nom, sa phrase et ton pseudo.</li>
<li><strong>Ton profil :</strong> le serveur garde une empreinte de la clé de ton profil, pour reconnaître tes envois. La clé reste sur ton Mac.</li>
<li><strong>Ajouter ou signaler un élément :</strong> le serveur ajoute 1 à un total. Il ne garde pas qui l'a fait.</li>
<li><strong>Tes images :</strong> les images que tu choisis pour une extension restent sur ton Mac, sauf si tu demandes à les joindre. Leur lieu et leur date sont alors retirés avant l'envoi.</li>
<li><strong>De l'aide pour relire :</strong> ChatGPT (OpenAI) peut aider le créateur de Dormer à relire un élément. Il reçoit son nom, sa phrase et son contenu, jamais ton pseudo, ton profil ni tes images. Si tu écris ton vrai nom dans le code de l'élément, il part avec.</li>
<li><strong>Remixer :</strong> si tu l'autorises, les autres peuvent faire leur version de ton élément. Elle affiche ton pseudo. Si tu retires l'original, ton pseudo s'efface aussi de ces versions.</li>
<li><strong>Prévenir l'auteur d'une panne :</strong> seulement si tu cliques, le serveur ajoute 1 à un total pour cette version et ce genre de panne. Il ne garde pas qui l'a fait.</li>
<li><strong>Retirer un élément :</strong> son contenu, sa phrase et ton pseudo sont effacés du serveur. S'il a été en ligne, son nom, son symbole et son empreinte restent, pour pouvoir le bloquer en cas de danger. Ceux qui l'ont déjà ajouté gardent leur copie.</li>
<li><strong>Où :</strong> un service hébergé par Cloudflare. Ton adresse IP sert seulement à limiter le nombre de demandes par minute. Elle n'est pas enregistrée.</li>
</ul>

<h2 id="listes">Les listes à plusieurs (facultatif)</h2>
<p>Rien ne part tant que tu n'invites personne et que tu n'acceptes aucune invitation.</p>
<ul>
<li><strong>Ce qui part :</strong> les articles de cette liste, son titre, les prénoms que vous avez écrits et vos petits mots. Ils sont chiffrés sur ton Mac avant d'être envoyés, et le serveur n'en a pas la clé. Rien d'autre de ton Mac n'est partagé.</li>
<li><strong>Ce que le serveur voit :</strong> combien de personnes partagent la liste, quand leurs Mac sont reliés, et quand quelque chose change. Pas ce qui est écrit.</li>
<li><strong>Ce que les autres voient :</strong> la liste, ton prénom, tes petits mots, et si ton Mac est relié.</li>
<li><strong>Combien de temps :</strong> une invitation dure deux jours et ne sert qu'une fois. Un petit mot est effacé du serveur dès qu'il est reçu, ou après 30 jours. Une liste que plus personne n'ouvre est effacée du serveur après 90 jours.</li>
<li><strong>Arrêter :</strong> si la personne qui a créé le partage l'arrête, tout est effacé du serveur. Si tu quittes, ta place est effacée. Chacun garde sa copie sur son Mac.</li>
<li><strong>Le lien d'invitation :</strong> il contient la clé. Envoie-le seulement à la personne que tu invites.</li>
<li><strong>Où :</strong> un service hébergé par Cloudflare. Ton adresse IP sert seulement à limiter le nombre de demandes par minute. Elle n'est pas enregistrée.</li>
</ul>

<h2>Le site dormernotch.com</h2>
<p>Le site utilise Cloudflare Web Analytics pour compter ses visites : nombre de pages vues, pays, navigateur, site d'où vient le visiteur. Il n'y a ni cookie ni suivi d'une page à l'autre ou d'un site à l'autre, et aucune donnée n'est utilisée pour te reconnaître ni pour de la publicité. On ne voit que des totaux.</p>
<p>En bas de l'accueil, les badges des sites qui présentent Dormer (comme MacTools Pro) sont chargés depuis ces sites : ils voient l'adresse IP utilisée pour se connecter, comme pour toute image d'un autre site.</p>
<p>Sur l'accueil, le bouton d'achat de Dormer Pro ouvre le paiement de Polar par-dessus la page. Son script est chargé depuis jsDelivr (cdn.jsdelivr.net), qui voit l'adresse IP utilisée pour se connecter. Ce que tu saisis pour payer va directement à Polar, jamais à Dormer.</p>

<h2 id="internet">Les fonctions qui utilisent Internet</h2>
<ul>
<li><strong>Aperçu des liens copiés :</strong> la page du lien est demandée à son site (voir <em>Le presse-papiers</em>).</li>
<li><strong>État des services d'IA :</strong> quand la page d'utilisation de l'IA est ouverte, Dormer lit les pages d'état publiques d'Anthropic et d'OpenAI (status.anthropic.com et status.openai.com), au plus toutes les 10 minutes.</li>
<li><strong>Icônes de sites (désactivé par défaut) :</strong> pour une notification web ou un service 2FA inconnu, Dormer demande une fois son icône au site, puis la garde sur ton Mac.</li>
<li><strong>Prix de Dormer Pro :</strong> la page Dormer Pro des réglages demande le prix du moment à dormernotch.com.</li>
<li><strong>Widgets et activités personnalisés (Dormer Pro) :</strong> Dormer interroge l'adresse ou lance la commande que tu as indiquée.</li>
<li><strong>Mises à jour :</strong> Dormer demande à GitHub s'il existe une nouvelle version, et n'installe une mise à jour que si elle est signée avec le même certificat que l'app installée ou avec le certificat Apple « Developer ID » de Dormer.</li>
<li><strong>Licence Pro :</strong> ta clé de licence est vérifiée auprès de Polar, qui gère les achats. À l'activation, Dormer envoie aussi le nom de ton Mac (celui de Réglages Système › Général › Informations), pour que tu reconnaisses tes Mac sur ta page client Polar.</li>
<li><strong>Météo :</strong> la position approximative du Mac (à environ 1 km près) ou le nom de la ville est envoyé à Open-Meteo, pour les prévisions et la qualité de l'air. La ville que tu tapes dans les réglages est cherchée chez Open-Meteo aussi.</li>
<li><strong>Bourse (Dormer Pro) :</strong> les cryptos que tu suis sont demandées à CoinGecko, sans compte. Les actions et les indices sont demandés à Twelve Data, et l'actualité à Finnhub, avec ta propre clé, seulement si tu en ajoutes une. Les taux de change viennent de Frankfurter (taux de la Banque centrale européenne). Seuls les symboles suivis sont envoyés, et seulement quand le widget est à l'écran ou qu'une alerte est posée. Ton portefeuille reste sur ton Mac.</li>
<li><strong>Calculatrice :</strong> pour les conversions de devises, Dormer demande les taux du jour à Frankfurter, sans rien envoyer d'autre.</li>
<li><strong>Widgets GitHub, GitLab, Vercel et Tâches :</strong> GitHub est lu avec l'outil officiel gh, connecté à ton compte. GitLab (gitlab.com ou ton propre serveur), Vercel et Todoist sont interrogés directement, avec ta clé. Seul ce que le widget affiche est demandé. Rappels reste sur ton Mac.</li>
<li><strong>Compagnon (Dormer Pro) :</strong> avec Apple Intelligence, tout se passe sur ton Mac. Avec Ollama ou LM Studio, Dormer ne parle qu'au modèle installé sur ton propre Mac (127.0.0.1).</li>
<li><strong>Installation de Codex :</strong> si tu demandes à Dormer d'installer Codex pour ChatGPT, il télécharge l'outil officiel d'OpenAI depuis GitHub.</li>
<li><strong>Scores en direct (ESPN) :</strong> si tu actives cette fonction, Dormer interroge directement <code>site.api.espn.com</code> pour récupérer les scores, les listes d’équipes et les classements de tennis. Les requêtes indiquent le sport et la ligue. Dormer filtre les résultats selon tes favoris sur ton Mac et charge les logos ou drapeaux fournis avec les résultats. Aucun compte ESPN n’est nécessaire. ESPN voit l’adresse IP publique utilisée pour te connecter. Tu peux couper la fonction dans <strong>Réglages › Sports › Suivre mes équipes</strong>. <a href="https://support.espn.com/hc/en-us/articles/360035445411-Privacy-Policy">Politique de confidentialité d’ESPN</a>.</li>
<li><strong>Paroles et pochettes :</strong> le titre et l'artiste du morceau sont envoyés à lrclib.net et à la recherche iTunes d'Apple, puis à la recherche de Deezer quand iTunes ne trouve pas la pochette. Pour une musique jouée dans un navigateur, la pochette est chargée depuis le site qui la diffuse. À partir de la version 1.4, si la pochette d'un morceau Spotify manque, Dormer la demande à Spotify en envoyant seulement l'identifiant du morceau.</li>
<li><strong>Shazam :</strong> une empreinte du son, et non l'enregistrement, est envoyée à Shazam (Apple) pour reconnaître le morceau. La pochette du morceau trouvé est ensuite chargée depuis les serveurs d'Apple.</li>
<li><strong>Poser une question à Claude ou ChatGPT :</strong> la question part par l'outil Claude Code ou ChatGPT installé sur ton Mac, avec ton propre compte. Dormer n'a pas de serveur entre les deux. Une capture ou un fichier n'est joint que si tu l'ajoutes ou si tu as activé « voir l'écran ».</li>
<li><strong>Écouter ensemble et partager à proximité :</strong> les Mac se parlent directement, chiffrés, sur le réseau local ou en Bluetooth. Aucun serveur n'est utilisé. Les Mac proches voient le nom de ton Mac, pour savoir qui partage.</li>
<li><strong>Lecteur flottant (Dormer Pro, à partir de la version 1.3) :</strong> si tu ouvres le volet Artiste, le nom de l'artiste est envoyé à Wikidata, et sa photo est chargée depuis Wikimedia Commons.</li>
<li><strong>Ventes du jour (Dormer Pro, à partir de la version 1.3) :</strong> Dormer lit tes ventes directement chez Polar et Stripe, avec la clé que tu ajoutes. Le créateur de Dormer ne les voit pas.</li>
<li><strong>LocalSend (éteint au départ, à partir de la version 1.3) :</strong> tes fichiers vont directement à l'autre appareil, sur ton réseau local. Aucun serveur n'est utilisé. Les appareils proches voient le nom choisi dans les réglages, « Mac avec Dormer » au départ. Si l'autre appareil n'utilise pas le chiffrement, Dormer te le dit avant l'envoi.</li>
</ul>

<h2 id="nouvelles">Les nouvelles de Dormer</h2>
<p>Si tu achètes Dormer Pro, Dormer peut t’envoyer par e-mail ses nouveautés et ses offres, sauf si tu coches la case de refus au paiement. Tu peux aussi t’inscrire sur <a href="/news/">le site</a>. Les messages importants (sécurité, gros problème, licence) sont envoyés aux clients même sans ces nouvelles. L’envoi passe par Brevo (société française), qui garde ton adresse e-mail et, si tu l’as donné, ton nom. Chaque message de nouvelles contient un lien pour te désinscrire, et tu peux aussi l’écrire à info@dormernotch.com. L’adresse jointe à un signalement de problème ne sert jamais à ça.</p>
<h2>Tes droits</h2>
<p>Tu peux demander à voir, corriger ou effacer tes diagnostics à tout moment. Écris à {CONTACT} en donnant ta signature (affichée dans la fenêtre du diagnostic) ou l'e-mail que tu as utilisé. Pour obtenir une nouvelle signature, efface les réglages de Dormer. Tu peux aussi adresser une réclamation à la CNIL.</p>
<p>Tu peux aussi t'opposer à un traitement, demander à le limiter ou recevoir tes données dans un format lisible, en écrivant à la même adresse.</p>
<p>Le responsable de ces données est l'éditeur de Dormer : voir les <a href="{PATHS['legal']['fr']}">mentions légales</a>.</p>

<h2>Bases légales et transferts</h2>
<p>Les diagnostics sont envoyés avec ton consentement (le bouton Envoyer) ; tu peux le retirer à tout moment en demandant leur suppression. Le compteur d'installations repose sur l'intérêt légitime de Dormer à savoir combien de personnes l'installent. Les autres statistiques anonymes sont envoyées avec ton consentement, et tu peux les couper à tout moment. Le comptage des visites du site repose sur l'intérêt légitime de Dormer à savoir combien de personnes le visitent : il ne contient aucune donnée personnelle. La vérification de la licence Pro sert à te fournir ce que tu as acheté (le contrat).</p>
<p>Polar encaisse les achats en tant que revendeur officiel : le nom, l'e-mail, l'adresse de facturation et le moyen de paiement saisis au moment de l'achat sont traités par Polar, comme responsable de traitement, selon sa propre politique de confidentialité. Dormer reçoit de Polar ton e-mail et ta clé de licence, pour pouvoir t'aider en cas de problème.</p>
<p>Cloudflare, GitHub et Polar peuvent traiter des données aux États-Unis. Ces transferts reposent sur le cadre de protection des données UE–États-Unis (Data Privacy Framework) pour les sociétés certifiées, ou sur les clauses contractuelles types de la Commission européenne.</p>""",

"en": f"""<h2>The short version</h2>
<p>Questions about your data: {CONTACT}.</p>
<p>Dormer has no account and no ads. It doesn't track you: each install is <a href="#statistics">counted just once</a>, with no identifier. Only if you agree, it also sends other anonymous counts ("one more update", "one more Mac used Dormer today"), which you can turn off at any time. Almost everything stays on your Mac. When a feature needs the internet, it sends only what it needs. The <a href="#internet">full list</a> is below.</p>

<h2>Permissions</h2>
<p>macOS asks for each permission when a feature needs it. You can say no: only the features that need it won't work.</p>
<ul>
<li><strong>Accessibility:</strong> to show volume and brightness in the notch instead of macOS's own overlays, show your notifications, follow calls and ChatGPT, arrange your windows, run the window switcher and offer actions on the text you select. Dormer doesn't record what you type; the switcher only reads keys while it is on screen. It also lets Dormer see when Gemini or Perplexity is answering in your browser: it reads only the tab's address (or the window title) and the button labels, not the page. From version 1.3, if you turn on keyboard sounds, Dormer notices each key press to play a sound. It keeps nothing and sends nothing.</li>
<li><strong>Mac's sound:</strong> to move the equalizer with the music. The sound is analyzed live; nothing is recorded, except during meeting notes you start yourself (Dormer Pro).</li>
<li><strong>Music and Spotify:</strong> to show and control the current song.</li>
<li><strong>Calendar and Reminders:</strong> for your next events and to snooze a reminder from the notch. Nothing leaves your Mac.</li>
<li><strong>Microphone (optional):</strong> for Shazam, a few seconds when you ask, and for dictation and meeting notes (Dormer Pro) while you record. Speech is transcribed on your Mac; nothing is sent.</li>
<li><strong>Speech recognition (optional):</strong> for dictation and meeting notes, done on your Mac.</li>
<li><strong>Automation (optional):</strong> to send a reply in Messages and to read and control music playing in a browser. From version 1.3, also to search your open browser tabs from the command palette. The list stays on your Mac.</li>
<li><strong>Location (optional):</strong> for the weather and prayer times, rounded to about 1 km. Your Mac calculates the times.</li>
<li><strong>Camera (optional):</strong> for the mirror, on only while it is open.</li>
<li><strong>Contacts (optional):</strong> for the photo of the person calling you, only during the call, and for the names in your iMessage chats. From version 1.3, the command palette also looks them up when you type a name, to call or message that person. They stay on your Mac.</li>
<li><strong>Photos (optional):</strong> to show the album you pick in the Photo widget. Nothing leaves your Mac.</li>
<li><strong>Desktop and Documents folders (optional):</strong> to spot your new screenshots, only if you turn the option on.</li>
<li><strong>Full Disk Access (optional):</strong> so Cleanup (Dormer Pro) can see more folders: there, it reads only names and sizes. Also to show all your iMessage and WhatsApp messages, if you turn that option on.</li>
<li><strong>Bluetooth and local network:</strong> for the AirPods animation and to find nearby Macs running Dormer (Listen together). From version 1.3, also to find the devices on your network, if you turn LocalSend on.</li>
<li><strong>Screen recording (optional):</strong> only to attach a screenshot to a question, for window previews in the switcher and the Dock (kept in memory), to record your screen (the video is saved on your Mac), or with "It looks at your screen" for the companion. In that last case, Apple's on-device AI describes the image on your Mac, then forgets it: nothing is sent. Previews and the companion's screen view are off by default.</li>
</ul>

<h2>Clipboard</h2>
<p>By default, clipboard history stays in memory: it's gone when you quit Dormer. With Dormer Pro, you can turn on "Keep the history after restarting" (off at first). The history is then saved on your Mac, encrypted, with the key in the Keychain, for 1, 7 or 30 days. Sensitive information is never kept.</p>
<p>Dormer doesn't send what you copy. One thing to know about links: when you copy a web link, Dormer asks the site for the page to show its title, image and icon. So the site sees your IP address, as if you had opened the page. Links to your local network and copies detected as sensitive aren't requested.</p>
<p>The history skips passwords: copies that password managers mark as concealed, and anything copied from Keychain Access, the Passwords app, 1Password, Bitwarden, KeePassXC, Dashlane, LastPass, Proton Pass and a few others. You can turn the history off in settings.</p>

<h2>Notifications, windows and files attached to AI</h2>
<ul>
<li><strong>Notification history (Dormer Pro, on by default):</strong> notifications shown in the notch are kept for 7 days on your Mac, readable by your account only, left out of Time Machine backups and never sent. Calls, unchecked apps and verification codes aren't recorded; without "Show content", message text isn't either. You can delete one entry, clear everything or turn the history off.</li>
<li><strong>Window switcher (off by default):</strong> window titles and previews stay in memory. A direct shortcut to a window remembers its app, its title and the open document on your Mac. Dock previews (Dormer Pro) also stay in memory.</li>
<li><strong>Files attached to AI:</strong> they only go to the service you chose when you confirm. If Dormer has to copy something you dropped, it deletes the copy after sending or removing it, unless a coding agent has to open it: it then stays on your Mac.</li>
<li><strong>AI usage:</strong> Dormer reads usage figures from the files Claude Code and Codex keep on your Mac, without showing your conversations or reading your credentials. For Claude's limits, it can add a status line to Claude Code's settings, only if you click "Install".</li>
<li><strong>Coding agents:</strong> to follow Claude Code, Codex, Gemini CLI, Copilot CLI, Cursor or Antigravity and answer their requests from the notch, Dormer adds its own entries to that tool's hook settings on your Mac (for example <code>~/.claude/settings.json</code> or <code>~/.codex/hooks.json</code>), only after you approve the change it shows you. It leaves other entries alone and removes its own when you turn the feature off. Nothing is sent.</li>
</ul>

<h2>Codes, keys and recordings</h2>
<ul>
<li><strong>Two-factor codes (Dormer Pro):</strong> they're stored on your Mac, encrypted with a key created in its Secure Enclave that can't leave it, so a copied file or a backup won't open on another Mac. They're never sent and aren't part of the settings backup. While you share your screen they're hidden; when they're shown, Dormer asks macOS to keep the notch out of screenshots and recordings (some capture tools ignore that request). A copied code is cleared from the clipboard after 30 seconds.</li>
<li><strong>Service keys:</strong> your GitLab, Vercel, Todoist, Twelve Data and Finnhub keys are kept in this Mac's Keychain. Dormer never syncs them, never puts them in the settings backup, never writes them in a web address or a log, and only sends them to their own service. The same goes for the Polar and Stripe keys of the Today's sales widget, from version 1.3.</li>
<li><strong>Meeting notes and dictation (Dormer Pro):</strong> they're transcribed on your Mac, and a meeting is summarized by Apple's on-device model when it's available. Nothing is sent. Meeting audio is deleted after transcription unless you choose to keep it. Screen recordings are saved on your Mac.</li>
<li><strong>Settings backup and layout profiles:</strong> they're files you save where you choose. A profile only holds the notch's layout. The backup never contains your two-factor accounts, your keys, your Markets portfolio or your meeting recordings.</li>
</ul>

<h2>Diagnostics</h2>
<p>When you click <strong>Settings › About › Report a problem…</strong> and then <strong>Send</strong>, Dormer sends a diagnostic to its creator. Nothing leaves without that click, and you can read everything before it's sent.</p>
<p><strong>What's sent:</strong></p>
<ul>
<li>what you write, your email (so you can get a reply), and your first name if you give it (optional);</li>
<li>the screenshots or images you add yourself (10 at most), shrunk before sending;</li>
<li>Dormer and macOS versions, Mac model, language;</li>
<li>permissions granted to Dormer (Accessibility, Calendar);</li>
<li>Dormer's settings: numbers, switches and short keywords only;</li>
<li>Dormer's recent logs and a summary of its last crash, if any.</li>
</ul>
<p><strong>Removed before sending:</strong> file names, paths, your user name and full name, other email addresses, links, Bluetooth and IP addresses, first names in device names ("Anna's AirPods"), the content of your images and of on-screen text, clipboard content, and free text in settings (city, song, companion name…). <a href="{SOURCE}">The code that does this cleaning is public.</a></p>
<p><strong>The signature:</strong> each diagnostic carries a signature like <code>D-7F3A-91C2</code>. It's drawn at random on your Mac and only groups your diagnostics together. It has no link to your Mac or to you.</p>
<p><strong>Where it goes:</strong> the diagnostic passes through <code>diag.dormernotch.com</code>, a small service hosted by Cloudflare that keeps nothing and doesn't log the content. It's then stored in a private GitHub repository (GitHub, Inc., United States) that only Dormer's creator can read. Your IP address is only used to limit sends per minute against spam. It isn't stored with the diagnostic.</p>
<p><strong>Replies:</strong> if you leave “Get the reply in Dormer” checked, the service gives your Mac a secret code tied to your diagnostic. Every hour, for 14 days after the last message, Dormer uses it to ask whether there's a reply. Only messages from Dormer's creator and your own come back. The service keeps only a fingerprint of this code, which has no other use.</p>
<p><strong>How long:</strong> each diagnostic is deleted automatically one year after it was sent, with its images and replies, or sooner if you ask.</p>
<p><strong>Why:</strong> to understand and fix the problem you report, and to reply to you. That's its only use, with the consent you give by clicking Send. Your email is used for nothing else: never ads or a mailing list.</p>

<h2 id="statistics">Anonymous statistics</h2>
<p><strong>Installs:</strong> since version 1.4, each install is counted just once, even if you haven't agreed to the rest. The app sends <code>diag.dormernotch.com</code> "installed", or "already there" if your Dormer was never counted, with the Dormer and macOS versions. This count can't be turned off in the settings.</p>
<p><strong>The rest is off until you say yes.</strong> These counts tell how many people use Dormer. If you turn them on, the app also sends:</p>
<ul>
<li>on the first launch after an update: "updated", with the new version;</li>
<li>at most once per day you use Dormer: "active today", with the same versions;</li>
<li>if you answer the "Is everything working?" question, asked once after your first day: 👍 or 👎, with the Dormer version.</li>
</ul>
<p><strong>Nothing else:</strong> no identifier, no serial number, no name, no settings. The service only adds 1 to a counter for the day (for example "November 26: 12 active Macs"). Your IP address is only used to limit sends against spam and isn't stored. So there is no way to know who sent what, or to link two days together. <a href="https://github.com/Zerdoxy741/dormer/tree/main/source">The code is public.</a></p>
<p><strong>To turn it off:</strong> <strong>Settings › About › Help › Send anonymous statistics</strong>.</p>

<h2 id="messages">Messages: iMessage and WhatsApp</h2>
<ul>
<li><strong>At first:</strong> the Messages tab shows the messages that arrive as notifications. They are kept for 7 days on your Mac, encrypted, with the key in the Keychain.</li>
<li><strong>All your messages (optional):</strong> Dormer reads what the Messages and WhatsApp apps keep on your Mac, and never writes to it. You turn it on separately for each app.</li>
<li><strong>Nobody behind Dormer ever sees your messages.</strong> Not its creator, not anyone else. Your messages, contacts and files don't go through any Dormer server, and Dormer's logs keep none of their text. Your replies go out through Messages or WhatsApp. Dormer's creator only sees what you send them yourself, such as a screenshot added to a report.</li>
<li><strong>Reply to a message, react, edit or undo a send in iMessage:</strong> Dormer does it for you in the Messages app on your Mac, kept in the background, using Accessibility access. It only looks at the open conversation to find the right message.</li>
<li><strong>WhatsApp Web (optional):</strong> Dormer loads web.whatsapp.com, like a browser. So WhatsApp sees your IP address, and your Mac appears in your linked devices. The session stays on your Mac; you can delete it in Settings › Messages.</li>
<li><strong>Send with WhatsApp Web (optional, off at first):</strong> Dormer opens the chat in a hidden page, types, reacts, edits and sends for you. It reads that page only to do this. WhatsApp doesn't authorize it: the risks are in the terms of use.</li>
</ul>

<h2 id="icloud">iCloud Sync (optional)</h2>
<p>It is off at first. If you turn it on, what you choose goes through your private iCloud so your other Macs can find it: notes, timer, tasks and stats, text templates, companion, window profiles, automations and settings. The maker of Dormer can't access it.</p>
<p>The content is encrypted on your Mac before it leaves, then at Apple. It is end-to-end encrypted only if you turned on Advanced Data Protection for iCloud. Apple can see the type of each item and when it changed.</p>
<p>Passwords, codes, licenses, AI conversations, messages and files are never sent. Neither is the clipboard history, except the text you pinned, if you ask for it. You can erase everything from iCloud in Settings › General.</p>

<h2 id="village">The village (optional)</h2>
<p>Nothing is sent until you join the village. Your progress is worked out on your Mac, and you can enjoy it without joining.</p>
<ul>
<li><strong>What your neighbors see:</strong> your house, its decorations and your companion. Your level too, unless you hide it. Your nickname, your collection and your highlighted achievements only show if you choose to.</li>
<li><strong>What is never sent in the clear:</strong> your hours, your sessions, your files, your apps, your song titles and your clipboard. For the village project, your Mac only sends 0, 1 or 2 stars per day. One exception, from version 1.3: the <a href="#live-village">live village</a> shows the current song or your focus, only if you turn that on.</li>
<li><strong>Gestures:</strong> the server keeps who liked, watered or wrote to whom. The daily detail is erased after about ten days, postcards after 60 days. A neighbor you block isn't told.</li>
<li><strong>Your visits:</strong> the server keeps the date of your last visit, to free your spot after 7 days. No one else sees it.</li>
<li><strong>Favorites:</strong> they stay on your Mac. When Dormer asks for news about them, it doesn't say who is asking.</li>
<li><strong>Backup:</strong> your progress is encrypted on your Mac before it's sent. The server doesn't keep the key. You can delete the backup in My profile.</li>
<li><strong>iCloud (optional):</strong> only your profile key goes through your iCloud, so your other Macs can find your house. Keep your recovery code to yourself: it opens your profile.</li>
<li><strong>Leaving the village:</strong> your house, your card and your mail are erased right away. The backup stays until you delete it.</li>
<li><strong>Where:</strong> a service hosted by Cloudflare. Your IP address is only used to limit the number of requests per minute. It isn't stored.</li>
</ul>

<h2 id="live-village">The live village (optional, from version 1.3)</h2>
<p>Everything is off at first. You turn on each kind of sharing yourself in My house › Visibility, and you can turn it off whenever you like.</p>
<ul>
<li><strong>Showing yourself live:</strong> your neighbors see your companion where it walks. Your movements aren't kept in a history. In "Discreet" mode, you don't appear in the village.</li>
<li><strong>What you're doing:</strong> if you turn it on, your neighbors see the song you're playing, that you're focusing or that you're following a match. The song goes away when playback stops. If neighbors listen along, Dormer tells you how many, not who. From version 1.4, you can also agree to “Even with the village closed”: your neighbors then see it whenever Dormer is running on your Mac, without you opening the village, and your house stays there as if you had visited. In private mode or while your Mac is locked, nothing shows. None of it is kept in a history.</li>
<li><strong>The library:</strong> during a focus, your village sees your nickname, your companion and your time left. Never your task's name. If you walk around the room, your neighbors see where your companion goes while you're seated at the library or showing yourself live. That spot isn't kept.</li>
<li><strong>Your messages:</strong> an AI checks them before they show. They're then kept for 24 hours, in case someone reports them. A reported message stays until Dormer's creator decides.</li>
<li><strong>The guestbook:</strong> your note is checked by the AI, translated, then visible to the village until you or your host erase it.</li>
<li><strong>Greetings:</strong> the ones you leave for a neighbor who's away are erased once seen, or after about 60 days.</li>
<li><strong>Friends and "I'm done":</strong> the server keeps your list of friends. "I'm done" only tells them that a timer or a download has finished. Never the name of the task or the file. The message is erased after about an hour.</li>
<li><strong>Shared dates:</strong> your friend sees the name, the emoji and the date you share. Nothing else from your calendar.</li>
<li><strong>Blocking and reporting:</strong> a blocked neighbor no longer sees you and isn't told. The reason for a report goes to Dormer's creator. The other person doesn't know who reported them.</li>
<li><strong>Leaving the village:</strong> your notes, friends, greetings and shared dates are erased from the server too. Only a writing ban still in force is kept until it ends.</li>
<li><strong>Where:</strong> at Cloudflare, like the rest of the village. The AI that checks and translates also runs at Cloudflare.</li>
</ul>

<h2 id="polls">Polls in News</h2>
<p>Nothing is sent until you vote. When you vote, your Mac sends your choice and a random key, different for each poll. The key is only used to replace your vote if you change your mind. The server keeps your choice with that key, without your name or your IP address. Dormer only shows totals.</p>

<h2 id="ideas">Your ideas and comments (optional)</h2>
<p>If you suggest an idea or write a comment in News, your text, your nickname and your companion are visible to everyone once accepted. An automatic filter at Cloudflare reads them first. When it is unsure, the maker of Dormer decides.</p>
<p><strong>Help with reviewing and replying:</strong> Claude (Anthropic) can help the maker of Dormer. It receives your text and your nickname, sometimes before they are published, never your email address or your IP address. The maker of Dormer approves every decision and every reply prepared with it.</p>
<p><strong>Removing a text:</strong> if you remove an idea or a comment, it disappears right away for everyone. The server keeps a private copy for 30 days at most, then deletes it. A text that was not accepted is deleted within the same time.</p>

<h2 id="workshop">The Workshop (optional)</h2>
<p>What you make in the Workshop stays on your Mac until you share it.</p>
<ul>
<li><strong>What is sent if you share:</strong> the content of the item (a drawing and its images, a rule, an extension or a command), its name, its sentence, its symbol and your nickname.</li>
<li><strong>Review:</strong> the maker of Dormer reads every item before anyone can see it. A submission that isn't reviewed is erased after 30 days. A new nickname also goes through an automatic filter at Cloudflare.</li>
<li><strong>What others see:</strong> the item, its name, its sentence and your nickname.</li>
<li><strong>Your profile:</strong> the server keeps a fingerprint of your profile key, to recognize your submissions. The key stays on your Mac.</li>
<li><strong>Adding or reporting an item:</strong> the server adds 1 to a total. It doesn't keep who did it.</li>
<li><strong>Your pictures:</strong> the pictures you choose for an extension stay on your Mac, unless you ask to attach them. Their place and date are then removed before sending.</li>
<li><strong>Help with reviewing:</strong> ChatGPT (OpenAI) can help the maker of Dormer review an item. It receives its name, its sentence and its content, never your nickname, your profile or your pictures. If you write your real name in the code of the item, it is sent too.</li>
<li><strong>Remixing:</strong> if you allow it, others can make their own version of your item. It shows your nickname. If you withdraw the original, your nickname is erased from those versions too.</li>
<li><strong>Telling the author about a problem:</strong> only if you click, the server adds 1 to a total for that version and that kind of problem. It doesn't keep who did it.</li>
<li><strong>Withdrawing an item:</strong> its content, its sentence and your nickname are erased from the server. If it was online, its name, symbol and fingerprint stay, so it can be blocked if it's dangerous. People who already added it keep their copy.</li>
<li><strong>Where:</strong> a service hosted by Cloudflare. Your IP address is only used to limit the number of requests per minute. It isn't stored.</li>
</ul>

<h2 id="shared-lists">Shared lists (optional)</h2>
<p>Nothing is sent until you invite someone or accept an invitation.</p>
<ul>
<li><strong>What is sent:</strong> the items on this list, its title, the first names you typed and your little notes. They are encrypted on your Mac before being sent, and the server doesn't have the key. Nothing else on your Mac is shared.</li>
<li><strong>What the server sees:</strong> how many people share the list, when their Macs are connected, and when something changes. Not what is written.</li>
<li><strong>What the others see:</strong> the list, your first name, your little notes, and whether your Mac is connected.</li>
<li><strong>How long:</strong> an invitation lasts two days and works once. A little note is erased from the server as soon as it is received, or after 30 days. A list nobody opens anymore is erased from the server after 90 days.</li>
<li><strong>Stopping:</strong> if the person who started sharing stops it, everything is erased from the server. If you leave, your place is erased. Everyone keeps a copy on their own Mac.</li>
<li><strong>The invitation link:</strong> it contains the key. Send it only to the person you invite.</li>
<li><strong>Where:</strong> a service hosted by Cloudflare. Your IP address is only used to limit the number of requests per minute. It isn't stored.</li>
</ul>

<h2>The dormernotch.com website</h2>
<p>The website uses Cloudflare Web Analytics to count visits: page views, country, browser, referring site. There are no cookies and no tracking across pages or sites, and no data is used to recognize you or for ads. Only totals are visible.</p>
<p>At the bottom of the home page, badges from sites that feature Dormer (such as MacTools Pro) are loaded from those sites: they see the IP address used to connect, as with any image from another site.</p>
<p>On the home page, the Dormer Pro buy button opens Polar's checkout on top of the page. Its script is loaded from jsDelivr (cdn.jsdelivr.net), which sees the IP address used to connect. What you enter to pay goes straight to Polar, never to Dormer.</p>

<h2 id="internet">Features that use the internet</h2>
<ul>
<li><strong>Copied link previews:</strong> the linked page is requested from its site (see <em>Clipboard</em>).</li>
<li><strong>AI service status:</strong> while the AI usage page is open, Dormer reads Anthropic's and OpenAI's public status pages (status.anthropic.com and status.openai.com), at most every 10 minutes.</li>
<li><strong>Website icons (off by default):</strong> for a web notification or an unknown 2FA service, Dormer asks the site once for its icon, then keeps it on your Mac.</li>
<li><strong>Dormer Pro price:</strong> the Dormer Pro page in settings asks dormernotch.com for the current price.</li>
<li><strong>Custom widgets and activities (Dormer Pro):</strong> Dormer calls the address or runs the command you gave it.</li>
<li><strong>Updates:</strong> Dormer asks GitHub whether a new version exists, and only installs an update signed with the same certificate as the installed app or with Dormer's Apple "Developer ID" certificate.</li>
<li><strong>Pro license:</strong> your license key is checked with Polar, which handles purchases. When you activate it, Dormer also sends your Mac's name (the one in System Settings › General › About), so you can tell your Macs apart on your Polar customer page.</li>
<li><strong>Weather:</strong> the Mac's approximate location (to about 1 km) or the city name is sent to Open-Meteo, for the forecast and air quality. The city you type in settings is looked up with Open-Meteo too.</li>
<li><strong>Markets (Dormer Pro):</strong> the crypto you follow is requested from CoinGecko, with no account. Stocks and indices are requested from Twelve Data, and news from Finnhub, with your own key, only if you add one. Exchange rates come from Frankfurter (European Central Bank rates). Only the symbols you follow are sent, and only while the widget is on screen or an alert is set. Your portfolio stays on your Mac.</li>
<li><strong>Calculator:</strong> for currency conversions, Dormer asks Frankfurter for the day's rates and sends nothing else.</li>
<li><strong>GitHub, GitLab, Vercel and Tasks widgets:</strong> GitHub is read through GitHub's official gh tool, signed in with your account. GitLab (gitlab.com or your own server), Vercel and Todoist are requested directly, with your key. Only what the widget shows is requested. Reminders stays on your Mac.</li>
<li><strong>Companion (Dormer Pro):</strong> with Apple Intelligence, everything happens on your Mac. With Ollama or LM Studio, Dormer only talks to the model on your own Mac (127.0.0.1).</li>
<li><strong>Codex installation:</strong> if you ask Dormer to install Codex for ChatGPT, it downloads OpenAI's official tool from GitHub.</li>
<li><strong>Live scores (ESPN):</strong> when you enable this feature, Dormer requests scores, team lists and tennis rankings directly from <code>site.api.espn.com</code>. The requests specify the sport and league. Dormer filters results by your favorites on your Mac and loads logos or flags provided with the results. You do not need an ESPN account. ESPN sees the public IP address used to connect. You can turn off the feature in <strong>Settings › Sports › Follow my teams</strong>. <a href="https://support.espn.com/hc/en-us/articles/360035445411-Privacy-Policy">ESPN privacy policy</a>.</li>
<li><strong>Lyrics and artwork:</strong> the song title and artist are sent to lrclib.net and Apple's iTunes search, then to Deezer's search when iTunes does not find the cover. For music playing in a browser, the cover is loaded from the site that plays it. From version 1.4, if the cover of a Spotify song is missing, Dormer asks Spotify for it and only sends the song's identifier.</li>
<li><strong>Shazam:</strong> a sound fingerprint, not the recording, is sent to Shazam (Apple) to recognize the song. The cover of the song found is then loaded from Apple's servers.</li>
<li><strong>Asking Claude or ChatGPT:</strong> the question goes through the Claude Code or ChatGPT tool installed on your Mac, with your own account. Dormer has no server in between. A screenshot or a file is attached only if you add it or turned on "see the screen".</li>
<li><strong>Listen together and Share nearby:</strong> Macs talk directly, encrypted, over the local network or Bluetooth. No server is used. Nearby Macs see your Mac's name, so they know who is sharing.</li>
<li><strong>Floating player (Dormer Pro, from version 1.3):</strong> if you open the Artist panel, the artist's name is sent to Wikidata, and the photo is loaded from Wikimedia Commons.</li>
<li><strong>Today's sales (Dormer Pro, from version 1.3):</strong> Dormer reads your sales directly from Polar and Stripe, with the key you add. Dormer's creator doesn't see them.</li>
<li><strong>LocalSend (off at first, from version 1.3):</strong> your files go straight to the other device, over your local network. No server is used. Nearby devices see the name set in settings, "Mac with Dormer" at first. If the other device doesn't use encryption, Dormer tells you before sending.</li>
</ul>

<h2 id="news">News from Dormer</h2>
<p>If you buy Dormer Pro, Dormer may email you its news and offers, unless you tick the opt-out box at checkout. You can also sign up on <a href="/news/">the site</a>. Important notices (security, a major problem, your licence) are sent to customers even without that news. Emails are sent through Brevo (a French company), which keeps your email address and, if you gave it, your name. Every news email has an unsubscribe link, and you can also write to info@dormernotch.com. The address attached to a problem report is never used for this.</p>
<h2>Your rights</h2>
<p>You can ask to see, correct or delete your diagnostics at any time. Email {CONTACT} with your signature (shown in the diagnostic window) or the email you used. To get a new signature, reset Dormer's settings. You can also complain to your data protection authority.</p>
<p>You can also object to a processing, ask to restrict it or get your data in a portable format, by writing to the same address.</p>
<p>The controller of this data is Dormer's publisher: see the <a href="{PATHS['legal']['en']}">legal notice</a>.</p>

<h2>Legal bases and transfers</h2>
<p>Diagnostics are sent with your consent (the Send button); you can withdraw it at any time by asking for their deletion. The install count relies on Dormer's legitimate interest in knowing how many people install it. The other anonymous statistics are sent with your consent, and you can turn them off at any time. The website's visit counts rely on Dormer's legitimate interest in knowing how many people visit it: they contain no personal data. Checking a Pro license is needed to provide what you bought (the contract).</p>
<p>Polar processes purchases as Merchant of Record: the name, email, billing address and payment details you enter at checkout are handled by Polar as its own controller, under its own privacy policy. Dormer receives your email and license key from Polar, to help you if something goes wrong.</p>
<p>Cloudflare, GitHub and Polar may process data in the United States. These transfers rely on the EU–US Data Privacy Framework for certified companies, or on the European Commission's standard contractual clauses.</p>""",
}

# ---------------------------------------------------------------- Mentions légales

LEGAL = {
"fr": f"""<h2>Éditeur</h2>
<p><strong>Yanis Ziani Toumi EI</strong>, entrepreneur individuel (micro-entreprise), nom commercial Dormer.<br>Gaillard (74), France.<br>SIREN 133 955 559. RCS Thonon-les-Bains 133 955 559.<br>TVA non applicable, art. 293 B du CGI.<br>Contact : {CONTACT}</p>
<p>Directeur de la publication : Yanis Ziani Toumi.</p>

<h2>Hébergement</h2>
<p><strong>Site dormernotch.com et service de diagnostic :</strong> Cloudflare, Inc., 101 Townsend St, San Francisco, CA 94107, États-Unis.</p>
<p><strong>Téléchargements et code public :</strong> GitHub, Inc., 88 Colin P. Kelly Jr. Street, San Francisco, CA 94107, États-Unis.</p>

<h2>Ventes de Dormer Pro</h2>
<p>Les achats de Dormer Pro sont encaissés par Polar (polar.sh), qui agit comme revendeur : c'est Polar qui facture, perçoit la TVA et gère les remboursements, selon ses propres conditions affichées au moment de l'achat. Voir aussi les <a href="{PATHS['terms']['fr']}">conditions d'utilisation</a>.</p>

<h2>Données personnelles</h2>
<p>Voir la page <a href="{PATHS['privacy']['fr']}">Confidentialité</a>.</p>

<h2>Propriété intellectuelle</h2>
<p>Le nom Dormer, son icône, l'application et le contenu de ce site appartiennent à Yanis Ziani Toumi, sauf mention contraire. Le code publié dans le <a href="{SOURCE}">dossier source</a> est publié pour être lu et vérifié, pas pour être réutilisé : tous droits réservés, voir la <a href="{LICENSE_URL}">licence</a>. Mentionner, citer et faire un lien vers Dormer reste permis.</p>""",

"en": f"""<h2>Publisher</h2>
<p><strong>Yanis Ziani Toumi EI</strong>, sole trader (French micro-entreprise), trading as Dormer.<br>Gaillard (74), France.<br>SIREN 133 955 559. RCS Thonon-les-Bains 133 955 559.<br>VAT not applicable, article 293 B of the French Tax Code.<br>Contact: {CONTACT}</p>
<p>Publication director: Yanis Ziani Toumi.</p>

<h2>Hosting</h2>
<p><strong>dormernotch.com and the diagnostics service:</strong> Cloudflare, Inc., 101 Townsend St, San Francisco, CA 94107, United States.</p>
<p><strong>Downloads and public code:</strong> GitHub, Inc., 88 Colin P. Kelly Jr. Street, San Francisco, CA 94107, United States.</p>

<h2>Dormer Pro sales</h2>
<p>Dormer Pro purchases are processed by Polar (polar.sh), acting as reseller: Polar invoices, collects VAT and handles refunds, under its own terms shown at checkout. See also the <a href="{PATHS['terms']['en']}">terms of use</a>.</p>

<h2>Personal data</h2>
<p>See the <a href="{PATHS['privacy']['en']}">Privacy</a> page.</p>

<h2>Intellectual property</h2>
<p>The Dormer name, its icon, the app and this site's content belong to Yanis Ziani Toumi unless stated otherwise. The code published in the <a href="{SOURCE}">source folder</a> is published to be read and checked, not to be reused: all rights reserved, see the <a href="{LICENSE_URL}">license</a>. Mentioning, quoting and linking to Dormer is allowed.</p>""",
}

# ---------------------------------------------------------------- Conditions d'utilisation

TERMS = {
"fr": f"""<h2>L'essentiel</h2>
<p>En installant ou en utilisant Dormer, tu acceptes ces conditions. Elles sont courtes : Dormer est gratuit, Dormer Pro s'achète une seule fois, et tu peux arrêter de l'utiliser quand tu veux. Une question : {CONTACT}.</p>

<h2>Qui fournit Dormer</h2>
<p>Dormer est créé et publié par Yanis Ziani Toumi EI, entrepreneur individuel (micro-entreprise), nom commercial Dormer, Gaillard (74), France. SIREN 133 955 559. RCS Thonon-les-Bains 133 955 559. TVA non applicable, art. 293 B du CGI (voir les <a href="{PATHS['legal']['fr']}">mentions légales</a>).</p>

<h2>Dormer gratuit et Dormer Pro</h2>
<ul>
<li><strong>Gratuit :</strong> la notch, la musique, le calendrier, la météo et les autres fonctions de base restent gratuites, sans limite de durée. Sans Pro, le presse-papiers montre 25 éléments, l'étagère garde 5 fichiers, et tu ne peux pas ajouter, retirer ni agrandir de widgets.</li>
<li><strong>Essai :</strong> au premier lancement, l’essai des fonctions Pro démarre et dure 14 jours, sans carte bancaire. À la fin de l'essai, les fonctions Pro se mettent en pause ; tes réglages sont gardés.</li>
<li><strong>Dormer Pro :</strong> {PRICE['fr']}{PRICE_NOTE['fr']}, payé une seule fois, sans abonnement. Le prix affiché au moment de l'achat fait foi.</li>
<li><strong>Licence :</strong> une licence Dormer Pro s'active sur deux Mac. Pour passer à un autre Mac, désactive-la dans les réglages de Dormer sur l'ancien, puis active-la sur le nouveau.</li>
<li><strong>Mises à jour :</strong> les versions publiées après ton achat restent incluses, sans nouveau paiement.</li>
</ul>

<h2>L'achat</h2>
<p>Les achats sont encaissés par <strong>Polar</strong> (polar.sh), qui agit comme revendeur officiel : Polar établit la facture, perçoit la TVA et traite les remboursements, selon ses propres conditions affichées au moment du paiement. Si tu as un problème avec un achat, écris aussi à {CONTACT} : je t'aiderai à le régler.</p>

<h2>Droit de rétractation</h2>
<p>Dormer Pro est un contenu numérique fourni tout de suite : la clé de licence t'est envoyée par e-mail juste après le paiement. En achetant, tu demandes cette fourniture immédiate et tu reconnais perdre ton droit de rétractation de 14 jours dès que la clé t'est envoyée (article L221-28 du Code de la consommation). L'essai gratuit de 14 jours sert justement à essayer Dormer Pro avant de l'acheter. Tu gardes dans tous les cas la garantie légale de conformité : si Dormer Pro ne marche pas comme décrit, écris à {CONTACT}.</p>

<h2>Ta clé de licence</h2>
<ul>
<li>Après l'achat, tu reçois une clé de licence par e-mail. Elle est personnelle : tu peux l'utiliser sur tes propres Mac, dans la limite indiquée au moment de l'achat.</li>
<li>Tu ne peux pas la revendre, la partager publiquement ni la distribuer.</li>
<li>Pour changer de Mac, clique sur « Retirer de ce Mac » dans les réglages de Dormer, puis active la clé sur le nouveau.</li>
<li>Une clé obtenue par fraude, ou remboursée, peut être désactivée.</li>
</ul>

<h2>Ce que tu peux faire avec Dormer</h2>
<p>Tu peux utiliser Dormer sur tes Mac, pour un usage personnel ou professionnel. Tu ne peux pas contourner le système de licence, ni revendre ou redistribuer l'app modifiée en la présentant comme Dormer. Le code publié dans le <a href="{SOURCE}">dossier source</a> est publié pour être lu et vérifié : il reste sous la <a href="{LICENSE_URL}">licence</a> du dépôt (tous droits réservés).</p>

<h2>Les services d'autres sociétés</h2>
<p>Certaines fonctions s'appuient sur des services tiers que tu choisis d'utiliser : Spotify et Musique d'Apple, Shazam, les paroles et les pochettes (lrclib, iTunes, Deezer), la météo (Open-Meteo), les scores (ESPN), la bourse (CoinGecko, Twelve Data, Finnhub, Frankfurter), GitHub, GitLab, Vercel et Todoist, ChatGPT, Claude et les autres agents de code que tu utilises (avec ton propre compte), Polar pour les achats. Ces services ont leurs propres conditions, et Dormer n'est affilié à aucun d'eux. Les fonctions d'IA du compagnon utilisent l'IA d'Apple directement sur ton Mac : rien n'est envoyé. Le détail des données est sur la page <a href="{PATHS['privacy']['fr']}">Confidentialité</a>.</p>

<h2 id="whatsapp-web">Envoyer par WhatsApp Web (option)</h2>
<p>Dormer peut ouvrir tes discussions, écrire, réagir, modifier et envoyer à ta place dans une page WhatsApp Web cachée. Cette option est éteinte au départ : tu l'allumes toi-même, après un avertissement. WhatsApp ne l'autorise pas. WhatsApp peut limiter, suspendre ou fermer ton compte pour toujours, même avec peu d'envois. L'option peut cesser de marcher à tout moment.</p>
<p>Dormer n'est lié ni à WhatsApp ni à Meta. Dans les limites permises par la loi, Dormer décline toute responsabilité si ton compte est limité ou bloqué. Tes droits de consommateur restent entiers.</p>

<h2>Fonctions qui touchent à tes fichiers et à tes enregistrements</h2>
<p>Le Ménage peut supprimer des fichiers et désinstaller des apps, après ta confirmation : vérifie ce que tu choisis. Si tu enregistres une réunion, un appel ou ton écran, c'est à toi de prévenir les personnes concernées et de respecter la loi de ton pays.</p>

<h2>Garantie et responsabilité</h2>
<p>Dormer est fourni tel quel, par une seule personne. Je fais de mon mieux pour qu'il marche bien et sans danger, mais je ne peux pas garantir qu'il sera toujours sans erreur, ni qu'il marchera avec toutes les futures versions de macOS. Rien dans ces conditions ne retire les droits que la loi te donne en tant que consommateur, notamment la garantie légale de conformité et la réparation d'un dommage causé par ma faute.</p>

<h2>Changements</h2>
<p>Ces conditions peuvent évoluer, par exemple si une fonction change. La date en haut de la page indique la dernière version. Un changement ne retire jamais ce que tu as déjà acheté.</p>

<h2>Droit applicable</h2>
<p>Ces conditions sont soumises au droit français. En cas de désaccord, écris d'abord à {CONTACT} pour trouver une solution à l'amiable. Si tu habites dans l'Union européenne, tu gardes les protections de la loi de ton pays.</p>""",

"en": f"""<h2>The short version</h2>
<p>By installing or using Dormer, you agree to these terms. They're short: Dormer is free, Dormer Pro is a one-time purchase, and you can stop using it whenever you like. Questions: {CONTACT}.</p>

<h2>Who provides Dormer</h2>
<p>Dormer is made and published by Yanis Ziani Toumi EI, sole trader (French micro-entreprise), trading as Dormer, Gaillard (74), France. SIREN 133 955 559. RCS Thonon-les-Bains 133 955 559. VAT not applicable, article 293 B of the French Tax Code (see the <a href="{PATHS['legal']['en']}">legal notice</a>).</p>

<h2>Free Dormer and Dormer Pro</h2>
<ul>
<li><strong>Free:</strong> the notch, music, calendar, weather and the other core features stay free, with no time limit. Without Pro, the clipboard shows 25 items, the shelf holds 5 files, and you can't add, remove or resize widgets.</li>
<li><strong>Trial:</strong> the 14-day Pro trial starts when you first open Dormer, no card needed. When the trial ends, Pro features pause; your settings are kept.</li>
<li><strong>Dormer Pro:</strong> {PRICE['en']}{PRICE_NOTE['en']}, paid once, no subscription. The price shown at checkout is the one that applies.</li>
<li><strong>License:</strong> a Dormer Pro license activates on two Macs. To move to another Mac, deactivate it in Dormer's settings on the old one, then activate it on the new one.</li>
<li><strong>Updates:</strong> versions released after your purchase stay included, at no extra cost.</li>
</ul>

<h2>Buying</h2>
<p>Purchases are processed by <strong>Polar</strong> (polar.sh), acting as Merchant of Record: Polar issues the invoice, collects VAT and handles refunds, under its own terms shown at checkout. If you have a problem with a purchase, also write to {CONTACT} and I'll help sort it out.</p>

<h2>Right of withdrawal</h2>
<p>Dormer Pro is digital content supplied straight away: your license key is emailed right after payment. By buying, you ask for this immediate supply and acknowledge that you lose your 14-day right of withdrawal once the key is sent (EU Directive 2011/83/EU, article 16(m)). The free 14-day trial is there so you can try Dormer Pro before buying it. You always keep the legal guarantee of conformity: if Dormer Pro doesn't work as described, write to {CONTACT}.</p>

<h2>Your license key</h2>
<ul>
<li>After buying, you get a license key by email. It's personal: you can use it on your own Macs, up to the limit shown at checkout.</li>
<li>You can't resell it, share it publicly or distribute it.</li>
<li>To move to a new Mac, click “Remove from this Mac” in Dormer's settings, then activate the key on the new one.</li>
<li>A key obtained by fraud, or refunded, may be deactivated.</li>
</ul>

<h2>What you can do with Dormer</h2>
<p>You can use Dormer on your Macs, for personal or work use. You can't bypass the license system, or resell or redistribute a modified app presented as Dormer. The code published in the <a href="{SOURCE}">source folder</a> is published to be read and checked: it stays under the repository's <a href="{LICENSE_URL}">license</a> (all rights reserved).</p>

<h2>Other companies' services</h2>
<p>Some features rely on third-party services you choose to use: Spotify and Apple Music, Shazam, lyrics and artwork (lrclib, iTunes, Deezer), weather (Open-Meteo), sports scores (ESPN), markets (CoinGecko, Twelve Data, Finnhub, Frankfurter), GitHub, GitLab, Vercel and Todoist, ChatGPT, Claude and the other coding agents you use (with your own account), and Polar for purchases. These services have their own terms, and Dormer isn't affiliated with any of them. The companion's AI features use Apple's on-device AI on your Mac: nothing is sent. Data details are on the <a href="{PATHS['privacy']['en']}">Privacy</a> page.</p>

<h2 id="whatsapp-web">Sending with WhatsApp Web (optional)</h2>
<p>Dormer can open your chats, type, react, edit and send for you in a hidden WhatsApp Web page. This option is off at first: you turn it on yourself, after a warning. WhatsApp doesn't authorize it. WhatsApp may restrict, suspend or permanently close your account, even with few messages. The option may stop working at any time.</p>
<p>Dormer isn't affiliated with WhatsApp or Meta. To the extent permitted by law, Dormer accepts no liability if your account is restricted or banned. Your consumer rights are unaffected.</p>

<h2>Features that touch your files and recordings</h2>
<p>Cleanup can delete files and uninstall apps after you confirm, so check what you select. If you record a meeting, a call or your screen, it's up to you to tell the people involved and to follow your country's law.</p>

<h2>Warranty and liability</h2>
<p>Dormer is provided as is, by one person. I do my best to make it work well and safely, but I can't promise it will always be free of bugs, or that it will work with every future macOS version. Nothing in these terms takes away the rights the law gives you as a consumer, including the legal guarantee of conformity and compensation for damage caused by my fault.</p>

<h2>Changes</h2>
<p>These terms may change, for example when a feature changes. The date at the top of the page shows the latest version. A change never takes away something you've already bought.</p>

<h2>Governing law</h2>
<p>These terms are governed by French law. If there's a disagreement, write to {CONTACT} first so we can settle it amicably. If you live in the European Union, you keep the protections of your own country's law.</p>""",
}

# ---------------------------------------------------------------- Versions et empreintes

VERIFY = {
"fr": f"""<h2>Vérifier ton téléchargement</h2>
<p>Dormer est signé et notarisé par Apple. Voici comment vérifier que ton fichier vient bien de son créateur et n'a pas été modifié.</p>
<h3>1. L'empreinte du fichier</h3>
<p>Dans le Terminal, dans le dossier où se trouve le fichier :</p>
<pre dir="ltr">shasum -a 256 Dormer.dmg</pre>
<pre dir="ltr">shasum -a 256 Dormer.zip</pre>
<p>Le résultat doit être identique à l'empreinte SHA-256 de ta version ci-dessous. Elle est aussi écrite dans les notes de la version sur GitHub.</p>
<h3>2. La signature et la notarisation</h3>
<p>Dormer est signé avec un certificat « Developer ID » d'Apple (équipe <strong>Y7327TVJK6</strong>) et notarisé. Pour le vérifier :</p>
<pre>spctl --assess --type execute --verbose=2 /Applications/Dormer.app
codesign -dv --verbose=2 /Applications/Dormer.app</pre>
<p>La première commande doit répondre « accepted » avec « Notarized Developer ID ». Dormer refuse toute mise à jour qui n'est pas signée par cette équipe ou par le certificat de l'app installée.</p>
<h3>Avec Homebrew</h3>
<pre>{BREW}</pre>
<p>Homebrew vérifie l'empreinte du fichier pour toi.</p>
<h2>Toutes les versions</h2>""",

"en": f"""<h2>Check your download</h2>
<p>Dormer is signed and notarized by Apple. Here's how to check that your file comes from its creator and hasn't been changed.</p>
<h3>1. The file's fingerprint</h3>
<p>In Terminal, in the folder that holds the file:</p>
<pre dir="ltr">shasum -a 256 Dormer.dmg</pre>
<pre dir="ltr">shasum -a 256 Dormer.zip</pre>
<p>The result must match the SHA-256 of your version below. It's also written in the version's notes on GitHub.</p>
<h3>2. Signature and notarization</h3>
<p>Dormer is signed with an Apple "Developer ID" certificate (team <strong>Y7327TVJK6</strong>) and notarized. To check:</p>
<pre>spctl --assess --type execute --verbose=2 /Applications/Dormer.app
codesign -dv --verbose=2 /Applications/Dormer.app</pre>
<p>The first command must answer "accepted" with "Notarized Developer ID". Dormer refuses any update not signed by this team or by the installed app's certificate.</p>
<h3>With Homebrew</h3>
<pre>{BREW}</pre>
<p>Homebrew checks the file's fingerprint for you.</p>
<h2>All versions</h2>""",
}


def _day(iso: str, lang: str) -> str:
    import datetime
    d = datetime.date.fromisoformat(iso)
    months = {"en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
              "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]}
    m = months[lang][d.month - 1]
    return f"{m} {d.day}, {d.year}" if lang == "en" else f"{d.day} {m} {d.year}"


EN_HEADINGS = {"what's new", "new", "new features", "fixes", "bug fixes", "improvements", "changes"}


def _split_notes(notes: str) -> tuple[list, list | None]:
    """From 0.10 the GitHub note is French, then English: the English part starts at the first
    English heading (« - **What's new** », « - **Fixes** »…), or just after « - **English** ». Older notes are French only (None)."""
    lines = [l.strip() for l in notes.splitlines() if l.strip()]
    for i, l in enumerate(lines):
        h = re.fullmatch(r"[•\-*]\s*\*\*(.+?)\*\*", l)
        name = h.group(1).strip().lower().replace("’", "'") if h else ""
        if i and name == "english":  # « - **English** » only separates the two parts: shown in neither
            return lines[:i], lines[i + 1:]
        if i and name in EN_HEADINGS:
            return lines[:i], lines[i:]
    return lines, None


def _releases(lang: str, hooks: dict | None = None) -> str:
    """hooks (languages added by i18n.py): note(version, line) -> translation, day(iso), vt (link text)."""
    hooks = hooks or {}
    path = ROOT.parent / "data" / "releases.json"
    rels = json.loads(path.read_text()) if path.exists() else []
    out = []
    for index, r in enumerate(rels):
        # data/notes/<version>.md : la version détaillée, pour le site seulement (GitHub et l'app ont la courte)
        own = ROOT.parent / "data" / "notes" / f'{r["version"]}.md'
        notes = re.sub(r"<!--.*?-->", "", own.read_text(encoding="utf-8"), flags=re.S) if own.exists() else r["notes"]
        lines, english = _split_notes(notes)
        if lang == "en" and english:
            lines = english
        if "note" in hooks:
            # translations are keyed on the French line; a note with an English part that isn't
            # fully translated shows that English part as written
            def trl(l, v=r["version"]):
                bare = re.sub(r"^[-*]\s+", "", l)
                t = hooks["note"](v, bare)
                return l[:len(l) - len(bare)] + t if t else None
            done = [trl(l) for l in lines]
            shown_en = bool(english) and None in done
            lines = english if shown_en else [t or l for t, l in zip(done, lines)]
        bullets = [l for l in lines if l[:1] in "•-*"]
        intro = [l for l in lines if l[:1] not in "•-*" and not l.lower().startswith(("nouveautés", "what's new"))]
        body, items = "", []
        for l in (bullets or intro) + [None]:
            # Une puce entièrement en gras (« - **Corrections** ») ouvre une rubrique
            title = re.fullmatch(r"[•\-*]\s*\*\*(.+?)\*\*", l) if l else None
            if (l is None or title) and items:
                body += "<ul>" + "".join(f"<li>{html.escape(i)}</li>" for i in items) + "</ul>"
                items = []
            if title:
                body += f"<h4>{html.escape(title.group(1))}</h4>"
            elif l is not None:
                items.append(l.lstrip("•-* ").replace("**", "") if bullets else l)
        if "note" in hooks and shown_en:
            body = f'<div dir="ltr">{body}</div>'  # English inside an Arabic page reads left to right
        sep = " : " if lang == "fr" else ": "
        sha = "".join(
            f'<p class="sum" dir="ltr">Dormer.{ext} · SHA-256{sep}<code>{html.escape(digest)}</code></p>'
            for ext in ("dmg", "zip") if (digest := r.get(f"sha256_{ext}"))
        )
        vt = (f'<p class="sum"><a href="{r["virustotal"]}">ZIP · {hooks.get("vt") or ("Analyse antivirus (VirusTotal)" if lang == "fr" else "Antivirus scan (VirusTotal)")}</a></p>'
              if index == 0 and r.get("virustotal") else "")
        github = f' · <a href="{r["url"]}">GitHub</a>' if index == 0 else ""
        out.append(f'<div class="rel"><h3>Dormer {html.escape(r["version"])}</h3>'
                   f'<p class="when">{hooks["day"](r["date"]) if "day" in hooks else _day(r["date"], lang)}{github}</p>{body}{sha}{vt}</div>')
    if not out:
        out.append("<p>—</p>")
    english = [r["version"] for r in rels if _split_notes(r["notes"])[1]]
    note = "" if lang != "en" or hooks else (
        f"<p>Notes before Dormer {html.escape(english[-1])} are written in French.</p>" if english
        else "<p>Les notes des versions sont écrites en français.</p>")
    return note + "\n".join(out)


def _press(lang: str) -> str:
    fr = lang == "fr"
    rel = json.loads((ROOT.parent / "data" / "releases.json").read_text())
    rel = rel[0] if isinstance(rel, list) else rel
    version = rel["version"]
    shots_en = ["All your little apps, under one roof", "Drop files on the notch, then send them",
                "Answer your AI coding agent from the notch", "The notch lights up when something happens",
                "Drag a window to the notch to snap it"]
    shots_fr = ["Toutes les petites apps sous un même toit", "Déposer des fichiers sur l'encoche, puis les envoyer",
                "Répondre à son agent de code IA depuis l'encoche", "L'encoche s'allume quand il se passe quelque chose",
                "Glisser une fenêtre vers l'encoche pour la ranger"]
    tag = "fr" if fr else "en"
    figs = "\n".join(
        f'<figure><a href="/press/dormer-{i}-{tag}.png"><img src="/press/dormer-{i}-{tag}-mini.jpg" width="640" height="383" '
        f'loading="lazy" alt="{html.escape(t)}"></a><figcaption>{html.escape(t)}</figcaption></figure>'
        for i, t in enumerate(shots_fr if fr else shots_en, 1))
    if fr:
        return f"""<h2>En bref</h2>
<p><strong>Dormer transforme l'encoche du MacBook en boîte à outils.</strong> Une app Mac qui réunit plus de 35 petits outils (étagère à fichiers, presse-papiers, minuteur, calendrier, musique et paroles, rangement des fenêtres…) au même endroit : sous l'encoche, en haut de l'écran.</p>
<p>Dormer est développé seul par Yanis Ziani, développeur indépendant en France. La version 1.0 est sortie le 14 décembre 2026.</p>

<h2>Les faits</h2>
<ul class="facts">
<li><strong>Prix :</strong> gratuit pour commencer. Dormer Pro est un achat unique, sans abonnement, à {PRICE['fr']} TVA comprise, valable pour 2 Mac. Essai de Pro de 14 jours, sans compte.</li>
<li><strong>Configuration :</strong> Mac à puce Apple (M1 ou plus récente), macOS 14.2 ou plus récent. Fonctionne aussi sur les Mac sans encoche.</li>
<li><strong>Langues :</strong> 11 (français, anglais, allemand, espagnol, italien, portugais, japonais, chinois simplifié, arabe, hindi, russe).</li>
<li><strong>Version actuelle :</strong> {version} (<a href="{PATHS['changelog']['fr']}">notes de version</a>).</li>
<li><strong>Téléchargement :</strong> <a href="/download">dormernotch.com/download</a>, ou avec Homebrew : <code>{BREW}</code></li>
</ul>

<h2>Ce qui le distingue</h2>
<p>Il existe beaucoup d'apps d'encoche. Dormer a des choses plus rares :</p>
<ul>
<li>un chat en pixels vit dans l'encoche (Pro) ;</li>
<li>on écoute la même musique à plusieurs, entre Mac voisins équipés de Dormer (Pro) ;</li>
<li>quand un agent de code IA veut lancer une commande, on l'accepte ou on la refuse depuis l'encoche (Pro) ;</li>
<li>un ménage du Mac où rien ne part sans confirmation, des codes de double authentification chiffrés sur le Mac, une alerte quand un workflow GitHub ou un pipeline GitLab échoue (Pro) ;</li>
<li>les serveurs SSH s'ouvrent depuis la palette de commandes.</li>
</ul>

<h2>Tous les outils</h2>
<h3>25 en gratuit</h3>
<p>Étagère à fichiers, compression et archives, conversion, captures annotées, texte d'une image, loupe et pipette, presse-papiers, palette de commandes, emoji, actions sur le texte sélectionné, outils pour développeurs, rangement des fenêtres, anti-veille, calculatrice, minuteur, notes, calendrier, météo, miroir, téléprompteur, musique et paroles, reconnaissance de chansons, performances du Mac, batterie des accessoires, verrouillage du clavier pour le nettoyer.</p>
<h3>12 de plus avec Pro</h3>
<p>⌥Tab comme sous Windows, aperçus des fenêtres au survol, barre des menus rangée, enregistrement d'écran, dictée, volume par app, ménage et désinstallation, codes 2FA, tri automatique des dossiers, scores en direct, bourse, notes de réunion.</p>
<p>Et aussi : le code reçu par SMS ou e-mail se copie en un clic (gratuit), et les cartes Anki (Pro).</p>
<h3>Nouveau dans la 1.4</h3>
<p>En gratuit : DormerCraft, pour créer son propre widget en le décrivant à son IA (Claude, Codex, Antigravity ou Grok Build) ou en le dessinant, et une galerie de créations à parcourir.</p>
<p>Avec Pro : ajouter ces créations à l'encoche, et des listes chiffrées à remplir jusqu'à cinq personnes.</p>
<h3>Nouveau dans la 1.3</h3>
<p>En gratuit : le village en direct avec ses voisins et sa bibliothèque, les fichiers et les rendez-vous dans la palette de commandes, l'échange de fichiers avec LocalSend, les sons de clavier mécanique.</p>
<p>Avec Pro : le lecteur flottant, la musique sur l'écran verrouillé, l'écoute avec un voisin du village, un petit terminal, le suivi des builds Xcode, les ventes du jour de Polar et Stripe.</p>

<h2>Images et vidéo</h2>
<p>Libres d'utilisation pour parler de Dormer. Cliquez sur une image pour la télécharger en grand.</p>
<div class="shots">
{figs}
</div>
<ul>
<li><a href="/icon-1024.png">Icône de Dormer (1024 × 1024, PNG)</a></li>
<li><a href="/banner.png">Bannière (2560 × 1280, PNG)</a></li>
<li><a href="/film/poster.jpg">Image du film (1920 × 1080, JPG)</a></li>
<li><a href="https://www.youtube.com/watch?v=lqHJrq4hr7I">Film de lancement sur YouTube (en anglais)</a></li>
</ul>

<h2>On en parle</h2>
<p><a href="https://www.mac4ever.com/divers/199698-les-apps-des-lecteurs-du-jour-listopia-everthen-et-dormer">Mac4Ever, « Les apps des lecteurs du jour »</a>, 15 décembre 2026.</p>

<h2>Contact</h2>
<p>Yanis Ziani : {CONTACT}. Je réponds moi-même, en français ou en anglais.</p>
<p>Pour un test ou un article, je vous offre une licence Pro : un mot par e-mail suffit.</p>"""
    return f"""<h2>In short</h2>
<p><strong>Dormer turns the MacBook notch into a toolbox.</strong> It's a Mac app that brings more than 35 small tools (file shelf, clipboard history, timer, calendar, music and lyrics, window snapping…) into one place: under the notch, at the top of the screen.</p>
<p>Dormer is built by one person, Yanis Ziani, an independent developer in France. Version 1.0 came out on December 14, 2026.</p>

<h2>Key facts</h2>
<ul class="facts">
<li><strong>Price:</strong> free to start. Dormer Pro is a one-time purchase, no subscription, {PRICE['en']} VAT included, for 2 Macs. 14-day Pro trial, no account needed.</li>
<li><strong>Requirements:</strong> Mac with Apple silicon (M1 or later), macOS 14.2 or later. It also works on Macs without a notch.</li>
<li><strong>Languages:</strong> 11 (English, French, German, Spanish, Italian, Portuguese, Japanese, Simplified Chinese, Arabic, Hindi, Russian).</li>
<li><strong>Current version:</strong> {version} (<a href="{PATHS['changelog']['en']}">release notes</a>).</li>
<li><strong>Download:</strong> <a href="/download">dormernotch.com/download</a>, or with Homebrew: <code>{BREW}</code></li>
</ul>

<h2>What sets it apart</h2>
<p>There are plenty of notch apps. Dormer has a few rarer things:</p>
<ul>
<li>a pixel cat lives in the notch (Pro);</li>
<li>listen to the same music together, across nearby Macs running Dormer (Pro);</li>
<li>when an AI coding agent wants to run a command, allow or deny it from the notch (Pro);</li>
<li>a Mac cleanup where nothing goes without your OK, two-factor codes encrypted on the Mac, and an alert when a GitHub workflow or a GitLab pipeline fails (Pro);</li>
<li>SSH servers open from the command palette.</li>
</ul>

<h2>All the tools</h2>
<h3>25 free</h3>
<p>File shelf, compression and archives, file conversion, annotated screenshots, text from images, magnifier and color picker, clipboard history, command palette, emoji, actions on selected text, developer tools, window snapping, keep awake, calculator, timer, notes, calendar, weather, mirror, teleprompter, music and lyrics, song recognition, Mac performance, accessory batteries, keyboard lock for cleaning.</p>
<h3>12 more with Pro</h3>
<p>Windows-style ⌥Tab, window previews on hover, tidy menu bar, screen recording, dictation, per-app volume, cleanup and uninstaller, 2FA codes, automatic folder sorting, live scores, stocks, meeting notes.</p>
<p>Also: codes received by text message or email copy in one click (free), and Anki cards (Pro).</p>
<h3>New in 1.4</h3>
<p>Free: DormerCraft, to make your own widget by describing it to your AI (Claude, Codex, Antigravity or Grok Build) or by drawing it, and a gallery of creations to browse.</p>
<p>With Pro: add those creations to the notch, and encrypted lists that up to five people can fill in.</p>
<h3>New in 1.3</h3>
<p>Free: the live village with its neighbors and library, files and appointments in the command palette, file sharing with LocalSend, mechanical keyboard sounds.</p>
<p>With Pro: the floating player, music on the lock screen, listening along with a village neighbor, a small terminal, Xcode build tracking, today's sales from Polar and Stripe.</p>

<h2>Images and video</h2>
<p>Free to use when writing about Dormer. Click an image to download it in full size.</p>
<div class="shots">
{figs}
</div>
<ul>
<li><a href="/icon-1024.png">Dormer icon (1024 × 1024, PNG)</a></li>
<li><a href="/banner.png">Banner (2560 × 1280, PNG)</a></li>
<li><a href="/film/poster.jpg">Still from the film (1920 × 1080, JPG)</a></li>
<li><a href="https://www.youtube.com/watch?v=lqHJrq4hr7I">Launch film on YouTube</a></li>
</ul>

<h2>Coverage</h2>
<p><a href="https://www.mac4ever.com/divers/199698-les-apps-des-lecteurs-du-jour-listopia-everthen-et-dormer">Mac4Ever, “Les apps des lecteurs du jour”</a> (French), December 15, 2026.</p>

<h2>Contact</h2>
<p>Yanis Ziani: {CONTACT}. I answer myself, in English or French.</p>
<p>For a review or an article, I'm glad to give you a Pro license: just send an email.</p>"""


def build(write):
    for lang in ("en", "fr"):
        fr = lang == "fr"
        write(PATHS["privacy"][lang].strip("/") + "/index.html", _page(
            "privacy", lang, "Confidentialité : ce qui reste sur ton Mac" if fr else "Dormer Mac Privacy Policy: Data, Permissions & Tracking",
            "Ce que Dormer garde sur ton Mac, ce qu'il envoie sur Internet, les autorisations demandées et le fonctionnement du diagnostic." if fr else
            "What Dormer, the Mac notch app, keeps on your Mac, what it sends online, which permissions it asks for and how diagnostics work.",
            LABELS["privacy"][lang],
            "Dormer garde presque tout sur ton Mac. Voici exactement ce qui en sort, et quand." if fr else
            "Dormer keeps almost everything on your Mac. Here is exactly what leaves it, and when.",
            PRIVACY[lang]))
        write(PATHS["legal"][lang].strip("/") + "/index.html", _page(
            "legal", lang, "Mentions légales : éditeur et hébergeur" if fr else "Legal Notice: Publisher, Hosting & Intellectual Property",
            "Mentions légales de Dormer, l'app d'encoche pour Mac : qui la publie, qui héberge dormernotch.com, qui gère les ventes et le contact." if fr else
            "Legal notice for Dormer, the Mac notch app: who publishes it, who hosts dormernotch.com, who handles sales and how to get in touch.",
            LABELS["legal"][lang],
            "Qui publie Dormer, où il est hébergé et qui gère les ventes." if fr else
            "Who publishes Dormer, where it's hosted and who handles sales.",
            LEGAL[lang]))
        write(PATHS["terms"][lang].strip("/") + "/index.html", _page(
            "terms", lang, "Conditions d'utilisation : essai et licence" if fr else "Terms of use: trial, purchase, license",
            "Les règles de Dormer et Dormer Pro sur ton Mac : version gratuite, essai de 14 jours, achat en une fois, licence et garantie." if fr else
            "The rules for using Dormer and Dormer Pro on your Mac: free version, 14-day trial, one-time purchase, license and warranty.",
            LABELS["terms"][lang],
            "Dormer est gratuit ; Dormer Pro s'achète une fois. Voici les règles, en clair." if fr else
            "Dormer is free; Dormer Pro is bought once. Here are the rules, in plain words.",
            TERMS[lang]))
        write(PATHS["changelog"][lang].strip("/") + "/index.html", _page(
            "changelog", lang, "Notes de version et empreintes SHA-256" if fr else "Dormer Release Notes, SHA-256 Checksums & Verification Guide",
            "Ce qui change à chaque version de Dormer, l'app d'encoche pour Mac, avec l'empreinte SHA-256 pour vérifier ton téléchargement." if fr else
            "What changed in each version of Dormer, the Mac notch app, with the SHA-256 checksum and the steps to verify your download.",
            "Versions" if not fr else "Versions",
            "Ce qui change à chaque version, et comment vérifier ton téléchargement." if fr else
            "What changed in each version, and how to check your download.",
            VERIFY[lang] + "\n" + _releases(lang)))
        write(PATHS["press"][lang].strip("/") + "/index.html", _page(
            "press", lang, "Espace presse : infos, images et contact" if fr else "Dormer Press Kit: Facts, Images and Contact",
            "Tout pour écrire sur Dormer, l'app d'encoche pour Mac : les faits, la liste des outils, les images à télécharger et le contact." if fr else
            "Everything to write about Dormer, the Mac notch app: key facts, the full list of tools, images to download and the contact.",
            LABELS["press"][lang],
            "Pour les journalistes, blogueurs et vidéastes : tout ce qu'il faut pour parler de Dormer." if fr else
            "For journalists, bloggers and video makers: everything you need to write about Dormer.",
            _press(lang)))
