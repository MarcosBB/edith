"""Conversa com o motor, ligando-o se for preciso."""
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

from . import paths


class EdithError(Exception):
    pass


class Client:
    def __init__(self, start=True):
        self.stream = None
        if self.connect():
            return
        if not start:
            raise EdithError("a Edith não está rodando")
        launch()
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if self.connect():
                return
            time.sleep(0.05)
        raise EdithError(f"o motor não respondeu; veja {paths.LOG}")

    def connect(self):
        link = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        link.settimeout(10)
        try:
            link.connect(str(paths.SOCKET))
        except OSError:
            link.close()
            return False
        self.stream = link.makefile("rw", encoding="utf-8")
        link.close()  # o makefile mantém a conexão aberta
        return True

    def ask(self, cmd, **fields):
        try:
            self.stream.write(json.dumps({"cmd": cmd, **fields}, ensure_ascii=False) + "\n")
            self.stream.flush()
            line = self.stream.readline()
        except OSError as error:
            raise EdithError(f"perdi a conexão com o motor: {error}") from error
        if not line:
            raise EdithError("o motor foi encerrado")
        answer = json.loads(line)
        if not answer.pop("ok"):
            raise EdithError(answer["error"])
        return answer

    def close(self):
        try:
            self.stream.close()
        except OSError:
            pass


def launch():
    """Sessão própria: o motor continua vivo quando o terminal ou o Bash do Claude termina."""
    paths.prepare()
    with open(paths.LOG, "a") as log:
        subprocess.Popen(
            [sys.executable, "-m", "edith.engine"],
            cwd=Path(__file__).resolve().parent.parent, env=os.environ.copy(),
            stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True,
        )
