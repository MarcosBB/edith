"""Onde a Edith guarda as coisas. EDITH_HOME troca a pasta (usado nos testes)."""
import os
from pathlib import Path

HOME = Path(os.environ.get("EDITH_HOME") or Path.home() / ".local/share/edith")
AUDIO = HOME / "audios"
HISTORY = HOME / "historico.json"
SETTINGS = HOME / "estado.json"
GREETINGS = HOME / "cumprimentos.json"
SOCKET = HOME / "edith.sock"
LOCK = HOME / "motor.lock"
LOG = HOME / "motor.log"


def prepare():
    HOME.mkdir(parents=True, exist_ok=True, mode=0o700)
    AUDIO.mkdir(exist_ok=True, mode=0o700)
