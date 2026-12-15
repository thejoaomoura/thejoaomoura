"""Converte a foto de perfil numa matriz de niveis de luminosidade.

Saida: lista de linhas, cada uma com inteiros 0..levels-1 (0 = mais escuro).
A matriz e independente de tema; cada tema mapeia os niveis para sua rampa
de vermelhos.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

# Matriz de Bayer 4x4 normalizada em [-0.5, 0.5): pontilhado ordenado preserva
# transicoes suaves (macas do rosto, sombras) com poucos tons.
_BAYER = [
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
]


def build_matrix(
    image_path: str | Path,
    grid: int = 44,
    levels: int = 6,
    zoom: float = 1.0,
    offset_x: float = 0.0,
    offset_y: float = 0.0,
    contrast: float = 1.15,
    dither: float = 0.25,
    gamma: float = 1.7,
) -> list[list[int]]:
    im = Image.open(image_path).convert("RGB")
    w, h = im.size
    side = min(w, h) / max(1.0, zoom)
    cx = w / 2 + offset_x * w
    cy = h / 2 + offset_y * h
    left = min(max(0, cx - side / 2), w - side)
    top = min(max(0, cy - side / 2), h - side)
    im = im.crop((round(left), round(top), round(left + side), round(top + side)))

    gray = ImageOps.grayscale(im)
    gray = ImageOps.autocontrast(gray, cutoff=1)
    gray = ImageEnhance.Contrast(gray).enhance(contrast)
    # Reduz em dois passos: nitidez num tamanho intermediario mantem olhos,
    # sobrancelhas e contorno da barba apos a amostragem final.
    mid = gray.resize((grid * 4, grid * 4), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=3, percent=140, threshold=2))
    small = mid.resize((grid, grid), Image.BOX)
    small = ImageOps.autocontrast(small, cutoff=1)

    px = small.load()
    matrix = []
    for y in range(grid):
        row = []
        for x in range(grid):
            # gamma > 1 segura os tons de pele, deixando o brilho so nos realces
            v = (px[x, y] / 255) ** gamma * (levels - 1)
            v += ((_BAYER[y % 4][x % 4] + 0.5) / 16 - 0.5) * dither
            row.append(int(min(levels - 1, max(0, round(v)))))
        matrix.append(row)
    return matrix


def render_ascii(matrix: list[list[int]]) -> str:
    ramp = " .:*#@"
    return "\n".join("".join(ramp[min(len(ramp) - 1, v)] * 2 for v in row) for row in matrix)


if __name__ == "__main__":
    import sys

    print(render_ascii(build_matrix(sys.argv[1] if len(sys.argv) > 1 else "data/avatar.png")))
