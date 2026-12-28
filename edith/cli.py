"""Linha de comando da Edith."""
import argparse
import shutil
import sys
import time
from pathlib import Path

from . import paths
from .client import Client, EdithError
from .engine import VOLUME_STEP


def build_parser():
    parser = argparse.ArgumentParser(
        prog="edith", description="Interface de voz 8-bit. Sem comando, abre a tela.",
    )
    sub = parser.add_subparsers(dest="command", metavar="comando")

    screen = sub.add_parser("tela", help="abre a tela (padrão)")
    screen.add_argument("--sem-intro", action="store_true", help="pula a entrada de paraquedas")

    say = sub.add_parser("fala", help="pede uma fala e volta na hora")
    say.add_argument("text", nargs="?", help="o texto; sem ele, lê da entrada padrão")
    say.add_argument("--de", default="claude", help="quem está pedindo (padrão: claude)")
    say.add_argument("--esperar", action="store_true", help="só volta quando a fala acabar")

    say.add_argument("-o", dest="output", type=Path, metavar="arquivo.wav", help="também guarda o áudio neste arquivo")

    replay = sub.add_parser("replay", help="toca de novo uma fala anterior")
    replay.add_argument("which", nargs="?", default="1", help="id, ou 1 para a última, 2 para a penúltima...")
    replay.add_argument("--esperar", action="store_true", help="só volta quando a fala acabar")

    sub.add_parser("limpa", help="pula a atual e esvazia a fila")
    greet = sub.add_parser("oi", help="ela te cumprimenta, para testar a voz; não fica no histórico")
    greet.add_argument("--esperar", action="store_true", help="só volta quando a fala acabar")
    history = sub.add_parser("historico", help="lista as falas guardadas")
    history.add_argument("-n", type=int, default=10, help="quantas mostrar (padrão: 10)")

    volume = sub.add_parser("volume", help="mostra ou muda o volume (0 a 150)")
    volume.add_argument("value", nargs="?", metavar="valor", help="ex.: 80, + ou - (de 10 em 10), +25, -25")

    for name, text in (
        ("mudo", "tira o som; as falas seguem em texto"), ("som", "volta o som"),
        ("pausa", "para no ponto atual"), ("continua", "retoma de onde parou"),
        ("pula", "pula a fala atual"), ("esquece", "apaga as falas guardadas"),
        ("status", "mostra como ela está"), ("desliga", "encerra o motor"),
    ):
        sub.add_parser(name, help=text)
    return parser


def wait_for(client, ticket):
    while True:
        result = client.ask("ticket", ticket=ticket)["result"]
        if result:
            if result.startswith("erro"):
                raise EdithError(result)
            return
        time.sleep(0.2)


def save_audio(client, answer, target):
    """Copia o áudio assim que ele é gravado, sem esperar a fala acabar."""
    source = paths.AUDIO / f"{answer['id']}.wav"
    while not source.exists():
        result = client.ask("ticket", ticket=answer["ticket"])["result"]
        if result and not source.exists():
            raise EdithError(result if result.startswith("erro") else "a fala foi cancelada antes de ser gravada")
        time.sleep(0.1)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)


def requested(client, answer, wait):
    notes = [n for n, on in (("no mudo", answer["muted"]), ("pausada", answer["paused"])) if on]
    print(answer["id"] + (f" (Edith {' e '.join(notes)})" if notes else ""))
    if wait:
        wait_for(client, answer["ticket"])


def change_volume(client, value):
    if value is None:
        return client.ask("volume")["volume"]
    if value in ("+", "-"):
        value += str(VOLUME_STEP)
    try:
        number = int(value.rstrip("%"))
    except ValueError:
        raise EdithError("use um número de 0 a 150, + ou -") from None
    return client.ask("volume", **{"by" if value[0] in "+-" else "to": number})["volume"]


def run(args):
    command = args.command or "tela"
    if command == "tela":
        from .tui import open_screen
        return open_screen(intro=not getattr(args, "sem_intro", False))
    if command in ("status", "desliga"):
        try:
            client = Client(start=False)
        except EdithError as error:
            print(error)
            return 0
    else:
        client = Client()

    if command == "fala":
        text = args.text if args.text is not None else sys.stdin.read()
        if args.output and args.output.suffix.lower() != ".wav":
            raise EdithError("o arquivo do -o precisa terminar em .wav")
        answer = client.ask("say", text=text, who=args.de)
        requested(client, answer, wait=False)
        if args.output:
            save_audio(client, answer, args.output)
        if args.esperar:
            wait_for(client, answer["ticket"])
    elif command == "oi":
        requested(client, client.ask("greet"), args.esperar)
    elif command == "replay":
        # ids têm 8 caracteres; número curto é posição de trás para a frente
        short = args.which.isdigit() and len(args.which) < 8
        target = {"back": int(args.which)} if short else {"id": args.which}
        requested(client, client.ask("replay", **target), args.esperar)
    elif command == "historico":
        items = client.ask("status")["history"]
        for back, item in reversed(list(enumerate(reversed(items), 1))[:max(0, args.n)]):
            when = time.strftime("%d/%m %H:%M", time.localtime(item["at"]))
            print(f"{back:>3}  {item['id']}  {when}  {item['who']}: {' '.join(item['text'].split())}")
    elif command in ("mudo", "som"):
        client.ask("mute", on=command == "mudo")
    elif command in ("pausa", "continua"):
        client.ask("pause", on=command == "pausa")
    elif command == "volume":
        print(f"volume: {change_volume(client, args.value)}%")
    elif command == "pula":
        client.ask("skip")
    elif command == "limpa":
        client.ask("clear")
    elif command == "esquece":
        print(f"falas apagadas: {client.ask('forget')['forgotten']}")
    elif command == "desliga":
        client.ask("quit")
    elif command == "status":
        state = client.ask("status")
        print(f"som: {'mudo' if state['muted'] else 'ligado'}")
        print(f"volume: {state.get('volume', 100)}%")
        print(f"pausa: {'sim' if state['paused'] else 'não'}")
        print(f"falando: {state['current']['text'] if state['current'] else '-'}")
        print(f"na fila: {len(state['queue'])}")
    return 0


def main(argv=None):
    try:
        return run(build_parser().parse_args(argv))
    except EdithError as error:
        print(f"edith: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
