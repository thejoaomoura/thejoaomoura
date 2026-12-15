"""Hero 900x260: retrato em pixel art + nome em fonte bitmap.

Ciclo de 12s:
  0-2s   pixels dispersos surgem fora do lugar
  2-4s   os dispersos assentam e o restante preenche retrato e nome
  4-9s   composicao completa
  9-11s  os pixels somem progressivamente
  11-12s pausa antes do reinicio

Para manter o arquivo leve, os ~2.200 quadradinhos sao distribuidos em poucas
dezenas de grupos; cada grupo carrega uma unica animacao.
"""
from __future__ import annotations

import random

import pixel_font
from svgkit import Anim, char_w, document, fit, n, squares, text

W, H = 900, 260
CYCLE = 12.0
SCATTER_BUCKETS = 8
FORM_BUCKETS = 16
SCATTER_SHARE = 0.26


def _buckets(cells: list, rng: random.Random):
    """Divide as celulas em grupos dispersos (entram cedo, deslocados) e de formacao."""
    cells = cells[:]
    rng.shuffle(cells)
    cut = int(len(cells) * SCATTER_SHARE)
    scatter = [cells[i:cut:SCATTER_BUCKETS] for i in range(SCATTER_BUCKETS)]
    rest = cells[cut:]
    form = [rest[i::FORM_BUCKETS] for i in range(FORM_BUCKETS)]
    return scatter, form


def _animated_cells(colored: dict, draw, anim: Anim, rng: random.Random, spread: float) -> str:
    """colored: {cor: [celulas]}; draw(cells, cor) -> markup do path."""
    tagged = [(cell, color) for color, cells in colored.items() for cell in cells]
    scatter, form = _buckets(tagged, rng)
    out = []

    def group(bucket, inner_anim):
        if not bucket:
            return
        by_color = {}
        for cell, color in bucket:
            by_color.setdefault(color, []).append(cell)
        paths = "".join(draw(sorted(c), color) for color, c in sorted(by_color.items()))
        out.append(f"<g>{inner_anim}{paths}</g>")

    for i, bucket in enumerate(scatter):
        t_in = 0.15 + 1.7 * i / max(1, SCATTER_BUCKETS - 1) + rng.uniform(-0.05, 0.05)
        t_out = rng.uniform(9.0, 10.6)
        dx, dy = rng.uniform(-spread, spread), rng.uniform(-spread * 0.6, spread * 0.6)
        settle = 2.0 + rng.uniform(0.0, 0.6)
        group(bucket, anim.window(t_in, t_out, CYCLE, 0.25, 0.35) + anim.slide(dx, dy, settle, settle + 1.2, CYCLE))
    for i, bucket in enumerate(form):
        t_in = 2.1 + 1.6 * i / max(1, FORM_BUCKETS - 1)
        t_out = rng.uniform(9.0, 10.6)
        group(bucket, anim.window(t_in, t_out, CYCLE, 0.22, 0.35))
    return "".join(out)


def generate(theme: dict, config: dict, data: dict, matrix: list, anim: Anim) -> str:
    profile = config["profile"]
    rng = random.Random(73629399)
    body = []

    # ---------- retrato ----------
    grid = len(matrix)
    pitch = max(2, round(218 / grid))  # passo inteiro: coordenadas curtas no SVG
    area = pitch * grid
    size = pitch - 1
    px, py = 24, (H - area) // 2
    ramp = theme["portrait"]
    colored = {}
    for r, row in enumerate(matrix):
        for c, level in enumerate(row):
            colored.setdefault(ramp[min(level, len(ramp) - 1)], []).append((c, r))
    body.append(
        f'<rect x="{n(px - 4)}" y="{n(py - 4)}" width="{n(area + 7)}" height="{n(area + 7)}" rx="6" '
        f'fill="{theme["bg2"]}" stroke="{theme["border"]}"/>'
    )
    body.append(_animated_cells(colored, lambda cells, color: squares(cells, color, size, pitch, px, py), anim, rng, 26))

    # ---------- nome ----------
    name = profile.get("display_name") or profile["name"]
    lit, cols = pixel_font.layout(name)
    left, right = px + area + 36, W - 28
    npitch = min(8.0, (right - left) / max(1, cols))
    nsize = npitch - 1.6
    ny = 58
    rows = pixel_font.ROWS
    # grade completa de celulas vazias: o nome "acende" sobre ela, como num calendario
    ghost = [(c, r) for r in range(rows) for c in range(int((right - left) // npitch))]
    body.append(squares(ghost, theme["empty"], nsize, npitch, left, ny, 1.2))
    name_color = {theme["accent"]: lit}
    body.append(
        _animated_cells(name_color, lambda cells, color: squares(cells, color, nsize, npitch, left, ny, 1.2), anim, rng, 34)
    )

    # ---------- linhas de terminal ----------
    login = data["profile"]["login"]
    body.append(text(left, 40, f"{login}@github:~$ whoami", theme["muted"], 12))
    ty = ny + rows * npitch + 30
    role = fit(profile.get("role", ""), right - left - 30, 17)
    body.append(text(left, ty, "> ", theme["accent"], 17, 700))
    body.append(text(left + char_w(17) * 2, ty, role, theme["text"], 17, 700))
    cursor_x = left + char_w(17) * (len(role) + 2) + 4
    body.append(
        f'<rect x="{n(cursor_x)}" y="{n(ty - 14)}" width="9" height="17" fill="{theme["accent"]}">{anim.blink()}</rect>'
    )
    tagline = fit(profile.get("tagline", ""), right - left, 12.5)
    body.append(text(left, ty + 24, tagline, theme["muted"], 12.5))
    place = " · ".join(x for x in [profile.get("location", ""), f"github.com/{login}"] if x)
    body.append(squares([(0, 0)], theme["accent"], 7, 7, left, ty + 39, 1.2))
    body.append(text(left + 14, ty + 46, fit(place, right - left - 14, 11.5), theme["muted"], 11.5))

    label = f"{profile['name']} — {profile.get('role', '')}"
    return document(W, H, theme, "".join(body), label)
