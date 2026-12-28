"""Testes sem som: o alto-falante é falso e a síntese grava um WAV simples."""
import os
import tempfile
import threading
import time
import unittest
import wave
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

os.environ["EDITH_HOME"] = tempfile.mkdtemp(prefix="edith-teste-", dir="/tmp")

from edith import audio, engine, greetings, paths, speech, tui  # noqa: E402
from edith.canvas import Canvas, background, clean  # noqa: E402


def write_wav(path, seconds=0.5):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(8000)
        out.writeframes(b"\x00\x10" * int(8000 * seconds))


class FakeSpeaker:
    """Finge tocar: guarda de que ponto cada reprodução começou."""

    def __init__(self):
        self.starts, self.process, self.until = [], None, 0

    def acquire(self):
        return True

    def play(self, path, offset):
        self.starts.append((path.stem, offset))
        self.process = mock.Mock(returncode=0)
        self.until = time.monotonic() + audio.analyze(path)[0] - offset

    @property
    def active(self):
        return self.process is not None and time.monotonic() < self.until

    def silence(self):
        self.process = None

    release = silence


class EngineTest(unittest.TestCase):
    def setUp(self):
        paths.prepare()
        for file in (paths.HISTORY, paths.SETTINGS, paths.GREETINGS, *paths.AUDIO.iterdir()):
            file.unlink(missing_ok=True)
        self.start()

    def tearDown(self):
        self.stop()

    def start(self, seconds=0.5):
        self.speaker = FakeSpeaker()
        self.engine = engine.Engine(self.speaker, lambda text, path: write_wav(path, seconds))
        self.thread = threading.Thread(target=self.engine.work)
        self.thread.start()

    def stop(self):
        self.engine.handle({"cmd": "quit"})
        self.thread.join(3)
        self.assertFalse(self.thread.is_alive())

    def ask(self, cmd, **fields):
        answer = self.engine.handle({"cmd": cmd, **fields})
        self.assertTrue(answer["ok"], answer)
        return answer

    def until(self, check, limit=4):
        end = time.monotonic() + limit
        while time.monotonic() < end:
            if check():
                return
            time.sleep(0.01)
        self.fail("demorou demais")

    def result(self, answer):
        return self.ask("ticket", ticket=answer["ticket"])["result"]

    def test_plays_in_order_and_remembers(self):
        first, second = self.ask("say", text="um"), self.ask("say", text="dois")
        self.until(lambda: self.result(second))
        self.assertEqual(self.result(first), "ok")
        self.assertEqual([s[0] for s in self.speaker.starts], [first["id"], second["id"]])
        self.assertEqual([i["text"] for i in self.ask("status")["history"]], ["um", "dois"])

    def test_pause_resumes_from_same_point(self):
        answer = self.ask("say", text="um")
        self.until(lambda: self.engine.position > 0.15)
        self.ask("pause", on=True)
        self.until(lambda: self.speaker.process is None)
        stopped = self.engine.position
        time.sleep(0.6)
        self.assertEqual(self.engine.position, stopped)
        self.assertIsNone(self.result(answer))
        self.ask("pause", on=False)
        self.until(lambda: self.result(answer))
        self.assertAlmostEqual(self.speaker.starts[1][1], stopped, places=3)

    def test_mute_keeps_going_without_sound(self):
        self.ask("mute", on=True)
        answer = self.ask("say", text="um")
        self.until(lambda: self.result(answer))
        self.assertEqual(self.result(answer), "ok")
        self.assertEqual(self.speaker.starts, [])
        self.assertEqual(len(self.ask("status")["history"]), 1)

    def test_unmute_midway_starts_at_current_point(self):
        self.ask("mute", on=True)
        self.ask("say", text="um")
        self.until(lambda: self.engine.position > 0.15)
        self.ask("mute", on=False)
        self.until(lambda: self.speaker.starts)
        self.assertGreater(self.speaker.starts[0][1], 0.14)

    def test_volume_changes_midway_and_survives_restart(self):
        answer = self.ask("say", text="um")
        self.until(lambda: self.engine.position > 0.15)
        self.assertEqual(self.ask("volume", by=-10)["volume"], 90)
        self.until(lambda: len(self.speaker.starts) == 2)
        self.assertGreater(self.speaker.starts[1][1], 0.15)  # segue do mesmo ponto
        self.assertEqual(self.speaker.gain, 0.9)
        self.until(lambda: self.result(answer))
        self.assertEqual(self.ask("volume", by=999)["volume"], engine.MAX_VOLUME)
        self.assertEqual(self.ask("volume", to=0)["volume"], 0)
        self.assertEqual(self.ask("volume", to=70)["volume"], 70)
        self.stop()
        self.start()
        self.assertEqual((self.ask("status")["volume"], self.speaker.gain), (70, 0.7))

    def test_replay_does_not_duplicate_history(self):
        first, second = self.ask("say", text="um"), self.ask("say", text="dois")
        self.until(lambda: self.result(second))
        by_id = self.ask("replay", id=first["id"])
        by_position = self.ask("replay", back=1)
        self.until(lambda: self.result(by_position))
        self.assertEqual(self.result(by_id), "ok")
        self.assertEqual([s[0] for s in self.speaker.starts[2:]], [first["id"], second["id"]])
        self.assertEqual(len(self.ask("status")["history"]), 2)

    def test_skip_and_clear(self):
        first, second, third = (self.ask("say", text=t) for t in ("um", "dois", "três"))
        self.until(lambda: self.speaker.active)
        self.ask("skip")
        self.until(lambda: self.result(first) == "pulada")
        self.until(lambda: self.speaker.active)
        self.ask("clear")
        self.until(lambda: self.result(second) == "pulada")
        self.assertEqual(self.result(third), "pulada")

    def test_forget_keeps_what_is_in_use(self):
        first, second = self.ask("say", text="um"), self.ask("say", text="dois")
        self.until(lambda: self.result(second))
        self.ask("pause", on=True)
        self.ask("replay", id=second["id"])
        self.until(lambda: self.ask("status")["current"])
        self.assertEqual(self.ask("forget")["forgotten"], 1)
        self.assertEqual({p.stem for p in paths.AUDIO.iterdir()}, {second["id"]})
        self.assertFalse(self.engine.handle({"cmd": "replay", "id": first["id"]})["ok"])
        self.assertEqual(self.ask("clear")["cleared"], 1)
        self.until(lambda: not self.ask("status")["current"])
        self.assertEqual(self.ask("forget")["forgotten"], 1)
        self.assertEqual(engine.load(paths.HISTORY, None), [])

    def test_greeting_leaves_no_trace(self):
        with mock.patch.object(engine.greetings, "PHRASES", ["{hello}!", "Oi!"]), \
                mock.patch.object(engine.greetings, "LORE", []), \
                mock.patch.object(engine.greetings, "SPECIAL", []):
            first = self.ask("greet")
            self.until(lambda: self.result(first))
            self.stop()
            self.start()  # o motor novo lembra o que já saiu
            second = self.ask("greet")
            self.assertEqual(len(set(self.engine.greetings["usual"])), 2)
        self.until(lambda: self.result(second))
        self.assertEqual(len(self.speaker.starts), 1)
        self.assertEqual(self.ask("status")["history"], [])
        self.assertEqual(list(paths.AUDIO.iterdir()), [])

    def test_failure_does_not_stop_the_queue(self):
        good = self.engine.synthesize
        self.engine.synthesize = mock.Mock(side_effect=RuntimeError("quebrou"))
        with mock.patch("builtins.print"):
            bad = self.ask("say", text="um")
            self.until(lambda: self.result(bad))
        self.assertIn("quebrou", self.result(bad))
        self.engine.synthesize = good
        after = self.ask("say", text="dois")
        self.until(lambda: self.result(after) == "ok")

    def test_state_survives_restart(self):
        answer = self.ask("say", text="um")
        self.until(lambda: self.result(answer))
        self.ask("mute", on=True)
        self.stop()
        self.start()
        self.assertTrue(self.ask("status")["muted"])
        self.assertEqual(self.ask("status")["history"][0]["text"], "um")

    def test_old_audio_is_dropped(self):
        self.ask("mute", on=True)
        with mock.patch.object(engine, "KEEP", 2):
            self.stop()
            self.start(seconds=0.05)
            answers = [self.ask("say", text=str(n)) for n in range(4)]
            self.until(lambda: self.result(answers[-1]))
        self.assertEqual(len(self.engine.history), 2)
        self.assertEqual({p.stem for p in paths.AUDIO.iterdir()}, {a["id"] for a in answers[2:]})

    def test_refuses_bad_requests(self):
        for request in ({"cmd": "say", "text": " "}, {"cmd": "nada"}, {}, {"cmd": "replay"},
                        {"cmd": "replay", "id": "zzz"}):
            self.assertFalse(self.engine.handle(request)["ok"], request)


class AudioTest(unittest.TestCase):
    def test_cut_keeps_the_rest(self):
        with tempfile.TemporaryDirectory() as folder:
            source, target = Path(folder) / "a.wav", Path(folder) / "b.wav"
            write_wav(source, 1)
            audio.cut(source, 0.25, target)
            self.assertAlmostEqual(audio.analyze(target)[0], 0.75, places=2)


class SpeechTest(unittest.TestCase):
    def test_words_are_replaced_whole_and_in_any_case(self):
        words = {"deploy": "deplói", "pull": "pul"}
        self.assertEqual(speech.pronounce("Deploy do pullover: PULL", words), "deplói do pullover: pul")
        self.assertEqual(speech.pronounce("[[slnc 9]] pull", words), "[[slnc 9]] pul")

    def test_bundled_list_is_used(self):
        self.assertGreater(len(speech.load_words()), 150)
        self.assertEqual(speech.prepare("O deploy acabou. Fim"), "O deplói acabou. [[slnc 450]] Fim")

    def test_siri_gets_clean_sentences(self):
        self.assertEqual(
            speech.sentences("Oi, tudo bem? [[slnc 900]] O deploy acabou.\n\nFim ..."),
            ["Oi, tudo bem?", "O deplói acabou.", "Fim ..."])

    def test_voice_prefers_best_quality(self):
        basic = "Eddy (Português (Brasil)) pt_BR    # Olá\nLuciana (Português (Brasil)) pt_BR    # Olá\n"
        self.assertEqual(speech.choose_voice(basic, "Luciana"), "Luciana (Português (Brasil))")
        self.assertEqual(
            speech.choose_voice(basic + "Luciana (Premium) pt_BR    # Olá", "Luciana"), "Luciana (Premium)")
        self.assertIsNone(speech.choose_voice(basic, "Samantha"))

    def test_falls_back_to_luciana_and_tries_siri_again_later(self):
        calls = []

        def run(command, **_):
            calls.append(command[0])
            if command[0] == "swift":
                raise speech.subprocess.CalledProcessError(1, command, stderr=b"sem voz")
            return mock.Mock(stdout="Luciana (Portugu\u00eas (Brasil)) pt_BR    # Ol\u00e1")

        with mock.patch.object(speech.subprocess, "run", run), mock.patch("builtins.print"), \
                mock.patch.object(speech, "retry_at", {}), mock.patch.dict(os.environ, EDITH_VOZ=""):
            speech.record("oi", Path("/tmp/x.wav"), 0.6)
            self.assertEqual(calls, ["xcode-select", "swift", "say", "say"])
            speech.record("oi", Path("/tmp/x.wav"), 0.6)
            self.assertEqual(calls.count("swift"), 1)  # ainda dentro do intervalo
            speech.retry_at.clear()
            speech.record("oi", Path("/tmp/x.wav"), 0.6)
            self.assertEqual(calls.count("swift"), 2)


class GreetingTest(unittest.TestCase):
    def test_friday_lines_only_on_friday(self):
        lines = [p for matches, phrases in greetings.SPECIAL for p in phrases if "sexta-feira" in p.lower()]
        self.assertGreater(len(lines), 3)
        self.assertFalse([p for p in greetings.PHRASES if "sexta" in p.lower()])
        for day in range(365):
            now = datetime(2027, 1, 1, 18) + timedelta(days=day)
            if now.weekday() != greetings.FRIDAY:
                self.assertFalse(set(greetings.specials(now)) & set(lines), now)

    def test_no_line_is_repeated(self):
        lines = greetings.PHRASES + greetings.LORE + [p for _, phrases in greetings.SPECIAL for p in phrases]
        self.assertEqual(len(lines), len(set(lines)))

    def test_every_special_line_has_its_moment(self):
        moments = (datetime(2026, 1, 1) + timedelta(hours=h) for h in range(24 * 365))
        seen = {phrase for now in moments for phrase in greetings.specials(now)}
        self.assertEqual(seen, {p for _, phrases in greetings.SPECIAL for p in phrases})

    def test_hour_and_date_limits(self):
        def says(piece, *when):
            return any(piece in p for p in greetings.specials(datetime(*when)))

        self.assertTrue(says("madrugada", 2027, 3, 2, 4, 59))
        self.assertFalse(says("madrugada", 2027, 3, 2, 5))
        self.assertTrue(says("Natal!", 2027, 12, 25, 10))
        self.assertFalse(says("Natal!", 2027, 12, 26, 10))
        self.assertTrue(says("último dia do mês", 2028, 2, 29, 10))
        self.assertTrue(says("treze", 2026, 11, 13, 10))

    def test_pick_goes_through_every_line_before_repeating(self):
        now, heard, usual = datetime(2027, 3, 5, 18), {}, greetings.PHRASES + greetings.LORE
        special = greetings.specials(now)
        self.assertTrue(special)
        texts = [greetings.pick(heard, now) for _ in range(len(usual) + len(special))]
        self.assertEqual(len(set(texts)), len(texts))
        self.assertFalse([t for t in texts if "{" in t])
        for _ in range(500):  # nas voltas seguintes, as recentes demoram a voltar
            text = greetings.pick(heard, now)
            self.assertNotIn(text, texts[-10:])
            texts.append(text)

    def test_special_lines_return_the_next_day(self):
        heard = {}
        with mock.patch.object(greetings, "SPECIAL_CHANCE", 1):
            for day in (5, 12):
                now = datetime(2027, 3, day, 18)
                said = {greetings.pick(heard, now) for _ in greetings.specials(now)}
                self.assertEqual(said, {p.format(hello="Boa noite") for p in greetings.specials(now)})


class ScreenTest(unittest.TestCase):
    def test_clean_removes_escapes_and_wide_characters(self):
        self.assertEqual(clean("olá\x1b[2J\n mundo 🎉"), "olá[2J mundo ")

    def test_every_frame_draws_at_any_size(self):
        item = {"id": "a", "text": "palavra " * 80, "who": "claude", "at": 0}
        current = {**item, "position": 2, "duration": 5, "ready": True, "level": 0.9, "levels": [0.5] * 100}
        states = [tui.EMPTY, {**tui.EMPTY, "current": current, "history": [item] * 40, "queue": [item]},
                  {**tui.EMPTY, "current": {**current, "ready": False, "levels": [], "duration": 0}, "muted": True},
                  {**tui.EMPTY, "paused": True}, {**tui.EMPTY, "paused": True, "muted": True, "current": current}]
        for size in ((10, 3), (72, 23), (80, 24), (200, 60)):
            screen = tui.Screen()
            for step in range(0, 90, 3):
                self.assertEqual(screen.frame(size, step / 10, step / 10).width, size[0])
            for state in states:
                screen.state, screen.selected = state, max(0, len(state["history"]) - 1)
                screen.frame(size, 100, 100)

    def test_x_clears_queue_first_and_confirms_before_erasing(self):
        item = {"id": "a", "text": "um", "who": "claude", "at": 0}
        idle = {**tui.EMPTY, "history": [item]}
        screen, asked = tui.Screen(), []
        screen.ask = lambda cmd, **_: asked.append(cmd) or {"forgotten": 1}
        screen.state = {**idle, "queue": [item]}
        screen.press("x")
        self.assertEqual(asked, ["clear"])
        screen.state = idle
        screen.press("x")
        screen.press("down")  # outra tecla desiste
        screen.press("x")
        self.assertEqual(asked, ["clear"])
        screen.press("x")
        self.assertEqual(asked, ["clear", "forget"])

    def test_footer_fits_the_smallest_screen(self):
        for paused in (False, True):
            for muted in (False, True):
                screen = tui.Screen(False)
                screen.state = {**tui.EMPTY, "paused": paused, "muted": muted}
                keys = "".join(c[0] for c in screen.frame((tui.MIN_WIDTH, tui.MIN_HEIGHT), 1, 1).cells[-1])
                self.assertIn("q sair", keys)

    def test_accepts_an_older_engine(self):
        screen = tui.Screen(False)
        screen.ask = lambda cmd: {k: v for k, v in tui.EMPTY.items() if k != "volume"}
        screen.refresh()
        screen.frame((80, 24), 1, 1)

    def test_volume_keys(self):
        screen, asked = tui.Screen(), []
        screen.ask = lambda cmd, **fields: asked.append((cmd, fields["by"]))
        for key in "+=-_":
            screen.press(key)
        self.assertEqual(asked, [("volume", 10), ("volume", 10), ("volume", -10), ("volume", -10)])

    def test_render_only_sends_changes(self):
        first, second = Canvas(20, 5), Canvas(20, 5)
        background(first, 0)
        background(second, 0)
        self.assertEqual(second.render(first), "")
        second.pixel(3, 4, (1, 2, 3))
        self.assertLess(len(second.render(first)), 60)


if __name__ == "__main__":
    unittest.main()
