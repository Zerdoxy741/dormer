"""Découpe une page HTML en segments traduisibles (même découpage et mêmes identifiants que l'extraction des traductions),
en gardant la position de chaque segment dans le source pour pouvoir le remplacer."""
import hashlib, html, re
from html.parser import HTMLParser

INLINE = {"a", "strong", "b", "em", "i", "code", "kbd", "br", "span", "small", "sup", "sub", "abbr", "mark",
          "time", "u", "s", "img", "samp", "var", "wbr", "bdi", "cite", "q"}
VOID = {"br", "img", "wbr", "meta", "link", "input", "hr", "source", "area", "base", "col", "embed", "param", "track"}
SKIP = {"script", "style", "svg", "noscript", "template", "video", "canvas", "audio", "select", "textarea"}
KEEP_TAGS = {"pre"}
ATTRS = {"alt", "title", "aria-label", "placeholder"}
META = {("name", "description"), ("name", "keywords"), ("property", "og:title"), ("property", "og:description"),
        ("name", "twitter:title"), ("name", "twitter:description")}
LETTER = re.compile(r"[A-Za-zÀ-ɏ]{2,}")


class Seg:
    def __init__(self, text, tags, kind, ctx, translate=True):
        self.text, self.tags, self.kind, self.ctx, self.translate = text, tags, kind, ctx, translate
        self.start = self.end = None      # position dans le source (texte) ou (balise, attribut) pour les attributs
        self.tag = self.attr = None


class Segmenter(HTMLParser):
    """Découpe une page en segments ; lang = 'en' ou 'fr' pour filtrer les <span lang> de l'accueil."""

    def __init__(self, lang=None, skip_ids=()):
        super().__init__(convert_charrefs=False)
        self.lang, self.skip_ids = lang, set(skip_ids)
        self.stack, self.segs, self.buf, self.tagmap = [], [], [], {}
        self.skip_depth, self.cur_block, self.demo = 0, "", []
        self.in_title, self.drop = False, []   # drop : piles de balises <… lang=autre> ignorées
        self.demo_depth = 0
        self.in_pre = 0
        self.spans = []
        self.src, self.ls, self.pieces, self.cuts, self.svg_pending, self.drop_start = "", [0], [], [], False, 0

    def off(self):
        line, col = self.getpos()
        return self.ls[line - 1] + col

    def add(self, text, o0, o1, is_data=False):
        self.buf.append(text)
        self.pieces.append((text, o0, o1, is_data))

    def attr_seg(self, text, ctx, attr, kind="attr"):
        sg = Seg(text, {}, kind, ctx)
        o = self.off()
        sg.tag, sg.attr = (o, o + len(self.get_starttag_text())), attr
        self.segs.append(sg)

    def tag_end(self, o0):
        return self.src.index(">", o0) + 1

    # -- gestion des blocs
    def flush(self):
        raw = "".join(self.buf)
        pieces, self.pieces = self.pieces, []
        self.buf = []
        tmap, self.tagmap = self.tagmap, {}
        text = re.sub(r"\s+", " ", raw).strip()
        if not text:
            return
        visible = re.sub(r"<[^>]+>", "", text)
        translate = bool(LETTER.search(html.unescape(visible))) and not self.in_pre
        compact, tags = self.compact(text)
        if self.demo_depth:
            self.demo.append({"text": text, "ctx": self.cur_block})
            return
        seg = Seg(text, tags, "text", self.cur_block, translate)
        live = [q for q in pieces if q[0].strip()]
        if live:
            f, l = live[0], live[-1]
            seg.start = f[1] + (len(f[0]) - len(f[0].lstrip()) if f[3] else 0)
            seg.end = l[2] if l[2] is not None else l[1]
            if l[3]:
                seg.end = l[1] + len(l[0].rstrip())
        self.segs.append(seg)

    @staticmethod
    def compact(text):
        """<a href=…> → <1> ; </a> → </1> ; <br> → <2/>"""
        tags, out, stack, n = {}, [], [], 0
        for m in re.finditer(r"<(/?)([a-zA-Z0-9]+)([^>]*?)(/?)>|[^<]+|<", text):
            if m.group(2):
                close, name, attrs, selfc = m.group(1), m.group(2).lower(), m.group(3), m.group(4)
                if close:
                    k = next((i for i in range(len(stack) - 1, -1, -1) if stack[i][1] == name), None)
                    if k is not None:
                        out.append(f"</{stack[k][0]}>")
                        del stack[k:]
                    else:
                        out.append(m.group(0))
                elif name in VOID or selfc:
                    n += 1; tags[str(n)] = m.group(0); out.append(f"<{n}/>")
                else:
                    n += 1; tags[str(n)] = m.group(0); stack.append((n, name)); out.append(f"<{n}>")
            else:
                out.append(m.group(0))
        return "".join(out), tags

    def start_block(self, tag, attrs):
        self.flush()
        self.cur_block = tag

    # -- HTMLParser
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.drop:
            self.drop.append(tag) if tag not in VOID else None
            return
        if self.lang and tag != "html" and a.get("lang") in ("en", "fr") and a.get("lang") != self.lang:
            if tag not in VOID:
                self.drop = [tag]
                self.drop_start = self.off()
            return
        if self.skip_depth:
            if tag not in VOID:
                self.skip_depth += 1
            return
        if tag in SKIP and tag not in ("video",):
            if tag == "svg":
                self.add("<svg/>", self.off(), None); self.svg_pending = True      # icône en ligne : gardée comme balise vide
            else:
                self.flush()
            self.skip_depth = 1
            return
        if tag == "video":
            self.flush()
            for k in ("aria-label",):
                if a.get(k):
                    self.attr_seg(a[k], f"video {k}", k)
        if (a.get("id") in self.skip_ids or ("try" in self.skip_ids and "try" in (a.get("class") or "").split())) and not self.demo_depth:
            self.flush()
            self.demo_depth = 1
            self.demo_tag = tag
            self.demo_stack = [tag]
            return
        if self.demo_depth:
            if tag not in VOID:
                self.demo_stack.append(tag)
            for k in ATTRS:
                if a.get(k):
                    self.demo.append({"text": a[k], "ctx": f"{tag} {k}"})
            if tag in INLINE:
                self.add(self.get_starttag_text(), self.off(), self.off() + len(self.get_starttag_text()))
            else:
                self.flush(); self.cur_block = tag
            return
        if tag == "meta":
            for key, val in META:
                if a.get(key) == val and a.get("content"):
                    self.attr_seg(html.unescape(a["content"]), f"{key}={val}", "content", "meta")
            return
        if tag == "title":
            self.flush(); self.in_title = True
            self.title_start = self.off() + len(self.get_starttag_text()); return
        for k in ATTRS:
            if a.get(k) and LETTER.search(a[k]) and not (tag == "a" and k == "title" and False):
                self.attr_seg(html.unescape(a[k]), f"{tag} {k}", k)
        if tag in KEEP_TAGS:
            self.flush(); self.in_pre += 1; self.cur_block = tag
            return
        if tag == "span":
            unwrap = bool(self.lang and a.get("lang") in ("en", "fr"))
            self.spans.append(unwrap)
            if unwrap:
                self.cuts.append((self.off(), self.off() + len(self.get_starttag_text())))
                return
        if tag in INLINE:
            self.add(self.get_starttag_text(), self.off(), self.off() + len(self.get_starttag_text()))
        else:
            self.start_block(tag, attrs)

    def handle_endtag(self, tag):
        if self.drop:
            if tag in VOID:
                return
            if self.drop and self.drop[-1] == tag:
                self.drop.pop()
            elif tag in self.drop:
                while self.drop and self.drop.pop() != tag:
                    pass
            if not self.drop:
                self.cuts.append((self.drop_start, self.tag_end(self.off())))
            return
        if self.skip_depth:
            self.skip_depth -= 1
            if not self.skip_depth and self.svg_pending:
                self.svg_pending = False
                if self.pieces and self.pieces[-1][2] is None:
                    t, a0, _, d = self.pieces[-1]
                    self.pieces[-1] = (t, a0, self.tag_end(self.off()), d)
            return
        if self.demo_depth:
            if tag in INLINE:
                self.add(f"</{tag}>", self.off(), self.tag_end(self.off()))
            else:
                self.flush()
            if self.demo_stack and tag == self.demo_stack[-1]:
                self.demo_stack.pop()
                if not self.demo_stack:
                    self.demo_depth = 0
            return
        if tag == "title":
            self.in_title = False
            raw = self.src[self.title_start:self.off()]   # entier, même coupé par un « & »
            if raw.strip():
                sg = Seg(html.unescape(raw).strip(), {}, "title", "title")
                sg.start = self.title_start + len(raw) - len(raw.lstrip())
                sg.end = self.title_start + len(raw.rstrip())
                self.segs.append(sg)
            return
        if tag in KEEP_TAGS:
            self.flush(); self.in_pre = max(0, self.in_pre - 1)
            return
        if tag == "span" and self.spans and self.spans.pop():
            self.cuts.append((self.off(), self.tag_end(self.off())))
            return
        if tag in INLINE:
            self.add(f"</{tag}>", self.off(), self.tag_end(self.off()))
        else:
            self.flush()

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_data(self, data):
        if self.drop or self.skip_depth:
            return
        if self.in_title:
            return
        o = self.off(); self.add(data, o, o + len(data), True)

    def handle_entityref(self, name):
        if not self.drop and not self.skip_depth and not self.in_title:
            m = re.match(r"&#?\w+;?", self.src[self.off():]); self.add(f"&{name};", self.off(), self.off() + len(m.group(0)))

    def handle_charref(self, name):
        if not self.drop and not self.skip_depth and not self.in_title:
            m = re.match(r"&#?\w+;?", self.src[self.off():]); self.add(f"&#{name};", self.off(), self.off() + len(m.group(0)))

    def close(self):
        super().close()
        self.flush()


def segment(src, lang=None, skip_ids=()):
    p = Segmenter(lang, skip_ids)
    p.src, p.ls = src, [0] + [m.end() for m in re.finditer("\n", src)]
    p.feed(src)
    p.close()
    return p


def seg_id(page, kind, ctx, en):
    return f"site.{page}." + hashlib.sha1(f"{kind}\x1f{ctx}\x1f{en}".encode()).hexdigest()[:10]

