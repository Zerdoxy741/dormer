"""Les 9 langues ajoutées au site, en plus de l'anglais et du français.

Les pages anglaises sont générées comme avant (build.py, pages.py, blog.py) ; ce module en tire une page par langue :
chaque segment de texte (paragraphe, titre, cellule, attribut…) est remplacé par sa traduction, cherchée par identifiant
dans data/i18n/<langue>.json (identifiants : scripts/i18n_seg.py, les mêmes que ceux de l'extraction).
Un segment sans traduction reste en anglais ; `python3 scripts/i18n.py` liste ce qui manque.

URL : /<slug>/ + le chemin anglais (/de/privacy/, /zh/compare/…), comme /fr/ pour le français.
"""
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import i18n_seg as seg  # noqa: E402

DATA = Path(__file__).resolve().parent.parent / "data" / "i18n"
SITE = "https://dormernotch.com"

# code (clé des fichiers), dossier d'URL, hreflang / <html lang>, og:locale, sens, nom dans sa langue, libellé « Langue », court
LANGS = {
    "en":      ("", "en", "en_US", "ltr", "English", "Language", "EN"),
    "fr":      ("fr", "fr", "fr_FR", "ltr", "Français", "Langue", "FR"),
    "de":      ("de", "de", "de_DE", "ltr", "Deutsch", "Sprache", "DE"),
    "es":      ("es", "es", "es_ES", "ltr", "Español", "Idioma", "ES"),
    "it":      ("it", "it", "it_IT", "ltr", "Italiano", "Lingua", "IT"),
    "pt-BR":   ("pt-br", "pt-BR", "pt_BR", "ltr", "Português (Brasil)", "Idioma", "PT"),
    "ru":      ("ru", "ru", "ru_RU", "ltr", "Русский", "Язык", "RU"),
    "ja":      ("ja", "ja", "ja_JP", "ltr", "日本語", "言語", "JA"),
    "zh-Hans": ("zh", "zh-Hans", "zh_CN", "ltr", "简体中文", "语言", "ZH"),
    "hi":      ("hi", "hi", "hi_IN", "ltr", "हिन्दी", "भाषा", "HI"),
    "ar":      ("ar", "ar", "ar_AR", "rtl", "العربية", "اللغة", "AR"),
}
NEW = [l for l in LANGS if l not in ("en", "fr")]
ORDER = list(LANGS)

EN_PATHS = {"home": "/", "compare": "/compare/", "privacy": "/privacy/", "legal": "/legal/", "terms": "/terms/",
            "changelog": "/changelog/", "press": "/press/", "blog": "/blog/"}
FR_PATHS = {"home": "/fr/", "compare": "/fr/compare/", "privacy": "/fr/confidentialite/", "legal": "/fr/mentions-legales/",
            "terms": "/fr/conditions/", "changelog": "/fr/versions/", "press": "/fr/presse/"}
BLOG_POSTS: list = []          # rempli par build.py : slugs des articles
EN_ONLY: set = set()           # rempli par build.py : articles pas encore traduits, publiés en anglais seulement
LEGAL = ("privacy", "terms", "legal")


def en_path(key: str) -> str:
    return EN_PATHS[key] if key in EN_PATHS else f"/blog/{key.split(':', 1)[1]}/"


def path(key: str, lang: str):
    """Chemin de la page `key` dans la langue `lang`, ou None si elle n'existe pas."""
    if lang == "en":
        return en_path(key)
    if key in EN_ONLY:
        return None
    if lang == "fr":
        return "/fr" + en_path(key) if key.startswith("blog") else FR_PATHS.get(key)
    return "/" + LANGS[lang][0] + en_path(key)


def langs_of(key: str):
    return [l for l in ORDER if path(key, l)]


def key_of(en: str):
    for k in [*EN_PATHS, *(f"blog:{s}" for s in BLOG_POSTS)]:
        if en_path(k) == en:
            return k
    return None


def alternates(key: str) -> str:
    out = [f'<link rel="alternate" hreflang="{LANGS[l][1]}" href="{SITE}{path(key, l)}">' for l in langs_of(key)]
    out.append(f'<link rel="alternate" hreflang="x-default" href="{SITE}{en_path(key)}">')
    return "\n".join(out)


def redirect_script() -> str:
    """Renvoie vers la langue choisie plus tôt, seulement depuis l'accueil. Sans choix enregistré, l'accueil anglais
    renvoie vers la langue du navigateur quand le site la propose (comme le faisait le site en anglais / français)."""
    home = {LANGS[l][1]: path("home", l) for l in ORDER}
    return ("<script>(function(){var P=document.documentElement.lang,p=null;try{p=localStorage.getItem('lang')}catch(e){}\n"
            f"var u={json.dumps(home, separators=(',', ':'))};\n"
            "if(!p&&P==='en'){var L=navigator.languages||[navigator.language||''];"
            "for(var i=0;i<L.length&&!p;i++){var b=String(L[i]).toLowerCase().split('-')[0];"
            "if(b==='en')break;p=b==='pt'?'pt-BR':b==='zh'?'zh-Hans':(u[b]?b:null);}}\n"
            "if(p&&p!==P&&u[p]&&location.protocol!=='file:'&&location.pathname===u[P])location.replace(u[p]+location.hash);})();</script>")


def menu(key: str, lang: str) -> str:
    items = "".join(
        f'<li><a href="{path(key, l)}" lang="{LANGS[l][1]}" hreflang="{LANGS[l][1]}"'
        f'{" aria-current=\"true\"" if l == lang else ""} onclick="try{{localStorage.setItem(\'lang\',\'{LANGS[l][1]}\')}}catch(e){{}}">'
        f'{LANGS[l][4]}</a></li>' for l in langs_of(key))
    label = f"{LANGS[lang][5]} : {LANGS[lang][4]}" if lang == "fr" else f"{LANGS[lang][5]}: {LANGS[lang][4]}"
    return (f'<!--langmenu--><details class="lm"><summary aria-label="{html.escape(label)}">{LANGS[lang][6]}</summary>'
            f'<ul>{items}</ul></details><!--/langmenu-->')


MENU_CSS = """<style id="lm-css">
.lm{position:relative;font-size:13px;font-family:inherit}
.lm summary{list-style:none;cursor:pointer;display:inline-flex;align-items:center;gap:7px;border:1px solid var(--line2,rgba(243,234,216,.24));border-radius:8px;padding:4px 9px;font-weight:600;color:var(--mist,#b3b8da);user-select:none}
.lm summary::-webkit-details-marker{display:none}
.lm summary::after{content:"";width:5px;height:5px;border:solid currentColor;border-width:0 2px 2px 0;transform:rotate(45deg) translateY(-2px)}
.lm summary:hover,.lm[open] summary{color:var(--ink,#f3ead8);border-color:var(--ink,#f3ead8)}
.lm ul{position:absolute;inset-inline-end:0;top:calc(100% + 8px);z-index:80;list-style:none;margin:0;padding:6px;min-width:200px;max-height:75vh;overflow:auto;background:#141936;border:1px solid var(--line2,rgba(243,234,216,.24));border-radius:12px;box-shadow:0 14px 34px rgba(0,0,0,.45)}
.lm li{margin:0;padding:0}
.lm li a{display:block;padding:9px 12px;border-radius:8px;color:var(--ink,#f3ead8);white-space:nowrap;text-decoration:none;font-size:15px}
.lm li a:hover,.lm li a:focus-visible{background:rgba(243,234,216,.12)}
.lm li a[aria-current]{color:var(--lamp,#ffcf70);font-weight:600}
.mt{max-width:1120px;margin:0 auto;padding:12px 24px}
.mt p{margin:0;padding:10px 14px;border:1px solid var(--line2,rgba(243,234,216,.24));border-inline-start:4px solid var(--lamp,#ffcf70);border-radius:10px;background:rgba(255,207,112,.1);color:var(--ink,#f3ead8);font-size:15px;line-height:1.5}
.mt a{text-decoration:underline;text-underline-offset:3px}
</style>
<script>document.addEventListener('keydown',function(e){if(e.key==='Escape'){var m=document.querySelector('.lm[open]');if(m){m.open=false;m.querySelector('summary').focus()}}});
document.addEventListener('click',function(e){var m=document.querySelector('.lm[open]');if(m&&!m.contains(e.target))m.open=false});</script>"""

# Polices : uniquement celles du système (aucune requête externe). Young Serif et Figtree n'ont que le latin.
LANG_CSS = {
    "ru": 'html:lang(ru){--serif:Georgia,"Times New Roman",serif;--sans:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}',
    "ja": 'html:lang(ja){--serif:"Hiragino Mincho ProN","Yu Mincho","Noto Serif JP",serif;--sans:-apple-system,"Hiragino Sans","Hiragino Kaku Gothic ProN","Yu Gothic",Meiryo,"Noto Sans JP",sans-serif}html:lang(ja) :is(h1,h2,h3,p,li){word-break:auto-phrase}',
    "zh-Hans": 'html:lang(zh-Hans){--serif:"Songti SC","Noto Serif SC","SimSun",serif;--sans:-apple-system,"PingFang SC","Hiragino Sans GB","Microsoft YaHei","Noto Sans SC",sans-serif}',
    "hi": 'html:lang(hi){--serif:"Kohinoor Devanagari","Devanagari Sangam MN","Noto Serif Devanagari","Nirmala UI",serif;--sans:-apple-system,"Kohinoor Devanagari","Devanagari Sangam MN","Noto Sans Devanagari","Nirmala UI",sans-serif}'
          'html:lang(hi) body{line-height:1.75}',
    "ar": 'html:lang(ar){--serif:"Geeza Pro","Noto Naskh Arabic","Segoe UI",Tahoma,serif;--sans:-apple-system,"Geeza Pro","Noto Sans Arabic","Segoe UI",Tahoma,sans-serif}'
          'html:lang(ar) body{line-height:1.75}',
}
# Mots longs (allemand, russe, hindi) : césure et retour à la ligne plutôt que débordement.
WRAP_CSS = ('html:lang(de) body,html:lang(ru) body,html:lang(hi) body{overflow-wrap:break-word;hyphens:auto}'
            'html:lang(de) :is(h1,h2,h3,h4,.btn,.card,li,td,th),html:lang(ru) :is(h1,h2,h3,h4,.btn,.card,li,td,th),'
            'html:lang(hi) :is(h1,h2,h3,h4,.btn,.card,li,td,th){overflow-wrap:break-word;hyphens:auto;min-width:0}'
            'html:lang(de) h1,html:lang(ru) h1,html:lang(de) h2,html:lang(ru) h2{font-size-adjust:none}')
# Arabe et hindi : l'espacement des lettres casse les liaisons.
SCRIPT_CSS = ('html:lang(ar) *,html:lang(hi) *{letter-spacing:0!important}'
              'html:lang(ar) :is(code,pre,kbd,samp,.ltr){direction:ltr;unicode-bidi:isolate;text-align:left}')
RTL_CSS = ("[dir=rtl] :is(.arrow,.chev){transform:scaleX(-1)}")


def lang_style(lang: str) -> str:
    css = LANG_CSS.get(lang, "") + WRAP_CSS
    if lang in ("ar", "hi"):
        css += SCRIPT_CSS
    if LANGS[lang][3] == "rtl":
        css += RTL_CSS + rtl_overrides()
    return f'<style id="lx">{css}</style>'


def rtl_overrides() -> str:
    path_ = DATA / "rtl.css"
    return path_.read_text().strip() if path_.exists() else ""


_cache: dict = {}


def table(lang: str) -> dict:
    if lang not in _cache:
        p = DATA / f"{lang}.json"
        _cache[lang] = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    return _cache[lang]


def small(name: str) -> dict:
    p = DATA / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


# ───────────────────────── remplacement des segments ─────────────────────────
ASSETS = [('href="favicon.png?v=3"', 'href="/favicon.png?v=3"'), ('src="icon-64.png?v=2"', 'src="/icon-64.png?v=2"')]
MISSING: dict = {}
EN_MONTHS = "January February March April May June July August September October November December".split()


def page_id(key: str) -> str:
    return "home" if key == "home" else "compare" if key == "compare" else \
        "blog" if key == "blog" else key.replace("blog:", "blog-") if key.startswith("blog:") else key


def segments(src: str, key: str):
    s = seg.segment(src, "en" if key == "home" else None, ())
    return s, [seg.seg_id(page_id(key), x.kind, x.ctx, x.text) for x in s.segs]


def legacy_link(key: str) -> str:
    """Le lien FR/EN d'avant le menu : la segmentation l'a dans ses textes, les traductions aussi (identifiants inchangés)."""
    if key == "home":
        return '<a class="lang" id="lang" href="/fr/" hreflang="fr" aria-label="Version française">FR</a>'
    if key.startswith("blog"):
        return "<!--langmenu--><!--/langmenu-->"
    aria = ' aria-label="Version française"' if key == "compare" else ""
    return (f'<a class="lang" href="{FR_PATHS[key]}" hreflang="fr"{aria} '
            "onclick=\"try{localStorage.setItem('lang','fr')}catch(e){}\">FR</a>")


def apply(src: str, key: str, lang: str, extra: dict | None = None):
    """Page anglaise → texte traduit (sans les en-têtes : voir localize)."""
    src = re.sub(r"<!--langmenu-->.*?<!--/langmenu-->", lambda _: legacy_link(key), src, flags=re.S)
    p, ids = segments(src, key)
    tab = {**table(lang), **(small(f"demo-{lang}.json").get("seg", {}) if key == "home" else {}), **(extra or {})}
    edits, done, mapping, attrs = [], [], {}, {}
    for x, i in zip(p.segs, ids):
        t = tab.get(i)
        dm = re.fullmatch(r"([A-Z][a-z]+) (\d{1,2}), (\d{4})", x.text) if x.kind == "text" else None
        if dm and not t and dm.group(1) in EN_MONTHS:
            t = fmt_date(f"{dm.group(3)}-{EN_MONTHS.index(dm.group(1)) + 1:02d}-{int(dm.group(2)):02d}", lang)
        if not t or not x.translate:
            if x.translate and x.kind != "text" or (x.translate and re.search(r"[A-Za-z]{3}", re.sub(r"<[^>]+>", "", x.text))):
                MISSING.setdefault((lang, key), []).append(x.text[:70])
            continue
        mapping[x.text] = t
        if x.kind == "text":
            if "<svg/>" in t:   # icônes en ligne : la traduction garde « <svg/> », on remet le SVG d'origine, dans l'ordre
                svgs = iter(re.findall(r"<svg\b.*?</svg>", src[x.start:x.end], flags=re.S))
                t = re.sub(r"<svg/>", lambda m: next(svgs, m.group(0)), t)
            edits.append((x.start, x.end, t))
        elif x.kind == "title":
            edits.append((x.start, x.end, html.escape(t, quote=False)))
        else:
            attrs.setdefault(x.tag, []).append((x.attr, t))   # plusieurs attributs d'une même balise (title + aria-label)
    for (a, b), items in attrs.items():
        tag = src[a:b]
        for attr, t in items:
            tag = re.sub(rf'(\s{re.escape(attr)}\s*=\s*")[^"]*(")',
                         lambda m: m.group(1) + html.escape(t, quote=True) + m.group(2), tag, count=1)
        edits.append((a, b, tag))
    edits += [(a, b, "") for a, b in p.cuts]
    edits.sort(key=lambda e: (e[0], -(e[1] - e[0])))
    out, pos = [], 0
    for a, b, r in edits:
        if a < pos:
            continue                      # contenu dans un remplacement plus large
        out.append(src[pos:a]); out.append(r); pos = b
    out.append(src[pos:])
    res = re.sub(r'<a class="lang"[^>]*>[^<]*</a>', "<!--langmenu--><!--/langmenu-->", "".join(out))
    if key.startswith("blog") and "<!--langmenu-->" not in res:   # the translated nav is one segment: put the menu back
        res = res.replace('<a class="navlink"', '<!--langmenu--><!--/langmenu--> <a class="navlink"', 1)
    return res, mapping


# ───────────────────────── page complète ─────────────────────────
def _links(s: str, lang: str) -> str:
    def one(m):
        k = key_of(m.group(2))
        dest = path(k, lang) if k else None
        return f'{m.group(1)}{dest or m.group(2)}{m.group(3)}'
    return re.sub(r'(href=")(/[^"#?]*)([#?"])', one, s)


def _ld(s: str, lang: str, mapping: dict) -> str:
    """Titres et descriptions des données structurées d'une page (hors accueil, refait par build.py)."""
    def fix(m):
        try:
            d = json.loads(m.group(2))
        except ValueError:
            return m.group(0)
        def walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k == "inLanguage":
                        o[k] = LANGS[lang][1]
                    elif k in ("name", "headline", "description", "text") and isinstance(v, str):
                        o[k] = mapping.get(v) or mapping.get(html.escape(v, quote=False)) or mapping.get(html.escape(v)) or v
                    elif k in ("url", "mainEntityOfPage") and isinstance(v, str) and v.startswith(SITE):
                        k2 = key_of(v[len(SITE):]); o[k] = SITE + (path(k2, lang) or v[len(SITE):]) if k2 else v
                    else:
                        walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(d)
        return m.group(1) + json.dumps(d, ensure_ascii=False) + m.group(3)
    return re.sub(r'(<script type="application/ld\+json">\s*)(.*?)(\s*</script>)', fix, s, flags=re.S)


LOCALE = {"de": "de-DE", "es": "es-ES", "it": "it-IT", "pt-BR": "pt-BR", "ru": "ru-RU", "ja": "ja-JP", "zh-Hans": "zh-CN",
          "hi": "hi-IN", "ar": "ar-u-nu-latn"}
COMMA = ("de", "es", "it", "pt-BR", "ru")      # virgule décimale dans la calculatrice de la démo


def demo_script(lang: str) -> str:
    """Textes de la notch interactive : la démo cherche chaque phrase anglaise dans window.DT."""
    t = small(f"demo-{lang}.json").get("t", {})
    return ("<script>window.DT=" + json.dumps(t, ensure_ascii=False, separators=(",", ":")) + ";window.DL=" + json.dumps(LOCALE[lang])
            + (";window.DCOMMA=true" if lang in COMMA else "") + ";</script>")


def legal_banner(key: str, lang: str):
    n = small("legal-notice.json")
    if key not in LEGAL or lang not in n:
        return ""
    msg = n[lang].replace("{en}", en_path(key))
    return f'<div class="mt" role="note" lang="{LANGS[lang][1]}"><p>{msg}</p></div>'


def decorate(s: str, key: str, lang: str) -> str:
    """En-têtes propres à la langue : <html>, canonique, og:*, menu des langues, polices."""
    hl, dirn, loc = LANGS[lang][1], LANGS[lang][3], LANGS[lang][2]
    url = SITE + path(key, lang)
    s = re.sub(r'<html lang="[^"]*"[^>]*>', f'<html lang="{hl}"' + (' dir="rtl"' if dirn == "rtl" else "") + ">", s, count=1)
    s = re.sub(r'(<link rel="canonical" href=")[^"]*(")', lambda m: m.group(1) + url + m.group(2), s, count=1)
    s = re.sub(r'(<meta property="og:url" content=")[^"]*(")', lambda m: m.group(1) + url + m.group(2), s, count=1)
    # Review Collector affiche le bouton en anglais dans ces quatre langues.
    review = {
        "ar": "قيّمنا على Trustpilot",
        "hi": "Trustpilot पर अपनी राय दें",
        "ru": "Оцените нас на Trustpilot",
        "zh-Hans": "在 Trustpilot 上评价我们",
    }.get(lang)
    if review and 'class="trustpilot-widget"' in s:
        s = s.replace('<script async src="https://widget.trustpilot.com/bootstrap/v5/tp.widget.bootstrap.min.js"></script>', '')
        s = re.sub(r'<div class="trustpilot-widget" [^>]+>', '<div>', s)
        s = s.replace('<a href="https://www.trustpilot.com/review/dormernotch.com"', '<a class="btn" href="https://www.trustpilot.com/review/dormernotch.com"').replace('>Trustpilot</a>', f'>{review}</a>')
    else:
        widget_locale = loc.replace("_", "-")
        s = s.replace('data-locale="en-US"', f'data-locale="{widget_locale}"')
    s = re.sub(r'(<meta property="og:locale" content=")[^"]*(")', lambda m: m.group(1) + loc + m.group(2), s, count=1)
    s = re.sub(r"<!--langmenu-->.*?<!--/langmenu-->", lambda _: menu(key, lang), s, flags=re.S)
    return s


def localize(src: str, key: str, lang: str, extra: dict | None = None):
    """Version `lang` d'une page anglaise générée. Retourne (html, mapping anglais → traduction)."""
    s, mapping = apply(src, key, lang, extra)
    s = decorate(s, key, lang)
    if key == "home":
        for a, b in ASSETS:
            s = s.replace(a, b)
    s = _links(s, lang)
    s = _ld(s, lang, mapping)
    s = s.replace("</head>", lang_style(lang) + ("\n" + demo_script(lang) if key == "home" else "") + "\n</head>", 1) if lang in NEW else s
    ban = legal_banner(key, lang)
    if ban:
        s = s.replace("<header", ban + "\n<header", 1)
    return s, mapping


def report():
    for (lang, key), items in sorted(MISSING.items()):
        print(f"[{lang}] {key}: {len(items)} segment(s) non traduit(s), ex. {items[0]!r}")


# ───────────────────────── dates, notes de version, 404, llms.txt ─────────────────────────
MONTHS = {
    "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre",
    "de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember",
    "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre",
    "it": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre",
    "pt-BR": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro",
    "ru": "января февраля марта апреля мая июня июля августа сентября октября ноября декабря",
    "hi": "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर",
    "ar": "يناير فبراير مارس أبريل مايو يونيو يوليو أغسطس سبتمبر أكتوبر نوفمبر ديسمبر",
}


def fmt_date(iso: str, lang: str) -> str:
    y, m, d = (int(x) for x in iso.split("-"))
    if lang in ("ja", "zh-Hans"):
        return f"{y}年{m}月{d}日"
    mon = MONTHS[lang].split()[m - 1]
    return {"de": f"{d}. {mon} {y}", "es": f"{d} de {mon} de {y}", "pt-BR": f"{d} de {mon} de {y}",
            "ru": f"{d} {mon} {y} г."}.get(lang, f"{d} {mon} {y}")


def release_hooks(lang: str, mapping: dict) -> dict:
    tab = table(lang)
    return {"note": lambda ver, line: tab.get(seg.seg_id("releases", "note", ver, line)),
            "day": lambda iso: fmt_date(iso, lang),
            "vt": mapping.get("Antivirus scan (VirusTotal)")}


def page_404() -> str:
    """Une seule page 404 (Cloudflare Pages n'en sert qu'une) : le bloc de la langue du chemin ou du choix enregistré s'affiche."""
    ui = small("ui.json")
    blocks = []
    for l in ORDER:
        u = ui[l]
        rtl = ' dir="rtl"' if LANGS[l][3] == "rtl" else ""
        blocks.append(f'<section lang="{LANGS[l][1]}"{rtl} data-title="{html.escape(u["title"])}"{"" if l == "en" else " hidden"}>\n'
                      f'  <img src="/icon.png?v=2" alt="Dormer" width="72" height="72">\n  <h1>{html.escape(u["h1"], quote=False)}</h1>\n'
                      f'  <div class="links"><a href="{path("home", l)}">{html.escape(u["home"], quote=False)}</a>'
                      f'<a href="{path("changelog", l)}">{html.escape(u["versions"], quote=False)}</a></div>\n</section>')
    codes = {LANGS[l][0]: LANGS[l][1] for l in ORDER if LANGS[l][0]}
    js = ("<script>(function(){var m=" + json.dumps(codes, separators=(',', ':')) + ",p=null;try{p=localStorage.getItem('lang')}catch(e){}\n"
          "var l=m[location.pathname.split('/')[1]]||p||'en',s=document.querySelector('section[lang=\"'+l+'\"]');if(!s){s=document.querySelector('section[lang=\"en\"]')}\n"
          "document.querySelectorAll('main section').forEach(function(x){x.hidden=x!==s});document.documentElement.lang=s.lang;\n"
          "if(s.dir)document.documentElement.dir=s.dir;document.title=s.dataset.title;})();</script>")
    src = (Path(__file__).resolve().parent / "404.html").read_text()
    main = re.search(r"<main>.*?</main>", src, re.S)
    out = src.replace(main.group(0), "<main>\n" + "\n".join(blocks) + "\n</main>\n" + js)
    css = ("html:lang(ru) body{font-family:-apple-system,system-ui,sans-serif}html:lang(ja) body{font-family:-apple-system,\"Hiragino Sans\",sans-serif}"
           "html:lang(zh-Hans) body{font-family:-apple-system,\"PingFang SC\",sans-serif}html:lang(hi) body{font-family:-apple-system,\"Kohinoor Devanagari\",sans-serif;line-height:1.75}"
           "html:lang(ar) body{font-family:-apple-system,\"Geeza Pro\",sans-serif;line-height:1.75}")
    return out.replace("</style>", css + "\n</style>", 1)


PORTAL = "https://polar.sh/dormer-and-co/portal"   # espace client Polar (clés, factures)
CONTACT = "info@dormernotch.com"


# Pages en une seule adresse (après l'achat, retour du paiement) : affiche la section de la langue choisie sur le site,
# sinon de la langue du navigateur, sinon l'anglais.
PICK_LANG_JS = ("<script>(function(){var L=" + json.dumps([LANGS[l][1] for l in ORDER], separators=(',', ':')) +
                ",p=null;try{p=localStorage.getItem('lang')}catch(e){}\n"
                "function f(c){c=(c||'').toLowerCase();for(var i=0;i<L.length;i++){if(L[i].toLowerCase()===c)return L[i]}"
                "c=c.split('-')[0];if(c==='pt')return'pt-BR';if(c==='zh')return'zh-Hans';return L.indexOf(c)>=0?c:null}\n"
                "var l=f(p);(navigator.languages||[navigator.language]).forEach(function(x){l=l||f(x)});l=l||'en';\n"
                "var s=document.querySelector('section[lang=\"'+l+'\"]');document.querySelectorAll('body>section').forEach(function(x){x.hidden=x!==s});\n"
                "document.documentElement.lang=s.lang;if(s.dir)document.documentElement.dir=s.dir;document.title=s.dataset.title;})();</script>")


def page_thanks() -> str:
    """Page de retour après l'achat sur Polar (une seule adresse de retour) : le bloc de la langue choisie sur le site,
    sinon de la langue du navigateur, s'affiche. Textes dans data/i18n/thanks.json, gabarit dans scripts/thanks.html."""
    t = small("thanks.json")
    src = (Path(__file__).resolve().parent / "thanks.html").read_text()
    tpl = re.search(r"<!--section-->\n(.*?)\n<!--/section-->", src, re.S)
    esc = lambda s: html.escape(s, quote=False)
    blocks = []
    for l in ORDER:
        u, a = t[l], t[l]["app"]
        rtl = LANGS[l][3] == "rtl"
        def rich(s):
            s = esc(s).replace("{remove}", esc(a["remove"])).replace("{mail}", f'<a href="mailto:{CONTACT}">{CONTACT}</a>')
            return re.sub(r"\[(.+?)\]", lambda m: f'<a href="{PORTAL}">{m.group(1)}</a>', s)
        fill = {"HOME": path("home", l), "HOMELABEL": esc(small("ui.json")[l]["home"]),
                "SETTINGS": esc(a["settings"]), "ABOUT": esc(a["about"]), "LICENSE": esc(a["license"]),
                "PASTE": esc(a["paste"]), "ACTIVATE": esc(a["activate"]),
                **{k.upper(): esc(u[k]) for k in ("tag", "h1", "lede", "s1h", "s1p", "s2h", "s2p", "s3h", "s3p", "f1h", "f2h", "f3h", "dlq", "dl")},
                "F1P": rich(u["f1p"]), "F2P": rich(u["f2p"]), "F3P": rich(u["f3p"])}
        body = re.sub(r"@([A-Z0-9]+)@", lambda m: fill[m.group(1)], tpl.group(1))
        # un motif SVG d'une section cachée ne se dessine pas : identifiants propres à chaque langue
        for i in ("g", "t"):
            body = body.replace(f'id="{i}"', f'id="{i}-{l}"').replace(f"url(#{i})", f"url(#{i}-{l})")
        dir_ = ' dir="rtl"' if rtl else ""
        blocks.append(f'<section lang="{LANGS[l][1]}"{dir_} data-title="{html.escape(u["title"])}"'
                      f'{"" if l == "en" else " hidden"}>\n{body}\n</section>')
    return src.replace(tpl.group(0), "\n".join(blocks) + "\n" + PICK_LANG_JS)


NEWS_FORM = "https://b02f8b3e.sibforms.com/serve/MUIFAHf2QKmm9_gszeH2vZ1j4U_wqmgwck0mtNwk1ObM69hcsoQfbVVay5Z4K0eJRlQUNx661d5vqYxJ2iH6dqKJclV_SNQzoHzZMPaJakhRmZKAuYotEmcWsRP4-4Z8pcQfmVm2r0HOx8bYVE8-NKXew46uckSGh9kJH-KpVCQqm2rkQ58PnCR-CHr6bqzrBIhDsjFVZht2FyM4LQ=="


def page_news() -> str:
    """Inscription aux nouvelles (liste « Inscrits » de Brevo, double confirmation) : une seule adresse, le bloc de la
    langue du visiteur s'affiche ; après l'envoi, un merci remplace le formulaire. Textes dans data/i18n/news.json."""
    t = small("news.json")
    src = (Path(__file__).resolve().parent / "news.html").read_text()
    tpl = re.search(r"<!--section-->\n(.*?)\n<!--/section-->", src, re.S)
    esc = lambda x: html.escape(x, quote=False)
    blocks = []
    for l in ORDER:
        u = t[l]
        fill = {"HOME": path("home", l), "HOMELABEL": esc(small("ui.json")[l]["home"]), "LANG": LANGS[l][1],
                "PRIVACY": path("privacy", l), "PRIVACYLABEL": esc(u["privacy"]), "ACTION": NEWS_FORM,
                **{k.upper(): esc(u[k]) for k in ("h1", "lede", "label", "button", "small", "error", "thanksh", "thanksp", "back")}}
        body = re.sub(r"@([A-Z0-9]+)@", lambda m: fill[m.group(1)], tpl.group(1))
        for i in ("g", "t"):
            body = body.replace(f'id="{i}"', f'id="{i}-{l}"').replace(f"url(#{i})", f"url(#{i}-{l})")
        dir_ = ' dir="rtl"' if LANGS[l][3] == "rtl" else ""
        blocks.append(f'<section lang="{LANGS[l][1]}"{dir_} data-title="{html.escape(u["title"])}"'
                      f'{"" if l == "en" else " hidden"}>\n{body}\n</section>')
    # Envoi sans quitter la page (Brevo autorise dormernotch.com) ; sans JavaScript, le formulaire part normalement.
    js = ("<script>(function(){document.querySelectorAll('.news form').forEach(function(f){f.addEventListener('submit',function(e){\n"
          "e.preventDefault();var b=f.querySelector('button'),r=f.querySelector('.err'),d=f.parentNode.querySelector('.done');b.disabled=true;r.hidden=true;\n"
          "fetch(f.action+'?isAjax=1',{method:'POST',body:new FormData(f)}).then(function(x){return x.json()}).then(function(j){\n"
          "if(!j.success)throw 0;f.hidden=true;d.hidden=false;d.focus()}).catch(function(){b.disabled=false;r.hidden=false})})})})();</script>")
    return src.replace(tpl.group(0), "\n".join(blocks) + "\n" + PICK_LANG_JS + "\n" + js)


CHECKOUT = "https://buy.polar.sh/polar_cl_i0J4wAjf6ZKOnhGaEk4EFbYijV0jW689W7zpv001BK6"


def page_return(prices: dict, offer: dict | None) -> str:
    """Page de retour quand on quitte le paiement Polar : code de réduction (data/i18n/return.json) et nombre de codes
    restants (functions/api/codes-left.js). Pendant l'offre de lancement (`offer` : code, montant et date de fin déjà
    formatés par langue, dates ISO), elle montre le code de lancement à la place. Gabarit : scripts/return.html.
    Le HTML ne contient aucun lien de paiement : les robots suivaient ceux des onze langues, et chacun ouvrait un paiement
    chez Polar. Le script pose celui du bouton affiché ; sans JavaScript, le bouton mène aux tarifs de l'accueil."""
    t = small("return.json")
    disc = t["discount"]
    src = (Path(__file__).resolve().parent / "return.html").read_text()
    tpl = re.search(r"<!--section-->\n(.*?)\n<!--/section-->", src, re.S)
    esc = lambda x: html.escape(x, quote=False)
    attr = lambda x: html.escape(x, quote=True)
    mail = f'<a href="mailto:{CONTACT}">{CONTACT}</a>'
    blocks = []
    for l in ORDER:
        u = t[l]
        rtl = LANGS[l][3] == "rtl"
        launch = ""
        if offer:
            amt, until = offer["amount"][l], offer["until"][l]
            launch = (f'<div class="code rise" data-card="launch" data-from="{offer["from"]}" data-until="{offer["until_iso"]}" hidden style="animation-delay:.8s">\n'
                      f'    <div class="pct">{esc(u["launch"].format(amount=amt, until=until))}</div>\n'
                      f'    <div class="row"><span class="val">{esc(offer["code"])}</span><button class="copy" type="button" data-copied="{attr(u["copied"])}">{esc(u["copy"])}</button></div>\n'
                      f'    <p class="small">{esc(u["launch_small"])}</p>\n'
                      f'    <div class="cta"><a class="btn" href="{path("home", l)}#pricing" data-code="{attr(offer["code"])}">{esc(u["launch_cta"].format(amount=amt))}</a>'
                      f'<a class="alt" href="{path("home", l)}">{esc(u["alt"])}</a></div>\n  </div>\n  ')
        fill = {"HOME": path("home", l), "HOMELABEL": esc(small("ui.json")[l]["home"]), "LAUNCHCARD": launch,
                "LEDE": esc(u["lede"].format(price=prices[l])), "LEDEOFFER": ("" if l in ("ja", "zh-Hans") else " ") + esc(u["lede_offer"]), "CODE": disc["code"], "COPY": esc(u["copy"]), "COPIED": attr(u["copied"]),
                "LEFT": attr(u["left"]), "GONE": esc(u["gone"].format(max=disc["max"])), "BUY": attr(u["buy"]),
                "ASK": esc(u["ask"]).replace("{mail}", mail),
                **{k.upper(): esc(u[k]) for k in ("tag", "h1", "pct", "small", "cta", "alt", "w1h", "w1p", "w2h", "w2p", "w3h", "w3p")}}
        body = re.sub(r"@([A-Z0-9]+)@", lambda m: fill[m.group(1)], tpl.group(1))
        for i in ("g", "t"):
            body = body.replace(f'id="{i}"', f'id="{i}-{l}"').replace(f"url(#{i})", f"url(#{i}-{l})")
        dir_ = ' dir="rtl"' if rtl else ""
        blocks.append(f'<section lang="{LANGS[l][1]}"{dir_} data-title="{html.escape(u["title"])}"'
                      f'{"" if l == "en" else " hidden"}>\n{body}\n</section>')
    # Copier ; offre de lancement selon la date ; compteur lu chez Polar (sans réponse : pas de compteur, le code reste)
    # Paiement dans la langue de la section (si sa traduction est activée chez Polar ; sinon anglais), avec son étiquette
    host, link = CHECKOUT.rsplit("/", 1)
    js = ("<script>(function(){var s=document.querySelector('body>section:not([hidden])');if(!s)return;\n"
          f"function buy(c,code){{var a=c.querySelector('.btn');a.href='{host}/'+'{link}'+'?'+(code?'discount_code='+code+'&':'')+'locale='+s.lang"
          "+'&utm_source=site&utm_medium=retour&utm_content='+(code?'code':'sans-code')+'-'+s.lang.toLowerCase();return a}\n"
          "s.querySelectorAll('.copy').forEach(function(b){b.onclick=function(){var v=b.parentNode.querySelector('.val').textContent;"
          "try{navigator.clipboard.writeText(v)}catch(e){}b.textContent=b.dataset.copied}});\n"
          "var L=s.querySelector('[data-card=launch]'),C=s.querySelector('[data-card=code]'),n=Date.now();\n"
          "var O=s.querySelector('.lede .off');\nif(L&&n>=Date.parse(L.dataset.from+'T00:00:00')&&n<=Date.parse(L.dataset.until+'T23:59:59')){L.hidden=false;C.hidden=true;O.hidden=true;buy(L,L.querySelector('.btn').dataset.code);return}\n"
          "buy(C,C.querySelector('.btn').dataset.code);\n"
          "fetch('/api/codes-left').then(function(r){return r.ok?r.json():null}).then(function(d){if(!d||typeof d.left!=='number')return;\n"
          "if(d.left<=0||!d.active){['.row','.small','.left'].forEach(function(q){var e=C.querySelector(q);if(e)e.hidden=true});"
          "O.hidden=true;if(d.left<=0)C.querySelector('.gone').hidden=false;C.querySelector('.pct').hidden=true;var a=buy(C,'');a.textContent=a.dataset.buyLabel;return}\n"
          "var e=C.querySelector('.left');e.querySelector('span').innerHTML=e.dataset.t.replace('{n}','<b>'+d.left+'</b>').replace('{max}',d.max);"
          "e.querySelector('.bar i').style.width=(100*d.left/d.max)+'%';e.hidden=false}).catch(function(){})})();</script>")
    return src.replace(tpl.group(0), "\n".join(blocks) + "\n" + PICK_LANG_JS + "\n" + js)


def llms(file: Path) -> str:
    text = file.read_text().split("\n## Languages")[0].rstrip("\n")
    lines = ["", "", "## Languages", "",
             "Every page is available in 11 languages. The English pages are the reference; "
             "the privacy, terms and legal pages in other languages are machine translations.", ""]
    lines += [f"- [{LANGS[l][4]}]({SITE}{path('home', l)}): Dormer home page ({LANGS[l][1]})" for l in ORDER]
    return text + "\n".join(lines) + "\n"
