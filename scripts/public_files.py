"""What visitors get: the same pages and scripts, without our working notes. build.py runs publish() last, on the finished
files, so the dates of data/lastmod.json (taken before) and the markers of the build are not affected."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGEX_AFTER = set("(,=:[!&|?{};+-*%~^<>")  # a / after one of these, or after a keyword, starts a regular expression
KEYWORD = re.compile(r"(?:^|[^\w$.])(?:return|typeof|case|in|of|delete|void|throw|new|else|do|instanceof|yield|await)$")
CLOSED_TEST = re.compile(r"(?:^|[^\w$.])(?:if|while|for|with)\s*$")


def _drop(out: list, s: str, i: int, blank: str) -> int:
    """After a note: takes the whole line away when the note was alone on it, otherwise the spaces before a line's end."""
    end = re.compile(r"[ \t]*(\n|$)").match(s, i)
    if not end:
        out.append(blank)
        return i
    text = "".join(out[-400:])
    line = text[text.rfind("\n") + 1:]
    while out and out[-1] in (" ", "\t"):
        out.pop()
    return end.end() if not line.strip() else end.start(1)


def _string(s: str, i: int) -> int:
    q, i = s[i], i + 1
    while i < len(s) and s[i] != q:
        i += 2 if s[i] == "\\" else 1
    return i + 1


def _regex(s: str, i: int) -> int:
    i, group = i + 1, False
    while s[i] != "/" or group:
        group = True if s[i] == "[" else False if s[i] == "]" else group
        i += 2 if s[i] == "\\" else 1
        assert s[i - 1] != "\n", "not a regular expression: " + s[max(0, i - 80):i]
    return i + 1


def _js(s: str, i: int, out: list, nested: bool) -> int:
    """Copies code from i; nested: inside ${…}, stops after its closing brace."""
    depth, tests, last = 0, [], ""  # last: the code before i, without spaces or notes
    while i < len(s):
        c = s[i]
        if s.startswith("//", i):
            i = _drop(out, s, len(s) if (e := s.find("\n", i)) < 0 else e, "")
        elif s.startswith("/*", i) and not s.startswith("/*!", i):
            e = s.index("*/", i) + 2
            i = _drop(out, s, e, "\n" if "\n" in s[i:e] else " ")
        elif c in "'\"":
            e = _string(s, i)
            out.append(s[i:e])
            i, last = e, "x"
        elif c == "`":
            out.append(c)
            i += 1
            while s[i] != "`":
                if s.startswith("${", i):
                    out.append("${")
                    i = _js(s, i + 2, out, True)
                else:
                    n = 2 if s[i] == "\\" else 1
                    out.append(s[i:i + n])
                    i += n
            out.append("`")
            i, last = i + 1, "x"
        elif c == "/" and (not last or last[-1] in REGEX_AFTER or KEYWORD.search(last)):
            e = _regex(s, i)
            out.append(s[i:e])
            i, last = e, "x"
        else:
            out.append(c)
            i += 1
            if c == "}" and nested and not depth:
                return i
            depth += (c == "{") - (c == "}")
            if c == "(":
                tests.append(bool(CLOSED_TEST.search(last)))
            if c == ")" and tests and tests.pop():
                last = ";"  # if (…) /regex/
            elif c.isspace():
                last += " " if last and (last[-1].isalnum() or last[-1] in "_$") else ""
            else:
                last = (last.rstrip() if not (c.isalnum() or c in "_$") else last)[-40:] + c
                continue
            if c.isspace() and KEYWORD.search(last.rstrip()):
                last = last.rstrip()
    return i


def js(s: str) -> str:
    out: list = []
    _js(s, 0, out, False)
    return "".join(out)


def css(s: str) -> str:
    out, i = [], 0
    while i < len(s):
        if s[i] in "'\"":
            e = _string(s, i)
            out.append(s[i:e])
            i = e
        elif s.startswith("/*", i) and not s.startswith("/*!", i):
            i = _drop(out, s, s.index("*/", i) + 2, "")
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


CODE = re.compile(r"(<(script|style)\b([^>]*)>)(.*?)(</\2>)", re.S)


def _markup(s: str) -> str:
    s = re.sub(r"(?m)^[ \t]*(?:<!--(?:(?!-->).)*-->[ \t]*)+\n", "", s, flags=re.S)
    return re.sub(r"<!--.*?-->", "", s, flags=re.S)


def html(s: str) -> str:
    out, at = [], 0
    for m in CODE.finditer(s):
        out.append(_markup(s[at:m.start()]))
        clean = css if m[2] == "style" else (lambda x: x) if "json" in m[3] else js
        out += [m[1], clean(m[4]), m[5]]
        at = m.end()
    return "".join(out) + _markup(s[at:])


def publish(docs: Path):
    for f in sorted((ROOT / "data" / "js").rglob("*.js")):  # their sources, with our notes
        to = docs / f.relative_to(ROOT / "data" / "js")
        to.write_text(js(f.read_text()))
    for f in docs.rglob("*.html"):
        page = f.read_text()
        if (clean := html(page)) != page:
            f.write_text(clean)
