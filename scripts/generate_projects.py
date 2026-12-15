"""Secao projects: um card SVG por repositorio (o link fica no README)."""
from __future__ import annotations

import re

from svgkit import Anim, char_w, document, fit, n, pixel_icon, text, wrap

W, H = 442, 164
CYCLE = 20.0


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9._-]+", "-", name.lower()).strip("-") or "repo"


def generate(theme: dict, project: dict, index: int, anim: Anim, t: dict) -> str:
    pad = 20
    body = []
    body.append(pixel_icon("repo", pad, 20, 2, theme["muted"]))
    body.append(text(pad + 24, 32, fit(project["name"], W - pad * 2 - 24, 15), theme["accent"], 15, 700))

    lines = wrap(project["description"] or t["no_description"], W - pad * 2, 11.5, 3)
    for i, line in enumerate(lines):
        body.append(text(pad, 58 + 17 * i, line, theme["text"] if project["description"] else theme["muted"], 11.5))

    # tecnologias: topicos do repositorio; sem topicos, as linguagens detectadas
    primary = project.get("language") or ""
    techs = project.get("topics") or [x for x in project.get("languages", []) if x != primary]
    x, y = pad, 108
    for tech in techs:
        w = char_w(10) * len(tech) + 14
        if x + w > W - pad:
            break
        body.append(
            f'<rect x="{n(x)}" y="{y}" width="{n(w)}" height="18" rx="4" fill="{theme["bg2"]}" stroke="{theme["border"]}"/>'
        )
        body.append(text(x + 7, y + 12.5, tech, theme["muted"], 10))
        x += w + 6

    fy = H - 18
    if primary:
        body.append(f'<rect x="{pad}" y="{fy - 9.5}" width="10" height="10" rx="2" fill="{theme["accent"]}"/>')
        body.append(text(pad + 16, fy, primary, theme["text"], 11))
    right = W - pad
    forks = str(project["forks"])
    stars = str(project["stars"])
    fx = right - char_w(11) * len(forks)
    body.append(text(fx, fy, forks, theme["muted"], 11))
    body.append(pixel_icon("fork", fx - 19, fy - 11.5, 2, theme["muted"]))
    sx = fx - 19 - 16 - char_w(11) * len(stars)
    body.append(text(sx, fy, stars, theme["muted"], 11))
    body.append(pixel_icon("star", sx - 19, fy - 11.5, 2, theme["muted"]))

    t_in = 0.2 + 0.18 * index
    content = "<g>" + anim.window(t_in, CYCLE - 0.8, CYCLE, 0.4, 0.5) + anim.slide(0, 6, t_in, t_in + 0.5, CYCLE) + "".join(body) + "</g>"
    label = f"{project['name']}: {project['description']} — {primary}, {stars} {t['stars']}, {forks} forks"
    return document(W, H, theme, content, label)
