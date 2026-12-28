"""Tela de caracteres com pixels de meio bloco: cada célula tem dois pixels, um sobre o outro."""
import math
import os
import unicodedata

INK, PAPER = (255, 255, 255), (0, 0, 0)


def clean(text):
    """Só caracteres de largura 1: nada de escapes nem emoji que desalinhe a tela."""
    text = unicodedata.normalize("NFC", " ".join(text.split()))
    return "".join(
        c for c in text
        if c.isprintable() and not unicodedata.combining(c)
        and unicodedata.east_asian_width(c) not in "WF"
    )


def blend(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def truecolor():
    return os.environ.get("COLORTERM", "").lower() in ("truecolor", "24bit")


def sgr(kind, color, full):
    if full:
        return f"{kind};2;{color[0]};{color[1]};{color[2]}"
    levels = [0 if v < 48 else 1 if v < 115 else (v - 35) // 40 for v in color]
    return f"{kind};5;{16 + 36 * levels[0] + 6 * levels[1] + levels[2]}"


class Canvas:
    def __init__(self, width, height):
        self.width, self.height = width, height
        self.cells = [[(" ", INK, PAPER)] * width for _ in range(height)]

    def pixel(self, x, y, color):
        row = y // 2
        if not (0 <= x < self.width and 0 <= row < self.height):
            return
        char, ink, paper = self.cells[row][x]
        top, bottom = (ink, paper) if char == "▀" else (paper, paper)
        self.cells[row][x] = ("▀", color, bottom) if y % 2 == 0 else ("▀", top, color)

    def text(self, x, y, text, ink, paper):
        if 0 <= y < self.height:
            for i, char in enumerate(text):
                if 0 <= x + i < self.width:
                    self.cells[y][x + i] = (char, ink, paper)

    def box(self, x, y, width, height, paper, border):
        """Caixa com cantos comidos, no estilo de janela 8-bit."""
        for py in range(y * 2, (y + height) * 2):
            for px in range(x, x + width):
                side = px in (x, x + width - 1)
                edge = py in (y * 2, (y + height) * 2 - 1)
                if not (side and edge):
                    self.pixel(px, py, border if side or edge else paper)

    def render(self, previous=None, full=True):
        """Só reescreve o que mudou desde `previous`."""
        out, style = [], None
        for y, row in enumerate(self.cells):
            old = previous.cells[y] if previous else None
            cursor = None
            for x, cell in enumerate(row):
                if old and old[x] == cell:
                    continue
                if cursor != x:
                    out.append(f"\x1b[{y + 1};{x + 1}H")
                if cell[1:] != style:
                    style = cell[1:]
                    out.append(f"\x1b[{sgr(38, style[0], full)};{sgr(48, style[1], full)}m")
                out.append(cell[0])
                cursor = x + 1
        return "".join(out)


STOPS = [
    (0.00, (226, 134, 200)), (0.45, (196, 92, 182)), (0.68, (134, 72, 172)), (1.00, (56, 58, 150)),
]
GLYPHS = ["0‡", "8‡", "01", "8*", "*/", "//"]


def ramp(value):
    for (low, a), (high, b) in zip(STOPS, STOPS[1:]):
        if value <= high:
            return blend(a, b, (value - low) / (high - low))
    return STOPS[-1][1]


SHADES = [(ramp(i / 23), blend(ramp(i / 23), (255, 225, 248), 0.42)) for i in range(24)]


def background(canvas, time):
    """Campo de caracteres rosa que escorre para o azul no canto, como na tela invadida."""
    w, h = canvas.width, canvas.height
    for y in range(h):
        v = y / h
        for x in range(w):
            u = x / w
            wave = (
                math.sin(u * 7 + time * 0.21 + math.sin(v * 5 - time * 0.13) * 1.3)
                + math.sin(v * 6 - u * 4 + time * 0.17)
            ) / 4
            corner = max(0, u - 0.45) * 1.5 * abs(v - 0.45) * 2.2 + max(0, 0.18 - u) * max(0, v - 0.6) * 9
            value = min(1, max(0, 0.26 + wave * 0.5 + corner * 0.8))
            paper, ink = SHADES[int(value * 23)]
            chars = GLYPHS[min(5, int(value * 6))]
            canvas.cells[y][x] = (chars[(x * 7 + y * 13 + x * y) % 5 % 2], ink, paper)
