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

installed, recheck = set(), {}  # o que já se sabe das vozes da Siri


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
    text = re.sub(r"(?<=[.!?:;])\s+", " [[slnc 450]] ", text.strip())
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


def render(voice):
    """Áudio de uma palavra curta, só para comparar vozes; não toca nada."""
    with tempfile.TemporaryDirectory(prefix="edith-voz-") as folder:
        path = Path(folder) / "voz.wav"
        subprocess.run(
            ["say", "-v", voice, "-o", str(path), "--data-format=LEI16@22050", "oi"],
            capture_output=True, timeout=20,
        )
        return path.read_bytes() if path.exists() else b""


def siri_installed(voice):
    """O `say` não lista as vozes da Siri e, sem a voz, usa outra calado.

    Por isso a comparação com um nome que não existe: áudio igual quer dizer voz ausente.
    """
    if voice in installed:
        return True
    if time.monotonic() < recheck.get(voice, 0):
        return False
    if render(voice) != render(SIRI_PREFIX + "Inexistente"):
        installed.add(voice)
        return True
    recheck[voice] = time.monotonic() + 60  # pode ser baixada com o motor ligado
    return False


def voice_options():
    """Argumentos de voz do `say`: EDITH_VOZ, senão a Sandra da Siri, senão a Luciana."""
    wanted = os.environ.get("EDITH_VOZ") or SIRI_VOICE
    if wanted.startswith(SIRI_PREFIX):
        if siri_installed(wanted):
            return ["-v", wanted]
        wanted = VOICE
    listing = subprocess.run(["say", "-v", "?"], capture_output=True, text=True).stdout
    voice = choose_voice(listing, wanted)
    return ["-v", voice] if voice else []
