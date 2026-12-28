"""Síntese com o `say` e reprodução com o `afplay`."""
import array
import fcntl
import os
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

LEAD = 0.6  # silêncio inicial, para a saída de som acordar sem cortar o começo
STEP = 0.05  # tamanho de cada passo da curva de volume, em segundos


def pronounce(text):
    """Usa as pronúncias do `fala`, se ele existir; senão devolve o texto como veio."""
    fala = shutil.which("fala") or str(Path.home() / ".local/bin/fala")
    try:
        done = subprocess.run(
            [fala, "--texto", "--", text], capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.TimeoutExpired):
        return text
    return done.stdout.strip() if done.returncode == 0 and done.stdout.strip() else text


def synthesize(text, path):
    """Grava o texto em WAV. O arquivo só aparece em `path` quando está completo."""
    partial = path.with_name(f"parcial-{path.name}")
    script = f"[[slnc {int(LEAD * 1000)}]] {pronounce(text)}"
    try:
        subprocess.run(
            ["say", "-o", str(partial), "--data-format=LEI16@22050", "-f", "-"],
            input=script.encode(), check=True, capture_output=True, timeout=300,
        )
        duration, _ = analyze(partial)
        if duration <= 0:
            raise RuntimeError("o say não gerou áudio")
        partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)


def analyze(path):
    """Devolve (duração, curva de volume de 0 a 1), que mexe a boca da Edith."""
    with wave.open(str(path)) as source:
        rate, channels = source.getframerate(), source.getnchannels()
        samples = array.array("h", source.readframes(source.getnframes()))
    if sys.byteorder == "big":
        samples.byteswap()
    size = max(1, int(rate * STEP) * channels)
    levels = []
    for start in range(0, len(samples), size):
        chunk = samples[start:start + size:4]
        levels.append((sum(s * s for s in chunk) / len(chunk)) ** 0.5)
    top = max(levels, default=0) or 1
    return len(samples) / channels / rate, [round(v / top, 2) for v in levels]


def cut(path, offset, target):
    """Copia o áudio a partir de `offset` segundos: é assim que a pausa retoma do ponto certo."""
    with wave.open(str(path)) as source, wave.open(str(target), "wb") as out:
        out.setparams(source.getparams())
        source.setpos(min(source.getnframes(), int(offset * source.getframerate())))
        out.writeframes(source.readframes(source.getnframes()))


class Speaker:
    """Um `afplay` por vez, dividindo a saída de som com o comando `fala`."""

    def __init__(self, folder, volume=None):
        self.temp = Path(folder) / "tocando.wav"
        # EDITH_VOLUME=0 permite testar o caminho inteiro sem fazer barulho
        self.volume = volume if volume is not None else os.environ.get("EDITH_VOLUME", "1")
        self.process = None
        self.lock = None

    def acquire(self):
        """Tenta pegar a saída de som. False se outra fala ainda está tocando."""
        if self.lock:
            return True
        lock = open(Path(tempfile.gettempdir()) / f"fala-{os.getuid()}.lock", "w")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            lock.close()
            return False
        if any(subprocess.run(["pgrep", "-xq", n]).returncode == 0 for n in ("say", "afplay")):
            lock.close()
            return False
        self.lock = lock
        return True

    def play(self, path, offset):
        self.silence()
        cut(path, offset, self.temp)
        self.process = subprocess.Popen(
            ["afplay", "-v", str(self.volume), str(self.temp)],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )

    @property
    def active(self):
        return self.process is not None and self.process.poll() is None

    def silence(self):
        if self.process:
            if self.process.poll() is None:
                self.process.terminate()
            self.process.wait()
            self.process = None

    def release(self):
        self.silence()
        if self.lock:
            self.lock.close()
            self.lock = None
