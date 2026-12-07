"""Funções compartilhadas: transformam o HTML do Webflow em HTML com arquivos locais."""
import os
import re
from urllib.parse import unquote, urlparse

CDN_RE = re.compile(r"https://(?:cdn\.prod\.website-files\.com|s3\.amazonaws\.com/webflow-prod-assets)/[^\"'\s)]+")

# scripts e estilos externos -> nome do arquivo local em assets/wf/
SCRIPT_MAP = {
    "jquery-3.5.1.min": "jquery-3.5.1.min.js",
    "gsap@3.13.0/dist/gsap.min.js": "gsap-3.13.0.min.js",
    "gsap@3.13.0/dist/ScrollTrigger.min.js": "ScrollTrigger-3.13.0.min.js",
    "gsap@3.13.0/dist/SplitText.min.js": "SplitText-3.13.0.min.js",
    "gsap@3.12.5/dist/gsap.min.js": "gsap-3.12.5.min.js",
    "gsap@3.12.5/dist/ScrollTrigger.min.js": "ScrollTrigger-3.12.5.min.js",
}


def wf_asset_name(url):
    """Nome local de um CSS/JS do Webflow."""
    path = unquote(urlparse(url).path)
    base = os.path.basename(path)
    if base.endswith(".css"):
        return "webflow.css"
    return base


def img_name(url):
    return unquote(os.path.basename(urlparse(url).path))


def localize(html, root):
    """Reescreve URLs do Webflow para arquivos locais. root = '', '../' ou '../../'."""
    # remove coisas que não mudam o visual e dependem do Webflow
    html = re.sub(r'<script type="text/x-wf-template"[^>]*>.*?</script>', "", html, flags=re.S)
    html = re.sub(r'\s(?:srcset|sizes|integrity)="[^"]*"', "", html)
    html = re.sub(r'\scrossorigin="anonymous"', "", html)
    html = html.replace('<link href="https://cdn.prod.website-files.com" rel="preconnect"/>', "")

    def script_src(m):
        url = m.group(1)
        for key, local in SCRIPT_MAP.items():
            if key in url:
                return f'src="{root}assets/wf/{local}"'
        if "website-files.com" in url and url.split("?")[0].endswith(".js"):
            return f'src="{root}assets/wf/{wf_asset_name(url)}"'
        return m.group(0)

    html = re.sub(r'src="(https://(?:d3e54v103j8qbb\.cloudfront\.net|cdn\.jsdelivr\.net|cdn\.prod\.website-files\.com)/[^"]+\.js[^"]*)"', script_src, html)
    html = re.sub(
        r'href="https://cdn\.prod\.website-files\.com/[^"]+\.css"', f'href="{root}assets/wf/webflow.css"', html
    )
    # og:image precisa de endereço absoluto
    html = re.sub(
        r'(<meta content=")(https://[^"]+)(" (?:property="og:image"|name="twitter:image")/>)',
        lambda m: m.group(1) + "https://www.gabrielpadilha.com/assets/img/" + img_name(m.group(2)) + m.group(3),
        html,
    )
    html = CDN_RE.sub(lambda m: f"{root}assets/img/{img_name(m.group(0))}", html)

    # links internos
    html = re.sub(r'href="/projects/([^"/#]+)"', rf'href="{root}projects/\1/"', html)
    html = html.replace('href="/about"', f'href="{root}about/"')
    html = html.replace('href="/"', f'href="{root or "./"}"')
    return html
