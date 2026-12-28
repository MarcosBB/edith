"""Cumprimentos para testar a voz. Alguns têm termos em inglês, para testar as pronúncias."""
import random
import time

PHRASES = [
    "{hello}! Eu sou a Edith. Está me ouvindo bem?",
    "{hello}! O Visão me mandou aqui. Brincadeira, foi o Claude.",
    "Oi! Testando, um, dois, três. Som na caixa!",
    "Oi, oi! Pousei agora mesmo. O paraquedas ficou meio amassado.",
    "{hello}! Se você está me ouvindo, o teste passou.",
    "Olá! Tudo pronto por aqui. Quando o Claude tiver novidade, eu aviso.",
    "{hello}! O deploy pode esperar. Já bebeu água hoje?",
    "Oi! Vim conferir o seu backend, o seu frontend e, principalmente, o seu café.",
    "{hello}! Nenhum bug foi ferido durante este teste de voz.",
    "Oi! Review feita, commit no lugar e óculos limpos. Pode mandar!",
]


def hello(hour):
    return "Bom dia" if 5 <= hour < 12 else "Boa tarde" if 12 <= hour < 18 else "Boa noite"


def pick(previous=None):
    """Sorteia uma frase diferente da anterior; devolve (frase, texto pronto)."""
    phrase = random.choice([p for p in PHRASES if p != previous])
    return phrase, phrase.format(hello=hello(time.localtime().tm_hour))
