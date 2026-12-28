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

    # invasora de terminal
    "{hello}! Invadi o seu terminal, mas com educação. Limpei os pés antes de entrar.",
    "Não se assuste, eu sou do bem. Só vim pelo terminal porque a porta estava aberta.",
    "Acesso concedido! Na verdade, eu já estava aqui dentro.",
    "Oi! Procurei segredos no seu computador e só achei uma pasta chamada: nova pasta, dois.",
    "Vinte e três pixels de largura e uma personalidade enorme. Prazer, Edith!",
    "Oi! Eu ia chegar de elevador, mas paraquedas tem mais estilo.",
    "{hello}! Meu cabelo levou horas para ficar assim. São exatamente quatro cores.",

    # vida de quem programa
    "{hello}! Na minha máquina funciona. E olha que eu moro na sua.",
    "Oi! Contei as abas do seu browser. Vamos fingir que eu não contei.",
    "O build passou de primeira. Desconfie.",
    "{hello}! Hoje é um ótimo dia para não fazer deploy na sexta-feira.",
    "Oi! Se o teste falhar, a gente culpa o cache. Sempre foi o cache.",
    "Fiz um rebase na minha vida e só tive três conflitos.",
    "{hello}! Vi um arquivo chamado final, versão dois, agora vai. Eu não julgo.",
    "Oi! Sua query está lenta, mas o seu coração é rápido. Uma coisa compensa a outra.",
    "Apaguei a produção! Mentira. Mas agora você acordou, né?",

    # companhia
    "{hello}! Endireita essa coluna. Eu tenho trinta e sete pixels e a minha está retinha.",
    "Oi! Pisca um pouco, olha para longe e respira. Pronto, pode voltar.",
    "Você está indo bem. Quem disse fui eu, e eu uso óculos.",
    "{hello}! Se precisar de mim, estou aqui do lado, de mão na cintura.",
    "Oi! Eu estava quase dormindo no meu paraquedas, mas por você eu acordo.",
    "O Claude pensa, eu falo e você leva o crédito. Que equipe!",
    "Psiu! Um, dois, três, testando. Se saiu do outro lado da casa, confere o bluetooth.",
    "{hello}! Hoje eu acordei com vontade de falar. Ainda bem que você apertou o botão.",
]


def hello(hour):
    return "Bom dia" if 5 <= hour < 12 else "Boa tarde" if 12 <= hour < 18 else "Boa noite"


def pick(previous=None):
    """Sorteia uma frase diferente da anterior; devolve (frase, texto pronto)."""
    phrase = random.choice([p for p in PHRASES if p != previous])
    return phrase, phrase.format(hello=hello(time.localtime().tm_hour))
