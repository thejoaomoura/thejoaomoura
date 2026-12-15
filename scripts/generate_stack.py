"""Secao stack: grade de tecnologias com icones oficiais (Simple Icons, CC0).

Os vetores ficam versionados em scripts/icons.json (ver fetch_icons.py) e sao
embutidos diretamente no SVG: nenhuma requisicao externa na renderizacao.
"""
from __future__ import annotations

import json
from pathlib import Path

from svgkit import Anim, document, fit, header, n, squares, text

W = 900
TILE = 74
ICON = 30
BLOCK_GAP = 30
ROW_H = 104
CYCLE = 20.0

ICONS = json.loads((Path(__file__).with_name("icons.json")).read_text(encoding="utf-8"))


def _luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def icon_fill(hex_color: str, theme: dict) -> str:
    """Cor oficial da marca; troca apenas quando sumiria contra o fundo."""
    lum, bg = _luminance(hex_color), _luminance(theme["bg"])
    if bg < 0.5 and lum < 0.12:
        return theme["text"]
    if bg >= 0.5 and lum > 0.92:
        return theme["text"]
    return hex_color


def icon(slug: str, x: float, y: float, size: float, theme: dict, fill: str | None = None) -> str:
    data = ICONS[slug]
    color = fill or icon_fill("#" + data["hex"], theme)
    return f'<path transform="translate({n(x)} {n(y)}) scale({n(size / 24)})" fill="{color}" d="{data["path"]}"/>'


def generate(theme: dict, config: dict, data: dict, anim: Anim) -> str:
    groups = [g for g in config.get("stack", []) if g.get("items")]
    # fluxo: blocos de categoria lado a lado, quebrando linha quando necessario
    rows, cur, used = [], [], 0
    for g in groups:
        width = TILE * len(g["items"])
        if cur and used + BLOCK_GAP + width > W - 48:
            rows.append(cur)
            cur, used = [], 0
        cur.append(g)
        used += width + (BLOCK_GAP if len(cur) > 1 else 0)
    if cur:
        rows.append(cur)

    top = 66
    H = top + ROW_H * len(rows) + 4
    body = [header(theme, "stack", "cat stack.json", W)]
    index = 0
    for r, row in enumerate(rows):
        x = 24
        y = top + ROW_H * r
        for g in row:
            width = TILE * len(g["items"])
            body.append(squares([(0, 0)], theme["accent"], 6, 6, x + 4, y - 1, 1))
            body.append(text(x + 16, y + 5, g["category"].lower(), theme["muted"], 11.5, 700))
            body.append(
                f'<line x1="{n(x + 16 + 7.2 * (len(g["category"]) + 1))}" y1="{y + 1.5}" x2="{n(x + width - 6)}" '
                f'y2="{y + 1.5}" stroke="{theme["border"]}"/>'
            )
            for i, item in enumerate(g["items"]):
                cx = x + TILE * i + TILE / 2
                t_in = 0.25 + 0.07 * index
                index += 1
                tile = (
                    f'<rect x="{n(cx - TILE / 2 + 4)}" y="{y + 16}" width="{TILE - 8}" height="74" rx="6" '
                    f'fill="{theme["bg2"]}" stroke="{theme["border"]}"/>'
                    # "color" no config sobrepoe a cor do catalogo (passa pelo mesmo ajuste de contraste)
                    + icon(item["icon"], cx - ICON / 2, y + 28, ICON, theme, icon_fill(item["color"], theme) if item.get("color") else None)
                    + text(cx, y + 79, fit(item["name"], TILE - 10, 10), theme["text"], 10, anchor="middle")
                )
                body.append(
                    "<g>"
                    + anim.window(t_in, CYCLE - 0.8, CYCLE, 0.35, 0.5)
                    + anim.slide(0, 7, t_in, t_in + 0.45, CYCLE)
                    + tile
                    + "</g>"
                )
            x += width + BLOCK_GAP

    names = ", ".join(i["name"] for g in groups for i in g["items"])
    return document(W, H, theme, "".join(body), "stack: " + names)
