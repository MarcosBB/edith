"""Linha de comando da Edith."""
import argparse
import sys
import time

from .client import Client, EdithError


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

    replay = sub.add_parser("replay", help="toca de novo uma fala anterior")
    replay.add_argument("which", nargs="?", default="1", help="id, ou 1 para a última, 2 para a penúltima...")
    replay.add_argument("--esperar", action="store_true", help="só volta quando a fala acabar")

    sub.add_parser("limpa", help="pula a atual e esvazia a fila")
    greet = sub.add_parser("oi", help="ela te cumprimenta, para testar a voz; não fica no histórico")
    greet.add_argument("--esperar", action="store_true", help="só volta quando a fala acabar")
    history = sub.add_parser("historico", help="lista as falas guardadas")
    history.add_argument("-n", type=int, default=10, help="quantas mostrar (padrão: 10)")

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


def requested(client, answer, wait):
    notes = [n for n, on in (("no mudo", answer["muted"]), ("pausada", answer["paused"])) if on]
    print(answer["id"] + (f" (Edith {' e '.join(notes)})" if notes else ""))
    if wait:
        wait_for(client, answer["ticket"])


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
        requested(client, client.ask("say", text=text, who=args.de), args.esperar)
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
