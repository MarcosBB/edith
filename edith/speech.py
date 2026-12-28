"""Prepara a fala: escolhe a voz, troca as pronúncias e marca as pausas."""
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

SIRI_PREFIX = "com.apple.siri.natural."
SIRI_VOICE = SIRI_PREFIX + "Sandra"  # voz feminina brasileira da Siri, a mais natural
VOICE = "Luciana"  # usada enquanto a da Siri não estiver baixada
BETTER = ("premium", "aprimorada", "enhanced")  # versões melhores, se forem baixadas nos Ajustes
WORDS = Path(__file__).with_name("pronuncias.txt")
PAUSE = 0.45  # silêncio entre frases, em segundos
SIRI_SCRIPT = Path(__file__).with_name("siri.swift")

retry_at = {}  # voz da Siri que falhou -> quando tentar de novo


def load_words():
    lines = WORDS.read_text("utf-8").splitlines()
    pairs = (line.split("=", 1) for line in lines if "=" in line and not line.startswith("#"))
    return {word.strip().lower(): spoken.strip() for word, spoken in pairs}


def pronounce(text, words):
    if not words:
        return text
    options = "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True))
    # [[...]] são comandos do `say` (ex.: [[slnc 600]]) e ficam como estão
    pattern = re.compile(rf"\[\[.*?\]\]|(?<!\w)(?:{options})(?!\w)", re.IGNORECASE)
    return pattern.sub(lambda m: words.get(m[0].lower(), m[0]), text)


def add_pauses(text):
    """Silêncio depois de cada frase; sem isso o `say` emenda uma na outra."""
    text = re.sub(r"(?<=[.!?:;])\s+", f" [[slnc {int(PAUSE * 1000)}]] ", text.strip())
    return re.sub(r"(?<=,)\s+", " [[slnc 150]] ", text)


def prepare(text):
    """Lê a lista a cada fala, para uma correção valer sem reiniciar o motor."""
    return add_pauses(pronounce(text, load_words()))


def choose_voice(listing, wanted):
    """Nome da voz como o `say` lista, preferindo a melhor qualidade; None se não estiver instalada."""
    names = [m[1] for line in listing.splitlines() if (m := re.match(r"(.+?)\s+[a-z]{2,3}_\w+\s+#", line))]
    found = [n for n in names if n.lower().split(" (")[0] == wanted.lower().split(" (")[0]]
    better = [n for n in found if any(word in n.lower() for word in BETTER)]
    return next(iter(better or found), None)


def sentences(text):
    """Uma frase por linha, para as vozes da Siri, que não entendem os comandos [[...]] do `say`."""
    text = re.sub(r"\[\[.*?\]\]", " ", text)
    parts = (" ".join(part.split()) for part in re.split(r"(?<=[.!?:;])\s+|\n+", text))
    return [pronounce(part, load_words()) for part in parts if re.search(r"\w", part)]


def record_siri(voice, text, path, lead):
    """Grava com uma voz da Siri; False se ela não estiver no Mac ou não der para usar."""
    if time.monotonic() < retry_at.get(voice, 0):
        return False
    try:
        # sem as ferramentas da Apple, chamar o `swift` abriria um pedido de instalação
        subprocess.run(["xcode-select", "-p"], check=True, capture_output=True, timeout=5)
        with tempfile.TemporaryDirectory(prefix="edith-voz-") as folder:
            raw = Path(folder) / "voz.caf"
            subprocess.run(
                ["swift", str(SIRI_SCRIPT), voice, str(raw), str(lead), str(PAUSE)],
                input="\n".join(sentences(text)).encode(), check=True, capture_output=True, timeout=60,
            )
            subprocess.run(
                ["afconvert", "-f", "WAVE", "-d", "LEI16@22050", "-c", "1", str(raw), str(path)],
                check=True, capture_output=True, timeout=60,
            )
        return True
    except (OSError, subprocess.SubprocessError) as error:
        detail = (getattr(error, "stderr", None) or b"").decode(errors="replace").strip()
        print(f"sem a voz {voice}, uso a {VOICE}: {detail or error}", flush=True)
        retry_at[voice] = time.monotonic() + 60  # a voz pode ser baixada com o motor ligado
        return False


def record(text, path, lead):
    """Grava em WAV com EDITH_VOZ, senão a Sandra da Siri, senão a Luciana, senão a voz do Mac."""
    script = f"[[slnc {int(lead * 1000)}]] {prepare(text)}"
    wanted = os.environ.get("EDITH_VOZ") or SIRI_VOICE
    if wanted.startswith(SIRI_PREFIX):
        if record_siri(wanted, text, path, lead):
            return
        wanted = VOICE
    listing = subprocess.run(["say", "-v", "?"], capture_output=True, text=True).stdout
    voice = choose_voice(listing, wanted)
    subprocess.run(
        ["say", *(["-v", voice] if voice else []), "-o", str(path), "--data-format=LEI16@22050", "-f", "-"],
        input=script.encode(), check=True, capture_output=True, timeout=300,
    )
