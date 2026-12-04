#!/usr/bin/env python3
"""Copia o site publicado no Webflow (HTML, CSS, JS, fontes) para webflow-export/.

Roda uma vez no GitHub Actions, enquanto o site antigo ainda está no ar,
para servir de referência exata do visual e das animações.
"""
import os
import re
import urllib.request
from urllib.parse import urljoin, urlparse

BASE = "https://www.gabrielpadilha.com"
PAGES = ["/", "/about", "/404"] + [
    "/projects/" + s
    for s in [
        "skol-zero-zero", "spaten-fight-night", "from-zero-to-ze", "spaten-fight-night-ii",
        "ewc-trophy-system", "ze-delivery-chopp-brahma", "green-definition", "masters-of-discomfort",
        "the-new-tropical", "iem", "food-fight", "microphone-of-truth", "fanta-flavors",
    ]
]
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "webflow-export")
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131 Safari/537.36"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def save(rel, data):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    print("salvo:", rel, len(data))


def asset_name(url):
    p = urlparse(url)
    return "assets/" + p.netloc + p.path


def main():
    assets = set()
    for page in PAGES:
        try:
            html = get(BASE + page)
        except Exception as exc:  # noqa: BLE001
            print("FALHOU página", page, exc)
            continue
        name = "pages" + (page if page != "/" else "/index") + ".html"
        save(name, html)
        text = html.decode("utf-8", "replace")
        for m in re.finditer(r'<link[^>]+href="([^"]+\.css[^"]*)"', text):
            assets.add(urljoin(BASE, m.group(1)))
        for m in re.finditer(r'<script[^>]+src="([^"]+)"', text):
            assets.add(urljoin(BASE, m.group(1)))
    fonts = set()
    for url in sorted(assets):
        try:
            data = get(url)
        except Exception as exc:  # noqa: BLE001
            print("FALHOU asset", url, exc)
            continue
        save(asset_name(url), data)
        if ".css" in url:
            css = data.decode("utf-8", "replace")
            for m in re.finditer(r'url\(["\']?([^"\')]+\.(?:woff2?|ttf|otf)[^"\')]*)', css):
                fonts.add(urljoin(url, m.group(1)))
    for url in sorted(fonts):
        try:
            save(asset_name(url), get(url))
        except Exception as exc:  # noqa: BLE001
            print("FALHOU fonte", url, exc)
    with open(os.path.join(OUT, "assets-list.txt"), "w") as f:
        f.write("\n".join(sorted(assets | fonts)))


if __name__ == "__main__":
    main()
