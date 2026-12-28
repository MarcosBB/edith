"""Pixel art: cada letra é uma cor da paleta e o ponto é transparente."""
import math

PALETTE = {
    "K": (58, 28, 104),    # contorno
    "H": (201, 108, 138),  # cabelo
    "h": (226, 142, 164),  # brilho do cabelo
    "T": (47, 200, 214),   # faixa
    "W": (255, 240, 246),  # pele
    "w": (240, 200, 216),  # sombra da pele
    "L": (190, 238, 250),  # lente
    "S": (38, 188, 204),   # macacão
    "s": (24, 146, 172),   # sombra do macacão
    "R": (232, 62, 110),   # fita do mudo
    "C": (255, 247, 234),  # paraquedas
    "c": (236, 214, 226),  # dobras do paraquedas
}

HEAD = """
.....KKKK...................
....KHhhHK..................
...KHhHHHHKKKKKK............
...KHHHHHKTTHHHHKK..........
...KHHHHKTTHhhHHHHK.........
....KHHKTTHhHHHHHHHK........
.....KKTTHHHHHHHHHHHK.......
.....KHTHHHHWWWHHHHHK.......
.....KHHHHWWWWWWWHHHHK......
.....KHHKKKKKWKKKKKHHK......
.....KHHKLLLKKKLLLKHK.......
......KHKLKLKWKLKLKHK.......
......KHKLLLKWKLLLKK........
.......KWKKKWWWKKKWK........
.......KWWWWWWWWWWWK........
.......KWWWWWWWWWWWK........
........KWWWWWWWWWK.........
.........KKKWWWKKK..........
"""

BODY = """
.........KSSWWWSSK..........
.......KKSSSKWKSSSKK........
......KSSSSSSKSSSSSSK.......
......KSSSSSSKSSSSSSK.......
........KSSSSKSSSsK.........
........KSSSSKSSSsK.........
........KSSSSKSSSsK.........
........KSSSSKSSSsK.........
........KKKKKKKKKKK.........
........KSSSSSSSSsK.........
........KSSSSKSSSsK.........
........KSSSK.KSSsK.........
........KSSSK.KSSsK.........
........KSSSK.KSSsK.........
........KSSSK.KSSsK.........
.......KKKKKK.KKKKKK........
.......KKKKKK.KKKKKK........
"""

ARM_HIP = """
.....KSSS
....KSSSK
...KSSSK.
..KSSSK..
..KSSsKKK
...KSSWWK
....KKWWK
.......KK
"""

ARM_DOWN = """
SSSSK...
KSSSK...
.KSSSK..
..KSSK..
..KSSK..
..KSsK..
..KWWK..
..KWWK..
...KK...
"""

ARM_UP = """
.....KKK..
....KWWWK.
....KWWWK.
....KSKK..
...KSSSK..
..KSSSK...
.KSSSK....
SSSSK.....
SSSK......
SKK.......
"""

WIDTH, HEAD_HEIGHT = 28, 18
HEIGHT = HEAD_HEIGHT + 17


def rows(art):
    return art.strip("\n").split("\n")


def stamp(canvas, art, x, y, mirror=False):
    for dy, line in enumerate(rows(art)):
        for dx, key in enumerate(reversed(line) if mirror else line):
            if key != ".":
                canvas.pixel(x + dx, y + dy, PALETTE[key])


def edith(canvas, x, y, arm="down", mouth=0.0, blink=False, muted=False, swing=0):
    """Desenha a Edith. `arm`: down, wave ou chute; `mouth`: abertura de 0 a 1."""
    body = y + HEAD_HEIGHT
    stamp(canvas, HEAD, x, y)
    stamp(canvas, BODY, x, body)
    if arm == "chute":
        stamp(canvas, ARM_UP, x - 1, body - 5, mirror=True)
    else:
        stamp(canvas, ARM_HIP, x, body + 2)
    if arm == "down":
        stamp(canvas, ARM_DOWN, x + 18, body + 2)
    else:
        lines = rows(ARM_UP)
        stamp(canvas, "\n".join(lines[:4]), x + 18 + swing, body - 5)
        stamp(canvas, "\n".join(lines[4:]), x + 18, body - 1)
    if blink:
        for left in (9, 15):
            for dx in range(3):
                for dy in range(10, 13):
                    canvas.pixel(x + left + dx, y + dy, PALETTE["K" if dy == 11 else "L"])
    draw_mouth(canvas, x + 11, y + 14, mouth, muted)


def draw_mouth(canvas, x, y, opening, muted):
    if muted:
        art = "RRRRR\nRRRRR"
    elif opening < 0.18:
        art = "K...K\n.KKK."
    elif opening < 0.55:
        art = "KKKKK\n.KRK."
    else:
        art = "KKKKK\nKRRRK\n.KKK."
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
