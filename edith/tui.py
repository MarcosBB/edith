"""A tela da Edith."""
import math
import os
import select
import shutil
import signal
import sys
import termios
import textwrap
import time
import tty

from . import sprites
from .audio import LEAD
from .canvas import Canvas, background, blend, clean, truecolor
from .client import Client, EdithError
from .engine import VOLUME_STEP

FPS = 14
MIN_WIDTH, MIN_HEIGHT = 72, 23
DARK, PANEL, WHITE = (58, 28, 104), (38, 18, 72), (255, 250, 253)
PINK, CYAN, DIM, RED = (246, 160, 214), (92, 226, 238), (158, 126, 196), (255, 104, 140)
BARS = "▁▂▃▄▅▆▇█"

LAND, COVER, REVEAL, HELLO, WALK = 2.6, 3.4, 4.3, 7.3, 7.9  # fim de cada parte da entrada
KEYS = {
    b"\x1b[A": "up", b"\x1b[B": "down", b"\x1bOA": "up", b"\x1bOB": "down",
    b"\r": "enter", b"\n": "enter", b"\x03": "q", b" ": "pause", b"k": "up", b"j": "down",
}


def ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def home(canvas):
    """Posição da Edith na tela principal, em pixels."""
    return 4, canvas.height * 2 - 6 - sprites.HEIGHT


def draw_intro(canvas, t):
    center = canvas.width // 2
    left, floor_y = center - sprites.CENTER, home(canvas)[1]
    floor = floor_y + sprites.HEIGHT
    if t < LAND:
        sway = round(5 * math.sin(t * 2.6) * (1 - t / LAND))
        y = round(-sprites.HEIGHT - 6 + (floor_y + sprites.HEIGHT + 6) * ease(t / LAND))
        x = left + sway
        sprites.parachute(canvas, center + sway, y - 26, ((x + 3, y + 9), (x + 22, y + 9)))
        sprites.edith(canvas, x, y, arm="chute")
    elif t < REVEAL:
        sprites.edith(canvas, left, floor_y)
        if t < COVER:
            part = ease((t - LAND) / (COVER - LAND) * 1.4)
            sprites.cloth(canvas, center, floor + 4, round(48 + 22 * part), round(20 + 32 * part))
        else:
            part = 1 - ease((t - COVER) / (REVEAL - COVER))
            sprites.cloth(canvas, center, floor + 4, round(70 + 30 * (1 - part)), round(52 * part))
    elif t < HELLO:
        sprites.edith(canvas, left, floor_y, arm="wave", wide=int(t * 3) % 2 == 1)
        if floor_y >= 20 and canvas.width >= 96:
            lines, y, middle = ["HELLO. VISION SENT ME.", "I'M EDITH!"], floor_y - 19, center
        else:
            lines, y, middle = ["HELLO."], floor_y + 2, center // 2 - 6
            right = center + 15 + (canvas.width - center - 15) // 2
            for i, line in enumerate(["I'M", "EDITH!"]):
                if t > REVEAL + 1.1:
                    sprites.big_text(canvas, line, right - sprites.big_text_width(line) // 2, y + i * 8)
        for i, line in enumerate(lines):
            if t > REVEAL + 0.3 + i * 0.8:
                sprites.big_text(canvas, line, middle - sprites.big_text_width(line) // 2, y + i * 9)
    else:
        x = round(left + (home(canvas)[0] - left) * ease((t - HELLO) / (WALK - HELLO)))
        sprites.edith(canvas, x, floor_y)


def spoken_part(current):
    """Quanto do texto já foi dito, para as palavras aparecerem junto com a voz."""
    if not current["ready"]:
        return 0
    length = max(0.1, current["duration"] - LEAD - 0.3)
    return min(1, max(0, (current["position"] - LEAD) / length))


def draw_wave(canvas, x, y, width, current):
    levels = current["levels"]
    done = current["position"] / current["duration"] if current["ready"] else 0
    for i in range(width):
        chunk = levels[i * len(levels) // width:max((i + 1) * len(levels) // width, i * len(levels) // width + 1)]
        level = max(chunk, default=0)
        ink = (222, 60, 150) if i / width < done else (206, 186, 222)
        canvas.text(x + i, y, BARS[min(7, int(level * 7.99))], ink, WHITE)


def draw_bubble(canvas, state, x, y, width, height):
    canvas.box(x, y, width, height, WHITE, DARK)
    tip = max(y * 2 + 5, min((y + height) * 2 - 6, home(canvas)[1] + 13))  # altura da boca
    for i in range(3):  # ponta do balão virada para ela
        for dy in range(-2 + i, 3 - i):
            edge = abs(dy) == 2 - i
            canvas.pixel(x - i, tip + dy, DARK if edge else WHITE)
    inner, rows = width - 4, height - 4
    current = state["current"]
    if not current:
        if state["paused"]:
            message = "Zzz... Aperte espaço para me acordar."
        elif state["queue"]:
            message = "Já vou falar..."
        elif state["muted"]:
            message = "Estou no mudo. O que me pedirem aparece aqui em texto."
        else:
            message = "Pronta! Quando o Claude quiser falar com você, é por aqui."
        for i, line in enumerate(textwrap.wrap(message, inner)[:rows]):
            canvas.text(x + 2, y + 1 + i, line, DARK, WHITE)
        return
    text = clean(current["text"])
    lines = textwrap.wrap(text, inner) or [""]
    shown = round(sum(map(len, lines)) * spoken_part(current))
    visible, used = [], 0
    for line in lines:
        if used >= shown and visible:
            break
        visible.append(line[:max(0, shown - used)])
        used += len(line)
    for i, line in enumerate(visible[-rows:]):
        canvas.text(x + 2, y + 1 + i, line, DARK, WHITE)
    draw_wave(canvas, x + 2, y + height - 2, inner - 14, current)
    clock = "preparando" if not current["ready"] else f"{stamp(current['position'])} / {stamp(current['duration'])}"
    canvas.text(x + 2 + inner - len(clock), y + height - 2, clock, (128, 90, 160), WHITE)


def stamp(seconds):
    return f"{int(seconds) // 60}:{int(seconds) % 60:02}"


def draw_history(canvas, state, selected, x, y, width, height):
    canvas.box(x, y, width, height, PANEL, DARK)
    waiting = len(state["queue"])
    title = "FALAS ANTERIORES" + (f"   +{waiting} na fila" if waiting else "")
    canvas.text(x + 2, y + 1, title[:width - 4], PINK, PANEL)
    items, rows = state["history"][::-1], height - 3
    if not items:
        canvas.text(x + 2, y + 2, "nenhuma ainda", DIM, PANEL)
    first = max(0, min(selected - rows // 2, len(items) - rows))
    playing = state["current"]["id"] if state["current"] else None
    for i, item in enumerate(items[first:first + rows]):
        chosen = first + i == selected
        paper = (104, 56, 156) if chosen else PANEL
        mark = "♪" if item["id"] == playing else "▸" if chosen else " "
        when = time.strftime("%H:%M", time.localtime(item["at"]))
        line = f"{mark} {when} {clean(item['who'])[:10]}: {clean(item['text'])}"
        size = width - 4
        line = line if len(line) <= size else line[:size - 1] + "…"
        canvas.text(x + 2, y + 2 + i, line.ljust(size), CYAN if item["id"] == playing else WHITE, paper)


def draw_footer(canvas, state, notice):
    y = canvas.height - 2
    for row in (y, y + 1):
        canvas.text(0, row, " " * canvas.width, WHITE, PANEL)
    if notice:
        label, ink = notice, RED
    elif state["paused"]:
        label, ink = "PAUSADA", PINK
    elif state["current"]:
        label, ink = ("FALANDO" if state["current"]["ready"] else "PREPARANDO"), CYAN
    else:
        label, ink = "ESPERANDO", DIM
    canvas.text(2, y, f"EDITH  {label}"[:canvas.width - 16], ink, PANEL)
    sound = f"{'MUDO' if state['muted'] else 'SOM'} {state['volume']}%"
    canvas.text(canvas.width - len(sound) - 7, y, sound, RED if state["muted"] else WHITE, PANEL)
    canvas.text(canvas.width - 5, y, "- +", CYAN, PANEL)
    x = 2
    for key, name in (
        ("espaço", "voltar" if state["paused"] else "pausar"),
        ("m", "som" if state["muted"] else "mudo"), ("↑↓", "lista"),
        ("enter", "tocar"), ("c", "oi"), ("s", "pular"), ("x", "limpar"), ("q", "sair"),
    ):
        canvas.text(x, y + 1, key, CYAN, PANEL)
        canvas.text(x + len(key) + 1, y + 1, name, WHITE, PANEL)
        x += len(key) + len(name) + 2


def draw_main(canvas, state, selected, notice, now):
    current = state["current"]
    talking = bool(current and current["ready"])
    x, y = home(canvas)
    if state["paused"]:
        sprites.asleep(canvas, x, y, now, muted=state["muted"])
    else:
        gesture = talking and not state["muted"] and int(now / 1.6) % 2
        sprites.edith(
            canvas, x, y, arm="wave" if gesture else "down", wide=int(now * 3) % 2 == 1,
            mouth=current["level"] if talking else 0,
            blink=now % 4.2 < 0.15, muted=state["muted"],
        )
    left = 37
    width = min(canvas.width - left - 2, 90)
    usable = canvas.height - 4
    bubble = max(8, min(14, usable * 45 // 100))
    draw_bubble(canvas, state, left, 1, width, bubble)
    draw_history(canvas, state, selected, left, bubble + 2, width, usable - bubble - 1)
    draw_footer(canvas, state, notice)


EMPTY = {"muted": False, "paused": False, "volume": 100, "current": None, "queue": [], "history": []}


class Screen:
    def __init__(self, intro=True):
        self.intro = intro
        self.state = EMPTY
        self.client = None
        self.selected = 0
        self.notice, self.notice_until = "", 0
        self.retry = 0
        self.confirm_until = 0  # até quando um segundo x apaga o histórico
        self.running = True

    def ask(self, cmd, **fields):
        """Pede algo ao motor e religa a conexão se ele tiver caído."""
        try:
            if not self.client:
                if time.monotonic() < self.retry:
                    return None
                self.client = Client()
        except EdithError as error:
            self.retry = time.monotonic() + 3
            self.warn(str(error))
            return None
        try:
            return self.client.ask(cmd, **fields)
        except EdithError as error:
            self.warn(str(error))
            if "motor" in str(error):
                self.client.close()
                self.client = None
            return None

    def warn(self, text, seconds=3):
        self.notice, self.notice_until = text, time.monotonic() + seconds

    def press(self, key):
        items = self.state["history"]
        confirmed = time.monotonic() < self.confirm_until
        self.confirm_until = self.notice_until = 0  # qualquer outra tecla desiste de apagar
        if key == "q":
            self.running = False
            if self.client:  # sem conexão não há o que desligar, e pedir ligaria um motor novo
                self.ask("quit")
        elif key == "up":
            self.selected = max(0, self.selected - 1)
        elif key == "down":
            self.selected = min(max(0, len(items) - 1), self.selected + 1)
        elif key == "enter" and items:
            self.ask("replay", id=items[-1 - self.selected]["id"])
        elif key in ("pause", "p"):
            self.ask("pause")
        elif key == "m":
            self.ask("mute")
        elif key in ("+", "=", "-", "_"):  # = e _ são as mesmas teclas, com ou sem shift
            self.ask("volume", by=VOLUME_STEP if key in "+=" else -VOLUME_STEP)
        elif key == "c":
            self.ask("greet")
        elif key == "s":
            self.ask("skip")
        elif key == "x":
            self.clear(confirmed)

    def clear(self, confirmed):
        """Primeiro o que está tocando e a fila; sem nada disso, o histórico, com confirmação."""
        count = len(self.state["history"])
        if confirmed:
            answer = self.ask("forget")
            if answer:
                self.selected = 0
                self.warn(f"falas apagadas: {answer['forgotten']}")
        elif self.state["current"] or self.state["queue"]:
            if self.ask("clear"):
                self.warn("fila limpa")
        elif count:
            self.confirm_until = time.monotonic() + 5
            self.warn(f"apagar as falas anteriores ({count})? x confirma", 5)
        else:
            self.warn("nada para limpar")

    def refresh(self):
        fresh = self.ask("status")
        if not fresh:
            return
        old, new = self.state["history"], fresh["history"]
        # a escolha acompanha a mesma fala quando chegam outras
        if self.selected and old and self.selected < len(old):
            chosen = old[-1 - self.selected]["id"]
            ids = [item["id"] for item in reversed(new)]
            self.selected = ids.index(chosen) if chosen in ids else max(0, len(ids) - 1)
        self.state = {**EMPTY, **fresh}  # um motor de versão anterior pode não mandar tudo

    def read_keys(self, timeout):
        if not select.select([sys.stdin], [], [], timeout)[0]:
            return []
        data = os.read(sys.stdin.fileno(), 64)
        if not data:
            self.running = False
        found = []
        while data:
            size = 3 if data[:2] in (b"\x1b[", b"\x1bO") else 1
            token, data = data[:size], data[size:]
            found.append(KEYS.get(token) or token.decode("ascii", "ignore").lower())
        return found

    def frame(self, size, now, elapsed):
        canvas = Canvas(*size)
        if size[0] < MIN_WIDTH or size[1] < MIN_HEIGHT:
            message = f"Preciso de {MIN_WIDTH}x{MIN_HEIGHT}; aqui tem {size[0]}x{size[1]}."
            canvas.text(0, 0, message[:size[0]], PINK, (0, 0, 0))
            return canvas
        background(canvas, int(now * 3) / 3)
        if self.intro and elapsed < WALK:
            draw_intro(canvas, elapsed)
        else:
            self.intro = False
            notice = self.notice if now < self.notice_until else ""
            draw_main(canvas, self.state, self.selected, notice, now)
        return canvas

    def loop(self):
        start, previous, full = time.monotonic(), None, truecolor()
        while self.running:
            began = time.monotonic()
            self.refresh()
            size = tuple(shutil.get_terminal_size())
            canvas = self.frame(size, began, began - start)
            if previous and (previous.width, previous.height) != size:
                previous = None
                sys.stdout.write("\x1b[0m\x1b[2J")
            changes = canvas.render(previous, full)
            sys.stdout.write(f"\x1b[?2026h{changes}\x1b[?2026l")
            sys.stdout.flush()
            previous = canvas
            for key in self.read_keys(max(0.001, 1 / FPS - (time.monotonic() - began))):
                if self.intro and key != "q":
                    self.intro = False
                else:
                    self.press(key)


def open_screen(intro=True):
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise EdithError("a tela precisa de um terminal; para falar, use: edith fala \"texto\"")
    saved = termios.tcgetattr(sys.stdin)
    screen = Screen(intro)

    def stop(*_):
        screen.running = False

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGHUP, stop)
    try:
        tty.setcbreak(sys.stdin)
        sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        screen.loop()
    finally:
        try:
            sys.stdout.write("\x1b[0m\x1b[?25h\x1b[?1049l")
            sys.stdout.flush()
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, saved)
        except (OSError, termios.error):
            pass  # a janela do terminal foi fechada
    return 0
