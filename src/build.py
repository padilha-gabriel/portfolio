#!/usr/bin/env python3
"""Gera o site em site/ a partir de src/projects.json + src/templates/.

O HTML gerado é o mesmo do site original no Webflow (mesmas classes, scripts e animações),
só que com todos os arquivos servidos pelo próprio site.

Uso: python3 src/build.py
"""
import json
import os
import re
import shutil
from urllib.parse import unquote, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
TPL = os.path.join(SRC, "templates")
OUT = os.path.join(ROOT, "site")
SITE_URL = "https://www.gabrielpadilha.com"

PROJECTS = json.load(open(os.path.join(SRC, "projects.json"), encoding="utf-8"))
BY_SLUG = {p["slug"]: p for p in PROJECTS}

TEXT_NODE = {
    "overview": "1770cbf2-ff36-47ad-f4a2-37a6c783e8e3",
    "1": "274aadd8-7f42-89b4-571b-e6bd1f6a5143",
    "2": "2adafac8-bf4e-003b-22ac-946d8b92c569",
    "3": "40a175ae-34be-e04b-db5e-6195f852d841",
    "4": "3ce09818-9211-9b3b-f5f7-f062e143cca3",
}
TRANSFORM = ";".join(
    f"{p}transform:translate3d(0, 2rem, 0) scale3d(1, 1, 1) rotateX(0) rotateY(0) rotateZ(0) skew(0, 0)"
    for p in ("-webkit-", "-moz-", "-ms-", "")
)
EMPTY = '<div class="w-dyn-hide w-dyn-empty"><div>No items found.</div></div>'


def esc(text):
    """Mesmo escape que o Webflow usa."""
    return (
        text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        .replace('"', "&quot;").replace("'", "&#x27;")
    )


def img(url, root):
    """Imagem do Webflow -> arquivo local (baixado pela Action para site/assets/img/)."""
    if url.startswith("http"):
        return f"{root}assets/img/{unquote(os.path.basename(urlparse(url).path))}"
    return url


def abs_img(url):
    return SITE_URL + "/" + img(url, "")


def tpl(name):
    return open(os.path.join(TPL, name), encoding="utf-8").read()


def fill(text, values):
    for k, v in values.items():
        text = text.replace("{{" + k + "}}", v)
    return text


# ---------- blocos ----------

def list_item(p, root, cls):
    return (
        f'<div role="listitem" class="{cls} w-dyn-item"><a aria-label="project-link" '
        f'href="{root}projects/{p["slug"]}/" class="project-item w-inline-block">'
        f'<div class="project-item-image-wrap"><img src="{img(p["thumbnail"], root)}" loading="lazy" alt="" '
        f'class="project-item-image"/></div><div class="project-item-details-wrap">'
        f'<div class="text-size-large">{esc(p["name"])}</div><div class="text-style-muted"><div>'
        f'{esc(p["services"])}</div></div></div></a></div>'
    )


def video(b):
    e = b.get("embed")
    if not e:  # vídeo novo: {"type": "video", "provider": "youtube"|"vimeo", "id": "..."}
        if b["provider"] == "youtube":
            src = f"https://www.youtube.com/embed/{b['id']}?rel=0"
        else:
            src = f"https://player.vimeo.com/video/{b['id']}?title=0&byline=0&portrait=0"
        e = {"id": None, "padding": "56.25%", "src": src, "width": "1920", "height": "1080",
             "title": "Video", "allow": "autoplay; fullscreen; encrypted-media; picture-in-picture"}
    id_attr = f' id="{e["id"]}"' if e.get("id") else ""
    return (
        f'<div{id_attr} style="padding-top:{e["padding"]}" class="w-video w-embed">'
        f'<iframe class="embedly-embed" src="{e["src"]}" width="{e["width"]}" height="{e["height"]}" '
        f'scrolling="no" title="{e["title"]}" frameborder="0" allow="{e["allow"]}" allowfullscreen="true">'
        f"</iframe></div>"
    )


def text_block(b):
    slot = b.get("slot", "1")
    node = TEXT_NODE.get(slot, TEXT_NODE["1"])
    node = ("_" + node) if node[0].isdigit() else node
    label = "OVERVIEW" if slot == "overview" else ""
    return (
        f'<div class="container"><div class="paragraph-12px medium"><br/>{label}</div>'
        f'<div class="project-overview"><div class="po-content"><div class="po-wrapper"></div></div>'
        f'<div id="w-node-{node}-9b655e35"><div class="text-block-4">{esc(b.get("title", ""))}</div></div>'
        f'<div><div></div></div><div><div class="text-block-5">{esc(b.get("copy", ""))}</div></div></div></div>'
    )


def gallery(b, root):
    if b.get("slot", "2") == "1":  # galeria com animação de entrada
        items = "".join(
            f'<div data-w-id="0a61a3dc-7286-959b-4b5c-90f9287b262a" style="{TRANSFORM};opacity:0" role="listitem" '
            f'class="project-cms-gallery-item w-dyn-item w-dyn-repeater-item"><img src="{img(u, root)}" '
            f'loading="lazy" data-w-id="a089895e-a2ad-1fca-03b5-9f00258e5fc0" alt=""/></div>'
            for u in b["images"]
        )
        return (
            f'<div class="project-cms-gallery-list-wrapper w-dyn-list"><div role="list" '
            f'class="project-cms-gallery-list w-dyn-items">{items}</div>{EMPTY}</div>'
        )
    items = "".join(
        f'<div role="listitem" class="w-dyn-item w-dyn-repeater-item"><img src="{img(u, root)}" '
        f'loading="lazy" alt=""/></div>'
        for u in b["images"]
    )
    return f'<div class="w-dyn-list"><div role="list" class="w-dyn-items">{items}</div>{EMPTY}</div>'


# ---------- páginas ----------

def build_home():
    root = "./"
    items = "".join(list_item(p, root, "home-projects-list-item") for p in PROJECTS)
    return fill(tpl("home.html"), {"project_items": items, "root": root})


def build_project(p):
    root = "../../"
    parts = []
    for b in p["blocks"]:
        if b["type"] == "video":
            parts.append(video(b))
        elif b["type"] == "text":
            parts.append(text_block(b))
        elif b["type"] == "gallery":
            parts.append(gallery(b, root))
    others = p.get("other_work") or []
    if not others:
        i = PROJECTS.index(p)
        others = [PROJECTS[(i + k) % len(PROJECTS)]["slug"] for k in (1, 2)]
    other = "".join(list_item(BY_SLUG[s], root, "projects-cms-list-item") for s in others if s in BY_SLUG)
    return fill(tpl("project.html"), {
        "slug": p["slug"],
        "name_html": esc(p["name"]),
        "name_attr": esc(p["name"]),
        "client_html": esc(p["client"]),
        "description_attr": esc(p.get("description", "")),
        "og_image": abs_img(p.get("og_image") or p["thumbnail"]),
        "blocks": "".join(parts),
        "other_work": other,
        "root": root,
    })


def write(rel, content):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def main():
    # páginas antigas desta pasta (de versões anteriores do gerador) saem; imagens ficam
    for name in os.listdir(OUT) if os.path.isdir(OUT) else []:
        if name != "assets":
            path = os.path.join(OUT, name)
            shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
    wf = os.path.join(OUT, "assets", "wf")
    os.makedirs(wf, exist_ok=True)
    for name in os.listdir(os.path.join(SRC, "static", "wf")):
        src = os.path.join(SRC, "static", "wf", name)
        if name == "portfolio.template.js":
            order = json.dumps([p["name"] for p in PROJECTS], ensure_ascii=True)
            js = open(src, encoding="utf-8").read().replace("{{project_order}}", order)
            write("assets/wf/portfoliojs-53.0.0.js", js)
        else:
            shutil.copy(src, os.path.join(wf, name))
    for old in ("style.css", "main.js"):
        p = os.path.join(OUT, "assets", old)
        if os.path.exists(p):
            os.remove(p)

    write("index.html", build_home())
    write("about/index.html", fill(tpl("about.html"), {"root": "../"}))
    write("404.html", fill(tpl("404.html"), {"root": "/"}))
    for p in PROJECTS:
        write(f"projects/{p['slug']}/index.html", build_project(p))
    write(".nojekyll", "")
    print(f"ok: {len(PROJECTS)} projetos")


if __name__ == "__main__":
    main()
