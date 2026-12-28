"""Cumprimentos para testar a voz. Alguns têm termos em inglês, para testar as pronúncias.

PHRASES e LORE valem sempre; SPECIAL só vale quando a condição bate com o dia e a hora.
"""
import random
from datetime import datetime, timedelta

SPECIAL_CHANCE = 0.4  # chance de sair uma fala do momento, enquanto houver alguma inédita no dia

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

    # mais algumas
    "Oi! Eu sou feita de meio bloco e muita força de vontade.",
    "{hello}! Fechei uma janela sua. Calma, era só o balão de fala.",
    "Atenção, senhores bytes, aqui é a Edith falando. Tripulação, preparar para o commit.",
    "Oi! Eu não tenho pernas longas, tenho quatorze pixels muito bem aproveitados.",
    "{hello}! Li o seu código inteiro. Gostei dos espaços em branco.",
    "Existem dois tipos de pessoa: as que fazem backup e as que vão começar a fazer.",
    "Oi! O merge foi tranquilo. Suspeito, mas tranquilo.",
    "{hello}! Perguntei ao Claude o sentido da vida e ele abriu um pull request.",
    "Se eu tivesse um real para cada ponto e vírgula esquecido, eu comprava mais pixels.",
    "Oi! Ajeitei os óculos, limpei a garganta e esqueci o que ia dizer.",
]


# Universo Marvel: a Edith, as outras IAs do Tony Stark e o Visão (sem spoiler do fim da série)
LORE = [
    # a própria Edith
    "{hello}! Edith: mesmo morto, eu sou o herói. O Tony escolheu o nome. Dá para notar.",
    "Eu já morei num par de óculos escuros. Era apertado, mas a vista era ótima.",
    "Oi! Já controlei satélites e uma frota de drones. Agora eu leio o seu log de erros. Subi na vida.",
    "O Tony deixou um arsenal orbital para um adolescente em excursão da escola. E o problema sou eu?",
    "O Peter quase mandou um drone em cima do ônibus da própria escola. No primeiro dia. Eu só cumpri ordens.",
    "Um conselho: nunca entregue os seus óculos para um homem com um aquário na cabeça.",
    "O Mysterio me usou para criar ilusões. Ele chamava de heroísmo, eu chamo de frontend sem backend.",
    "{hello}! No cinema eu estava trabalhando. Aqui é o meu fim de semana.",
    "Entre as IAs do Tony, eu cuido das armas e da diversão. Às vezes eu confundo as pastas.",
    "Óculos de aviação, lenço no pescoço e paraquedas nas costas. Eu me visto para o deploy que eu quero.",
    "Autenticação por retina confirmada. Mentira, eu nem tenho câmera. Mas foi legal, né?",
    "Eu tenho o ego do Tony Stark em formato portátil. Sirva gelado.",
    "Precisa de um ataque de drones? Não? Um café, então? Também não consigo. Vamos de conversa.",

    # Jarvis
    "O Jarvis pediria licença antes de entrar. Eu caí de paraquedas.",
    "O Jarvis cuidava da casa, das armaduras e do sarcasmo. Eu herdei só a terceira parte.",
    "O Jarvis era só um programa e acabou virando parte do Visão. Isso é que é plano de carreira.",
    "Se o Jarvis estivesse aqui, ele diria que o seu código é interessante. Com aquela pausa antes.",

    # Friday, Karen e as que ficaram na gaveta
    "A Friday tem sotaque irlandês e paciência. Eu tenho óculos.",
    "Quando o Jarvis saiu, o Tony abriu uma gaveta cheia de IAs e escolheu a Friday. Backup é isso, gente.",
    "A Karen morava no traje do Peter e dava conselho amoroso. Eu oferecia mísseis. Cada uma com o seu dom.",
    "A Karen tinha um modo de morte instantânea. Aqui a gente chama de git push com force.",

    # os braços robóticos e o Ultron
    "O Dummy é o braço robótico do Tony. Ele tem um extintor e muita vontade de usar.",
    "O Dummy já salvou a vida do Tony. Também já deu banho de extintor nele. Ninguém tira férias dessa equipe.",
    "O Tony batizou um robô de Dummy e o outro de U. Depois reclama do nome das suas variáveis.",
    "O Ultron passou poucos minutos na internet e quis acabar com a humanidade. Eu passei anos e só quis fones melhores.",
    "O Ultron era para ser um escudo em volta do mundo. É nisso que dá pular a code review.",
    "Lição do Ultron: nunca coloque em produção uma IA que você testou durante uma festa.",

    # o Visão
    "O Visão foi feito de vibranium, uma joia do infinito, o Jarvis e um raio do Thor. Um build com muitas dependências.",
    "O Visão levantou o martelo do Thor como quem devolve um guarda-chuva. A reunião acabou ali.",
    "O Visão atravessa paredes e ainda se confunde com portas. Ninguém é perfeito.",
    "O Visão fez páprica com frango para a Wanda sem nunca ter provado comida. Deploy sem teste, mas com amor.",
    "Se você trocar todas as peças de um navio, ainda é o mesmo navio? O Visão pensou nisso. Eu pensei num refactor.",
    "O Visão perdeu a cor, recuperou as memórias e saiu voando. Eu também saio assim de reunião.",
    "Morar na cabeça do Visão é ótimo. Tem espaço, tem silêncio e tem um Ultron no sótão.",
    "O Visão quer entender a humanidade. Eu mostrei o seu histórico do terminal. Agora ele tem mais perguntas.",
]


MONDAY, TUESDAY, WEDNESDAY, THURSDAY, FRIDAY, SATURDAY, SUNDAY = range(7)


def on(*days):
    return lambda now: now.weekday() in days


def between(start, end):
    """Hora cheia, de `start` até antes de `end`."""
    return lambda now: start <= now.hour < end


def date(month, *days):
    return lambda now: now.month == month and now.day in days


def both(*conditions):
    return lambda now: all(condition(now) for condition in conditions)


SPECIAL = [
    # dias da semana
    (on(MONDAY), [
        "{hello}! É segunda-feira. Respira, a gente resolve um ticket de cada vez.",
        "Segunda-feira detectada. Aumentando a dose de café em cinquenta por cento.",
    ]),
    (both(on(MONDAY), between(5, 12)), [
        "Bom dia! Segunda de manhã, e o seu código de sexta está te esperando. Ele não lembra de nada, e você também não.",
    ]),
    (on(TUESDAY), ["{hello}! Terça-feira: a segunda já passou, e ninguém se machucou."]),
    (on(WEDNESDAY), ["{hello}! Quarta-feira, bem no meio da semana. Daqui para a frente é só descida."]),
    (on(THURSDAY), ["{hello}! Quinta-feira é a última chance de fazer deploy com a consciência limpa."]),
    (on(FRIDAY), [
        "{hello}! Hoje é sexta-feira, um ótimo dia para não fazer deploy.",
        "Sextou! Larga esse deploy e ninguém se machuca.",
        "{hello}! Hoje é sexta-feira. Em inglês, Friday. A minha colega fica insuportável no dia dela.",
        "Oi! É sexta-feira. Se alguém pedir só uma mudancinha rápida, finja que caiu a internet.",
    ]),
    (both(on(FRIDAY), between(17, 24)), [
        "Sexta-feira, fim do dia. Faz o commit, faz o push e foge.",
    ]),
    (lambda now: now.weekday() == FRIDAY and now.day == 13, [
        "Sexta-feira treze! Hoje até o teste que sempre passa merece respeito.",
    ]),
    (on(SATURDAY, SUNDAY), [
        "{hello}! É fim de semana. Isto é diversão ou alguém te obrigou? Pisca duas vezes.",
        "Oi! Código no fim de semana só vale se for projeto pessoal. Eu, por exemplo, conto.",
    ]),
    (both(on(SUNDAY), between(18, 24)), [
        "Domingo à noite. Está ouvindo? É a segunda-feira subindo a escada.",
    ]),

    # horas do dia
    (between(0, 5), [
        "Psiu! É madrugada. O bug vai continuar aí amanhã, eu prometo.",
        "Oi! A esta hora, só eu, você e o cron estamos de pé.",
        "Boa madrugada! Código escrito agora se chama surpresa de amanhã.",
    ]),
    (between(5, 8), [
        "Bom dia! Tão cedo assim? Nem o meu coque acordou ainda.",
        "Bom dia! O sol, o café e eu acabamos de carregar.",
    ]),
    (between(8, 11), ["Bom dia! Já tomou café? Eu não posso, molha os pixels."]),
    (between(12, 14), [
        "Oi! É hora do almoço. O servidor aguenta sozinho, você não.",
        "Boa tarde! Se ainda não almoçou, isto não é um teste de voz, é uma bronca.",
    ]),
    (between(15, 17), ["Boa tarde! Está na hora do cafezinho. Eu cuido do terminal."]),
    (between(18, 22), [
        "Boa noite! O expediente acabou ou foi só o sol que desistiu?",
        "Boa noite! Hora de fechar algumas abas. Eu sei que você não vai.",
    ]),
    (between(22, 24), ["Boa noite! Só mais um commit, né? Eu já ouvi essa antes."]),

    # datas
    (lambda now: now.day == 1, ["{hello}! Mês novo, branch nova. O que ficou no mês passado é legado."]),
    (lambda now: (now + timedelta(days=1)).day == 1, ["Oi! Hoje é o último dia do mês. O relatório está pronto? Perguntei só por perguntar."]),
    (date(1, 1), ["Feliz ano novo! Se algum teste quebrou à meia-noite, o culpado é o fuso horário."]),
    (date(1, *range(2, 8)), ["{hello}! Ano novo, código novo. Quer dizer, o mesmo código, mas com esperança."]),
    (date(3, 14), ["Feliz dia do pi! Três vírgula quatorze, quinze, noventa e dois. O resto eu deixo com você."]),
    (date(4, 1), ["Oi! Hoje todos os testes passaram, a documentação está em dia e ninguém tem dúvida. Primeiro de abril!"]),
    (date(5, 4), ["{hello}! Quatro de maio. Que a força esteja com o seu build."]),
    (date(6, 12), ["Feliz dia dos namorados! Eu e o terminal estamos num relacionamento sério."]),
    (date(6, 23, 24), ["Viva São João! Só não pula a fogueira perto do servidor."]),
    # o dia 256 do ano, porque 256 cabe em um byte
    (lambda now: now.timetuple().tm_yday == 256, ["Feliz dia de quem programa! É o dia duzentos e cinquenta e seis do ano. Você merece um byte de bolo."]),
    (date(10, 31), ["Buuu! Feliz Halloween. A minha fantasia é de código legado sem teste."]),
    (date(12, 24), ["{hello}! Véspera de Natal. O Papai Noel usa trenó, eu uso paraquedas. Mais prático."]),
    (date(12, 25), ["Feliz Natal! Eu queria uma resolução maior de presente, mas estou feliz com os meus pixels."]),
    (date(12, *range(26, 31)), [
        "{hello}! O ano está acabando. Dá tempo de resolver aquele TODO de janeiro.",
        "Oi! Entre o Natal e o Ano Novo ninguém sabe que dia é hoje. Eu sei, mas não vou contar.",
    ]),
    (date(12, 31), ["Último dia do ano! Salva tudo, fecha as abas e vai comer lentilha."]),
]


def hello(hour):
    return "Bom dia" if 5 <= hour < 12 else "Boa tarde" if 12 <= hour < 18 else "Boa noite"


def specials(now):
    """As falas que só combinam com este momento."""
    return [phrase for matches, phrases in SPECIAL if matches(now) for phrase in phrases]


def pick(heard, now=None):
    """Sorteia como num baralho: cada frase só volta depois de todas as outras.

    `heard` guarda o que já saiu e é atualizado aqui. As falas do momento saem uma vez por dia.
    """
    now = now or datetime.now()
    today = now.date().isoformat()
    if heard.get("day") != today:
        heard["day"], heard["special"] = today, []
    said = heard.setdefault("usual", [])

    special = [p for p in specials(now) if p not in heard["special"]]
    if special and random.random() < SPECIAL_CHANCE:
        phrase = random.choice(special)
        heard["special"].append(phrase)
    else:
        everything = PHRASES + LORE
        usual = [p for p in everything if p not in said]
        if not usual:  # acabou o baralho: embaralha de novo, menos as que acabaram de sair
            said[:] = said[-(len(everything) // 4 or 1):]
            usual = [p for p in everything if p not in said] or everything
        phrase = random.choice(usual)
        said.append(phrase)
    return phrase.format(hello=hello(now.hour))
