#!/usr/bin/env python3
"""Baixa para site/assets/img/ as imagens referenciadas em src/*.json que ainda não estão lá.

Roda no GitHub Actions (que tem acesso à internet) antes do build.
Depois que as imagens estão no repositório, o site não depende mais do Webflow.
"""
import json
import os
import re
import sys
import urllib.request
from urllib.parse import unquote, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(ROOT, "site", "assets", "img")


def urls():
    found = set()
    text = open(os.path.join(ROOT, "src", "projects.json"), encoding="utf-8").read()
    for u in re.findall(r'"(https://[^"]+\.(?:avif|gif|png|jpe?g|webp|svg))"', text, re.I):
        found.add(u)
    lst = os.path.join(ROOT, "src", "remote-images.txt")
    if os.path.exists(lst):
        found.update(line.strip() for line in open(lst) if line.strip())
    return sorted(found)


def main():
    os.makedirs(IMG_DIR, exist_ok=True)
    failed = 0
    for u in urls():
        name = unquote(os.path.basename(urlparse(u).path))
        dest = os.path.join(IMG_DIR, name)
        if os.path.exists(dest):
            continue
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
                f.write(r.read())
            print("baixado:", name)
        except Exception as exc:  # noqa: BLE001
            failed += 1
            print("FALHOU:", u, exc, file=sys.stderr)
    print("falhas:", failed)


if __name__ == "__main__":
    main()
