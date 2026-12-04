# Gabriel Padilha — portfolio

Site gerado por `src/build.py` a partir de `src/site.json` (home, about, contatos) e `src/projects.json` (projetos).
Publicado no GitHub Pages pela Action `.github/workflows/deploy.yml` (pasta `site/`).

## Como editar

- **Texto do About, experiência, prêmios, contatos:** `src/site.json`
- **Projetos (ordem da home = ordem do arquivo):** `src/projects.json`
  - vídeo: `{"type": "video", "provider": "youtube" | "vimeo", "id": "..."}`
  - texto: `{"type": "text", "title": "frase grande", "copy": "texto pequeno"}`
  - imagens: `{"type": "gallery", "images": ["https://..."]}`
- **Visual:** `src/static/style.css`

Depois de salvar no GitHub (commit na branch `main`), a Action baixa as imagens novas para `site/assets/img/`,
gera as páginas e publica sozinha em 1 a 2 minutos.

Para testar no computador: `python3 src/build.py` e abrir `site/index.html`.
