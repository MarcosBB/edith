"""Motor da Edith: um processo em segundo plano com a fila, o som e o histórico."""
import fcntl
import json
import os
import socket
import threading
import time
import uuid

from . import audio, greetings, paths

KEEP = 100  # quantas falas ficam guardadas
MAX_VOLUME = 150  # em %; acima disso o som começa a distorcer
VOLUME_STEP = 10
IDLE_EXIT = 15 * 60  # sem nada para fazer e ninguém olhando, o motor se encerra


def save(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    temp.replace(path)


def load(path, default):
    try:
        return json.loads(path.read_text("utf-8"))
    except (OSError, ValueError):
        return default


class Engine:
    def __init__(self, speaker=None, synthesize=audio.synthesize):
        paths.prepare()
        self.speaker = speaker or audio.Speaker(paths.HOME)
        self.synthesize = synthesize
        self.changed = threading.Condition(threading.RLock())
        self.history = [
            item for item in load(paths.HISTORY, []) if (paths.AUDIO / f"{item['id']}.wav").exists()
        ]
        known = {f"{item['id']}.wav" for item in self.history}
        for stray in paths.AUDIO.iterdir():  # sobras de uma parada no meio da gravação
            if stray.name not in known:
                stray.unlink()
        settings = load(paths.SETTINGS, {})
        self.muted = bool(settings.get("muted"))
        self.paused = bool(settings.get("paused"))
        self.volume = min(MAX_VOLUME, max(0, int(settings.get("volume", 100))))
        self.speaker.gain = self.volume / 100
        self.queue = []  # cada pedido: {"ticket", "id", "text", "who", "at", "replay", "keep"}
        self.current = None
        self.position = 0.0
        self.duration = 0.0
        self.levels = []
        self.skipping = False
        self.greetings = load(paths.GREETINGS, {})  # cumprimentos que já saíram, para não repetir
        self.running = True
        self.touched = time.monotonic()
        self.finished = {}  # ticket -> "ok", "pulada" ou mensagem de erro

    # --- pedidos -----------------------------------------------------------

    def handle(self, request):
        action = request.get("cmd")
        method = getattr(self, f"do_{action}", None) if isinstance(action, str) else None
        if not method:
            return {"ok": False, "error": f"comando desconhecido: {action}"}
        with self.changed:
            self.touched = time.monotonic()
            answer = method(request)
            self.changed.notify_all()
        return {"ok": True, **answer} if "error" not in answer else {"ok": False, **answer}

    def do_say(self, request):
        text = str(request.get("text") or "").strip()
        if not text:
            return {"error": "texto vazio"}
        item = {
            "id": uuid.uuid4().hex[:8], "text": text,
            "who": str(request.get("who") or "claude"), "at": time.time(),
        }
        return self.enqueue(item, replay=False)

    def do_greet(self, request):
        """Um cumprimento para testar a voz; não entra no histórico."""
        text = greetings.pick(self.greetings)
        save(paths.GREETINGS, self.greetings)
        item = {"id": uuid.uuid4().hex[:8], "text": text, "who": "edith", "at": time.time()}
        return self.enqueue(item, replay=False, keep=False)

    def do_replay(self, request):
        if not self.history:
            return {"error": "ainda não há falas guardadas"}
        wanted = request.get("id")
        if wanted is None:
            back = int(request.get("back") or 1)
            if not 1 <= back <= len(self.history):
                return {"error": f"só há {len(self.history)} falas guardadas"}
            item = self.history[-back]
        else:
            item = next((i for i in self.history if i["id"] == wanted), None)
            if not item:
                return {"error": f"não achei a fala {wanted}"}
        return self.enqueue(item, replay=True)

    def enqueue(self, item, replay, keep=True):
        ticket = uuid.uuid4().hex
        self.queue.append({**item, "ticket": ticket, "replay": replay, "keep": keep})
        return {"id": item["id"], "ticket": ticket, "muted": self.muted, "paused": self.paused}

    def do_mute(self, request):
        return self.switch("muted", request)

    def do_pause(self, request):
        return self.switch("paused", request)

    def switch(self, name, request):
        value = request.get("on")
        setattr(self, name, (not getattr(self, name)) if value is None else bool(value))
        self.save_settings()
        return {name: getattr(self, name)}

    def save_settings(self):
        save(paths.SETTINGS, {"muted": self.muted, "paused": self.paused, "volume": self.volume})

    def do_volume(self, request):
        """`to` define o volume em %; `by` soma ao atual."""
        wanted = request["to"] if request.get("to") is not None else self.volume + (request.get("by") or 0)
        wanted = min(MAX_VOLUME, max(0, int(wanted)))
        if wanted != self.volume:
            self.volume = wanted
            self.speaker.gain = wanted / 100
            self.save_settings()
            if self.speaker.active:
                self.speaker.silence()  # o `play` recomeça deste ponto, já no volume novo
        return {"volume": self.volume}

    def do_skip(self, request):
        self.skipping = self.current is not None
        return {"skipped": self.skipping}

    def do_clear(self, request):
        count = len(self.queue)
        for item in self.queue:
            self.finish(item, "pulada")
        self.queue.clear()
        self.skipping = self.current is not None
        return {"cleared": count + self.skipping}

    def do_forget(self, request):
        """Apaga o histórico e os áudios, menos os que ainda estão tocando ou na fila."""
        busy = {item["id"] for item in self.queue}
        if self.current:
            busy.add(self.current["id"])
        gone = [item for item in self.history if item["id"] not in busy]
        self.history = [item for item in self.history if item["id"] in busy]
        save(paths.HISTORY, self.history)
        for item in gone:
            (paths.AUDIO / f"{item['id']}.wav").unlink(missing_ok=True)
        return {"forgotten": len(gone)}

    def do_status(self, request):
        step = int(self.position / audio.STEP)
        level = self.levels[step] if step < len(self.levels) else 0
        current = self.current and {
            **self.current, "position": self.position, "duration": self.duration,
            "ready": self.duration > 0, "level": 0 if self.paused else level,
            "levels": self.levels,
        }
        return {
            "muted": self.muted, "paused": self.paused, "volume": self.volume, "current": current,
            "queue": list(self.queue), "history": self.history[-KEEP:],
        }

    def do_ticket(self, request):
        return {"result": self.finished.get(request.get("ticket"))}

    def do_quit(self, request):
        self.running = False
        paths.SOCKET.unlink(missing_ok=True)  # quem chegar agora já liga um motor novo
        return {}

    # --- reprodução --------------------------------------------------------

    def finish(self, item, result):
        self.finished[item["ticket"]] = result
        while len(self.finished) > 500:
            self.finished.pop(next(iter(self.finished)))

    def remember(self, item):
        self.history.append({k: item[k] for k in ("id", "text", "who", "at")})
        for old in self.history[:-KEEP]:
            if not any(q["id"] == old["id"] for q in self.queue):
                (paths.AUDIO / f"{old['id']}.wav").unlink(missing_ok=True)
        self.history = self.history[-KEEP:]
        save(paths.HISTORY, self.history)

    def work(self):
        """Laço principal: pega um pedido por vez e toca até o fim."""
        while self.running:
            with self.changed:
                if not self.queue:
                    self.speaker.release()
                    if time.monotonic() - self.touched > IDLE_EXIT:
                        self.running = False
                    self.changed.wait(1)
                    continue
                item = self.current = self.queue.pop(0)
                self.position, self.duration, self.levels = 0.0, 0.0, []
                self.skipping = False
            try:
                result = self.perform(item)
            except Exception as error:  # um pedido ruim não derruba o motor
                print(f"erro na fala {item['id']}: {error}", flush=True)
                result = f"erro: {error}"
            with self.changed:
                self.speaker.silence()
                if not item["keep"]:
                    (paths.AUDIO / f"{item['id']}.wav").unlink(missing_ok=True)
                self.current = None
                self.skipping = False
                self.touched = time.monotonic()
                self.finish(item, result)
        self.speaker.release()

    def perform(self, item):
        path = paths.AUDIO / f"{item['id']}.wav"
        if not item["replay"]:
            self.synthesize(item["text"], path)
            if item["keep"]:
                with self.changed:
                    self.remember(item)
        duration, levels = audio.analyze(path)
        with self.changed:
            self.duration, self.levels = duration, levels
        return self.play(path, duration)

    def play(self, path, duration):
        """O relógio anda também no mudo; tirar do mudo liga o som no ponto certo."""
        last = time.monotonic()
        while self.running:
            with self.changed:
                if self.skipping:
                    return "pulada"
                now = time.monotonic()
                if self.paused:
                    self.speaker.release()
                elif self.muted:
                    self.speaker.release()
                    self.position += now - last
                elif self.speaker.active:
                    self.position += now - last
                elif self.position >= duration - 0.15:
                    return "ok"
                elif self.speaker.process:
                    code = self.speaker.process.returncode
                    if code:
                        raise RuntimeError(f"afplay saiu com código {code}")
                    return "ok"
                elif self.speaker.acquire():
                    self.speaker.play(path, self.position)
                    now = time.monotonic()
                last = now
                if self.muted and self.position >= duration:
                    return "ok"
                self.changed.wait(0.03 if not self.paused else 0.5)
        return "encerrada"

    # --- servidor ----------------------------------------------------------

    def serve(self):
        paths.SOCKET.unlink(missing_ok=True)
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
            server.bind(str(paths.SOCKET))
            os.chmod(paths.SOCKET, 0o600)
            server.listen(16)
            server.settimeout(0.5)
            worker = threading.Thread(target=self.work)
            worker.start()
            try:
                while self.running:
                    try:
                        client, _ = server.accept()
                    except socket.timeout:
                        continue
                    threading.Thread(target=self.attend, args=(client,), daemon=True).start()
            finally:
                self.running = False
                with self.changed:
                    self.changed.notify_all()
                worker.join()
                paths.SOCKET.unlink(missing_ok=True)

    def attend(self, client):
        client.settimeout(None)
        with client, client.makefile("rw", encoding="utf-8") as stream:
            try:
                for line in stream:
                    try:
                        request = json.loads(line)
                        answer = self.handle(request)
                    except (ValueError, TypeError, AttributeError) as error:
                        answer = {"ok": False, "error": f"pedido inválido: {error}"}
                    stream.write(json.dumps(answer, ensure_ascii=False) + "\n")
                    stream.flush()
            except OSError:
                pass  # o cliente foi embora


def main():
    paths.prepare()
    lock = open(paths.LOCK, "w")
    deadline = time.monotonic() + 3  # o motor anterior pode estar terminando de fechar
    while True:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except OSError:
            if time.monotonic() > deadline:
                return  # já existe um motor rodando
            time.sleep(0.05)
    Engine().serve()


if __name__ == "__main__":
    main()
