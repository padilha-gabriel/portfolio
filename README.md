# Gabriel Padilha — portfolio

Site de gabrielpadilha.com. O HTML é o mesmo do site original no Webflow (classes, CSS, animações),
gerado por `src/build.py` e publicado no GitHub Pages pela Action `.github/workflows/deploy.yml`.

## Como editar

- **Projetos:** `src/projects.json` — a ordem do arquivo é a ordem da home.
  - `name`, `client`, `services`, `description` (texto do Google/redes), `thumbnail` (imagem da home)
  - `blocks`, na ordem em que aparecem na página:
    - texto: `{"type": "text", "slot": "overview" | "1" | "2" | "3" | "4", "title": "frase grande", "copy": "texto pequeno"}`
    - imagens: `{"type": "gallery", "slot": "1" (com animação) | "2", "images": ["https://..."]}`
    - vídeo novo: `{"type": "video", "provider": "youtube" | "vimeo", "id": "..."}`
      (os vídeos importados do Webflow têm um campo `embed` com o player original)
  - `other_work`: os 2 projetos sugeridos no fim da página (slugs)
- **Home, About, 404:** `src/templates/home.html`, `about.html`, `404.html` (HTML do Webflow; editar o texto direto)
- **Visual:** `src/static/wf/webflow.css`

Depois de salvar na branch `main`, a Action baixa imagens novas para `site/assets/img/`,
gera as páginas e publica em 1–2 minutos.

## Referência

`webflow-export/` guarda a cópia do site original no Webflow.
`python3 tools/verify.py` compara as páginas geradas com essa cópia.
