"""Pixel art: cada letra é uma cor da paleta e o ponto é transparente."""
import math

PALETTE = {
    "K": (52, 28, 112),    # contorno
    "k": (112, 50, 146),   # contorno do cabelo e do rosto
    "H": (228, 168, 198),  # cabelo
    "B": (238, 138, 190),  # coque
    "T": (82, 222, 240),   # faixa
    "W": (255, 252, 255),  # pele
    "L": (208, 246, 252),  # lente
    "S": (72, 220, 236),   # macacão
    "R": (232, 62, 110),   # boca aberta e fita do mudo
    "m": (168, 146, 200),  # canto do sorriso, meio pixel na série
    "C": (255, 247, 234),  # paraquedas
    "c": (236, 214, 226),  # dobras do paraquedas
}

# Pixels medidos nas imagens da série; os braços ficam à parte para poder animar.
HEAD = """
....kkk...............
...kBBBk..............
..kBBBBBkkkkkkkk......
.kBBBBBKTTKHHHHHk.....
.kBBBBKTTKHHHHHHHk....
.kBBBKTTKHHHHHHHHHk...
..kBKTTKHHHHkkkHHHHk..
...kKTKHHHHkWWWkHHHHk.
....KKHHHHKKKKWKKKKHHk
....KHHHHKLLLLKLLLLKk.
....KHHHkLLKLLKLKLLLK.
.....kHHkLLLLKWKLLLK..
......kHHkKKKWWWKKK...
......kHHkWWWWWWWk....
.......kkkWWWWWWk.....
"""

BODY = """
..........kkkkkk....
........KKSKWWKSKK..
........SSSKWWKSSS..
........KSSSKKSSSK..
........KSSSKSSSSK..
........KSSSKSSSSK..
........KSSSKSSSSK..
........KSSSKSSSSK..
........KKSSKSSSKK..
........KSSKKKKSSK..
........KSSSSSSSSK..
........KSSSSSSSSK..
........KSSSSSSSSK..
........KSSSSSSSSK..
........KSSKKKKSSK..
........KSSK..KSSK..
........KSSK..KSSK..
........KSSK..KSSK..
........KSSK..KSSK..
........KKKK..KKKK..
.......KSSSK..KSSSK.
.......KKKKK..KKKKK.
"""

ARM_HIP = """
...KKKK
..KSSSS
.KSSKK
KSSK.K
KSK..K
KSSK.K
.KSKKK
..KWWK
...KWK
....KK
"""

ARM_DOWN = """
KKKK..
SSSSK.
SKSSSK
SKKSSK
SKKSSK
SKKSSK
SKKSSK
KKKWWK
SKKWWK
SK.KK.
"""

# Os dois quadros do aceno: mão perto do rosto e braço aberto
ARM_NEAR = """
.....KK.
....KWWK
....KWWK
.....KSK
....KSSK
...KSSK.
KKKSSK..
SSSSK...
SSKK....
"""

ARM_WIDE = """
..........
.......KK.
......KWWK
.....KSWWK
....KSSKK.
...KSSK...
KKKSSK....
SSSSK.....
SSKK......
"""

WIDTH, HEIGHT = 26, 37
CENTER = 12  # coluna do meio do corpo


def rows(art):
    return art.strip("\n").split("\n")


def stamp(canvas, art, x, y, mirror=False):
    for dy, line in enumerate(rows(art)):
        for dx, key in enumerate(reversed(line) if mirror else line):
            if key != ".":
                canvas.pixel(x + dx, y + dy, PALETTE[key])


def edith(canvas, x, y, arm="down", mouth=0.0, blink=False, muted=False, wide=False):
    """Desenha a Edith. `arm`: down, wave ou chute; `mouth`: abertura de 0 a 1."""
    stamp(canvas, HEAD, x, y)
    stamp(canvas, BODY, x, y + 15)
    if arm == "chute":
        stamp(canvas, ARM_NEAR, x + 2, y + 10, mirror=True)
    else:
        stamp(canvas, ARM_HIP, x + 3, y + 16)
    if arm == "down":
        stamp(canvas, ARM_DOWN, x + 16, y + 16)
    else:
        stamp(canvas, ARM_WIDE if wide else ARM_NEAR, x + 16, y + 10)
    if blink:
        for left in (10, 15):
            stamp(canvas, "LLL\nKKK", x + left, y + 9)
    draw_mouth(canvas, x + 11, y + 12, mouth, muted)


def draw_mouth(canvas, x, y, opening, muted):
    if muted:
        art = ".......\nRRRRR\nRRRRR"
    elif opening < 0.18:
        art = "....m\n..KK."
    elif opening < 0.55:
        art = "....m\n.KKK.\n.KRK."
    else:
        art = "....m\nKKKK.\nKRRK."
    stamp(canvas, art, x, y)


def parachute(canvas, cx, top, hands):
    """Velame com borda recortada e cordas até as mãos."""
    radius, height = 24, 15
    bottoms = {}
    for dx in range(-radius, radius + 1):
        arch = round(height * (1 - math.sqrt(max(0, 1 - (dx / radius) ** 2))))
        bottom = height + 3 - round(3 * abs(math.sin(math.pi * (dx + radius) / 16)))
        bottoms[dx] = bottom
        for dy in range(arch, bottom + 1):
            edge = dy <= arch + (abs(dx) > radius - 5) or dy == bottom or abs(dx) == radius
            fold = (dx + radius) % 16 == 0 and dy > 5
            canvas.pixel(cx + dx, top + dy, PALETTE["K" if edge else "c" if fold else "C"])
    for dx, (hx, hy) in zip((-22, -8, 8, 22), (hands[0], hands[0], hands[1], hands[1])):
        start = (cx + dx, top + bottoms[dx] + 1)
        steps = max(abs(hx - start[0]), abs(hy - start[1]), 1)
        for step in range(steps):
            canvas.pixel(
                round(start[0] + (hx - start[0]) * step / steps),
                round(start[1] + (hy - start[1]) * step / steps), PALETTE["K"],
            )


def cloth(canvas, cx, floor, width, height):
    """O paraquedas murcho caindo por cima dela."""
    half = max(1, width // 2)
    previous = None
    for dx in range(-half, half + 1):
        t = dx / half
        bump = 0.62 * (1 - t * t) ** 0.5 + 0.38 * max(0, 1 - (t * 2.4) ** 2) ** 0.5
        top = floor - round(height * bump + 1.2 * math.sin(dx * 0.7) * (abs(t) < 0.95))
        for y in range(top, floor + 1):
            fold = abs(dx - round((y - floor) * 0.35 * (1 if dx > 0 else -1)) - (half // 3) * (1 if dx > 0 else -1)) < 1
            canvas.pixel(cx + dx, y, PALETTE["c" if fold and y > top + 4 else "C"])
        near = top if previous is None else previous
        for y in range(min(top, near), max(top, near) + 1):
            canvas.pixel(cx + dx, y, PALETTE["K"])
        previous = top


FONT = {
    "H": "X.X X.X XXX X.X X.X", "E": "XXX X.. XX. X.. XXX", "L": "X.. X.. X.. X.. XXX",
    "O": "XXX X.X X.X X.X XXX", "V": "X.X X.X X.X X.X .X.", "I": "XXX .X. .X. .X. XXX",
    "S": "XXX X.. XXX ..X XXX", "N": "X..X XX.X X.XX X..X X..X", "T": "XXX .X. .X. .X. .X.",
    "M": "X...X XX.XX X.X.X X...X X...X", "D": "XX. X.X X.X X.X XX.", "'": "X X . . .",
    "!": "X X X . X", ".": ". . . . X", " ": ".. .. .. .. ..",
}


def big_text_width(text):
    return sum(len(FONT[c].split()[0]) + 1 for c in text) - 1


def big_text(canvas, text, x, y):
    dots = []
    for char in text:
        glyph = FONT[char].split()
        dots += [(x + dx, y + dy) for dy, l in enumerate(glyph) for dx, k in enumerate(l) if k == "X"]
        x += len(glyph[0]) + 1
    for px, py in dots:
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                canvas.pixel(px + ox, py + oy, PALETTE["K"])
    for px, py in dots:
        canvas.pixel(px, py, (255, 255, 255))
