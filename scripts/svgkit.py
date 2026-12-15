"""Base compartilhada pelos geradores: paleta, tipografia e primitivas SVG.

Convencao usada em todos os componentes: os atributos base de cada elemento
descrevem o estado FINAL (legivel). As animacoes SMIL apenas sobrepoem esse
estado, entao um renderizador sem suporte a animacao mostra a peca completa.
"""
from __future__ import annotations

from html import escape

FONT = (
    "'JetBrains Mono','IBM Plex Mono',ui-monospace,SFMono-Regular,'SF Mono',"
    "Menlo,Consolas,'Liberation Mono',monospace"
)

THEMES = {
    "dark": {
        "bg": "#050505",
        "bg2": "#0D1117",
        "text": "#F5F5F5",
        "muted": "#8B949E",
        "border": "#21262D",
        "accent": "#FF2020",
        "accent2": "#DC2626",
        "empty": "#12161C",
        # atividade: pouco -> muito
        "levels": ["#350909", "#7F1D1D", "#DC2626", "#FF2020"],
        # retrato: pixel escuro -> pixel claro
        "portrait": ["#120303", "#350909", "#7F1D1D", "#DC2626", "#FF2020", "#FF8A8A"],
        # matriz de linguagens
        "series": ["#FF2020", "#F5F5F5", "#DC2626", "#8B949E", "#7F1D1D", "#350909"],
        "wave": "#FFFFFF",
        "wave_opacity": 0.16,
    },
    "light": {
        "bg": "#FFFFFF",
        "bg2": "#F6F8FA",
        "text": "#1F2328",
        "muted": "#656D76",
        "border": "#D0D7DE",
        "accent": "#DC2626",
        "accent2": "#B91C1C",
        "empty": "#EBEDF0",
        "levels": ["#FECACA", "#F87171", "#DC2626", "#7F1D1D"],
        "portrait": ["#350909", "#7F1D1D", "#B91C1C", "#DC2626", "#F87171", "#FECACA"],
        "series": ["#DC2626", "#1F2328", "#F87171", "#8B949E", "#7F1D1D", "#FECACA"],
        "wave": "#FFFFFF",
        "wave_opacity": 0.55,
    },
}

# Icones em pixel art (mesma linguagem dos quadradinhos).
PIXEL_ICONS = {
    "repo": ["#######", "##....#", "##....#", "##....#", "#######", "##.....", "#######"],
    "star": ["...#...", "...#...", "#######", ".#####.", "..###..", ".##.##.", ".#...#."],
    "fork": ["##...##", "##...##", ".#...#.", ".#####.", "...#...", "..###..", "..###.."],
    "mail": ["#######", "##...##", "#.#.#.#", "#..#..#", "#.....#", "#.....#", "#######"],
    "link": ["..####.", ".#....#", "#..##.#", "#.#..#.", "#.##..#", "#....#.", ".####.."],
}


def n(v: float) -> str:
    """Numero compacto para atributos SVG."""
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return s if s not in ("-0", "") else "0"


def esc(s: str) -> str:
    return escape(str(s), quote=True)


def cells_path(cells, size: float, pitch: float, ox: float = 0, oy: float = 0, inset: float = 0) -> str:
    """Um unico atributo `d` com um quadrado por celula (col, row).

    `inset` encolhe o quadrado; combinado com stroke-linejoin=round e um stroke
    da mesma cor, gera cantos arredondados sem um <rect> por celula.
    """
    s = n(size - 2 * inset)
    parts = []
    for c, r in cells:
        parts.append(f"M{n(ox + c * pitch + inset)} {n(oy + r * pitch + inset)}h{s}v{s}h-{s}z")
    return "".join(parts)


def squares(cells, fill: str, size: float, pitch: float, ox: float = 0, oy: float = 0, radius: float = 0, extra: str = "") -> str:
    if not cells:
        return ""
    if radius:
        d = cells_path(cells, size, pitch, ox, oy, inset=radius)
        return (
            f'<path d="{d}" fill="{fill}" stroke="{fill}" stroke-width="{n(radius * 2)}" '
            f'stroke-linejoin="round"{extra}/>'
        )
    return f'<path d="{cells_path(cells, size, pitch, ox, oy)}" fill="{fill}"{extra}/>'


def pixel_icon(name: str, x: float, y: float, px: float, fill: str) -> str:
    rows = PIXEL_ICONS[name]
    cells = [(c, r) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == "#"]
    return squares(cells, fill, px, px, x, y)


def text(x, y, s, fill, size=12, weight=400, anchor="start", extra="") -> str:
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    w = f' font-weight="{weight}"' if weight != 400 else ""
    # textLength fixa a largura do texto: o layout nao muda quando o visitante
    # nao tem JetBrains Mono/IBM Plex Mono e o navegador usa outro monoespacado.
    s = str(s)
    tl = f' textLength="{n(char_w(size) * len(s))}"' if len(s) > 1 else ""
    return f'<text x="{n(x)}" y="{n(y)}" font-size="{n(size)}" fill="{fill}"{w}{a}{tl}{extra}>{esc(s)}</text>'


def char_w(size: float) -> float:
    """Avanco aproximado de um caractere monoespacado."""
    return size * 0.6


def fit(s: str, max_px: float, size: float) -> str:
    limit = max(1, int(max_px / char_w(size)))
    return s if len(s) <= limit else s[: limit - 1].rstrip() + "…"


def wrap(s: str, max_px: float, size: float, max_lines: int) -> list[str]:
    limit = max(8, int(max_px / char_w(size)))
    lines, cur = [], ""
    for word in s.split():
        if len(cur) + len(word) + (1 if cur else 0) <= limit:
            cur = f"{cur} {word}".strip()
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = fit(lines[-1] + " …", max_px, size) if len(lines[-1]) + 2 <= limit else lines[-1][: limit - 1].rstrip() + "…"
    return lines


class Anim:
    """Fabrica de animacoes SMIL; em modo estatico nao emite nada."""

    def __init__(self, enabled: bool = True):
        self.enabled = enabled

    def _kt(self, times, cycle):
        return ";".join(n(min(1, max(0, t / cycle))).ljust(1) for t in times)

    def window(self, t_in: float, t_out: float, cycle: float, fade_in=0.3, fade_out=0.4, attr="opacity", lo="0", hi="1") -> str:
        """Aparece em t_in, some em t_out, repete a cada `cycle` segundos."""
        if not self.enabled:
            return ""
        t_in = max(0.001, t_in)
        times = [0, t_in, t_in + fade_in, t_out, min(cycle, t_out + fade_out), cycle]
        vals = [lo, lo, hi, hi, lo, lo]
        return (
            f'<animate attributeName="{attr}" dur="{n(cycle)}s" repeatCount="indefinite" '
            f'keyTimes="{self._kt(times, cycle)}" values="{";".join(vals)}"/>'
        )

    def keyed(self, attr: str, times, values, cycle: float, discrete=False) -> str:
        if not self.enabled:
            return ""
        mode = ' calcMode="discrete"' if discrete else ""
        return (
            f'<animate attributeName="{attr}" dur="{n(cycle)}s" repeatCount="indefinite"{mode} '
            f'keyTimes="{self._kt(times, cycle)}" values="{";".join(str(v) for v in values)}"/>'
        )

    def slide(self, dx: float, dy: float, t0: float, t1: float, cycle: float) -> str:
        """Fica deslocado ate t0 e assenta na posicao final em t1 (ease-out)."""
        if not self.enabled:
            return ""
        t0 = max(0.001, t0)
        times = [0, t0, t1, cycle]
        off = f"{n(dx)} {n(dy)}"
        return (
            f'<animateTransform attributeName="transform" type="translate" dur="{n(cycle)}s" '
            f'repeatCount="indefinite" calcMode="spline" keyTimes="{self._kt(times, cycle)}" '
            f'values="{off};{off};0 0;0 0" keySplines="0 0 1 1;0.16 1 0.3 1;0 0 1 1"/>'
        )

    def blink(self, period: float = 1.1) -> str:
        if not self.enabled:
            return ""
        return (
            f'<animate attributeName="opacity" dur="{n(period)}s" repeatCount="indefinite" '
            f'calcMode="discrete" keyTimes="0;0.5" values="1;0"/>'
        )


def document(width: float, height: float, theme: dict, body: str, label: str, frame: bool = True, defs: str = "") -> str:
    """Envelope SVG autocontido: sem scripts, sem CSS ou fontes externas."""
    card = ""
    if frame:
        card = (
            f'<rect x="0.5" y="0.5" width="{n(width - 1)}" height="{n(height - 1)}" rx="10" '
            f'fill="{theme["bg"]}" stroke="{theme["border"]}"/>'
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n(width)} {n(height)}" '
        f'width="{n(width)}" height="{n(height)}" role="img" aria-label="{esc(label)}" '
        f'font-family="{FONT}" shape-rendering="geometricPrecision">'
        f"<title>{esc(label)}</title>"
        + (f"<defs>{defs}</defs>" if defs else "")
        + card
        + body
        + "</svg>\n"
    )


def header(theme: dict, name: str, command: str, width: float, x: float = 24, y: float = 30) -> str:
    """Cabecalho de secao: bloco vermelho + nome + comando + divisor de quadradinhos."""
    out = [
        f'<rect x="{n(x)}" y="{n(y - 10)}" width="11" height="11" rx="2" fill="{theme["accent"]}"/>',
        text(x + 20, y, name, theme["text"], 14, 700),
        text(x + 20 + char_w(14) * (len(name) + 2), y, f"$ {command}", theme["muted"], 12),
    ]
    # divisor: fileira de quadradinhos que esmaece para a direita
    start = x
    count = int((width - 2 * x) // 8)
    dots = [(i, 0) for i in range(count)]
    out.append(squares(dots[:6], theme["accent"], 4, 8, start, y + 12, 1))
    out.append(squares(dots[6:14], theme["levels"][1], 4, 8, start, y + 12, 1))
    out.append(squares(dots[14:], theme["empty"], 4, 8, start, y + 12, 1))
    return "".join(out)
