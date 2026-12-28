# Edith

Interface de voz 8-bit no terminal. O Claude pede uma fala, a Edith fala.

![A Edith falando, com o texto num balão e as falas anteriores embaixo](docs/falando.png)

Projeto pessoal de fã, inspirado na bonequinha da agente Edith da série VisionQuest. Não tem ligação com a Marvel nem com a Disney.

## Instalar

Precisa de macOS e Python 3, sem outras dependências. O Xcode é opcional: só a voz da Siri usa.

```bash
git clone https://github.com/MarcosBB/edith.git
cd edith
./install.sh
```

O comando `edith` vai para `~/.local/bin`, que precisa estar no PATH.

## A tela

```bash
edith
```

| Ela chega de paraquedas | E se apresenta |
|---|---|
| ![A Edith descendo de paraquedas](docs/paraquedas.png) | ![A Edith acenando e se apresentando](docs/entrada.png) |

| Na pausa, ela dorme | No mudo, as falas seguem em texto |
|---|---|
| ![A Edith dormindo enrolada no paraquedas](docs/dormindo.png) | ![A Edith com o aviso de som desligado](docs/mudo.png) |

| Tecla | O que faz |
|-------|-----------|
| `espaço` | pausa e continua do mesmo ponto (na pausa, ela dorme) |
| `m` | mudo: as falas seguem em texto, sem som |
| `+` `-` | aumenta e diminui o volume dela, de 0 a 150%, mesmo no meio de uma fala |
| `↑` `↓` | escolhe uma fala anterior |
| `enter` | toca de novo a fala escolhida |
| `c` | ela te cumprimenta, para testar a voz (não fica no histórico) |
| `s` | pula a fala atual |
| `x` | para a fala atual e esvazia a fila; sem nada tocando, apaga as falas anteriores (pede um segundo `x`) |
| `q` | fecha a tela e desliga o motor na hora, mesmo no meio de uma fala |

`edith tela --sem-intro` pula a entrada de paraquedas; qualquer tecla também. O terminal precisa de pelo menos 72x23.

## Pedir uma fala

```bash
edith fala "Os testes passaram."
```

O comando volta na hora e mostra o id da fala. A tela não precisa estar aberta.

| Comando | O que faz |
|---------|-----------|
| `edith fala --esperar "texto"` | só volta quando a fala acabar |
| `edith fala -o arquivo.wav "texto"` | também guarda o áudio no arquivo; volta quando ele estiver gravado |
| `edith fala --de ci "texto"` | diz quem pediu (padrão: `claude`) |
| `echo "texto" \| edith fala` | lê da entrada padrão |
| `edith oi` | ela te cumprimenta, para testar a voz (não fica no histórico) |
| `edith historico` | lista as falas guardadas |
| `edith replay` | toca a última; `2` é a penúltima; também aceita o id |
| `edith mudo` / `edith som` | tira e volta o som |
| `edith volume` | mostra o volume; `edith volume 80` define, `edith volume +` e `edith volume -` mudam de 10 em 10 |
| `edith pausa` / `edith continua` | para e retoma |
| `edith pula` / `edith limpa` | pula a atual / pula e esvazia a fila |
| `edith esquece` | apaga as falas guardadas, sem perguntar |
| `edith status` / `edith desliga` | mostra o estado / encerra o motor |

## Como funciona

- Um motor em segundo plano (`edith/engine.py`) cuida da fila, do som e do histórico. Ele liga sozinho no primeiro pedido e se encerra com o `q` da tela, com `edith desliga` ou após 15 minutos sem uso.
- A tela e os comandos conversam com ele por um socket local, que só o seu usuário acessa.
- A voz é a Sandra, a feminina brasileira da Siri. Ela precisa do Xcode (ou das ferramentas de linha de comando) e deve ser baixada em Ajustes → Acessibilidade → Leitura e Fala → ⓘ de Voz do sistema → Voz → Siri → Voz 2. Sem ela, a Edith usa a Luciana, mais robótica.
- As pronúncias dos termos em inglês ficam em `edith/pronuncias.txt` (`palavra=pronúncia`, uma por linha) e valem já na próxima fala.
- Os cumprimentos do `c` ficam em `edith/greetings.py`: `PHRASES` e `LORE` (universo Marvel) valem sempre, e `SPECIAL` só em certos dias, horas ou datas (sexta-feira, madrugada, Natal...).
- A Edith nunca toca ao mesmo tempo que outro `say` ou `afplay`: ela espera ele acabar.
- As últimas 100 falas ficam em `~/.local/share/edith`, com texto e áudio. Mudo, pausa e volume continuam valendo depois de reiniciar.

`EDITH_HOME` troca a pasta dos dados, `EDITH_VOZ` troca a voz (nome do `say` ou `com.apple.siri.natural.Nome`) e `EDITH_VOLUME` multiplica o volume (`0` serve para testar sem som).

## Testes

```bash
python3 -m unittest discover -s tests
```

## Licença

O código usa a licença [MIT](LICENSE). A personagem Edith e a série VisionQuest são da Marvel e não fazem parte dela.
