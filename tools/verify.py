#!/usr/bin/env python3
"""Compara cada página gerada em site/ com a página original do Webflow (webflow-export/).

Uso: python3 tools/verify.py      -> lista as diferenças; sai com erro se houver alguma.
Diferenças ignoradas de propósito (não mudam o visual):
  - endereços dos arquivos (Webflow CDN -> arquivos do próprio site)
  - srcset/sizes (versões menores das imagens), integrity, templates internos do Webflow
  - ordem dos projetos no HTML da home (a página reordena pelo script, igual ao original)
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wf import localize  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP = os.path.join(ROOT, "webflow-export", "pages")
OUT = os.path.join(ROOT, "site")

ITEM_RE = re.compile(r'<div role="listitem" class="home-projects-list-item w-dyn-item">.*?</a></div>')


def norm(html):
    items = sorted(ITEM_RE.findall(html))
    return ITEM_RE.sub("", html) + "".join(items)


def first_diff(a, b):
    i = next((k for k in range(min(len(a), len(b))) if a[k] != b[k]), min(len(a), len(b)))
    return i, a[max(0, i - 120): i + 160], b[max(0, i - 120): i + 160]


def main():
    slugs = [p["slug"] for p in json.load(open(os.path.join(ROOT, "src", "projects.json")))]
    pages = [("index.html", "index.html", "./"), ("about.html", "about/index.html", "../"), ("404.html", "404.html", "/")]
    pages += [(f"projects/{s}.html", f"projects/{s}/index.html", "../../") for s in slugs]
    bad = 0
    for exp_rel, out_rel, root in pages:
        exp_path = os.path.join(EXP, exp_rel)
        if not os.path.exists(exp_path):
            print("sem original para comparar:", out_rel)
            continue
        expected = norm(localize(open(exp_path, encoding="utf-8").read(), root))
        got = norm(open(os.path.join(OUT, out_rel), encoding="utf-8").read())
        if expected == got:
            print("igual:     ", out_rel)
        else:
            bad += 1
            i, e, g = first_diff(expected, got)
            print("DIFERENTE: ", out_rel, "posição", i)
            print("   original:", e.replace("\n", "\\n"))
            print("   gerado:  ", g.replace("\n", "\\n"))
    print("páginas diferentes:", bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
