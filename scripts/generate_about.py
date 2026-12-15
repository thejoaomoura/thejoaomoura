"""Secao about: trajetoria como historico de commits (`git log --oneline`)."""
from __future__ import annotations

import hashlib

from svgkit import Anim, char_w, document, fit, header, n, text

W = 900
ROW = 36
CYCLE = 18.0


def generate(theme: dict, config: dict, data: dict, anim: Anim) -> str:
    items = config.get("about", [])
    top = 74
    H = top + ROW * (len(items) - 1) + 34
    x_line, x_text = 42, 74
    body = [header(theme, "about", "git log --oneline", W)]

    # linha vertical: cresce acompanhando a revelacao dos commits
    y_end = top + ROW * (len(items) - 1)
    reveal_span = 0.45 * len(items)
    grow = anim.keyed("y2", [0, 0.3, 0.3 + reveal_span, CYCLE], [top, top, y_end, y_end], CYCLE)
    body.append(
        f'<line x1="{x_line}" y1="{top}" x2="{x_line}" y2="{y_end}" stroke="{theme["accent2"]}" '
        f'stroke-width="2" stroke-linecap="round">{grow}</line>'
    )

    hash_w = char_w(12) * 8
    for i, item in enumerate(items):
        y = top + ROW * i
        last = item.get("pending", False)
        t_in = 0.3 + 0.45 * i
        node = (
            f'<circle cx="{x_line}" cy="{y}" r="5.5" fill="{theme["bg"]}" stroke="{theme["accent"]}" stroke-width="2"/>'
            if last
            else f'<circle cx="{x_line}" cy="{y}" r="6" fill="{theme["accent"]}" stroke="{theme["bg"]}" stroke-width="2"/>'
        )
        kind = item["type"] + ":"
        sha = hashlib.sha1(f'{item["type"]}{item["text"]}'.encode()).hexdigest()[:7]
        tx = x_text + hash_w
        msg_x = tx + char_w(13) * (len(kind) + 1)
        row = (
            f'<line x1="{x_line + 9}" y1="{y}" x2="{x_text - 8}" y2="{y}" stroke="{theme["border"]}" stroke-width="2"/>'
            + text(x_text, y + 4.5, sha, theme["muted"], 12)
            + text(tx, y + 4.5, kind, theme["accent"], 13, 700)
            + text(msg_x, y + 4.5, fit(item["text"], W - 28 - msg_x, 13), theme["muted"] if last else theme["text"], 13)
        )
        body.append(
            "<g>"
            + anim.window(t_in, CYCLE - 0.9, CYCLE, 0.35, 0.5)
            + anim.slide(-10, 0, t_in, t_in + 0.5, CYCLE)
            + row
            + "</g>"
        )
        body.append(f"<g>{anim.window(t_in, CYCLE - 0.9, CYCLE, 0.2, 0.5)}{node}</g>")

    return document(W, H, theme, "".join(body), "about: " + "; ".join(f'{i["type"]}: {i["text"]}' for i in items))
