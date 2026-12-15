"""Secao connect: chips de contato (um SVG por link) e o terminal de encerramento."""
from __future__ import annotations

from generate_stack import icon
from svgkit import Anim, char_w, document, header, n, pixel_icon, squares, text

W = 900
CYCLE = 12.0
BLOCKS = 20


def connect_items(config: dict, data: dict) -> list[dict]:
    """Somente os contatos realmente configurados viram links."""
    profile, login = config["profile"], data["profile"]["login"]
    items = [{"key": "github", "label": f"github.com/{login}", "url": f"https://github.com/{login}", "icon": "github"}]
    linkedin = (profile.get("linkedin") or "").strip()
    if linkedin:
        handle = linkedin.rstrip("/").split("/")[-1]
        items.append({"key": "linkedin", "label": f"linkedin.com/in/{handle}", "url": linkedin, "icon": "linkedin"})
    portfolio = (profile.get("portfolio") or "").strip()
    if portfolio:
        shown = portfolio.split("://")[-1].rstrip("/")
        items.append({"key": "portfolio", "label": shown, "url": portfolio, "pixel": "link"})
    email = (profile.get("email") or "").strip()
    if email:
        items.append({"key": "email", "label": email, "url": f"mailto:{email}", "pixel": "mail"})
    return items


def generate_header(theme: dict, name: str, command: str) -> str:
    """Faixa fina com o titulo da secao; os itens clicaveis vem logo abaixo no README."""
    return document(W, 54, theme, header(theme, name, command, W, y=29), name)


def generate_chip(theme: dict, item: dict) -> str:
    size = 12.5
    w = 16 + 18 + 10 + char_w(size) * len(item["label"]) + 16
    h = 38
    body = [
        f'<rect x="0.5" y="0.5" width="{n(w - 1)}" height="{h - 1}" rx="8" fill="{theme["bg"]}" stroke="{theme["border"]}"/>'
    ]
    if item.get("icon"):
        body.append(icon(item["icon"], 16, 10, 18, theme))
    else:
        body.append(pixel_icon(item["pixel"], 17, 12, 2, theme["accent"]))
    body.append(text(44, 24, item["label"], theme["text"], size))
    return document(w, h, theme, "".join(body), item["label"], frame=False)


def generate(theme: dict, config: dict, data: dict, anim: Anim) -> str:
    H = 88
    cmd = "git push origin main"
    x0, y_cmd, y_bar = 24, 34, 56
    size = 13.5
    body = []
    body.append(text(x0, y_cmd, "$", theme["accent"], size, 700))

    # digitacao: recorte que avanca um caractere por passo
    cw = char_w(size)
    tx = x0 + cw * 2
    steps = len(cmd)
    t0, t1 = 0.4, 2.0
    times = [0] + [t0 + (t1 - t0) * i / steps for i in range(steps + 1)] + [CYCLE - 0.5, CYCLE]
    widths = [0] + [n(cw * i + 0.5) for i in range(steps + 1)] + [0, 0]
    defs = ""
    if anim.enabled:
        defs = (
            f'<clipPath id="type"><rect x="{n(tx)}" y="{y_cmd - 14}" height="20" width="{n(cw * steps + 2)}">'
            f'{anim.keyed("width", times, widths, CYCLE, discrete=True)}</rect></clipPath>'
        )
        body.append(f'<g clip-path="url(#type)">{text(tx, y_cmd, cmd, theme["text"], size)}</g>')
        cursor_x = [n(tx + float(w)) for w in widths[:-2]] + [n(tx), n(tx)]
        body.append(
            f'<rect x="{n(tx + cw * steps)}" y="{y_cmd - 12}" width="8" height="15" fill="{theme["accent"]}">'
            f'{anim.keyed("x", times, cursor_x, CYCLE, discrete=True)}{anim.blink()}</rect>'
        )
    else:
        body.append(text(tx, y_cmd, cmd, theme["text"], size))

    # barra de progresso: 20 quadradinhos, um por passo
    pitch, sq = 15.0, 12.0
    bx = x0 + cw * 1.2
    body.append(text(x0, y_bar + 10.5, "[", theme["muted"], size))
    body.append(squares([(i, 0) for i in range(BLOCKS)], theme["empty"], sq, pitch, bx, y_bar, 2))
    p0, p1 = 2.3, 5.3
    for i in range(BLOCKS):
        color = theme["levels"][min(3, 1 + i * 3 // BLOCKS)]
        t_in = p0 + (p1 - p0) * i / BLOCKS
        body.append(
            f"<g>{anim.window(t_in, CYCLE - 0.5, CYCLE, 0.06, 0.3)}"
            f"{squares([(i, 0)], color, sq, pitch, bx, y_bar, 2)}</g>"
        )
    ex = bx + BLOCKS * pitch - 1
    body.append(text(ex, y_bar + 10.5, "]", theme["muted"], size))

    # percentual em degraus; o estado base (sem animacao) mostra apenas 100%
    px = ex + cw * 2
    marks = [0, 25, 50, 75, 100]
    for k, pct in enumerate(marks):
        t_show = p0 + (p1 - p0) * pct / 100
        t_hide = p0 + (p1 - p0) * marks[k + 1] / 100 if k + 1 < len(marks) else CYCLE - 0.5
        final = pct == 100
        if not anim.enabled and not final:
            continue
        anim_tag = anim.keyed("opacity", [0, max(0.001, t_show), t_hide, CYCLE], [0, 1, 0, 0], CYCLE, discrete=True)
        base = "" if final else ' opacity="0"'
        body.append(
            f'<text x="{n(px)}" y="{n(y_bar + 10.5)}" font-size="{size}" font-weight="700" '
            f'fill="{theme["accent"] if final else theme["text"]}"{base}>{pct}%{anim_tag}</text>'
        )
    done_x = px + cw * 6
    done = "✓ " + (config.get("footer", {}).get("message") or config["_t"]["footer"])
    body.append(
        f'<g>{anim.window(p1 + 0.3, CYCLE - 0.5, CYCLE, 0.3, 0.3)}{text(done_x, y_bar + 10.5, done, theme["muted"], 11.5)}</g>'
    )

    return document(W, H, theme, "".join(body), f"$ {cmd} — 100%", defs=defs)
