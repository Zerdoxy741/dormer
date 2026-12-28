#!/usr/bin/env python3
"""python3 scripts/test_public_files.py : retrait des commentaires (public_files.py), sans abîmer le code."""
from public_files import css, html, js

CASES = [
    (js, "a=1 // note\nb=2\n", "a=1\nb=2\n"),
    (js, "// tête\n(function(){})()\n", "(function(){})()\n"),
    (js, "a/* x */+b", "a +b"),
    (js, "return/* a\nb */1", "return\n1"),  # un saut de ligne compte en JavaScript
    (js, "u='https://a.b/c' // d\n", "u='https://a.b/c'\n"),
    (js, r"u='l\'eau // x'", r"u='l\'eau // x'"),
    (js, "t=`a // b ${c /* d */ + `/* e */`} // f`", "t=`a // b ${c   + `/* e */`} // f`"),
    (js, "r=/[/*]\\/\\/x/g // y\n", "r=/[/*]\\/\\/x/g\n"),
    (js, "x=>/a//2", "x=>/a//2"),
    (js, "a=b/2 // c/d\n", "a=b/2\n"),
    (js, "if(x)/\\/*$/.test(y)", "if(x)/\\/*$/.test(y)"),
    (js, "return /'/.test(a) // b\n", "return /'/.test(a)\n"),
    (css, "/* nav */\na{b:c}/* d */\n", "a{b:c}\n"),
    (css, "a{b:url('x/*y*/z');content:\"/*\"}", "a{b:url('x/*y*/z');content:\"/*\"}"),
    (html, "<p>a<!-- note -->b</p>", "<p>ab</p>"),
    (html, "<!--x-->\n<p>a</p>", "<p>a</p>"),
    (html, "<style>/* a */b{}</style><script>c//d\n</script>", "<style>b{}</style><script>c\n</script>"),
    (html, '<script type="application/ld+json">{"u":"https://a//b"}</script>', '<script type="application/ld+json">{"u":"https://a//b"}</script>'),
]
bad = [(f.__name__, a, f(a), b) for f, a, b in CASES if f(a) != b]
for name, a, got, want in bad:
    print(f"✗ {name} {a!r}\n   obtenu  {got!r}\n   attendu {want!r}")
print(f"{len(CASES) - len(bad)} réussis sur {len(CASES)}")
raise SystemExit(bool(bad))
