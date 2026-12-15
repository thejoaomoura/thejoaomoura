"""Fonte bitmap proporcional 5x7 com faixa superior de 3 linhas para acentos.

Cada glifo e uma lista de 7 linhas; '#' acende um quadradinho. `layout()`
devolve as celulas (coluna, linha) acesas para um texto, numa grade de
ROWS linhas (2 de acento + 1 de respiro + 7 de corpo).
"""
from __future__ import annotations

import unicodedata

BODY = 7
ACCENT_ROWS = 3
ROWS = ACCENT_ROWS + BODY

_G = {
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#",
    "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
    "C": ".####|#....|#....|#....|#....|#....|.####",
    "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
    "E": "#####|#....|#....|####.|#....|#....|#####",
    "F": "#####|#....|#....|####.|#....|#....|#....",
    "G": ".####|#....|#....|#.###|#...#|#...#|.###.",
    "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
    "I": "###|.#.|.#.|.#.|.#.|.#.|###",
    "J": "....#|....#|....#|....#|....#|#...#|.###.",
    "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#",
    "L": "#....|#....|#....|#....|#....|#....|#####",
    "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#",
    "N": "#...#|##..#|#.#.#|#.#.#|#..##|#...#|#...#",
    "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.",
    "P": "####.|#...#|#...#|####.|#....|#....|#....",
    "Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#",
    "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    "S": ".####|#....|#....|.###.|....#|....#|####.",
    "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
    "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.",
    "V": "#...#|#...#|#...#|#...#|.#.#.|.#.#.|..#..",
    "W": "#...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#",
    "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
    "Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..",
    "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
    "0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.",
    "1": ".#.|##.|.#.|.#.|.#.|.#.|###",
    "2": ".###.|#...#|....#|...#.|..#..|.#...|#####",
    "3": "####.|....#|....#|.###.|....#|....#|####.",
    "4": "#...#|#...#|#...#|#####|....#|....#|....#",
    "5": "#####|#....|####.|....#|....#|#...#|.###.",
    "6": ".###.|#....|#....|####.|#...#|#...#|.###.",
    "7": "#####|....#|...#.|..#..|..#..|..#..|..#..",
    "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.",
    "9": ".###.|#...#|#...#|.####|....#|....#|.###.",
    ".": ".|.|.|.|.|.|#",
    ",": "..|..|..|..|..|.#|#.",
    "-": "...|...|...|###|...|...|...",
    "_": ".....|.....|.....|.....|.....|.....|#####",
    "'": "#|#|.|.|.|.|.",
    "!": "#|#|#|#|#|.|#",
    "/": "....#|....#|...#.|..#..|.#...|#....|#....",
    "&": ".##..|#..#.|#..#.|.##..|#.#.#|#..#.|.##.#",
    "@": ".###.|#...#|#.###|#.#.#|#.###|#....|.###.",
    " ": "...|...|...|...|...|...|...",
}
GLYPHS = {k: v.split("|") for k, v in _G.items()}

# Marcas combinantes -> duas linhas acima do corpo (centralizadas no glifo).
ACCENTS = {
    "̃": [".#..#", "#.##."],  # til
    "́": ["...#.", "..#.."],  # agudo
    "̀": [".#...", "..#.."],  # grave
    "̂": ["..#..", ".#.#."],  # circunflexo
    "̈": [".#.#.", "....."],  # trema
}


def _decompose(ch: str):
    d = unicodedata.normalize("NFD", ch.upper())
    base = d[0]
    marks = [m for m in d[1:] if m in ACCENTS]
    cedilla = "̧" in d[1:]
    return base, (marks[0] if marks else None), cedilla


def layout(text: str, spacing: int = 1):
    """Retorna (celulas_acesas, total_de_colunas)."""
    cells, x = [], 0
    for ch in text:
        base, mark, cedilla = _decompose(ch)
        glyph = GLYPHS.get(base)
        if glyph is None:
            continue
        w = len(glyph[0])
        for r, row in enumerate(glyph):
            for c, bit in enumerate(row):
                if bit == "#":
                    cells.append((x + c, ACCENT_ROWS + r))
        if mark and w >= 5:
            for r, row in enumerate(ACCENTS[mark]):
                for c, bit in enumerate(row):
                    if bit == "#":
                        cells.append((x + c, r))
        if cedilla:  # gancho simples sob o C
            cells.append((x + 2, ROWS - 1))
        x += w + spacing
    return cells, max(0, x - spacing)


def render_ascii(text: str) -> str:
    """Pre-visualizacao em texto, util para depurar glifos."""
    cells, cols = layout(text)
    lit = set(cells)
    return "\n".join("".join("#" if (c, r) in lit else "." for c in range(cols)) for r in range(ROWS))


if __name__ == "__main__":
    import sys

    print(render_ascii(" ".join(sys.argv[1:]) or "JOÃO V. MOURA"))
