"""Secao stats: dois paineis (stats.svg e languages.svg), exibidos lado a lado.

stats.svg      barras verticais de blocos empilhados (escala logaritmica,
               para que 3 estrelas e centenas de commits caibam no mesmo eixo)
languages.svg  matriz 20x5 em que cada quadradinho vale 1% dos bytes de codigo
"""
from __future__ import annotations

import math

from svgkit import Anim, document, fit, header, n, squares, text

W, H = 442, 252
CYCLE = 16.0
MAX_BLOCKS = 10

BARS = [
    ("commits", "commits"),
    ("pull_requests", "prs"),
    ("issues", "issues"),
    ("stars", "stars"),
    ("repositories", "repos"),
]


def _compact(v: int) -> str:
    if v >= 10000:
        return f"{v / 1000:.0f}k"
    if v >= 1000:
        return f"{v / 1000:.1f}k".replace(".0k", "k")
    return str(v)


def generate_stats(theme: dict, config: dict, data: dict, anim: Anim) -> str:
    stats = data["stats"]
    values = [max(0, int(stats.get(key, 0))) for key, _ in BARS]
    top_log = math.log10(max(values + [10]) + 1)
    heights = [0 if v == 0 else max(1, round(MAX_BLOCKS * math.log10(v + 1) / top_log)) for v in values]

    body = [header(theme, "stats", "gh api graphql", W)]
    bw, bh, gap = 46, 9, 3
    slot = (W - 48) / len(BARS)
    base = 214
    levels = theme["levels"]
    # um grupo por "andar": 10 animacoes cobrem todas as barras
    floors = [[] for _ in range(MAX_BLOCKS)]
    for i, h in enumerate(heights):
        x = 24 + slot * i + (slot - bw) / 2
        for j in range(MAX_BLOCKS):
            y = base - (j + 1) * (bh + gap) + gap
            rect = (x, y)
            (floors[j] if j < h else []).append(rect)
            if j >= h:
                body.append(f'<rect x="{n(x)}" y="{n(y)}" width="{bw}" height="{bh}" rx="2" fill="{theme["empty"]}"/>')
        label = BARS[i][1]
        body.append(text(x + bw / 2, base + 18, label, theme["muted"], 11, anchor="middle"))
        vy = base - MAX_BLOCKS * (bh + gap) - 4  # acima do trilho, alinhado entre as barras
        body.append(text(x + bw / 2, vy, _compact(values[i]), theme["text"], 13, 700, anchor="middle"))
    for j, rects in enumerate(floors):
        if not rects:
            continue
        color = levels[min(len(levels) - 1, j * len(levels) // MAX_BLOCKS)]
        shapes = "".join(f'<rect x="{n(x)}" y="{n(y)}" width="{bw}" height="{bh}" rx="2"/>' for x, y in rects)
        t_in = 0.4 + 0.14 * j
        body.append(f'<g fill="{color}">{anim.window(t_in, CYCLE - 0.8, CYCLE, 0.12, 0.4)}{shapes}</g>')
    body.append(text(W - 24, 30, config["_t"]["log_scale"], theme["muted"], 9.5, anchor="end"))

    label = "stats: " + ", ".join(f"{name} {v}" for (_, name), v in zip(BARS, values))
    return document(W, H, theme, "".join(body), label)


def language_shares(languages: list, top: int = 5, others: str = "outras"):
    """[(nome, pct_float, celulas)] somando exatamente 100 celulas."""
    total = sum(size for _, size in languages)
    if not total:
        return []
    ranked = [(name, size) for name, size in languages[:top]]
    rest = total - sum(size for _, size in ranked)
    if rest > 0:
        ranked.append((others, rest))
    exact = [(name, size * 100 / total) for name, size in ranked]
    cells = [int(p) for _, p in exact]
    # maiores restos recebem as celulas que faltam
    order = sorted(range(len(exact)), key=lambda i: exact[i][1] - cells[i], reverse=True)
    for i in order[: 100 - sum(cells)]:
        cells[i] += 1
    return [(name, pct, c) for (name, pct), c in zip(exact, cells)]


def generate_languages(theme: dict, config: dict, data: dict, anim: Anim) -> str:
    shares = language_shares(data.get("languages", []), others=config["_t"]["others"])
    body = [header(theme, "languages", "github-linguist", W)]
    cols, rows = 20, 5
    pitch = (W - 48) / cols
    size = pitch - 3.4
    ox, oy = 24 + 1.7, 62
    series = theme["series"]

    # preenchimento por colunas (de cima para baixo, esquerda para direita)
    order = [(c, r) for c in range(cols) for r in range(rows)]
    owner = []
    for idx, (_, _, count) in enumerate(shares):
        owner += [idx] * count
    by_col = [dict() for _ in range(cols)]
    for (c, r), idx in zip(order, owner):
        by_col[c].setdefault(idx, []).append((c, r))
    if not shares:
        body.append(squares(order, theme["empty"], size, pitch, ox, oy, 1.6))
        body.append(text(W / 2, 200, config["_t"]["no_languages"], theme["muted"], 11, anchor="middle"))
    for c, groups in enumerate(by_col):
        if not groups:
            continue
        paths = "".join(squares(cells, series[idx % len(series)], size, pitch, ox, oy, 1.6) for idx, cells in groups.items())
        body.append(f"<g>{anim.window(0.3 + 0.07 * c, CYCLE - 0.8, CYCLE, 0.2, 0.4)}{paths}</g>")

    # legenda em duas colunas
    ly = oy + rows * pitch + 22
    col_w = (W - 48) / 2
    for idx, (name, pct, _) in enumerate(shares):
        lx = 24 + col_w * (idx % 2)
        y = ly + 20 * (idx // 2)
        body.append(
            f'<rect x="{n(lx)}" y="{n(y - 9.5)}" width="11" height="11" rx="2" fill="{series[idx % len(series)]}" '
            f'stroke="{theme["border"]}" stroke-width="0.6"/>'
        )
        body.append(text(lx + 18, y, fit(name, col_w - 80, 11.5), theme["text"], 11.5))
        shown = "<0.1%" if 0 < pct < 0.1 else f"{pct:.1f}%"
        body.append(text(lx + col_w - 16, y, shown, theme["muted"], 11.5, anchor="end"))

    label = "languages: " + ", ".join(f"{name} {pct:.1f}%" for name, pct, _ in shares)
    return document(W, H, theme, "".join(body), label)
