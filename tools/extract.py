#!/usr/bin/env python3
"""Uso único: transforma a cópia do Webflow (webflow-export/) em templates + projects.json.

Gera:
  src/projects.json          conteúdo dos projetos (ordem da home)
  src/templates/*.html       páginas e blocos com {{marcadores}}
  src/static/wf/*            CSS, scripts e fonte do Webflow, apontando para arquivos locais
  src/remote-images.txt      imagens usadas nos templates (baixadas pela Action)
"""
import html as H
import json
import os
import re
import shutil
import sys
from urllib.parse import unquote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wf import CDN_RE, localize, wf_asset_name  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP = os.path.join(ROOT, "webflow-export")
SRC = os.path.join(ROOT, "src")
TPL = os.path.join(SRC, "templates")
R = "{{root}}"

TEXT_IDS = {
    "1770cbf2-ff36-47ad-f4a2-37a6c783e8e3": "overview",
    "274aadd8-7f42-89b4-571b-e6bd1f6a5143": "1",
    "2adafac8-bf4e-003b-22ac-946d8b92c569": "2",
    "40a175ae-34be-e04b-db5e-6195f852d841": "3",
    "3ce09818-9211-9b3b-f5f7-f062e143cca3": "4",
}
GALLERY_IDS = {
    "0a61a3dc-7286-959b-4b5c-90f9287b2629": "1",
    "7ca6da4b-9e30-115b-897a-178ec87326bd": "2",
    "340bc93e-f81a-94a1-897e-3f710f5fbcae": "3",
    "3a007a0b-a39c-c2c1-520e-3e79aa0bceee": "4",
}
ORDER = [
    "skol-zero-zero", "spaten-fight-night", "from-zero-to-ze", "spaten-fight-night-ii", "ewc-trophy-system",
    "ze-delivery-chopp-brahma", "green-definition", "masters-of-discomfort", "the-new-tropical", "iem",
    "food-fight", "microphone-of-truth", "fanta-flavors",
]


def read(rel):
    return open(os.path.join(EXP, rel), encoding="utf-8").read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def balanced(s, start):
    """Fim (exclusivo) do elemento <div ...> que começa em start."""
    depth = 0
    for m in re.compile(r"<(/?)div\b[^>]*>").finditer(s, start):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return m.end()
    raise ValueError("div sem fechamento")


def children(s, start, end):
    """Elementos <div> filhos diretos entre start e end."""
    out, i = [], start
    while i < end:
        j = s.find("<div", i)
        if j < 0 or j >= end:
            break
        k = balanced(s, j)
        out.append(s[j:k])
        i = k
    return out


def text_of(fragment):
    return H.unescape(re.sub(r"<[^>]+>", "", fragment))


def parse_project(slug):
    raw = read(f"pages/projects/{slug}.html")
    head = raw[: raw.find("<body")]
    meta = lambda key: H.unescape(re.search(rf'<meta content="([^"]*)" (?:name|property)="{key}"/>', head).group(1))  # noqa: E731
    p = {"slug": slug}
    p["name"] = text_of(re.search(r'class="project-title">(.*?)</h1>', raw).group(1))
    ss = re.findall(r'<div class="paragraph-12px medium">(.*?)</div>', raw[raw.find('class="sticky-section"'):])
    p["client"] = text_of(ss[3])
    p["description"] = meta("description")
    p["og_image"] = meta("og:image")
    comp = raw.find('<div class="project-cms-hero-component">')
    comp_end = balanced(raw, comp)
    inner_start = raw.find(">", comp) + 1
    kids = children(raw, inner_start, comp_end - len("</div>"))
    blocks = []
    for k in kids[2:]:
        if 'class="w-video w-embed"' in k:
            div = re.match(r"<div([^>]*)>", k).group(1)
            ifr = re.search(r"<iframe([^>]*)>", k).group(1)
            attr = lambda s, n: (re.search(rf' {n}="([^"]*)"', s) or [None, None])[1]  # noqa: E731
            blocks.append({
                "type": "video",
                "embed": {
                    "id": attr(div, "id"),
                    "padding": attr(div, "style").replace("padding-top:", ""),
                    "src": H.unescape(attr(ifr, "src")),
                    "width": attr(ifr, "width"),
                    "height": attr(ifr, "height"),
                    "title": attr(ifr, "title"),
                    "allow": attr(ifr, "allow"),
                },
            })
        elif k.startswith('<div class="container">'):
            nid = re.search(r'id="w-node-_?([0-9a-f-]+)-9b655e35"', k).group(1)
            t4 = re.search(r'<div class="text-block-4">(.*?)</div>', k, re.S)
            t5 = re.search(r'<div class="text-block-5">(.*?)</div>', k, re.S)
            blocks.append({
                "type": "text",
                "slot": TEXT_IDS[nid],
                "title": H.unescape(t4.group(1)) if t4 else "",
                "copy": H.unescape(t5.group(1)) if t5 else "",
            })
        elif "w-dyn-list" in k:
            tid = re.search(r'id="wf-template-([0-9a-f-]+)"', k).group(1)
            imgs = re.findall(r'<div[^>]*role="listitem"[^>]*><img src="([^"]+)"', k)
            blocks.append({"type": "gallery", "slot": GALLERY_IDS[tid], "images": imgs})
        else:
            raise ValueError(f"bloco desconhecido em {slug}: {k[:80]}")
    p["blocks"] = blocks
    more = raw[raw.find("project-cms-more-works-section"):]
    p["other_work"] = re.findall(r'href="/projects/([^"]+)"', more)
    return p


def home_items(raw):
    out = {}
    for m in re.finditer(r'<div role="listitem" class="home-projects-list-item w-dyn-item">(.*?)</a></div>', raw):
        a = m.group(1)
        slug = re.search(r'href="/projects/([^"]+)"', a).group(1)
        out[slug] = {
            "thumbnail": re.search(r'<img src="([^"]+)"', a).group(1),
            "services": text_of(re.search(r'<div class="text-style-muted"><div>(.*?)</div>', a).group(1)),
        }
    return out


def main():
    # ---- projetos
    home_raw = read("pages/index.html")
    items = home_items(home_raw)
    projects = []
    for slug in ORDER:
        p = parse_project(slug)
        p["services"] = items[slug]["services"]
        p["thumbnail"] = items[slug]["thumbnail"]
        projects.append(p)
    # reordena chaves para ficar legível
    keys = ["slug", "name", "client", "services", "description", "thumbnail", "og_image", "blocks", "other_work"]
    projects = [{k: p[k] for k in keys} for p in projects]
    write(os.path.join(SRC, "projects.json"), json.dumps(projects, indent=2, ensure_ascii=False) + "\n")

    # ---- templates de página
    def tpl_from(rel):
        return localize(read(rel), R)

    home = tpl_from("pages/index.html")
    s = home.find('<div role="list" class="home-projects-list w-dyn-items">')
    s = home.find(">", s) + 1
    e = home.find("</div></div>", home.rfind('<div role="listitem" class="home-projects-list-item'))
    e = home.find("</a></div>", home.rfind('<div role="listitem" class="home-projects-list-item')) + len("</a></div>")
    home = home[:s] + "{{project_items}}" + home[e:]
    write(os.path.join(TPL, "home.html"), home)

    write(os.path.join(TPL, "about.html"), tpl_from("pages/about.html"))
    write(os.path.join(TPL, "404.html"), tpl_from("pages/404.html"))

    proj = tpl_from("pages/projects/iem.html")
    p0 = parse_project("iem")
    proj = proj.replace('data-wf-item-slug="iem"', 'data-wf-item-slug="{{slug}}"')
    proj = re.sub(r"<title>.*?</title>", "<title>{{name_html}} — Gabriel Padilha</title>", proj)
    proj = re.sub(r'<meta content="[^"]*" (name|property)="(description|og:description|twitter:description)"/>',
                  r'<meta content="{{description_attr}}" \1="\2"/>', proj)
    proj = re.sub(r'<meta content="[^"]*" (name|property)="(og:title|twitter:title)"/>',
                  r'<meta content="{{name_attr}} — Gabriel Padilha" \1="\2"/>', proj)
    proj = re.sub(r'<meta content="[^"]*" (name|property)="(og:image|twitter:image)"/>',
                  r'<meta content="{{og_image}}" \1="\2"/>', proj)
    proj = re.sub(r'(class="project-title">).*?(</h1>)', r"\1{{name_html}}\2", proj)
    ss = proj.find('class="sticky-section"')
    sect = proj[ss:]
    sect = sect.replace(f'<div class="paragraph-12px medium">{H.escape(p0["name"], quote=False)}</div>',
                        '<div class="paragraph-12px medium">{{name_html}}</div>', 1)
    sect = sect.replace(f'<div class="paragraph-12px medium">{H.escape(p0["client"], quote=False)}</div>',
                        '<div class="paragraph-12px medium">{{client_html}}</div>', 1)
    proj = proj[:ss] + sect
    comp = proj.find('<div class="project-cms-hero-component">')
    comp_end = balanced(proj, comp)
    sticky = proj.find('<div class="sticky-section">', comp)
    blocks_start = balanced(proj, sticky)
    proj = proj[:blocks_start] + "{{blocks}}" + proj[comp_end - len("</div>"):]
    ls = proj.find('<div role="list" class="projects-cms-list w-dyn-items">')
    ls = proj.find(">", ls) + 1
    le = proj.find("</a></div>", proj.rfind('<div role="listitem" class="projects-cms-list-item')) + len("</a></div>")
    proj = proj[:ls] + "{{other_work}}" + proj[le:]
    write(os.path.join(TPL, "project.html"), proj)

    # ---- assets do Webflow (CSS, JS, fonte)
    wf_out = os.path.join(SRC, "static", "wf")
    os.makedirs(wf_out, exist_ok=True)
    assets_dir = os.path.join(EXP, "assets")
    images = set()
    for dirpath, _, files in os.walk(assets_dir):
        for f in files:
            src_path = os.path.join(dirpath, f)
            url_path = unquote(os.path.relpath(src_path, assets_dir))
            low = url_path.lower()
            if low.endswith(".css"):
                css = open(src_path, encoding="utf-8").read()
                for u in CDN_RE.findall(css):
                    images.add(u)
                css = re.sub(r'url\("https://cdn\.prod\.website-files\.com/[^"]+?/([^"/]+\.ttf)"\)', r'url("\1")', css)
                css = CDN_RE.sub(lambda m: "../img/" + unquote(os.path.basename(m.group(0))), css)
                write(os.path.join(wf_out, "webflow.css"), css)
            elif low.endswith(".ttf"):
                shutil.copy(src_path, os.path.join(wf_out, os.path.basename(url_path)))
            elif low.endswith(".js"):
                from wf import SCRIPT_MAP
                name = None
                for key, local in SCRIPT_MAP.items():
                    if url_path.replace(os.sep, "/").endswith(key) or key in url_path:
                        name = local
                if name is None:
                    name = os.path.basename(url_path)
                js = open(src_path, encoding="utf-8").read()
                for u in CDN_RE.findall(js):
                    images.add(u)
                # scripts personalizados: caminhos que funcionam também na prévia /portfolio/
                if "portfoliojs" in name or "aboutbg" in name:
                    js = js.replace("location.pathname", "location.pathname.replace(/^\\/portfolio/,'')")
                    js = CDN_RE.sub(lambda m: "../assets/img/" + unquote(os.path.basename(m.group(0))), js)
                    if "portfoliojs" in name:
                        js = re.sub(r"var O=\[[^\]]*\];", "var O={{project_order}};", js)
                        name = "portfolio.template.js"
                write(os.path.join(wf_out, name), js)
    for name in ("home.html", "about.html", "404.html", "project.html"):
        pass
    for rel in ["pages/index.html", "pages/about.html", "pages/404.html"] + [
        f"pages/projects/{s}.html" for s in ORDER
    ]:
        images.update(u for u in CDN_RE.findall(read(rel)) if not u.split("?")[0].endswith((".js", ".css")) and not re.search(r"-p-\d+\.", u))
    write(os.path.join(SRC, "remote-images.txt"), "\n".join(sorted(images)) + "\n")
    print("ok:", len(projects), "projetos,", len(images), "imagens referenciadas")


if __name__ == "__main__":
    main()
