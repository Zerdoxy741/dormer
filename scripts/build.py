#!/usr/bin/env python3
"""Build the Dormer website's generated files.

Edit data/home.src.html (the home page source: English, and the French text in
<span lang="fr"> tags), then run:

    python3 scripts/build.py

It rewrites:
  - the SEO block (<!--seo--> … <!--/seo-->) of the home page: hreflang links,
    language redirect, and structured data (app, organization, website, video, FAQ built from the page's FAQ)
  - docs/index.html (English) and docs/fr/index.html (French): written from the source with the other language's
    <span lang> removed, so each page holds one language only (the source keeps both)
  - docs/compare/ and docs/fr/compare/ (old URLs redirected in docs/_redirects)
  - docs/privacy/, docs/legal/, docs/changelog/ and their French pages (scripts/pages.py,
    the changelog from data/releases.json, written by release.sh)
  - docs/<lang>/… for de, es, zh, it, hi, ar, pt-br, ru, ja: one page per language and per page, made from the
    English pages with the translations in data/i18n/ (scripts/i18n.py; `python3 scripts/check_site.py` checks them)
  - docs/404.html and docs/thanks/ (11 languages in one file each), docs/llms.txt (language list)
  - docs/sitemap.xml
  - the Dormer Pro price (<!--pro-price--> … <!--/pro-price-->) and the comparison table prices,
    from data/prices.json (kept up to date by scripts/sync_prices.py)
"""
import datetime
import hashlib
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "docs"
SITE = "https://dormernotch.com"
DOWNLOAD = "https://dormernotch.com/download"
BUY = "https://buy.polar.sh/polar_cl_i0J4wAjf6ZKOnhGaEk4EFbYijV0jW689W7zpv001BK6"
LASTMOD = "2026-11-27"  # fallback; real dates come from data/lastmod.json (see sitemap())
HOME_SRC = ROOT.parent / "data" / "home.src.html"  # the bilingual source of the home page
LASTMOD_FILE = ROOT.parent / "data" / "lastmod.json"

PRICES = json.loads((ROOT.parent / "data" / "prices.json").read_text())["apps"]
OFFER = json.loads((ROOT.parent / "data" / "offer.json").read_text())  # launch code, shown under the Pro price


def money(amount: float, currency: str, lang: str) -> str:
    sym = {"EUR": "€", "USD": "$", "CHF": "CHF "}.get(currency, currency + " ")
    n = f"{amount:.2f}".removesuffix(".00")
    if lang == "fr":
        return f"{n.replace('.', ',')}\u00a0{sym.strip()}"
    return f"{sym}{n}" if currency in ("EUR", "USD") else f"{n} {currency}"


def price_text(name: str, lang: str) -> str:
    """Short price of the full version, for the comparison table."""
    p = PRICES[name]
    if name == "Dormer":  # in dollars like the others: Polar sells it at the same figure in EUR, USD and CHF
        p = {**p, "currency": "USD"}
    if "lifetime" not in p:
        return "Free" if lang == "en" else "Gratuit"
    s = money(p["lifetime"], p["currency"], lang)
    if p.get("minimum"):
        s = ("from " if lang == "en" else "dès ") + s
    if p.get("regular"):
        s += (" launch price (then " if lang == "en" else " prix de lancement (puis ") + money(p["regular"], p["currency"], lang) + ")"
    if p.get("monthly"):
        s += (" or " if lang == "en" else " ou ") + money(p["monthly"], p["currency"], lang) + ("/mo" if lang == "en" else "/mois")
    return s


def pro_price_block() -> str:
    p = PRICES["Dormer"]
    now = (f'<span lang="en">{money(p["lifetime"], p["currency"], "en")}</span>'
           f'<span lang="fr">{money(p["lifetime"], p["currency"], "fr")}</span>')
    vat = '<span class="vat"><span lang="en">VAT included</span><span lang="fr">TVA comprise</span></span>'
    if not p.get("regular"):
        return f"<!--pro-price-->{now}{vat}{offer_tag()}<!--/pro-price-->"
    # Pas de prix barré : un prix de référence barré doit avoir été pratiqué dans les 30 jours (directive Omnibus).
    # On annonce le prix de lancement et le prix qui suivra.
    tag = (f'<span class="offer"><span lang="en">Launch price, then {money(p["regular"], p["currency"], "en")}</span>'
           f'<span lang="fr">Prix de lancement, puis {money(p["regular"], p["currency"], "fr")}</span></span>')
    return f"<!--pro-price-->{now}{vat}{tag}{offer_tag()}<!--/pro-price-->"


def offer_on() -> bool:
    import datetime
    o = OFFER
    return bool(o.get("code")) and o["from"] <= datetime.date.today().isoformat() <= o["until"]


def launch_bar() -> str:
    """Empty marker while an offer runs: fill_offer() writes the strip in the page's language (data/i18n/offer.json)."""
    return '<div id="launchbar"></div>' if offer_on() else ""


def set_launch_bar(src: str) -> str:
    out, n = re.subn(r"<!--launchbar-->.*?<!--/launchbar-->",
                     lambda m: f"<!--launchbar-->{launch_bar()}<!--/launchbar-->", src, flags=re.S)
    assert n == 1, "data/home.src.html needs one <!--launchbar--><!--/launchbar--> before <nav>"
    return out


def offer_tag() -> str:
    """Empty marker after the Pro price, a block of its own: see fill_offer()."""
    return '<div class="offer"></div>' if offer_on() else ""


OFFER_COPY = json.loads((ROOT.parent / "data" / "i18n" / "offer.json").read_text())


def offer_text(lang: str, key: str) -> str:
    """One text of the current offer. Prices keep the "€14.99" / "14,99 €" forms that data/js/price.js converts."""
    comma, after = lang in ("fr", "de", "es", "it", "pt-BR", "ru"), lang in ("fr", "de", "es", "it", "ru")

    def amount(v):
        n = f"{v:.2f}".replace(".", ",") if comma else f"{v:.2f}"
        return f"{n}\u00a0€" if after else f"€{n}"
    return html.escape(OFFER_COPY[lang][key], quote=False).format(
        price=f'<b class="op">{amount(OFFER["amount"])}</b>', regular=amount(PRICES["Dormer"]["lifetime"]),
        code=f'<b class="ocode">{html.escape(OFFER["code"])}</b>', until=note_date(OFFER["until"], lang))


def offer_bar(lang: str, href: str) -> str:
    return (f'<div id="launchbar" data-offer><a href="{href}"><span class="opct">{offer_text(lang, "pct")}</span>'
            f'<span class="otext">{offer_text(lang, "bar")}</span> <strong>{offer_text(lang, "see")}</strong></a></div>')


def offer_js() -> str:
    """After the last day, removes the offer and shows the regular price and button again, without a new build."""
    return ("<script>(function(){var n=Date.now();if(n>=Date.parse('%sT00:00:00')&&n<=Date.parse('%sT23:59:59'))return;"
            "document.querySelectorAll('[data-offer]').forEach(function(e){e.remove()});"
            "document.querySelectorAll('[data-regular]').forEach(function(e){e.hidden=false})})()</script>"
            % (OFFER["from"], OFFER["until"]))


def fill_offer(rel: str, page: str) -> str:
    """The home page's strip, hero reminder, Pro price and buy button while an offer runs, after translation."""
    if not offer_on() or '<div id="launchbar"></div>' not in page:
        return page.replace("<!--offer-hero-->", "")
    lang = PATH_LANG.get(rel.split("/")[0], "fr" if rel.startswith("fr/") else "en")
    t = lambda k: offer_text(lang, k)
    page = page.replace('<div id="launchbar"></div>', offer_bar(lang, "#pricing"))
    page = page.replace("<!--offer-hero-->", f'<a class="offer-hero" data-offer href="#pricing"><span class="opct">{t("pct")}</span>'
                                             f'<span>{t("hero")}</span><span aria-hidden="true">{"←" if lang == "ar" else "→"}</span></a>')

    def price(m):
        vat = re.search(r'<span class="vat">(?:<span[^>]*>.*?</span>|[^<])*</span>', m[1], re.S)  # en, fr: a span inside the span
        return (f'<!--pro-price--><div data-offer><span class="opct">{t("pct")}</span>{t("price")}{vat[0] if vat else ""}'
                f'<div class="offer">{t("tag")}</div></div><div data-regular hidden>{m[1]}</div>')
    page, n = re.subn(r'<!--pro-price-->((?:(?!<!--pro-price-->).)*?)<div class="offer"></div>', price, page, flags=re.S)
    page, k = re.subn(rf'<a class="btn pri" href="{re.escape(BUY)}">(.*?)</a>',
                      lambda m: (f'<a class="btn pri" data-offer href="{BUY}?discount_code={html.escape(OFFER["code"])}">'
                                 f'<span>{t("btn")}</span></a><small class="ofilled" data-offer>{t("filled")}</small>'
                                 + m[0].replace('<a class="btn pri"', '<a class="btn pri" data-regular hidden')), page, flags=re.S)
    assert n == 1 and k == 1, (rel, "offer", n, k)
    return page.replace("</body>", offer_js() + "\n</body>", 1)


def pro_price_spec() -> dict:
    """Price as charged, VAT included. No StrikethroughPrice: the regular price hasn't been charged yet (Omnibus)."""
    p = PRICES["Dormer"]
    return {"priceSpecification": [
        {"@type": "UnitPriceSpecification", "price": f'{p["lifetime"]:.2f}', "priceCurrency": p["currency"],
         "valueAddedTaxIncluded": True}]}


def set_fonts(page: str) -> str:
    return re.sub(r"<!--fonts-->.*?<!--/fonts-->", lambda _: "<!--fonts-->\n" + pages.FONT_HEAD + "\n<!--/fonts-->", page, flags=re.S)


def set_pro_price(page: str) -> str:
    return re.sub(r"<!--pro-price-->.*?<!--/pro-price-->", lambda _: pro_price_block(), page, flags=re.S)


import i18n  # les 9 langues ajoutées
import public_files
import compare_duels
import pages  # Confidentialité, Mentions légales, Versions
import blog  # docs/blog/ (English only)

PAGES = {  # language -> URL path
    "home": {"en": "/", "fr": "/fr/"},
    "alt": {"en": "/compare/", "fr": "/fr/compare/"},
    **pages.PATHS,
}

TEXT = {
    "en": {
        "title": "Dormer: Free Mac Notch App, a Dynamic Island for Mac",
        "desc": ("Free Mac notch app: music and lyrics, clipboard history, per-app volume mixer, AirDrop file shelf, focus timer, teleprompter, AI agents and a pixel cat."),
        "keywords": ("MacBook notch app, Dynamic Island Mac, notch music player, macOS notch, AirDrop shelf, "
                     "clipboard history Mac, per-app volume, NotchNook alternative"),
        "og_title": "Dormer for Mac",
        "og_desc": "Control your music, check the weather and see your next meeting right in your MacBook notch.",
        "og_image": f"{SITE}/share/dormer-night-en.jpg",
        "og_alt": "Dormer on a MacBook with music, calendar, stocks, batteries and weather in the notch. A pixel cat sits above the screen. Your day, up top. Replace 35+ apps with your MacBook notch.",
        "locale": "en_US",
        "app_desc": "A Dynamic Island for your MacBook notch with a free music player, file shelf and clipboard history, plus optional Pro features.",
        "offer": "Free version, plus a 14-day free trial of Dormer Pro",
        "pro_offer": "One-time purchase, yours for life: one license for 2 Macs, after a 14-day free trial",
    },
    "fr": {
        "title": "Dynamic Island pour Mac : ta notch enfin réveillée | Dormer",
        "desc": ("App gratuite pour l’encoche du Mac : musique et paroles, historique du presse-papiers, volume par app, étagère AirDrop, téléprompteur, IA et chat en pixels."),
        "keywords": ("app encoche MacBook, Dynamic Island Mac, notch Mac, encoche Mac musique, étagère AirDrop, "
                     "presse-papiers Mac, volume par application, alternative à NotchNook"),
        "og_title": "Dynamic Island pour Mac : ta notch enfin réveillée | Dormer",
        "og_desc": "Une Dynamic Island pour l'encoche de ton MacBook, avec un chat en pixels qui vit dedans.",
        "locale": "fr_FR",
        "app_desc": "Une Dynamic Island pour l’encoche de ton MacBook avec lecteur, étagère et presse-papiers gratuits, et des fonctions Pro en option.",
        "offer": "Version gratuite, plus 14 jours d'essai gratuit de Dormer Pro",
        "pro_offer": "Achat unique, à vie : une licence pour 2 Mac, après 14 jours d'essai gratuit",
    },
}


def only_lang(page: str, keep: str) -> str:
    """The home source carries both languages (<span lang="en">…</span><span lang="fr">…</span>) and a CSS rule hides
    one. Crawlers that read the HTML without the CSS (many AI crawlers) would see both glued together, so each served
    page keeps its own language only. The language menu is left alone (its links carry lang= on purpose)."""
    drop = "fr" if keep == "en" else "en"
    menu = re.search(r"<!--langmenu-->.*?<!--/langmenu-->", page, re.S)
    head, tail = (page[:menu.start()], page[menu.end():]) if menu else (page, "")
    def clean(chunk):
        out, i = [], 0
        tag = re.compile(rf'<span lang="{drop}">')
        while True:
            m = tag.search(chunk, i)
            if not m:
                out.append(chunk[i:]); break
            out.append(chunk[i:m.start()])
            depth, j = 1, m.end()
            while depth:
                n = re.compile(r"<(/?)span\b[^>]*>").search(chunk, j)
                assert n, "unbalanced <span lang> in the home source"
                depth += -1 if n.group(1) else 1
                j = n.end()
            i = j
        return "".join(out)
    return clean(head) + (menu.group(0) if menu else "") + clean(tail)


def strip(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def faq_items(page: str, lang: str):
    items = []
    for d in re.findall(r"<details>(.*?)</details>", page, re.S):
        if lang in ("en", "fr"):
            q = re.search(rf'<summary>.*?<span lang="{lang}">(.*?)</span>', d, re.S)
            a = re.search(rf'<p>.*?<span lang="{lang}">(.*?)</span>', d, re.S)
        else:  # translated page: no language spans left
            q = re.search(r"<summary>(.*?)</summary>", d, re.S)
            a = re.search(r"<p>(.*?)</p>", d, re.S)
        if q and a:
            items.append({"@type": "Question", "name": strip(q.group(1)),
                          "acceptedAnswer": {"@type": "Answer", "text": strip(a.group(1))}})
    return items


def i18n_key(key: str) -> str:
    return "compare" if key == "alt" else key


def alternates(key: str) -> str:
    return i18n.alternates(i18n_key(key))


REDIRECT = i18n.redirect_script()  # only to the language the visitor chose earlier, never from the browser's language


def seo_block(page: str, lang: str) -> str:
    t = TEXT.get(lang) or i18n.small("jsonld.json")[lang]
    url = SITE + i18n.path("home", lang)
    # Offers point to the page's prices, never to Polar: robots follow this data, and each visit there opens a checkout
    graph = [
        {"@type": "SoftwareApplication", "name": "Dormer", "url": url, "image": [f"{SITE}/icon-1024.png", f"{SITE}/icon.png"],
         "operatingSystem": "macOS 14.2+ (Apple silicon)", "applicationCategory": "UtilitiesApplication",
         "description": t["app_desc"], "downloadUrl": DOWNLOAD, "inLanguage": lang,
         "disambiguatingDescription": "Dormer is a macOS app for MacBooks with a notch (not a roof window).",
         "publisher": {"@id": SITE + "/#organization"}, "sameAs": pages.SAME_AS,
         "offers": [{"@type": "Offer", "price": "0", "priceCurrency": "EUR", "description": t["offer"]},
                    {"@type": "Offer", "name": "Dormer Pro", "price": f'{PRICES["Dormer"]["lifetime"]:.2f}',
                     "priceCurrency": PRICES["Dormer"]["currency"], "url": url + "#pricing", "description": t["pro_offer"], **pro_price_spec()},
                    # Polar sells it at the same figure in USD and CHF (see price_text)
                    *({"@type": "Offer", "name": "Dormer Pro", "price": f'{PRICES["Dormer"]["lifetime"]:.2f}',
                       "priceCurrency": c, "url": url + "#pricing", "description": t["pro_offer"]} for c in ("USD", "CHF"))]},
        {**pages.ORG, "@id": SITE + "/#organization"},
        {"@type": "WebPage", "@id": url + "#webpage", "url": url, "inLanguage": lang, "isPartOf": {"@id": SITE + "/#website"},
         "primaryImageOfPage": {"@type": "ImageObject", "url": f"{SITE}/icon-1024.png", "width": 1024, "height": 1024},
         "image": [f"{SITE}/icon-1024.png", TEXT["en"]["og_image"] if lang == "en" else f"{SITE}/banner.png?v=3"]},
        {"@type": "WebSite", "@id": SITE + "/#website", "name": "Dormer", "url": SITE + "/", "inLanguage": lang,
         "publisher": {"@id": SITE + "/#organization"}},
        {"@type": "VideoObject", "name": "Dormer, the film", "description": t["app_desc"], "inLanguage": "en", "duration": "PT2M",
         "thumbnailUrl": f"{SITE}/film/film-poster.jpg", "uploadDate": "2026-12-30T09:00:00+01:00", "contentUrl": f"{SITE}/film/dormer-film.mp4"},
        {"@type": "FAQPage", "inLanguage": lang, "mainEntity": faq_items(page, lang)},
    ]
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    return f"<!--seo-->\n{alternates('home')}\n{REDIRECT}\n<script type=\"application/ld+json\">\n{ld}\n</script>\n<!--/seo-->"


def set_menu(page: str, key: str, lang: str) -> str:
    return re.sub(r"<!--langmenu-->.*?<!--/langmenu-->", lambda _: i18n.menu(key, lang), page, flags=re.S)


def set_seo(page: str, lang: str) -> str:
    return re.sub(r"<!--seo-->.*?<!--/seo-->", lambda _: seo_block(page, lang), page, flags=re.S)


def meta(page: str, attr: str, name: str, value: str) -> str:
    pat = rf'(<meta {attr}="{re.escape(name)}" content=")[^"]*(">)'
    assert re.search(pat, page), name
    return re.sub(pat, lambda m: m.group(1) + html.escape(value, quote=True) + m.group(2), page, count=1)


def english_home(page: str) -> str:
    """Apply the English share card only to the served page, leaving the translation source intact."""
    t = TEXT["en"]
    page = only_lang(page, "en")
    page = meta(page, "property", "og:title", t["og_title"])
    page = meta(page, "property", "og:description", t["og_desc"])
    page = meta(page, "property", "og:image", t["og_image"])
    extra = [
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta property="og:image:type" content="image/jpeg">',
        f'<meta property="og:image:alt" content="{html.escape(t["og_alt"])}">',
    ]
    for name, key in (("title", "og_title"), ("description", "og_desc"), ("image", "og_image"), ("image:alt", "og_alt")):
        extra.append(f'<meta name="twitter:{name}" content="{html.escape(t[key])}">')
    card = '<meta name="twitter:card" content="summary_large_image">'
    return page.replace(card, "\n".join([card, *extra]), 1)


def french(page: str) -> str:
    t = TEXT["fr"]
    s = page.replace('<html lang="en">', '<html lang="fr">', 1)
    s = re.sub(r"<title>.*?</title>", f"<title>{html.escape(t['title'], quote=False)}</title>", s, count=1)
    s = meta(s, "name", "description", t["desc"])
    s = meta(s, "name", "keywords", t["keywords"])
    s = meta(s, "property", "og:title", t["og_title"])
    s = meta(s, "property", "og:description", t["og_desc"])
    s = meta(s, "property", "og:url", f"{SITE}/fr/")
    s = s.replace(f'<link rel="canonical" href="{SITE}/">', f'<link rel="canonical" href="{SITE}/fr/">', 1)
    s = s.replace('data-locale="en-US"', 'data-locale="fr-FR"')
    s = s.replace('<meta property="og:locale" content="en_US">', '<meta property="og:locale" content="fr_FR">', 1)
    # the French page sits one folder down: make asset paths absolute
    for a, b in [('href="favicon.png?v=3"', 'href="/favicon.png?v=3"'), ('src="icon-64.png?v=2"', 'src="/icon-64.png?v=2"'),
                 ]:
        s = s.replace(a, b)
    s = s.replace('href="/compare/"', 'href="/fr/compare/"')
    for key, p in pages.PATHS.items():
        s = s.replace(f'href="{p["en"]}"', f'href="{p["fr"]}"')
    s = s.replace('href="/blog/"', 'href="/fr/blog/"')
    return set_menu(set_seo(s, "fr"), "home", "fr")


# ───────────────────────── comparison page ("Comparatif") ─────────────────────────
# Facts about other apps come from their official websites, checked on CHECKED.
# "—" means "not mentioned on their site", never "proven missing": say so on the page.
CHECKED = {"en": "December 13, 2026", "fr": "13 décembre 2026"}
UPDATED = {"en": "December 13, 2026", "fr": "13 décembre 2026"}  # last day the page text itself was edited
APPS = ["Dormer", "NotchNook", "Alcove", "DynamicLake", "DynamicHorizon", "Boring Notch", "Atoll"]
SOURCES = {"NotchNook": "https://lo.cafe/notchnook", "Alcove": "https://tryalcove.com",
           "DynamicLake": "https://www.dynamiclake.com", "DynamicHorizon": "https://www.dynamichorizon.app",
           "Boring Notch": "https://github.com/TheBoredTeam/boring.notch", "Atoll": "https://github.com/Ebullioscopic/Atoll"}
Y, N = True, False
# (key, values in APPS order). Text values are shown as-is.
MATRIX = [
    ("only", [
        ("light",     [Y, N, N, N, N, N, N]),
        ("pet",       [Y, N, N, N, N, N, N]),
        ("party",     [Y, N, N, N, N, N, N]),
        ("codes",     [Y, N, N, N, N, N, N]),
        ("shazam",    [Y, N, N, N, N, N, N]),
        ("anki",      [Y, N, N, N, N, N, N]),
        ("health",    [Y, N, N, N, N, N, N]),
        ("pinch",     [Y, N, N, N, N, N, N]),
        ("snap",      [Y, N, N, N, N, N, N]),
        ("palette",   [Y, N, N, N, N, N, N]),
        ("twofa",     [Y, N, N, N, N, N, N]),
        ("record",    [Y, N, N, N, N, N, N]),
        ("cleanup",   [Y, N, N, N, N, N, N]),
        ("prayer",    [Y, N, N, N, N, N, N]),
    ]),
    ("common", [
        ("agents",    [Y, Y, N, N, N, N, N]),
        ("switcher",  [Y, N, N, "apps", N, N, N]),
        ("attach",    [Y, N, N, N, N, N, Y]),
        ("aiscreen",  [Y, N, N, N, N, N, Y]),
        ("claude",    [Y, Y, N, N, N, N, N]),
        ("reply",     [Y, Y, N, Y, N, N, N]),
        ("mixvol",    [Y, Y, N, N, N, N, Y]),
        ("scores",    [Y, N, N, "iphone", N, N, N]),
        ("private",   [Y, N, N, N, N, "hide", "hide"]),
        ("dictation", [Y, N, N, "audio", N, N, N]),
        ("music",     [Y, Y, Y, Y, Y, Y, Y]),
        ("lyrics",    [Y, Y, N, N, Y, "beta", Y]),
        ("hud",       [Y, Y, Y, Y, Y, Y, Y]),
        ("shelf",     [Y, Y, N, Y, N, Y, Y]),
        ("clip",      [Y, Y, N, "plugin", Y, N, Y]),
        ("notifs",    [Y, Y, Y, Y, Y, "beta", N]),
        ("calls",     [Y, N, N, Y, N, N, N]),
        ("cal",       [Y, Y, Y, Y, Y, Y, Y]),
        ("weather",   [Y, Y, Y, Y, Y, N, Y]),
        ("battery",   [Y, Y, Y, Y, Y, Y, Y]),
        ("timer",     [Y, Y, N, Y, Y, N, Y]),
        ("mirror",    [Y, Y, N, "call", N, Y, Y]),
        ("downloads", [Y, Y, N, Y, Y, N, Y]),
        ("shortcuts", [Y, Y, N, N, N, N, N]),
        ("perf",      [Y, Y, N, N, N, N, Y]),
        ("calc",      [Y, N, N, N, N, N, N]),
        ("picker",    [Y, N, N, N, N, N, Y]),
        ("convert",   [Y, Y, N, Y, N, N, Y]),
        ("lock",      [Y, Y, Y, Y, Y, N, Y]),
    ]),
    ("price", [
        ("free",    [Y, N, N, N, N, Y, Y]),
        ("price",   ["$price"] * 7),
        ("trial",   ["14 d", "48 h", "72 h", "yes", N, "—", "—"]),
        ("macos",   ["14.2+", "14.6+", "15+", "14+", "14.6+", "14+", "14.6+"]),
    ]),
]

ALT = {
    "en": {
        "nav": "Compare", "nav_home": "Home",
        # Like the French title: the comparison table's own query, not "best … apps" / "… alternative",
        # which the English blog posts (best-mac-notch-apps, notchnook-alternative) already target.
        "title": "Mac Notch App Comparison 2026: Features & Prices",
        "desc": ("NotchNook, Alcove, DynamicLake, Boring Notch, Atoll… which one to pick? Features, prices and macOS support compared. Dormer is free and replaces 35+ apps."),
        "h1": "Dormer vs. the other Mac notch apps.",
        "lead": ("Every notch app plays your music. Here's how the best-known ones compare, feature by feature, "
                 "including live sports scores and highlights from Dormer."),
        "tldr": ("Short answer: all seven apps play your music in the notch. Dormer is the only one of them whose official site mentions "
                 "Shazam, verification codes, Anki flashcards and a pixel companion. Every fact comes from each app's own website."),
        "updated": "Updated {date}.",
        "faq_h": "Questions",
        "vol": "Also looking at volume control? Read our {a}Mac volume mixer comparison{z}.",
        # English only (no French article): the blog post and this table answer different searches, linked both ways
        "best": "Prefer a guide with our picks? Read {a}the best Mac notch apps in 2026{z}.",
        "faq": [("Which Mac notch app is best?", "It depends on what you need. All the apps in this table play music in the notch. Check the rows you care about, then the price and the macOS version each one needs."),
                ("Is there a free Mac notch app?", "Yes. Boring Notch and Atoll are free, and Dormer has a free version. The price rows show what the full versions cost."),
                ("Is there a free NotchNook alternative?", "Yes. Dormer has a free version, and Boring Notch and Atoll are free and open source. NotchNook is paid, with a 48-hour trial."),
                ("What does a dash mean in the table?", "It means the feature isn't mentioned on the app's official site. It does not prove the app lacks it.")],
        "groups": {"only": "Dormer highlights", "common": "Also found elsewhere", "price": "Price and setup"},
        "rows": {"pet": "Pixel companion with games & local AI", "party": "Listen together with nearby Macs",
                 "reply": "Reply to messages from the notch", "codes": "Verification codes, copied in one click",
                 "aiscreen": "AI that sees & crops your screen (Claude, ChatGPT)", "claude": "Approve Claude Code and Codex in the notch",
                 "switcher": "Window switcher in the notch (⌥Tab)", "light": "Notch light showing download & timer progress",
                 "attach": "Attach files & screenshots to an AI", "agents": "Write to Claude Code & Codex from the notch",
                 "shazam": "Shazam in the notch", "mixvol": "A volume for every app",
                 "scores": "Live scores (football, F1, NBA, tennis)", "anki": "Anki flashcards due in the notch",
                 "health": "Smart health breaks (water, stretch, 20-20-20)", "pinch": "Pinch the notch for notes & calculator",
                 "music": "Music controls", "lyrics": "Synced lyrics", "hud": "Volume & brightness HUD",
                 "shelf": "File shelf & AirDrop", "clip": "Clipboard history", "notifs": "Notifications in the notch",
                 "calls": "Calls", "cal": "Calendar", "weather": "Weather", "battery": "Mac & Bluetooth battery",
                 "timer": "Timer", "mirror": "Camera mirror", "downloads": "Download progress",
                 "shortcuts": "Apple Shortcuts & quick actions", "perf": "Mac performance (CPU, GPU, RAM)",
                 "calc": "Calculator & conversions", "picker": "Color picker",
                 "snap": "Window snapping, drag a window to the notch", "palette": "Command palette", "twofa": "2FA code generator",
                 "private": "Private mode while screen sharing", "record": "Screen recording & scrolling capture",
                 "dictation": "Dictation & meeting notes on your Mac", "cleanup": "Disk cleanup & app uninstaller", "prayer": "Prayer times",
                 "convert": "Convert & compress files", "lock": "Widgets on the lock screen",
                 "free": "Free version", "price": "Price of the full version", "trial": "Free trial of the paid version", "macos": "Works from macOS"},
        "trial_words": {"14 d": "14 days", "yes": "Yes", "beta": "Beta", "plugin": "Plugin", "apps": "Apps only", "iphone": "Via iPhone", "hide": "Hides the notch", "audio": "Audio files", "call": "Before a call"},
        "tiers": {"switcher": "Pro", "attach": "Pro", "agents": "Pro", "claude": "Pro", "pet": "Pro", "party": "Pro", "aiscreen": "Pro", "mixvol": "Pro", "scores": "Pro", "anki": "Pro", "calls": "Pro", "twofa": "Pro", "private": "Pro", "record": "Pro", "dictation": "Pro", "cleanup": "Pro",
                  "light": "Color: Free · Progress: Pro", "shelf": "5 files free · More: Pro", "clip": "25 copies free · More: Pro",
                  "hud": "Standard: Free · Custom styles: Pro", "calc": "Free · Sheet: Pro", "notifs": "Free · History: Pro",
                  "convert": "Free · Video: Pro", "lock": "Timer only", "shazam": "Free", "pinch": "Free", "reply": "Free", "codes": "Free", "health": "Free", "snap": "Free", "palette": "Free", "prayer": "Free"},
        "yes": "Yes", "no": "Not mentioned",
        "note": ("Based on each app's official website, checked on {date}. A dash means the feature isn't mentioned there, "
                 "not that it can't exist. Spotted a mistake? Tell us on GitHub."),
        "price_note": ("Regular prices, without sales. Dormer, NotchNook and DynamicLake prices are checked automatically every day "
                       "(confirmed on {auto}); the others were checked by hand on {manual}."),
        "sources": "Sources",
        "only_h": "What Dormer offers",
        "only": [("A pixel companion", "A cat (or dog, curly pup, bunny, robot, ghost) lives in your notch. Feed it, level it up, play 5 games including haptic hide-and-seek, and let it speak via Apple Intelligence (macOS 27.2 or later) or a local model (Ollama or LM Studio)."),
                 ("Live scores for matches & races", "Follow football (Champions League, Premier League, LaLiga, Ligue 1, MLS…), NBA, WNBA, NFL, NHL, MLB, rugby (Top 14, Six Nations), Formula 1 (position and lap) and ATP/WTA tennis right in the closed notch wings, with standings and alerts for each team."),
                 ("Listen together", "Friends nearby see your song in their notch and listen in sync, with Spotify or Apple Music. No server, no account."),
                 ("Reply from the notch", "A message lands in the notch: type your answer right there and send it, without opening Messages."),
                 ("Verification codes", "A code from a text or an email shows up in the notch. One click copies it."),
                 ("An AI that sees & crops your screen", "Ask Claude or ChatGPT from the notch, with an optional screenshot you can crop right inside the notch. One click turns that off."),
                 ("Window switcher", "Hold ⌥Tab to see your windows in the notch, act on them, search them or give one its own shortcut."),
                 ("A light with progress", "It follows the notch in your color and fills up during a download or a timer."),
                 ("Files for your AI", "Attach files or a screenshot to a chat or to a Claude Code or Codex session; nothing leaves until you press Return."),
                 ("Claude Code approvals & AI progress", "Allow or deny Claude Code and Codex tool commands right from the notch, track active sessions, and see when ChatGPT or Claude finishes writing."),
                 ("Shazam", "What's this song? The notch listens and names it."),
                 ("A volume for every app", "Turn the browser down and keep the music up, right from the notch."),
                 ("Pinch for notes & calculator", "Pinch two fingers on the notch to send a quick note to Apple Reminders, or spread them for the scientific calculator, unit/currency conversions and world time zones."),
                 ("Anki cards in the notch", "See due flashcards (new, learning, review) at a glance with a daily review reminder."),
                 ("Health breaks", "Reminders to drink water, stretch or rest your eyes (20-20-20). They wait while you're on a call, in full screen, in a Focus or locked."),
                 ("Windows, put away", "Drag a window onto the notch and pick its spot: half, third or quarter. A command palette (⌃⌥Space) runs notch actions. Both are free, and you turn them on first."),
                 ("2FA codes", "With Pro, your two-factor codes live in the notch, encrypted on your Mac, with Touch ID if you want."),
                 ("Private mode", "With Pro, the notch hides what you choose while you share your screen."),
                 ("Record, dictate, take notes", "With Pro, record the screen as MP4 or GIF, dictate by holding a shortcut, or get a meeting transcribed and summarized. It all stays on your Mac."),
                 ("Cleanup", "With Pro, find large files, space to free and apps to uninstall. Nothing goes without your confirmation.")],
        "pick_h": "Which one should you pick?",
        "pick": ("If you want something free and open source with the basics, Boring Notch and Atoll are good picks. "
                 "If you want live sports and a pixel companion in your notch, try Dormer. "
                 "The 14-day Pro trial starts when you first open the app. The free features remain available afterward."),
        "cta": "Download Dormer for Mac", "home": "Back to Dormer", "meta": "For Macs with Apple silicon, on macOS 14.2 or later. Made for the notch.",
        "lang_label": "FR", "lang_aria": "Version française", "download": "Download",
    },
    "fr": {
        "nav": "Comparatif", "nav_home": "Accueil",
        "title": "App notch Mac : comparatif 2026, alternative à NotchNook",
        "desc": ("NotchNook, Alcove, DynamicLake, Boring Notch, Atoll… lequel choisir ? Fonctions, prix et macOS comparés. Dormer est gratuit et remplace plus de 35 apps."),
        "h1": "Dormer face aux autres apps de notch.",
        "lead": ("Toutes les apps de notch jouent ta musique. Voici comment les plus connues se comparent, fonction par fonction, "
                 "y compris les scores en direct et les points forts de Dormer."),
        "tldr": ("En bref : les sept apps jouent ta musique dans la notch. Dormer est la seule dont le site officiel mentionne "
                 "Shazam, les codes de vérification, les cartes Anki et un compagnon en pixels. Chaque info vient du site de l'app."),
        "updated": "Mis à jour le {date}.",
        "faq_h": "Questions",
        "vol": "Tu cherches aussi un volume par app ? Lis notre {a}comparatif des mixeurs de volume pour Mac{z}.",
        "faq": [("Quelle est la meilleure app de notch pour Mac ?", "Ça dépend de ton besoin. Toutes les apps du tableau jouent la musique dans la notch. Regarde les lignes qui comptent pour toi, puis le prix et la version de macOS demandée."),
                ("Existe-t-il une app de notch gratuite pour Mac ?", "Oui. Boring Notch et Atoll sont gratuites, et Dormer a une version gratuite. Les lignes de prix montrent le prix des versions complètes."),
                ("Existe-t-il une alternative gratuite à NotchNook ?", "Oui. Dormer a une version gratuite, et Boring Notch et Atoll sont gratuites et open source. NotchNook est payante, avec 48 heures d'essai."),
                ("Que veut dire un tiret dans le tableau ?", "La fonction n'est pas mentionnée sur le site officiel de l'app. Ça ne prouve pas qu'elle n'existe pas.")],
        "groups": {"only": "Points forts de Dormer", "common": "Ce que d’autres font aussi", "price": "Prix et installation"},
        "rows": {"pet": "Compagnon en pixels avec jeux et IA locale", "party": "Écouter ensemble avec les Mac proches",
                 "reply": "Répondre aux messages depuis la notch", "codes": "Codes de vérification copiés en un clic",
                 "aiscreen": "IA qui voit et recadre ton écran (Claude, ChatGPT)", "claude": "Autoriser Claude Code et Codex depuis la notch",
                 "switcher": "Sélecteur de fenêtres dans la notch (⌥Tab)", "light": "Lumière de notch : progression des téléchargements et du minuteur",
                 "attach": "Joindre fichiers et captures à une IA", "agents": "Écrire à Claude Code et Codex depuis la notch",
                 "shazam": "Shazam dans la notch", "mixvol": "Un volume par app",
                 "scores": "Scores en direct (foot, F1, NBA, tennis)", "anki": "Cartes Anki à réviser dans la notch",
                 "health": "Pauses santé intelligentes (eau, étirements, 20-20-20)", "pinch": "Pincement sur la notch : notes et calculatrice",
                 "music": "Commandes de musique", "lyrics": "Paroles synchronisées", "hud": "HUD volume et luminosité",
                 "shelf": "Étagère de fichiers et AirDrop", "clip": "Historique du presse-papiers", "notifs": "Notifications dans la notch",
                 "calls": "Appels", "cal": "Calendrier", "weather": "Météo", "battery": "Batterie Mac et Bluetooth",
                 "timer": "Minuteur", "mirror": "Miroir caméra", "downloads": "Suivi des téléchargements",
                 "shortcuts": "Raccourcis Apple et boutons rapides", "perf": "Performances du Mac (CPU, GPU, RAM)",
                 "calc": "Calculatrice et conversions", "picker": "Pipette à couleurs",
                 "snap": "Rangement des fenêtres, glisser vers la notch", "palette": "Palette de commandes", "twofa": "Générateur de codes 2FA",
                 "private": "Mode privé en partage d’écran", "record": "Enregistrement d’écran et capture défilante",
                 "dictation": "Dictée et notes de réunion sur ton Mac", "cleanup": "Ménage du disque et désinstallation", "prayer": "Horaires de prière",
                 "convert": "Convertir et compresser des fichiers", "lock": "Widgets sur l’écran verrouillé",
                 "free": "Version gratuite", "price": "Prix de la version complète", "trial": "Essai gratuit de la version payante", "macos": "Marche à partir de macOS"},
        "trial_words": {"14 d": "14 jours", "yes": "Oui", "beta": "Bêta", "plugin": "Extension", "apps": "Apps seulement", "iphone": "Via iPhone", "hide": "Cache la notch", "audio": "Fichiers audio", "call": "Avant un appel"},
        "tiers": {"switcher": "Pro", "attach": "Pro", "agents": "Pro", "claude": "Pro", "pet": "Pro", "party": "Pro", "aiscreen": "Pro", "mixvol": "Pro", "scores": "Pro", "anki": "Pro", "calls": "Pro", "twofa": "Pro", "private": "Pro", "record": "Pro", "dictation": "Pro", "cleanup": "Pro",
                  "light": "Couleur gratuite · Progression Pro", "shelf": "5 fichiers gratuits · Plus : Pro", "clip": "25 copies gratuites · Plus : Pro",
                  "hud": "Indicateurs gratuits · Styles Pro", "calc": "Gratuit · Feuille : Pro", "notifs": "Gratuit · Historique : Pro",
                  "convert": "Gratuit · Vidéo : Pro", "lock": "Minuteur seulement", "shazam": "Gratuit", "pinch": "Gratuit", "reply": "Gratuit", "codes": "Gratuit", "health": "Gratuit", "snap": "Gratuit", "palette": "Gratuit", "prayer": "Gratuit"},
        "yes": "Oui", "no": "Non mentionné",
        "note": ("D'après le site officiel de chaque app, consulté le {date}. Un tiret veut dire que la fonction n'y est pas mentionnée, "
                 "pas forcément qu'elle n'existe pas. Une erreur ? Dis-le-nous sur GitHub."),
        "price_note": ("Prix normaux, hors promotions. Les prix de Dormer, NotchNook et DynamicLake sont vérifiés automatiquement chaque jour "
                       "(confirmés le {auto}) ; les autres ont été relevés à la main le {manual}."),
        "sources": "Sources",
        "only_h": "Ce que propose Dormer",
        "only": [("Un compagnon en pixels", "Un chat (ou chien, chien à lunettes, lapin, robot, fantôme) vit dans ta notch. Nourris-le, fais-le monter de niveau, joue à 5 jeux dont cache-cache haptique, et laisse-le parler avec Apple Intelligence (macOS 27.2 ou plus récent) ou un modèle local (Ollama ou LM Studio)."),
                 ("Scores en direct des matchs et des courses", "Suis le football (Ligue des champions, Ligue 1, Premier League, MLS…), la NBA, la WNBA, la NFL, la NHL, la MLB, le rugby (Top 14, Tournoi des Six Nations), la Formule 1 (position et tour) et le tennis ATP/WTA dans les ailes de la notch fermée, avec classements et alertes pour chaque équipe."),
                 ("Écouter ensemble", "Tes amis proches voient ton morceau dans leur notch et l'écoutent en même temps, avec Spotify ou Musique. Sans serveur, sans compte."),
                 ("Répondre depuis la notch", "Un message arrive dans la notch : tape ta réponse directement dedans et envoie, sans ouvrir Messages."),
                 ("Codes de vérification", "Un code reçu par SMS ou par mail s'affiche dans la notch. Un clic le copie."),
                 ("Une IA qui voit et recadre ton écran", "Pose ta question à Claude ou ChatGPT depuis la notch, avec une capture d'écran que tu peux recadrer directement dedans. Un clic coupe ça."),
                 ("Sélecteur de fenêtres", "Maintiens ⌥Tab pour voir tes fenêtres dans la notch, agis dessus, cherche-les ou donne à l’une son propre raccourci."),
                 ("Une lumière avec progression", "Elle suit la notch dans ta couleur et se remplit pendant un téléchargement ou un minuteur."),
                 ("Des fichiers pour ton IA", "Joins des fichiers ou une capture à un chat ou à une session Claude Code ou Codex ; rien ne part avant Entrée."),
                 ("Permissions Claude Code et suivi IA", "Autorise ou refuse les commandes de Claude Code et Codex depuis la notch, suis tes sessions actives et sois prévenu quand ChatGPT ou Claude a fini d'écrire."),
                 ("Shazam", "C'est quoi ce morceau ? La notch écoute et te le dit."),
                 ("Un volume par app", "Baisse le navigateur et garde la musique, directement depuis la notch."),
                 ("Pincement : notes et calculatrice", "Pince deux doigts sur la notch pour envoyer une note dans Rappels, ou écarte-les pour ouvrir la calculatrice scientifique, convertir unités et devises ou vérifier les fuseaux horaires."),
                 ("Cartes Anki dans la notch", "Vois tes cartes à réviser (nouvelles, en cours, révisions) d'un coup d'œil avec un rappel quotidien."),
                 ("Pauses santé", "Des rappels pour boire, t'étirer ou reposer tes yeux (20-20-20). Ils attendent pendant un appel, en plein écran, en Concentration ou écran verrouillé."),
                 ("Les fenêtres rangées", "Glisse une fenêtre sur la notch et choisis sa place : moitié, tiers ou quart. Une palette de commandes (⌃⌥Espace) lance les actions de la notch. Les deux sont gratuites, à activer."),
                 ("Codes 2FA", "Avec Pro, tes codes à deux facteurs sont dans la notch, chiffrés sur ton Mac, avec Touch ID si tu veux."),
                 ("Mode privé", "Avec Pro, la notch cache ce que tu choisis pendant que tu partages ton écran."),
                 ("Enregistrer, dicter, noter", "Avec Pro, enregistre l’écran en MP4 ou en GIF, dicte en maintenant un raccourci, ou fais transcrire et résumer une réunion. Tout reste sur ton Mac."),
                 ("Ménage", "Avec Pro, trouve les gros fichiers, la place à récupérer et les apps à désinstaller. Rien ne part sans ta confirmation.")],
        "pick_h": "Lequel choisir ?",
        "pick": ("Si tu veux du gratuit et open source avec l'essentiel, Boring Notch et Atoll sont de bons choix. "
                 "Pour avoir les scores en direct et un compagnon en pixels dans ta notch, essaie Dormer. "
                 "L’essai Pro de 14 jours commence à la première ouverture. Les fonctions gratuites restent disponibles ensuite."),
        "cta": "Télécharger Dormer pour Mac", "home": "Retour à Dormer", "meta": "Pour les Mac à puce Apple, sous macOS 14.2 ou plus récent, pensé pour l'encoche.",
        "lang_label": "EN", "lang_aria": "English version", "download": "Télécharger",
    },
}

ALT_CSS = """:root{--sky:#1b2147;--sky2:#141936;--deep:#0f1330;--lamp:#ffcf70;--lamp-ink:#241c33;--ink:#f3ead8;--mist:#b3b8da;--faint:#8a91bb;--line:rgba(243,234,216,.13);--line2:rgba(243,234,216,.24);--serif:"Young Serif",Georgia,serif;--sans:"Figtree",-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}
*{box-sizing:border-box;margin:0;padding:0}
html{overflow-x:clip;background:var(--deep);scrollbar-color:#6b4a5a var(--deep)}
body{background:linear-gradient(180deg,var(--sky) 0,var(--sky) 900px,var(--sky2) 2200px,var(--deep) 100%);color:var(--ink);font:17px/1.6 var(--sans);-webkit-font-smoothing:antialiased}
::selection{background:var(--lamp);color:var(--lamp-ink)}
:focus-visible{outline:2px solid var(--lamp);outline-offset:3px;border-radius:6px}
a{color:inherit;text-decoration:none}
.wrap{max-width:1120px;margin:0 auto;padding:0 24px}
.narrow{max-width:820px}
nav{position:sticky;top:0;z-index:5;background:rgba(27,33,71,.94);border-bottom:1px solid var(--line)}
nav .wrap{display:flex;align-items:center;gap:16px;height:64px}
.brand{display:flex;align-items:center;gap:10px;font-family:var(--serif);font-size:21px}
.brand img{width:30px;height:30px;border-radius:8px}
.sp{margin-left:auto}
.lang{display:inline-block;border:1px solid var(--line2);border-radius:8px;padding:4px 9px;font-size:13px;font-weight:600;color:var(--mist)}
.lang:hover{color:var(--ink);border-color:var(--ink)}
.navlink{font-size:15px;font-weight:600;color:var(--mist)}
.navlink:hover,.navlink[aria-current]{color:var(--lamp)}
.btn{display:inline-flex;align-items:center;gap:9px;border-radius:12px;padding:14px 22px;font-weight:600;font-size:16px;background:var(--lamp);color:var(--lamp-ink);transition:background .2s,box-shadow .2s}
.btn:hover{background:#ffdb8f;box-shadow:0 10px 28px -8px rgba(255,207,112,.55)}
.btn.sm{padding:9px 15px;font-size:14.5px;border-radius:10px}
header{padding:84px 0 20px}
h1,h2{font-family:var(--serif);font-weight:400;letter-spacing:-.012em;text-wrap:balance}
h1{font-size:clamp(38px,5.8vw,68px);line-height:1.02;max-width:16ch}
.lead{color:var(--mist);font-size:19px;margin-top:20px;max-width:62ch}
section{padding:56px 0}
h2{font-size:clamp(28px,3.4vw,38px);line-height:1.12;margin-bottom:22px}
/* the matrix */
.tablewrap{position:relative;margin-top:44px;overflow-x:auto;border-radius:16px;border:1px solid var(--line)}
table.cmp{width:100%;min-width:900px;border-collapse:separate;border-spacing:0;font-size:15px}
.cmp th,.cmp td{padding:13px 12px;border-bottom:1px solid var(--line);text-align:center;vertical-align:middle}
.cmp thead th{font-weight:600;font-size:14.5px;color:var(--mist);padding-top:18px;padding-bottom:16px;position:sticky;top:0}
.cmp tbody th{text-align:left;font-weight:500;color:var(--ink);position:sticky;left:0;background:var(--sky);z-index:1;min-width:250px;box-shadow:1px 0 0 var(--line)}
.cmp thead th:first-child{position:sticky;left:0;background:var(--sky);z-index:2}
.cmp .us{background:rgba(255,207,112,.1)}
.cmp thead th.us{color:var(--lamp);font-family:var(--serif);font-weight:400;font-size:19px}
.cmp tr.grp th{background:var(--sky2);color:var(--lamp);font-family:var(--serif);font-weight:400;font-size:18px;padding-top:20px;text-align:left}
.cmp tr.grp td{background:var(--sky2)}
.cmp tr.grp td.us{background:rgba(255,207,112,.1)}
.cmp tr:last-child th,.cmp tr:last-child td{border-bottom:0}
.yes{display:inline-block;width:12px;height:7px;border-left:2.4px solid currentColor;border-bottom:2.4px solid currentColor;transform:translateY(-3px) rotate(-45deg);color:#8ee3b4}
.us .yes{color:var(--lamp)}
.no{color:rgba(243,234,216,.28)}
.txt{color:var(--mist);font-variant-numeric:tabular-nums}
.us .txt{color:var(--lamp);font-weight:600}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.tldr{color:var(--ink);font-size:16px;margin-top:14px;max-width:70ch}
.pick h3,section h3{font-size:17px;margin-top:18px}
.note{color:var(--faint);font-size:14px;margin-top:16px;max-width:80ch}
.src{color:var(--faint);font-size:14px;margin-top:6px}
.src a{text-decoration:underline;text-underline-offset:3px}
.src a:hover{color:var(--ink)}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:30px 48px}
.card{border-top:1px solid var(--line2);padding-top:18px}
.card h3{font-size:18px;font-weight:600;margin-bottom:6px}.card p{color:var(--mist);font-size:16px}
.pick p{color:var(--mist);max-width:65ch}
.final{text-align:center;padding:40px 0 110px}
.final .meta{color:var(--faint);font-size:14px;margin-top:16px}
footer{border-top:1px solid var(--line);padding:30px 0 44px;font-size:14.5px;color:var(--faint)}
footer .wrap{display:flex;gap:20px;flex-wrap:wrap}
footer a:hover{color:var(--ink)}
@media (max-width:640px){.cards{grid-template-columns:1fr}header{padding-top:56px}.wrap{padding:0 18px}.brand span{display:none}nav .wrap{gap:12px}.cmp tbody th{min-width:150px;font-size:14px}.cmp th,.cmp td{padding:11px 9px}}"""

# The comparison page only (ALT_CSS is shared with the blog).
DUEL_CSS = """header{padding:26px 0 0;text-align:center}
h1{font-size:clamp(30px,4.2vw,50px);line-height:1.08;margin:10px auto 0;max-width:22ch}
.tablewrap{margin-top:22px}
.final{padding:40px 0 90px}
main.wrap{max-width:1060px}
section{padding:0}
.crumb{font-size:13px;color:var(--faint)}.crumb a:hover{color:var(--ink)}
.chips{display:flex;gap:8px;justify-content:center;margin-top:22px;flex-wrap:wrap}
.chips a{display:flex;align-items:center;gap:8px;white-space:nowrap;border:1px solid var(--line2);border-radius:99px;padding:7px 15px 7px 8px;font-size:14px;font-weight:600;color:var(--mist)}
.chips a:hover{color:var(--ink);border-color:var(--ink)}
.chips a[aria-current]{background:var(--lamp);border-color:var(--lamp);color:var(--lamp-ink)}
.chips img{width:22px;height:22px;object-fit:contain}
.duel{scroll-margin-top:80px;padding-top:34px}
.vs-h{text-align:center;margin:0;font-size:clamp(26px,3.2vw,38px)}
.short{text-align:center;color:var(--mist);max-width:66ch;margin:8px auto 0;font-size:16.5px}
.vs{display:grid;grid-template-columns:1fr 64px 1fr;gap:14px;align-items:stretch;margin-top:26px}
.side{border:1px solid var(--line);border-radius:18px;padding:0 20px 18px;text-align:center;background:rgba(243,234,216,.03);display:flex;flex-direction:column;align-items:center;justify-content:flex-end;min-width:0}
.side.us{border-color:rgba(255,207,112,.45);background:rgba(255,207,112,.08)}
.side h3{font:400 26px var(--serif);margin:8px 0 2px;overflow-wrap:anywhere}
.side .p{font-size:30px;font-weight:600;color:var(--ink)}.side.us .p{color:var(--lamp)}
.promo del{color:var(--faint);font-weight:400;font-size:.85em;text-decoration-thickness:2px;margin-inline-end:4px}.promo ins{text-decoration:none;color:var(--lamp);font-weight:700}
.pnote{display:block;margin-top:4px;font-size:13px;line-height:1.35;font-weight:400;color:var(--ink)}
.side small{color:var(--faint);display:block;font-size:13.5px;line-height:1.4}
.side .logo{width:72px;height:72px;object-fit:contain;margin-top:20px}
.vsm{align-self:center;font:30px var(--serif);color:var(--faint);text-align:center}
.rf{display:block;position:relative;width:100%;max-width:340px;margin:12px auto 0}.rf img{width:100%;height:auto;display:block;image-rendering:pixelated}.rf img+img{position:absolute;inset:0}
.screen{margin-top:14px;border:1px solid var(--line2);border-bottom:0;border-radius:22px 22px 0 0;background:radial-gradient(120% 100% at 50% 100%,#6b4a5a 0,#2b2a5c 45%,#161a3c 100%);display:flex;justify-content:center;padding-bottom:34px}
.screen img{width:min(640px,94%);height:auto;border-radius:0 0 30px 30px;filter:drop-shadow(0 18px 30px rgba(0,0,0,.45))}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:14px}
.stat{border:1px solid var(--line);border-radius:14px;padding:12px 14px}.stat small{display:block;color:var(--faint);font-size:12.5px;line-height:1.35}.stat b{color:var(--lamp);font-size:19px;margin-inline-end:8px}.stat span{color:var(--mist);font-size:14px;display:inline-block}
.duel .gh{font:400 clamp(22px,2.4vw,28px) var(--serif);text-align:center;margin:42px 0 18px}
.gal{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.f{border:1px solid var(--line);border-radius:16px;overflow:hidden;background:rgba(243,234,216,.03);min-width:0}
.f .pic{aspect-ratio:2.6;background:linear-gradient(180deg,#2d3166,#1d2249);display:flex;justify-content:center;align-items:flex-start;padding:0 14px}
.f .pic img{width:100%;height:100%;object-fit:contain;object-position:top;padding-bottom:10px}
.duel .f h3{margin:0;padding:12px 14px 2px;font-size:16px}.f p{padding:0 14px 14px;color:var(--mist);font-size:14px;line-height:1.45}
.more{margin-top:14px;border:1px solid var(--line2);border-radius:12px}
.more summary{cursor:pointer;text-align:center;padding:12px;font-weight:600;color:var(--lamp)}
.more ul{columns:2;column-gap:36px;padding:4px 20px 16px 38px;color:var(--mist);font-size:15px}.more li{break-inside:avoid;padding:3px 0}
.pk{display:grid;grid-template-columns:1fr 1fr;gap:14px}.pk div{border:1px solid var(--line);border-radius:16px;padding:16px 20px}.pk div:first-child{border-color:rgba(255,207,112,.45)}
.pk h4{margin-bottom:6px;font-size:17px}.pk ul{padding-inline-start:18px;color:var(--mist);font-size:15px}
.folds{margin-top:48px;border-top:1px solid var(--line)}
.fold{border-bottom:1px solid var(--line)}
.fold>summary{display:flex;justify-content:space-between;align-items:center;gap:14px;cursor:pointer;padding:15px 2px;list-style:none}
.fold>summary::-webkit-details-marker{display:none}
.fold>summary h2{font:600 17px var(--sans);letter-spacing:0;margin:0;color:var(--ink)}
.fold>summary::after{content:"+";color:var(--lamp);font-size:22px;line-height:1}.fold[open]>summary::after{content:"−"}
.fold[open]{padding-bottom:24px}.fold>p{color:var(--mist)}.fold>h2{margin:18px 0 6px;font:600 17px var(--sans);letter-spacing:0}.fold>h2+p{color:var(--mist)}
.fold>.lead{margin-top:4px;font-size:17px}
.final .rf{max-width:520px;margin:0 auto 14px}
@media (max-width:900px){.gal{grid-template-columns:1fr 1fr}.chips{gap:6px}.chips a{padding:6px 10px 6px 6px;font-size:13px}.chips img{width:20px;height:20px}}
@media (max-width:640px){header{padding-top:18px}
.chips{flex-wrap:nowrap;overflow-x:auto;justify-content:flex-start;margin-inline:-18px;padding:0 18px 4px;scrollbar-width:none}
.vs{grid-template-columns:1fr 24px 1fr;gap:6px}.side{padding:0 8px 14px}.side .logo{width:52px;height:52px}.side .p{font-size:21px}.side h3{font-size:19px}.side small{font-size:12.5px}.vsm{font-size:19px}
.screen{padding-bottom:18px}.screen img{border-radius:0 0 16px 16px}
.stats{grid-template-columns:1fr 1fr;gap:8px}.stat span{display:block}
.gal{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;margin-inline:-18px;padding:0 18px 6px;scroll-padding-inline:18px}.f{flex:0 0 82%;scroll-snap-align:start}
.more ul{columns:1}.pk{grid-template-columns:1fr}
table.cmp{font-size:12.5px;table-layout:fixed;width:738px;min-width:0}.cmp th,.cmp td{padding:9px 4px;overflow-wrap:anywhere}.cmp thead th{width:88px;font-size:11.5px}.cmp thead th.us{font-size:15px}.cmp thead th:first-child{width:122px}.cmp tbody th{min-width:0;font-size:12px;padding-inline:8px}.cmp tr.grp th{font-size:13.5px}}"""

# Without JavaScript the six duels follow each other; with it, one at a time, chosen by the chips (or the #vs-… link).
ALT_JS = """(function(){var d=[].slice.call(document.querySelectorAll('.duel')),c=[].slice.call(document.querySelectorAll('.chips a'));
if(!d.length)return;function show(id){var i=d.findIndex(function(s){return s.id===id});if(i<0)i=0;
d.forEach(function(s,n){s.hidden=n!==i});c.forEach(function(a,n){if(n===i)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current')})}
c.forEach(function(a){a.addEventListener('click',function(e){e.preventDefault();var id=a.getAttribute('href').slice(1);history.replaceState(null,'','#'+id);show(id)})});
addEventListener('hashchange',function(){show(location.hash.slice(1))});show(location.hash.slice(1))})();"""


def day(iso: str, lang: str) -> str:
    import datetime
    d = datetime.date.fromisoformat(iso)
    months = {"en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
              "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]}
    m = months[lang][d.month - 1]
    return f"{m} {d.day}, {d.year}" if lang == "en" else f"{d.day} {m} {d.year}"


def alt_page(lang: str) -> str:
    t = ALT[lang]
    other = "fr" if lang == "en" else "en"
    url = SITE + PAGES["alt"][lang]
    home = PAGES["home"][lang]
    e = lambda x: html.escape(x, quote=False)
    ld = json.dumps({"@context": "https://schema.org", "@type": "WebPage", "name": t["title"], "url": url,
                     "description": t["desc"], "inLanguage": lang, "dateModified": "2026-12-13",
                     "about": {"@type": "SoftwareApplication", "name": "Dormer", "url": SITE + home,
                               "operatingSystem": "macOS 14.2+ (Apple silicon)", "applicationCategory": "UtilitiesApplication"}},
                    ensure_ascii=False)
    ld += '</script>\n<script type="application/ld+json">' + json.dumps(
        {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": lang,
         "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in t["faq"]]},
        ensure_ascii=False)

    ld += '</script>\n<script type="application/ld+json">' + json.dumps(
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Dormer", "item": SITE + home},
            {"@type": "ListItem", "position": 2, "name": t["nav"], "item": url}]}, ensure_ascii=False)
    ld += '</script>\n<script type="application/ld+json">' + json.dumps(
        {"@context": "https://schema.org", "@type": "ItemList", "numberOfItems": len(APPS), "itemListElement": [
            {"@type": "ListItem", "position": n + 1, "name": a, "url": SOURCES.get(a, SITE + home)} for n, a in enumerate(APPS)]},
        ensure_ascii=False)

    def cell(key, v, i):
        cls = ' class="us"' if i == 0 else ""
        if i == 0 and key in t["tiers"]:
            return f'<td{cls}><span class="txt">{e(t["tiers"][key])}</span></td>'
        if v == "$price":
            return f'<td{cls}><span class="txt">{e(price_text(APPS[i], lang))}</span></td>'
        if v is True:
            return f'<td{cls}><span class="yes" aria-hidden="true"></span><span class="sr">{t["yes"]}</span></td>'
        if v is False or v == "—":
            return f'<td{cls}><span class="no" aria-hidden="true">—</span><span class="sr">{t["no"]}</span></td>'
        return f'<td{cls}><span class="txt">{e(t["trial_words"].get(v, v))}</span></td>'

    us = ' class="us"'
    head = '<th scope="col"><span class="sr">—</span></th>' + "".join(
        f'<th scope="col"{us if i == 0 else ""}>{e(a)}</th>' for i, a in enumerate(APPS))
    body = ""
    for g, rows in MATRIX:
        body += f'<tr class="grp"><th scope="rowgroup">{e(t["groups"][g])}</th>' + "".join(
            f'<td{us if i == 0 else ""}></td>' for i in range(len(APPS))) + "</tr>"
        for key, vals in rows:
            body += f'<tr><th scope="row">{e(t["rows"][key])}</th>' + "".join(cell(key, v, i) for i, v in enumerate(vals)) + "</tr>"
    vol = ("/blog/mac-volume-mixer/" if lang == "en" else "/fr/blog/mac-volume-mixer/")
    best_a = '<a href="/blog/best-mac-notch-apps/">'
    best = f"<p>{t['best'].format(a=best_a, z='</a>')}</p>" if "best" in t else ""
    faq_html = "".join(f"<h3>{e(q)}</h3><p>{e(a)}</p>" for q, a in t["faq"])
    only = "".join(f'<div class="card"><h3>{e(a)}</h3><p>{e(b)}</p></div>' for a, b in t["only"])
    sources = ", ".join(f'<a href="{u}" rel="nofollow noopener">{e(n)}</a>' for n, u in SOURCES.items())
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(t['title'])}</title>
<meta name="description" content="{html.escape(t['desc'], quote=True)}">
<meta name="theme-color" content="#1b2147">
<link rel="icon" href="/favicon.ico?v=3" sizes="48x48">
<link rel="icon" href="/favicon-96.png?v=3" type="image/png" sizes="96x96">
<link rel="icon" href="/logo.svg?v=3" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png?v=3">
<link rel="canonical" href="{url}">
{alternates('alt')}
<meta property="og:title" content="{html.escape(t['title'], quote=True)}">
<meta property="og:description" content="{html.escape(t['desc'], quote=True)}">
<meta property="og:image" content="{SITE}/banner.png?v=3">
<meta property="og:url" content="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Dormer">
<meta property="og:locale" content="{TEXT[lang]['locale']}">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">
{ld}
</script>
{pages.FONT_HEAD}
<style>
{ALT_CSS}
{DUEL_CSS}
</style>
</head>
<body>
<nav><div class="wrap">
  <a class="brand" href="{home}" aria-label="Dormer"><img src="/icon-64.png?v=2" alt="Dormer" width="32" height="32"><span>Dormer</span></a>
  <span class="sp"></span>
  {i18n.menu('compare', lang)}
  <a class="navlink" href="{home}">{e(t['nav_home'])}</a>
  <a class="btn sm" href="{DOWNLOAD}">{e(t['download'])}</a>
</div></nav>
<main class="wrap">
  <header>
    <!--crumb-->
    <h1>{e(t['h1'])}</h1>
  </header>
  <!--duels-->
  <div class="folds">
    <details class="fold"><summary><h2><!--s:table--></h2></summary>
      <p class="lead">{e(t['lead'])}</p>
      <p class="tldr">{e(t['tldr'])} {e(t['updated'].format(date=UPDATED[lang]))}</p>
      <div class="tablewrap" role="region" aria-label="{e(t['nav'])}" tabindex="0">
        <table class="cmp"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>
      </div>
      <p class="note">{e(t['note'].format(date=CHECKED[lang]))} {e(t['price_note'].format(auto=AUTO_TOKEN, manual=day(min(a['checked'] for a in PRICES.values() if not a.get('sync')), lang)))}</p>
    </details>
    <details class="fold"><summary><h2>{e(t['only_h'])}</h2></summary><div class="cards">{only}</div></details>
    <details class="fold"><summary><h2>{e(t['faq_h'])}</h2></summary>{faq_html}<p>{t['vol'].format(a=f'<a href="{vol}">', z='</a>')}</p>{best}
      <h2>{e(t['pick_h'])}</h2><p>{e(t['pick'])}</p></details>
    <details class="fold"><summary><h2><!--s:sources--></h2></summary><p class="src">{t['sources']}{' :' if lang == 'fr' else ':'} {sources}</p></details>
  </div>
  <div class="final">
    <!--roof-->
    <a class="btn" href="{DOWNLOAD}">{e(t['cta'])}</a>
    <p class="meta">{e(t['meta'])}</p>
  </div>
</main>
<script>{ALT_JS}</script>
<footer><div class="wrap">
  <span>© 2026 Dormer</span>
  <a href="{home}">{e(t['home'])}</a>
  <a href="https://github.com/Zerdoxy741/dormer">GitHub</a>
  <a href="{BUY}">Dormer Pro</a>
</div></footer>
</body>
</html>
"""


LD_BLOCK = re.compile(r'(<script type="application/ld\+json">\s*)(.*?)(\s*</script>)', re.S)
CHANGELOG_DAY = "2026-11-26"  # the day written in pages.UPDATED and its translations, swapped for the latest version's


def stamp(key: str, loc: str, lang: str, day_: str):
    """Tell robots the day a page last changed (the sitemap's), and which articles the blog page lists.
    Done on the finished file, after its hash is taken, so the date never counts as a change of the page."""
    f = ROOT / loc.strip("/") / "index.html"
    page = f.read_text()
    m = LD_BLOCK.search(page)
    d = json.loads(m[2])
    if key == "home":  # the graph holds the app, the company and the film: the page itself is one more node
        title = html.unescape(re.search(r"<title>(.*?)</title>", page, re.S)[1])
        d["@graph"].append({"@type": "WebPage", "@id": SITE + loc, "url": SITE + loc, "name": title,
                            "inLanguage": i18n.LANGS[lang][1], "dateModified": day_})
    else:
        assert d["@type"] in ("WebPage", "CollectionPage"), (loc, d["@type"])
        d["dateModified"] = day_
    if key == "blog":
        posts = re.search(r'<ul class="posts">(.*?)</ul>', page, re.S)[1]
        links = re.findall(r'<li><a href="([^"]+)">(.*?)</a>', posts, re.S)
        assert len(links) == posts.count("<li>") > 0, loc
        d["mainEntity"] = {"@type": "ItemList", "numberOfItems": len(links), "itemListElement": [
            {"@type": "ListItem", "position": n, "url": SITE + u, "name": html.unescape(t)} for n, (u, t) in enumerate(links, 1)]}
    ld = json.dumps(d, ensure_ascii=False).replace("</", "<\\/")
    page = page[:m.start(2)] + ld + page[m.end(2):]
    if key == "changelog":
        latest = max(x["date"] for x in json.loads((ROOT.parent / "data" / "releases.json").read_text()))
        old, new = (note_date(x, lang) for x in (CHANGELOG_DAY, latest))
        page, n = re.subn(rf'(<p class="updated">[^<]*?){re.escape(old)}', lambda x: x[1] + new, page)
        assert n == 1, (loc, old)
    f.write_text(page)


def sitemap() -> str:
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    blog_dates = {"blog": blog.urls()[0][1] if blog.urls() else LASTMOD, **{f"blog:{p['slug']}": p.get("modified", p["date"]) for p in blog.POSTS}}
    seen = json.loads(LASTMOD_FILE.read_text()) if LASTMOD_FILE.exists() else {}
    today, kept = datetime.date.today().isoformat(), {}

    def changed_on(loc: str) -> str:
        """The day this page's file last changed: a page whose file is the same as at the previous build keeps its date."""
        f = ROOT / ((loc.strip("/") + "/index.html") if loc != "/" else "index.html")
        h = hashlib.md5(f.read_text().encode()).hexdigest() if f.exists() else ""
        old = seen.get(loc)
        kept[loc] = {"h": h, "d": old["d"] if old and old["h"] == h else today}
        return kept[loc]["d"]
    for key in ["home", "compare", *pages.PATHS, "blog", *(f"blog:{p['slug']}" for p in blog.POSTS)]:
        for lang in i18n.langs_of(key):
            loc = i18n.path(key, lang)
            lm = blog_dates.get(key) or changed_on(loc)
            if not key.startswith("blog:"):  # an article already carries its own dates
                stamp(key, loc, lang, lm)
            out.append(f"  <url><loc>{SITE}{loc}</loc><lastmod>{lm}</lastmod>")
            for l2 in i18n.langs_of(key):
                out.append(f'    <xhtml:link rel="alternate" hreflang="{i18n.LANGS[l2][1]}" href="{SITE}{i18n.path(key, l2)}"/>')
            out.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{i18n.en_path(key)}"/>')
            out.append("  </url>")
    out.append("</urlset>")
    LASTMOD_FILE.write_text(json.dumps(kept, indent=1, sort_keys=True) + "\n")
    return "\n".join(out) + "\n"


GENERATED: dict = {}


PRO_TOKEN = "@PRO@"  # Dormer Pro's amount in prose (blog), from data/prices.json, so translations survive a price change
COMMA_LANGS = {"fr", "de", "es", "it", "pt-br", "ru"}


# The day the synced prices were last confirmed (comparison note) changes with every daily sync:
# a token keeps it out of the translated text, filled in each language's date format when written.
AUTO_TOKEN = "@AUTODATE@"
OFFER_AMT, OFFER_UNTIL, OFFER_CODE = "@OFFERAMT@", "@OFFERUNTIL@", "@OFFERCODE@"  # filled at write time, like @PRO@
PATH_LANG = {"pt-br": "pt-BR", "zh": "zh-Hans", **{l: l for l in ("fr", "de", "es", "it", "ru", "ja", "hi", "ar")}}


def note_date(iso: str, lang: str) -> str:
    """The date as the comparison note writes it in each language (zh: spaced, ru: without « г. »)."""
    if lang in ("en", "fr"):
        return day(iso, lang)
    if lang == "zh-Hans":
        y, m, d = (int(x) for x in iso.split("-"))
        return f"{y} 年 {m} 月 {d} 日"
    return i18n.fmt_date(iso, lang).removesuffix(" г.")


def fill_duels(rel: str, content: str) -> str:
    """The comparison page's duels, written in the page's language after translation."""
    if "<!--duels-->" not in content:
        return content
    first = rel.split("/")[0]
    lang = first if first in compare_duels.LANGS else "en"
    # the feature names as the translated table writes them, in the same order as MATRIX
    labels = [html.unescape(x) for x in re.findall(r'<th scope="row">(.*?)</th>', content)]
    keys = [k for _, rows in MATRIX for k, _ in rows]
    assert len(labels) == len(keys), (rel, len(labels), len(keys))
    offer = ({"offer": OFFER, "date": note_date(OFFER["until"], PATH_LANG.get(first, "en"))} if offer_on() else {})
    for marker, block in compare_duels.build(lang, apps=APPS, matrix=MATRIX, prices=PRICES, money=money,
                                             row_labels=dict(zip(keys, labels)), **offer).items():
        content = content.replace(marker, block)
    if offer:  # same price in the full table, then the script that puts the regular price back after 'until'
        regular = money(PRICES["Dormer"]["lifetime"], "USD", "fr" if lang in COMMA_LANGS else "en")
        cell = compare_duels.offer_price(lang, prices=PRICES, money=money, plain=regular, **offer)
        row = re.escape(f'<th scope="row">{html.escape(labels[keys.index("price")], quote=False)}</th><td class="us">')
        content, n = re.subn(f"({row}).*?(</td>)", lambda m: m[1] + f'<span class="txt">{cell}</span>' + m[2], content)
        assert n == 1, (rel, "price row")
        content = content.replace("</main>", "</main>\n" + compare_duels.OFFER_JS, 1)
    home = PAGES["home"][lang] if lang in ("en", "fr") else f"/{lang}/"
    return content.replace("<!--crumb-->", compare_duels.crumb(lang, home))


def fill_pro_amount(rel: str, content: str) -> str:
    if AUTO_TOKEN in content:
        iso, lang = max(a["checked"] for a in PRICES.values() if a.get("sync")), PATH_LANG.get(rel.split("/")[0], "en")
        content = content.replace(AUTO_TOKEN, note_date(iso, lang))
    if OFFER_CODE in content:
        o, lang = OFFER, PATH_LANG.get(rel.split("/")[0], "en")
        amt = f'{o["amount"]:.2f}'.removesuffix(".00")
        content = (content.replace(OFFER_CODE, html.escape(o["code"]))
                   .replace(OFFER_UNTIL, note_date(o["until"], lang))
                   .replace(OFFER_AMT, amt.replace(".", ",") if rel.split("/")[0] in COMMA_LANGS else amt))
    if PRO_TOKEN not in content:
        return content
    n = f'{PRICES["Dormer"]["lifetime"]:.2f}'.removesuffix(".00")
    return content.replace(PRO_TOKEN, n.replace(".", ",") if rel.split("/")[0] in COMMA_LANGS else n)


TOC_TITLE = {"en": "Table of Contents", "fr": "Sommaire", "de": "Inhaltsverzeichnis", "es": "Índice", "it": "Indice", "pt-BR": "Índice",
             "ru": "Содержание", "ja": "目次", "zh-Hans": "目录", "hi": "विषय-सूची", "ar": "المحتويات"}


def fill_toc(rel: str, content: str) -> str:
    if blog.TOC not in content:
        return content
    items = "".join(f'<li><a href="#{i}">{re.sub("<[^>]+>", "", t)}</a></li>\n'
                    for i, t in re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', content, re.S) if i != "tldr")
    title = TOC_TITLE[PATH_LANG.get(rel.split("/")[0], "en")]
    return content.replace(blog.TOC, f'<h2 id="table-of-contents">{title}</h2>\n<ul>\n{items}</ul>')


RELATED_TITLE = {"en": "Related guides", "fr": "Guides liés", "de": "Weitere Anleitungen", "es": "Guías relacionadas", "it": "Guide correlate",
                 "pt-BR": "Guias relacionados", "ru": "Другие руководства", "ja": "関連ガイド", "zh-Hans": "相关指南",
                 "hi": "मिलती-जुलती गाइड", "ar": "أدلة ذات صلة"}


def finish_blog():
    """On every written article, in each language: links to every other article, and FAQPage structured data
    made from the questions of the page, so both stay in step with the text without anything to translate."""
    every = [p["slug"] for p in blog.POSTS]
    plain = lambda s: " ".join(html.unescape(re.sub(r"<[^>]+>", "", s)).split())
    for folder, lang in {"": "en", **PATH_LANG}.items():
        base = ROOT / folder / "blog"
        slugs = [s for s in every if i18n.path(f"blog:{s}", lang)]
        pages_ = {s: (base / s / "index.html").read_text() for s in slugs}
        titles = {s: re.search(r"<h1[^>]*>(.*?)</h1>", c, re.S).group(1) for s, c in pages_.items()}
        pre = f"/{folder}" if folder else ""
        for n, slug in enumerate(slugs):
            page = pages_[slug]
            others = [slugs[(n + k) % len(slugs)] for k in range(1, len(slugs))]  # every other article, never itself
            items = "".join(f'<li><a href="{pre}/blog/{s}/">{titles[s]}</a></li>\n' for s in others)
            assert blog.RELATED in page, f"{folder} {slug}: related marker lost"
            page = page.replace(blog.RELATED, f'<h2 id="related">{RELATED_TITLE[lang]}</h2>\n<ul>\n{items}</ul>')
            faq = re.search(r'<h2 id="faq">.*?(?=<h2 |<div class="cta">)', page, re.S)
            qa = re.findall(r"<h3[^>]*>(.*?)</h3>\s*((?:<p>.*?</p>\s*)+)", faq.group(0), re.S) if faq else []
            if not qa:  # a synced article may have no FAQ: keep the links, add no FAQ data
                (base / slug / "index.html").write_text(page)
                continue
            ld = {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": i18n.LANGS[lang][1] if lang != "en" else "en",
                  "mainEntity": [{"@type": "Question", "name": plain(q),
                                  "acceptedAnswer": {"@type": "Answer", "text": plain(a)}} for q, a in qa]}
            ld = json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
            page = page.replace("</head>", f'<script type="application/ld+json">{ld}</script>\n</head>', 1)
            (base / slug / "index.html").write_text(page)


PRICE_JS = '<script src="/price.js" defer></script>'
BAR_CSS = ('<style>#launchbar a{display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:6px 14px;background:#ffcf70;color:#241c33;'
           'text-align:center;padding:14px 18px;font:500 17px/1.45 "Figtree",-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;text-decoration:none}'
           '#launchbar strong{white-space:nowrap;text-decoration:underline;text-underline-offset:4px}'
           '.opct{display:inline-block;background:#241c33;color:#ffcf70;border-radius:8px;padding:3px 10px;font-weight:700;white-space:nowrap}'
           '.ocode{display:inline-block;border:1.5px dashed currentColor;border-radius:7px;padding:0 8px;letter-spacing:.04em}'
           '@media(max-width:640px){#launchbar a{display:block;font-size:15.5px;line-height:30px;padding:8px 12px}#launchbar .opct,#launchbar .ocode{line-height:22px}#launchbar .opct{padding:0 8px;margin-inline-end:6px}#launchbar strong{display:none}}</style>')


def page_launch_bar(rel: str) -> str:
    """The home page's offer strip, for the comparison and blog pages, with the link going to the home page's pricing."""
    if not offer_on():
        return ""
    first = rel.split("/")[0]
    lang = PATH_LANG.get(first, "en")
    return BAR_CSS + offer_bar(lang, ("/" if lang == "en" else f"/{first}/") + "#pricing") + offer_js_bar()


def offer_js_bar() -> str:
    return offer_js().replace("<script>", "<script data-bar>", 1)


def with_launch_bar(rel: str, c: str) -> str:
    if not (rel.split("/")[-2:-1] == ["compare"] or "/blog/" in f"/{rel}") or 'id="launchbar"' in c:
        return c
    return c.replace("<body>", "<body>\n" + page_launch_bar(rel), 1)


PLAN_COPY = json.loads((HOME_SRC.parent / "i18n" / "plans.json").read_text())


def fill_plans(rel, page):
    """Fill the two home cards after translation, keeping one detailed list per plan."""
    if '<!--mac-spec-->' not in page:
        return page
    lang = PATH_LANG.get(rel.split("/")[0], "en")
    copy = PLAN_COPY[lang]
    page = page.replace("<!--mac-spec-->", html.escape(copy["mac"]))
    page = page.replace("<!--compare-plans-->", html.escape(copy["compare"]))
    page = page.replace('aria-label="Close"', 'aria-label="' + copy["close"] + '"')
    if "film" in copy:
        before, hero = page.split('<header class="hero">', 1)
        hero, rest = hero.split('</header>', 1)
        middle, plans = rest.split('<section id="pricing">', 1)
        plans, after = plans.split('</section>', 1)
        for original, field in (("Get Dormer Pro", "buy"),
                                ("Seen on", "seen"), ("Download", "download")):
            old, new = ">" + original + "<", ">" + html.escape(copy[field]) + "<"
            hero, plans = hero.replace(old, new), plans.replace(old, new)
        page = (before + '<header class="hero">' + hero + '</header>' + middle
                + '<section id="pricing">' + plans + '</section>' + after)
    for plan in ("free", "pro"):
        assert len(copy[plan]) == 10
        rows = "".join(f"<li>{html.escape(label)}</li>" for label in copy[plan])
        rows += f'<li><a href="#all-{plan}" data-plan="all-{plan}" aria-haspopup="dialog">{html.escape(copy["more"])}</a></li>'
        page = page.replace(f"<!--{plan}-highlights-->", rows)
        extras = copy["extra" + plan.title()]
        page = page.replace(f"<!--{plan}-extras-->", "".join(f"<li>{html.escape(label)}</li>" for label in extras))
    if lang == "fr":
        page = page.replace("Ta notch, enfin réveillée.</span></h1>", "Ta notch, <br><em>enfin réveillée.</em></span></h1>")
        page = page.replace("titres des images copiées", "nommage des images copiées par IA")
    elif lang == "en":
        page = page.replace("Your notch, wide awake.</span></h1>", "Your notch, <br><em>wide awake.</em></span></h1>")
    return page


def tag_buy(rel: str, page: str) -> str:
    """Says on each buy button which one it is (page, spot, language). Polar keeps these utm_* with the checkout and the
    order. Fixed text only: nothing about the visitor or where they came from (privacy page: no tracking across pages)."""
    lang = PATH_LANG.get(rel.split("/")[0], "en").lower()
    place = "comparatif" if rel.split("/")[-2:-1] == ["compare"] else "accueil"

    def tag(m):
        spot = "tarif" if 'class="btn pri"' in m[0] else "pied"
        return (f'{m[1]}{m[2]}{"&amp;" if "?" in m[2] else "?"}utm_source=site&amp;utm_medium={place}'
                f'&amp;utm_content={spot}-{lang}"')
    return re.sub(rf'(<a [^>]*href=")({re.escape(BUY)}[^"]*)"', tag, page)


def write(rel: str, content: str, serve=None):
    """GENERATED keeps `content` (the translations are made from it); the file served is `serve(content)` when given."""
    if "<!--langmenu-->" in content and 'id="lm-css"' not in content:
        content = content.replace("</head>", i18n.MENU_CSS + "\n</head>", 1)
    GENERATED[rel] = content
    path = ROOT / rel
    if rel.endswith(".html"):  # prices follow the visitor's currency on every page (data/js/price.js)
        plain = serve
        serve = lambda c: with_launch_bar(rel, fill_offer(rel, fill_plans(rel, plain(c) if plain else c))).replace("</body>", PRICE_JS + "\n</body>", 1)
    path.parent.mkdir(parents=True, exist_ok=True)
    page = fill_pro_amount(rel, fill_duels(rel, fill_toc(rel, serve(content) if serve else content)))  # GENERATED keeps the token
    path.write_text(tag_buy(rel, page) if rel.endswith(".html") else page)
    print("wrote", path.relative_to(ROOT.parent))


def build_languages():
    """One page per language and per page, made from the English pages (see i18n.py)."""
    keys = {"index.html": "home", "compare/index.html": "compare",
            **{p["en"].strip("/") + "/index.html": k for k, p in pages.PATHS.items()},
            "blog/index.html": "blog", **{f"blog/{p['slug']}/index.html": f"blog:{p['slug']}" for p in blog.POSTS}}
    for lang in ["fr", *i18n.NEW]:
        for rel, key in keys.items():
            if lang == "fr" and not key.startswith("blog"):  # the other French pages are written by build.py itself
                continue
            if not i18n.path(key, lang):  # "en_only" posts have no translated page yet
                continue
            page = GENERATED[rel]
            en_rels = pages._releases("en") if key == "changelog" else None
            if en_rels:
                assert en_rels in page
                page = page.replace(en_rels, "<!--RELS-->")
            out, mapping = i18n.localize(page, key, lang)
            if key == "home":
                out = set_seo(out, lang)
            if en_rels:
                out = out.replace("<!--RELS-->", pages._releases(lang, i18n.release_hooks(lang, mapping)))
            write(i18n.path(key, lang).strip("/") + "/index.html", out)
    write("404.html", i18n.page_404())
    write("thanks/index.html", i18n.page_thanks())
    write("news/index.html", i18n.page_news())
    write("return/index.html", i18n.page_return(*return_page_data()))


def return_page_data():
    """Price of Dormer Pro in each language's format, and the launch offer (data/offer.json, when its code is set and
    it hasn't ended) for the page people reach when they leave the Polar checkout."""
    import datetime

    def amount(x, lang):
        s = money(x, "EUR", "fr" if lang == "fr" else "en")
        return s.replace(".", ",") if i18n.LANGS[lang][0] in COMMA_LANGS else s
    prices = {l: amount(PRICES["Dormer"]["lifetime"], l) for l in i18n.ORDER}
    f = ROOT.parent / "data" / "offer.json"
    o = json.loads(f.read_text()) if f.exists() else {}
    if not o.get("code") or o["until"] < datetime.date.today().isoformat():
        return prices, None
    return prices, {"code": o["code"], "from": o["from"], "until_iso": o["until"],
                    "amount": {l: amount(o["amount"], l) for l in i18n.ORDER},
                    "until": {l: note_date(o["until"], l) for l in i18n.ORDER}}


def main():
    i18n.BLOG_POSTS[:] = [p["slug"] for p in blog.POSTS]
    i18n.EN_ONLY.update(f"blog:{p['slug']}" for p in blog.POSTS if p.get("en_only"))
    src = HOME_SRC.read_text()
    assert "<!--seo-->" in src, "data/home.src.html needs a <!--seo--><!--/seo--> block in <head>"
    if '<meta property="og:locale"' not in src:
        src = src.replace('<meta property="og:site_name" content="Dormer">',
                          '<meta property="og:site_name" content="Dormer">\n<meta property="og:locale" content="en_US">', 1)
    src = set_fonts(set_launch_bar(set_pro_price(src)))
    HOME_SRC.write_text(src)  # keep the source in sync with the price
    en = set_menu(set_seo(src, "en"), "home", "en")
    write("index.html", en, english_home)
    write("fr/index.html", french(en), lambda c: only_lang(c, "fr"))
    write("compare/index.html", alt_page("en"))
    write("fr/compare/index.html", alt_page("fr"))
    pages.build(write)
    blog.build(write)
    build_languages()
    finish_blog()
    llms = re.sub(r"Dormer Pro costs €[\d.]+", "Dormer Pro costs " + money(PRICES["Dormer"]["lifetime"], "EUR", "en"),
                  i18n.llms(ROOT / "llms.txt"))
    write("llms.txt", llms)
    write("sitemap.xml", sitemap())
    public_files.publish(ROOT)  # last: takes our notes out of the finished files
    i18n.report()


if __name__ == "__main__":
    main()
