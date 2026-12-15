"""Secao streak: calendario de contribuicoes fiel aos dados da API.

Cada quadrado corresponde a um dia real (mesma coluna/linha e mesmo nivel
informado pelo GitHub). A animacao so mexe em opacidade: preenche coluna a
coluna e depois passa uma faixa de brilho recortada no formato das celulas.
"""
from __future__ import annotations

from svgkit import Anim, cells_path, document, header, n, squares, text

W, H = 900, 226
PITCH, SIZE = 12.0, 10.0
CYCLE = 16.0


def generate(theme: dict, config: dict, data: dict, anim: Anim) -> str:
    cal = data["calendar"]
    t = config["_t"]
    weeks = cal["weeks"]
    today = cal["today"]
    ox, oy = 58, 78
    colors = [theme["empty"]] + theme["levels"]
    body = [header(theme, "streak", "git log --since=1.year", W)]

    for wd, name in t["weekdays"].items():
        body.append(text(ox - 10, oy + wd * PITCH + 8.5, name, theme["muted"], 9.5, anchor="end"))

    all_cells, today_cell, last_label, columns = [], None, -10, []
    for c, week in enumerate(weeks):
        by_level = {}
        for day in week:
            cell = (c, day["weekday"])
            all_cells.append(cell)
            by_level.setdefault(day["level"], []).append(cell)
            if day["date"] == today:
                today_cell = cell
        # rotulo do mes na primeira semana que contem o dia 1..7
        first = week[0]["date"]
        if int(first[8:10]) <= 7 and c - last_label >= 3 and c < len(weeks) - 1:
            body.append(text(ox + c * PITCH, oy - 9, t["months"][int(first[5:7]) - 1], theme["muted"], 9.5))
            last_label = c
        paths = "".join(
            squares(cells, colors[min(level, 4)], SIZE, PITCH, ox, oy, 1.8) for level, cells in sorted(by_level.items())
        )
        columns.append(f"<g>{anim.window(0.3 + 0.045 * c, CYCLE - 0.8, CYCLE, 0.18, 0.4)}{paths}</g>")

    # trilho permanente e discreto; as colunas reais se acendem sobre ele
    body.append(squares(all_cells, theme["empty"], SIZE, PITCH, ox, oy, 1.8, ' opacity="0.45"'))
    body.extend(columns)
    grid_w = len(weeks) * PITCH
    defs = ""
    if anim.enabled:
        # onda de luminosidade: gradiente estreito deslizando, recortado nas celulas
        defs = (
            f'<clipPath id="cells"><path d="{cells_path(all_cells, SIZE, PITCH, ox, oy)}"/></clipPath>'
            f'<linearGradient id="wave" x1="0" x2="1" y1="0" y2="0">'
            f'<stop offset="0" stop-color="{theme["wave"]}" stop-opacity="0"/>'
            f'<stop offset="0.5" stop-color="{theme["wave"]}" stop-opacity="{theme["wave_opacity"]}"/>'
            f'<stop offset="1" stop-color="{theme["wave"]}" stop-opacity="0"/></linearGradient>'
        )
        sweep = anim.keyed("x", [0, 4, 7.5, 9.5, 13, CYCLE], [ox - 90, ox - 90, ox + grid_w, ox - 90, ox + grid_w, ox + grid_w], CYCLE)
        body.append(
            f'<g clip-path="url(#cells)"><rect x="{n(ox - 90)}" y="{oy}" width="90" height="{n(7 * PITCH)}" '
            f'fill="url(#wave)">{sweep}</rect></g>'
        )

    if today_cell:
        tx, ty = ox + today_cell[0] * PITCH, oy + today_cell[1] * PITCH
        pulse = anim.keyed("stroke-opacity", [0, 0.8, 1.6], [1, 0.25, 1], 1.6)
        body.append(
            f'<rect x="{n(tx - 1.5)}" y="{n(ty - 1.5)}" width="{n(SIZE + 3)}" height="{n(SIZE + 3)}" rx="3" '
            f'fill="none" stroke="{theme["text"]}" stroke-width="1.4">{pulse}</rect>'
        )

    # legenda
    ly = oy + 7 * PITCH + 20
    body.append(text(ox, ly, t["less"], theme["muted"], 9.5))
    for i, color in enumerate(colors):
        body.append(squares([(i, 0)], color, SIZE, PITCH, ox + 40, ly - 9, 1.8))
    body.append(text(ox + 40 + 5 * PITCH + 6, ly, t["more"], theme["muted"], 9.5))
    body.append(
        f'<rect x="{n(ox + 190)}" y="{n(ly - 9.5)}" width="{SIZE}" height="{SIZE}" rx="2.5" fill="none" '
        f'stroke="{theme["text"]}" stroke-width="1.3"/>'
    )
    body.append(text(ox + 206, ly, t["today"], theme["muted"], 9.5))

    # numeros ao lado do calendario
    px = ox + grid_w + 30
    body.append(f'<line x1="{n(px - 14)}" y1="62" x2="{n(px - 14)}" y2="{H - 22}" stroke="{theme["border"]}"/>')
    metrics = [
        (cal["total"], t["contributions"], theme["accent"]),
        (cal["current_streak"], t["current_streak"], theme["text"]),
        (cal["longest_streak"], t["longest_streak"], theme["text"]),
    ]
    for i, (value, label, color) in enumerate(metrics):
        y = 86 + i * 46
        body.append(text(px, y, f"{value:,}".replace(",", t["thousands"]), color, 24, 700))
        body.append(text(px, y + 15, label, theme["muted"], 10))

    label = t["streak_alt"].format(total=cal["total"], current=cal["current_streak"], longest=cal["longest_streak"])
    return document(W, H, theme, "".join(body), label, defs=defs)
