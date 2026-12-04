#!/usr/bin/env python3
"""Gera o site estático em site/ a partir de src/site.json e src/projects.json.

Uso:  python3 src/build.py
Imagens: se o arquivo já foi baixado para site/assets/img/ (por src/fetch_assets.py),
usa a cópia local; senão, usa a URL original.
"""
import html
import json
import os
import shutil
from urllib.parse import unquote, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
OUT = os.path.join(ROOT, "site")
IMG_DIR = os.path.join(OUT, "assets", "img")

SITE = json.load(open(os.path.join(SRC, "site.json"), encoding="utf-8"))
PROJECTS = json.load(open(os.path.join(SRC, "projects.json"), encoding="utf-8"))

e = html.escape


def local_name(url):
    return unquote(os.path.basename(urlparse(url).path))


def img(url, root):
    """Caminho da imagem relativo à página (local se baixada, remoto se não)."""
    if not url:
        return ""
    name = local_name(url)
    if os.path.exists(os.path.join(IMG_DIR, name)):
        return root + "assets/img/" + name
    return url


def video(v):
    if v["provider"] == "youtube":
        src = f"https://www.youtube-nocookie.com/embed/{v['id']}?rel=0"
    else:
        src = f"https://player.vimeo.com/video/{v['id']}?title=0&byline=0&portrait=0&dnt=1"
    return (
        f'<div class="video"><iframe src="{e(src)}" loading="lazy" '
        'allow="autoplay; fullscreen; picture-in-picture; encrypted-media" '
        'allowfullscreen title="Video"></iframe></div>'
    )


def page(title, description, root, body, body_class="", og_image=None, path=""):
    og = img(og_image or SITE["images"]["og"], "")
    if not og.startswith("http"):
        og = SITE["url"] + "/" + og
    canonical = SITE["url"] + "/" + path
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{e(canonical)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:image" content="{e(og)}">
<meta property="og:type" content="website">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{img(SITE['images']['webclip'], root)}">
<link rel="apple-touch-icon" href="{img(SITE['images']['webclip'], root)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,300;1,300;1,400&family=Inter:opsz,wght@14..32,400;14..32,500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{root}assets/style.css">
</head>
<body class="{body_class}">
<nav class="nav"><a href="{root}about/">About</a><a href="{root}#work">Work</a></nav>
{body}
<footer class="footer">
  <a href="mailto:{e(SITE['email'])}">{e(SITE['email'])}</a>
  <a href="#top" class="to-top">↑ Back to top</a>
</footer>
<script src="{root}assets/main.js"></script>
</body>
</html>
"""


def bg(url, root, cls="bg"):
    return f'<div class="{cls}" style="background-image:url(\'{img(url, root)}\')" aria-hidden="true"></div>'


def project_list_item(p, root):
    return f"""<a class="work-item" href="{root}projects/{p['slug']}/">
  <img class="work-thumb" src="{img(p['thumbnail'], root)}" alt="" loading="lazy">
  <span class="work-text"><span class="work-title">{e(p['name'])}</span>
  <span class="work-services">{e(p['services'])}</span></span>
</a>"""


def build_home():
    root = ""
    items = "\n".join(project_list_item(p, root) for p in PROJECTS)
    body = f"""<header class="hero" id="top">
  <img class="hero-photo" src="{img(SITE['images']['hero'], root)}" alt="{e(SITE['name'])}">
  <div class="hero-bottom">
    <h1 class="hero-role">{e(SITE['role_line_1'])}<br>{e(SITE['role_line_2'])}</h1>
    <img class="hero-logo" src="{img(SITE['images']['logo'], root)}" alt="{e(SITE['name'])}">
  </div>
</header>
<main class="work" id="work">
  {bg(SITE['images']['hero'], root)}
  <div class="work-list">
{items}
  </div>
</main>"""
    return page(SITE["seo"]["home_title"], SITE["seo"]["home_description"], root, body, "home")


def build_about():
    root = "../"
    a = SITE["about"]
    bio = "\n".join(f"<p>{e(t)}</p>" for t in a["bio"])
    exp = "\n".join(
        f'<li><span class="exp-years">{e(y)}</span><span>{e(r)}</span></li>' for y, r in a["experience"]
    )

    def groups(gs):
        return "\n".join(
            f'<div class="award-group"><h3 class="label">{e(g["title"])}</h3>'
            + "".join(f"<p>{e(i)}</p>" for i in g["items"])
            + "</div>"
            for g in gs
        )

    c = a["contact"]
    emails = "".join(f'<a href="mailto:{e(m)}">{e(m)}</a>' for m in c["emails"])
    tel = "".join(ch for ch in c["phone"] if ch.isdigit() or ch == "+")
    body = f"""{bg(SITE['images']['about'], root, 'bg bg-about')}
<main class="about" id="top">
  <a class="back" href="{root}#work">← Back to work</a>
  <section class="about-bio">{bio}</section>
  <section class="about-cols">
    <div><h2 class="label">Experience</h2><ul class="exp">{exp}</ul></div>
    <div><h2 class="label">Awards &amp; Recognition</h2>{groups(a['awards'])}
      <h2 class="label jury">Jury</h2>{groups(a['jury'])}</div>
  </section>
  <section class="contact">
    <h2 class="label">Hit me up</h2>
    <div class="contact-big">{emails}<a href="tel:{tel}">{e(c['phone'])}</a></div>
    <a class="linkedin" href="{e(c['linkedin'])}" target="_blank" rel="noopener">LinkedIn →</a>
  </section>
</main>"""
    return page(SITE["seo"]["about_title"], SITE["seo"]["about_description"], root, body, "about-page", path="about/")


def text_block(title, copy):
    return f"""<section class="text-block">
  <div class="text-big">{e(title)}</div>
  <div class="text-small">{e(copy)}</div>
</section>"""


def build_project(i, p):
    root = "../../"
    blocks = []
    for b in p["blocks"]:
        if b["type"] == "video":
            blocks.append(video(b))
        elif b["type"] == "text":
            blocks.append(text_block(b["title"], b["copy"]))
        elif b["type"] == "gallery":
            blocks.append(
                '<div class="gallery">'
                + "".join(f'<img src="{img(u, root)}" alt="" loading="lazy">' for u in b["images"])
                + "</div>"
            )
    others = [PROJECTS[(i + k) % len(PROJECTS)] for k in (1, 2)]
    other_html = "\n".join(project_list_item(o, root) for o in others)
    overview = ""
    if p["overview_title"] or p["overview_copy"]:
        overview = '<div class="label overview-label">Overview</div>' + text_block(
            p["overview_title"], p["overview_copy"]
        )
    body = f"""{bg(SITE['images']['hero'], root)}
<main class="project" id="top">
  <a class="back" href="{root}#work">← Back to work</a>
  <h1 class="project-title">{e(p['name'])}</h1>
  <div class="project-meta">
    <div><div class="label">Project name</div><div>{e(p['name'])}</div></div>
    <div class="right"><div class="label">Client</div><div>{e(p['client'])}</div></div>
  </div>
  {video(p['main_video']) if p['main_video'] else ''}
  {overview}
  {''.join(blocks)}
  <section class="other">
    <h2 class="other-title">Other Work</h2>
    <div class="work-list">{other_html}</div>
  </section>
</main>"""
    return page(
        f"{p['name']} — {SITE['name']}",
        p["description"],
        root,
        body,
        "project-page",
        og_image=p["thumbnail"],
        path=f"projects/{p['slug']}/",
    )


def build_404():
    root = "/"
    body = f"""{bg(SITE['images']['hero'], root)}
<main class="notfound" id="top">
  <h1 class="project-title">Page not found</h1>
  <p>This page doesn't exist. But plenty of others do — <a href="/#work">start from the work</a>.</p>
</main>"""
    return page(
        "Page Not Found — Gabriel Padilha",
        "This page doesn't exist. But plenty of others do — start from the work.",
        root,
        body,
        "notfound-page",
    )


def write(rel, content):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)


def main():
    os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)
    for name in os.listdir(os.path.join(SRC, "static")):
        shutil.copy(os.path.join(SRC, "static", name), os.path.join(OUT, "assets", name))
    write("index.html", build_home())
    write("about/index.html", build_about())
    for i, p in enumerate(PROJECTS):
        write(f"projects/{p['slug']}/index.html", build_project(i, p))
    write("404.html", build_404())
    write(".nojekyll", "")
    print(f"ok: {len(PROJECTS)} projetos")


if __name__ == "__main__":
    main()
