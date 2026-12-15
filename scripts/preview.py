"""Gera preview.html: o README renderizado localmente nos temas dark e light.

    python scripts/preview.py        # cria preview.html na raiz
    python scripts/preview.py en     # cria preview.en.html a partir do README.en.md
    abra preview.html?theme=light    # força um tema (padrão: os dois, lado a lado)

A página apenas reproduz a coluna de README do GitHub; não é publicada.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PAGE = """<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><title>preview — profile README</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  body {{ margin: 0; display: flex; flex-wrap: wrap; font-family: -apple-system, 'Segoe UI', sans-serif; }}
  .pane {{ flex: 1 1 880px; padding: 24px; box-sizing: border-box; }}
  .pane.dark {{ background: #0d1117; color: #e6edf3; }}
  .pane.light {{ background: #ffffff; color: #1f2328; }}
  .readme {{ max-width: 846px; margin: 0 auto; }}
  .readme img {{ max-width: 100%; vertical-align: middle; }}
  .readme a {{ text-decoration: none; }}
  h6 {{ font: 600 13px ui-monospace, Consolas, monospace; opacity: .7; margin: 14px 0 8px; }}
  .tag {{ font: 12px ui-monospace, Consolas, monospace; opacity: .5; max-width: 846px; margin: 0 auto 12px; }}
</style></head><body>
<section class="pane dark"><p class="tag">prefers-color-scheme: dark</p><div class="readme">{dark}</div></section>
<section class="pane light"><p class="tag">prefers-color-scheme: light</p><div class="readme">{light}</div></section>
<script>
  const t = new URLSearchParams(location.search).get('theme');
  if (t) document.querySelectorAll('.pane').forEach(p => p.hidden = !p.classList.contains(t));
</script>
</body></html>
"""


def themed(readme: str, theme: str) -> str:
    # o navegador escolheria a <source> pelo tema do sistema; aqui fixamos cada painel
    html = re.sub(r"<source[^>]*>", "", readme)
    # o GitHub transforma cada bloco separado por linha em branco num paragrafo
    blocks = [b for b in html.split("\n\n") if "<picture>" in b]
    html = "".join(f'<p style="margin:0 0 16px">{b}</p>' for b in blocks)
    html = f'<div align="center">{html}</div>'
    return re.sub(r'src="(assets/(?:\w+/)?)dark/', rf'src="\g<1>{theme}/', html)


def main() -> None:
    import sys

    lang = sys.argv[1] if len(sys.argv) > 1 else ""  # ex.: `preview.py en` -> README.en.md
    readme = (ROOT / (f"README.{lang}.md" if lang else "README.md")).read_text(encoding="utf-8")
    out = ROOT / (f"preview.{lang}.html" if lang else "preview.html")
    out.write_text(PAGE.format(dark=themed(readme, "dark"), light=themed(readme, "light")), encoding="utf-8")
    print(f"[profile] {out}")


if __name__ == "__main__":
    main()
