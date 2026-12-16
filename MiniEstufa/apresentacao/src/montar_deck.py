#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["python-pptx>=1.0.2", "pillow>=10"]
# ///
"""Monta o deck do seminário da mini estufa sobre o template FEI_TEMPLATE_2024.pptx.

    uv run montar_deck.py            # grava ../mini-estufa-seminario.pptx e imprime a conferência mecânica

Os números vêm de `dados/metricas.md` (cópia de MiniEstufa/simulacao/resultados/); as figuras, de `figuras.py`;
as capturas e os vídeos, de `../img/` e `../video/`.
"""

from __future__ import annotations

import sys
from pathlib import Path

from kit import (ALERTA, ATLANTICO, BRANCO, CIANO, CIANO_CLARO, CINZA, CINZA_ESCURO, COBALTO, DIR, ESQ, GELO, LARANJA,
                 LARG, TINTA, VERDE, Deck, cor, largura_de, linhas_de, pol)
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Pt

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
IMG = RAIZ / "img"
VIDEO = RAIZ / "video"
SAIDA = RAIZ / "mini-estufa-seminario.pptx"
RODAPE = "PEL 220 · Internet das Coisas e Gêmeos Digitais · Seminário final · dezembro de 2026"
NB = " "
MONO = "Courier New"
GREGO = "Times New Roman"


# ---- peças da plataforma (slides do vídeo e do Grafana); os textos descrevem o que as capturas mostram
VIDEO_PLATAFORMA = VIDEO / "plataforma-uso.mp4"
POSTER_PLATAFORMA = IMG / "plataforma-uso-poster.jpg"
DURACAO_VIDEO = 35
PASSOS_VIDEO = [
    ("Configuração", f"o setpoint passa de 24 para 26{NB}°C"),
    ("Rega manual", f"5{NB}s de bomba; o solo sobe de 67 para 72{NB}%"),
    ("Luz de cultivo", "a cor passa de rosa para azul"),
    ("Grafana", "o histórico das 12:04 às 12:41, de uma execução anterior: o do próximo slide"),
]
FALA_VIDEO = ("Na página do gêmeo o setpoint passa de 24 para 26 graus, sai uma rega de cinco segundos e a umidade do "
              "solo sobe de 67 para 72 por cento, a luz muda de rosa para azul, e no fim aparece o Grafana.")
VIDEO_GRAFANA = VIDEO / "grafana-navegacao.mp4"
POSTER_GRAFANA = IMG / "grafana-navegacao-poster.jpg"
DURACAO_GRAFANA = 36
HORA_GRAFANA = "13:52"
PASSOS_GRAFANA = [
    ("Histórico", f"37{NB}min, das 12:04 às 12:41; a previsão segue a medida"),
    ("Zoom na falha", f"às 12:34 o Peltier é forçado a 80{NB}%; às 12:37:30 a previsão está em 31,7{NB}°C e a medida em 29,7{NB}°C"),
    ("Resíduo em tela cheia", f"chega a −2,1{NB}°C às 12:38; alerta disparado às 12:37:30"),
    ("Causa nos outros painéis", f"Peltier aplicado a 80{NB}% sem pedido do controle; ventoinhas em 0"),
]
GRAFANA_FAIXA = [
    ("Antes da falha, o resíduo ficou entre −0,6 e +0,6 °C.", {"negrito": True}),
    ("  O alerta exige |resíduo| > 1,2 °C por 1 minuto.", {}),
]
FALA_GRAFANA = (
    "Tudo o que passa pelo Orion vai para o MySQL pelo Cygnus, uma tabela por entidade, e o Grafana consulta essas "
    "tabelas. Este segundo vídeo, também sem áudio e com roteiro automático, navega pelo painel. Os gráficos mostram "
    "37 minutos da pilha rodando com a ESP simulada; os cartões do topo mostram o instante da gravação, por isso os "
    "valores deles são outros. No gráfico de temperatura, a linha verde é a de dentro, a amarela a de fora e a azul "
    "a previsão do gêmeo. O cursor percorre o aquecimento, de 23 para 27 graus, com a previsão junto, e o regime, em "
    "que a caixa segue o ar de fora, a 29 graus. Às 12 e 34 provocamos a falha do slide 7: ventoinhas paradas e "
    "Peltier forçado a 80 por cento. Arrastando o mouse damos zoom nesse trecho: a previsão sobe a 31,7 e a medida "
    "fica em 29,7. Depois abrimos o resíduo em tela cheia: ele tinha ficado entre menos 0,6 e mais 0,6 grau, desce a "
    "menos 2,1, e o alerta sai às 12:37:30. Mais abaixo, o painel do Peltier mostra os 80 por cento aplicados sem "
    "pedido do controle, e o das ventoinhas, zero. "
    "Antes do experimento, um slide sobre segurança."
)


def capa(d: Deck) -> None:
    slide = d.prs.slides.add_slide(d.layouts["Capa com figura_1"])
    d.slide, d.numero = slide, d.numero + 1
    for ph in slide.placeholders:
        indice = ph.placeholder_format.idx
        if indice == 0:
            ph.left, ph.top, ph.width, ph.height = pol(0.61), pol(1.7), pol(5.82), pol(1.95)
            trecho = ph.text_frame.paragraphs[0].add_run()
            trecho.text = "Mini estufa com Peltier e gêmeo digital"
            trecho.font.name, trecho.font.bold, trecho.font.size = "Poppins", True, Pt(34)
        elif indice == 1:
            ph.left, ph.top, ph.width, ph.height = pol(0.61), pol(3.85), pol(5.82), pol(1.3)
            ph.text_frame.text = "Guilherme Vieira Silva Gonçalves\vLeandro Carnevali Ferro\vLuiz Carlos José Louredo Junior\vLucas Mateus de Moraes"
            for paragrafo in ph.text_frame.paragraphs:  # um nome por linha, para não invadir a linha da disciplina
                for trecho in paragrafo.runs:
                    trecho.font.size = Pt(16)
        elif indice == 17:
            ph.left, ph.top, ph.width, ph.height = pol(0.61), pol(5.3), pol(5.82), pol(0.65)
            trecho = ph.text_frame.paragraphs[0].add_run()
            trecho.text = "PEL 220 · Internet das Coisas e Gêmeos Digitais · PPGEE\u00a0–\u00a0FEI · Prof. Dr. Rafael Gomes Alves · dez/2026"
            trecho.font.name, trecho.font.italic, trecho.font.size = "Poppins", False, Pt(14)
        elif indice == 10:
            foto = ph.insert_picture(str(IMG / "foto-interior-luz.jpg"))
            foto.name = "capa:foto"
    d.notas(
        "Boa noite. Somos o grupo da mini estufa. Em quinze minutos vamos mostrar uma caixa de cultivo pequena, "
        "projetada para ser aquecida por uma pastilha Peltier, que conversa com a plataforma FIWARE das aulas e tem "
        "um gêmeo digital que prevê a temperatura e comanda os atuadores. A foto é do interior da caixa no "
        "laboratório, com a luz de cultivo acesa. Começamos pela pergunta que o projeto quer responder."
    )


def pergunta(d: Deck) -> None:
    d.novo(
        [("A pergunta: gêmeo + rotina cuida da caixa ", False), ("melhor que uma rotina por horário?", True)],
        "A pergunta do projeto é esta: um gêmeo digital alimentado pelo FIWARE mantém a caixa na faixa de temperatura "
        "e o solo úmido, e percebe falhas físicas, melhor do que uma rotina fixa por horário? O foco é o gêmeo e o "
        "experimento de controle, não o resultado do cultivo. Guardem um detalhe da comparação: a linha de base não "
        "olha sensor nenhum e não aquece a caixa; a nossa estratégia controla pelo que mede e usa o modelo para "
        "acusar falha. Então o ganho de temperatura vem do controle pela medida, e o que o modelo acrescenta é o "
        "alerta. Antes da caixa, um minuto sobre o que já existe.",
    )
    d.texto(ESQ, 1.58, LARG, 0.4, "“Melhor” quer dizer três coisas que avaliamos, por ora em simulação:", 18, COBALTO, nome="chamada")
    largura, vao = 3.95, 0.28
    cartoes = [
        ("Temperatura na faixa", f"De dia, 24 a 27{NB}°C; à noite, 20 a 23{NB}°C. Medimos a parcela do tempo dentro da faixa."),
        ("Solo úmido", f"A rega entra quando o solo cai abaixo de 40{NB}%. Medimos o tempo com o solo abaixo de 35{NB}%."),
        ("Falha percebida", f"Tampa aberta ou ventoinha parada viram alerta rapidamente, sem alarme fora das falhas e da recuperação."),
    ]
    for i, (titulo, corpo) in enumerate(cartoes):
        x = ESQ + i * (largura + vao)
        d.retangulo(x, 2.15, largura, 3.0, GELO, nome=f"cartao:{i + 1}")
        d.retangulo(x, 2.15, largura, 0.09, COBALTO, nome=f"cartao:{i + 1}:acento")
        d.texto(x + 0.3, 2.36, 1.0, 0.75, str(i + 1), 38, ATLANTICO, negrito=True, entre=1.0, nome=f"numero:{i + 1}")
        d.texto(x + 0.3, 3.12, largura - 0.6, 0.4, titulo, 18, COBALTO, negrito=True, nome=f"cartao:{i + 1}:titulo")
        d.texto(x + 0.3, 3.58, largura - 0.6, 1.5, corpo, 15, TINTA, nome=f"cartao:{i + 1}:corpo")
    meio = LARG / 2 - 0.14
    d.retangulo(ESQ, 5.33, meio, 1.2, None, borda=LARANJA, espessura=1.5, nome="comparacao:base")
    d.texto(ESQ + 0.25, 5.43, meio - 0.5, 0.35, "Linha de base", 16, LARANJA, negrito=True, nome="comparacao:base:titulo")
    d.texto(ESQ + 0.25, 5.8, meio - 0.5, 0.65, "Rotina fixa por horário: não olha sensor nenhum e não aquece a caixa.", 15,
            TINTA, nome="comparacao:base:corpo")
    x2 = ESQ + meio + 0.28
    d.retangulo(x2, 5.33, meio, 1.2, None, borda=COBALTO, espessura=1.5, nome="comparacao:gemeo")
    d.texto(x2 + 0.25, 5.43, meio - 0.5, 0.35, "Gêmeo + rotina", 16, COBALTO, negrito=True, nome="comparacao:gemeo:titulo")
    d.texto(x2 + 0.25, 5.8, meio - 0.5, 0.65, "Controla pelo que mede, a cada 10 s, e acusa falha pelo que o modelo prevê.", 15,
            TINTA, nome="comparacao:gemeo:corpo")


def tabela(d: Deck, cabecas, linhas, larguras, y=1.55, alto_cabeca=0.48, alto_linha=0.66, tamanho=14, nome="tabela"):
    """Tabela nativa com linhas de altura igual. Cada célula é (texto, tinta, negrito, fundo) ou uma lista de
    parágrafos [(texto, tinta, negrito, tamanho)], sempre com o mesmo fundo da linha."""
    peca = d.slide.shapes.add_table(len(linhas) + 1, len(larguras), pol(ESQ), pol(y), pol(sum(larguras)),
                                    pol(alto_cabeca + alto_linha * len(linhas)))
    peca.name = nome
    grade = peca.table
    tbl_pr = grade._tbl.tblPr
    for estilo in tbl_pr.findall("{http://schemas.openxmlformats.org/drawingml/2006/main}tableStyleId"):
        tbl_pr.remove(estilo)
    grade.first_row = True
    grade.horz_banding = False
    for i, largura in enumerate(larguras):
        grade.columns[i].width = pol(largura)

    def celula(l, c, paragrafos, fundo):
        cel = grade.cell(l, c)
        cel.fill.solid()
        cel.fill.fore_color.rgb = cor(fundo)
        cel.margin_left = cel.margin_right = pol(0.14)
        cel.margin_top = cel.margin_bottom = pol(0.05)
        cel.vertical_anchor = MSO_ANCHOR.MIDDLE
        altura = 0.0
        for i, (texto, tinta, negrito, tam) in enumerate(paragrafos):
            paragrafo = cel.text_frame.paragraphs[0] if i == 0 else cel.text_frame.add_paragraph()
            paragrafo.line_spacing = 1.05
            trecho = paragrafo.add_run()
            trecho.text = texto
            trecho.font.name = "Poppins"
            trecho.font.size = Pt(tam)
            trecho.font.bold = negrito
            trecho.font.color.rgb = cor(tinta)
            altura += linhas_de(texto, tam, larguras[c] - 0.28, negrito) * tam * 1.05 * 1.25 / 72
        limite = (alto_cabeca if l == 0 else alto_linha) - 0.1
        if altura > limite + 0.03:
            d.problemas.append(f"slide {d.numero}: célula ({l},{c}) da tabela pede {altura:.2f} pol e a linha tem {limite:.2f}")

    for c, cabeca in enumerate(cabecas):
        celula(0, c, [(cabeca, BRANCO, True, tamanho)], COBALTO)
    grade.rows[0].height = pol(alto_cabeca)
    for l, (fundo, celulas) in enumerate(linhas, start=1):
        for c, conteudo in enumerate(celulas):
            celula(l, c, conteudo, fundo)
        grade.rows[l].height = pol(alto_linha)
    fim = y + alto_cabeca + alto_linha * len(linhas)
    if fim > 6.45:
        d.problemas.append(f"slide {d.numero}: tabela vai até {fim:.2f} pol")
    return fim


def relacionados(d: Deck) -> None:
    d.novo(
        [("FIWARE no campo e gêmeos de fazenda já existem; ", False), ("aqui, numa caixa com comando e linha de base", True)],
        "Onde este trabalho se encaixa. Martínez e colegas montaram em 2016 uma bancada de testes para saber se o "
        "FIWARE aguenta a agricultura de precisão; usamos a mesma pilha, e aqui ela também devolve comandos. Alves e "
        "colegas, em 2019, no projeto SWAMP, descrevem um gêmeo digital de fazenda ainda inicial: a "
        "sonda de solo manda dados e um painel mostra. Verdouw e colegas propõem uma tipologia e um arcabouço para "
        "gêmeos digitais no campo, com um caso em estufa. Pylianidis e colegas revisaram 28 casos de 2017 a 2020 e "
        "compararam a maturidade deles. E a detecção de falha baseada em modelo é tema clássico de controle, revisado por "
        "Isermann. O que fazemos de diferente é juntar tudo numa caixa pequena: o serviço comanda pela medida, o modelo "
        "prevê e acusa falha pelo resíduo, e é comparado com uma linha de base. O limite, que vai aparecer várias vezes: a avaliação "
        "ainda é simulada. Agora, a caixa.\n\n"
        "Referências: Martínez et al., Sensors 16(11):1979, 2016, DOI 10.3390/s16111979. Alves et al., IEEE GHTC "
        "2019, DOI 10.1109/GHTC46095.2019.9033075. Verdouw et al., Agricultural Systems 189:103046, 2021, DOI "
        "10.1016/j.agsy.2020.103046. Pylianidis et al., Computers and Electronics in Agriculture 184:105942, 2021, "
        "DOI 10.1016/j.compag.2020.105942. Isermann, Annual Reviews in Control 29(1):71-85, 2005, DOI "
        "10.1016/j.arcontrol.2004.12.002. Kritzinger et al., IFAC-PapersOnLine 51(11):1016-1022, 2018, DOI "
        "10.1016/j.ifacol.2018.08.474.",
    )
    obras = [
        ("Martínez et al. (2016)", "Sensors",
         "Bancada de testes do FIWARE para agricultura de precisão, com carga simulada",
         "A mesma pilha FIWARE; aqui ela também devolve comandos à caixa"),
        ("Alves et al. (2019)", "IEEE GHTC",
         "Gêmeo digital de fazenda em estágio inicial: sonda de solo e painel (projeto SWAMP)",
         "Aqui o ciclo fecha: o serviço comanda aquecimento, rega e luz"),
        ("Verdouw et al. (2021)", "Agricultural Systems",
         "Tipologia e arcabouço de gêmeos digitais no campo; cinco casos, um em estufa",
         "Um caso de bancada, com repositório que sobe com um comando"),
        ("Pylianidis et al. (2021)", "Comput. Electron. Agric.",
         "Revisão de 28 casos de gêmeo digital na agricultura, de 2017 a 2020",
         "Medimos o ganho contra uma linha de base, por ora em simulação"),
        ("Isermann (2005)", "Annual Reviews in Control",
         "Panorama da detecção e do diagnóstico de falhas baseados em modelo",
         f"Resíduo de um modelo térmico de 1ª ordem, com limiar de 1,2{NB}°C"),
    ]
    linhas = []
    for i, (autor, onde, faz, muda) in enumerate(obras):
        fundo = GELO if i % 2 == 0 else BRANCO
        linhas.append((fundo, [
            [(autor, COBALTO, True, 14), (onde, CINZA_ESCURO, False, 12)],
            [(faz, TINTA, False, 14)],
            [(muda, TINTA, False, 14)],
        ]))
    linhas.append((CIANO_CLARO, [
        [("Este trabalho", COBALTO, True, 14)],
        [("FIWARE das aulas, controle pela medida, alerta pelo resíduo do modelo, linha de base", COBALTO, True, 14)],
        [("Limite: a avaliação ainda é simulada; falta o ensaio na caixa", COBALTO, True, 14)],
    ]))
    tabela(d, ["Trabalho", "O que faz", "O que muda neste projeto"], linhas, [2.95, 4.95, LARG - 7.9], alto_linha=0.72,
           nome="tabela:relacionados")
    d.fonte_dado("Classificação de modelo, sombra e gêmeo digital: Kritzinger et al. (2018), no slide do gêmeo. Referências com DOI nas notas.")


def bancada(d: Deck) -> None:
    d.novo(
        [("Os sensores já estão na caixa", True), ("; no vídeo, um relé ligado e a ventoinha de fora girando", False)],
        "Esta é a bancada no laboratório, como ficou em 16 de dezembro. À esquerda, a foto do interior com as peças "
        "numeradas: a ESP32, o DHT22 que mede o ar de dentro, o vaso com o sensor de solo, a ventoinha de dentro, a fita de "
        "LED, o reservatório e, no alto, o módulo de relés. À direita, um vídeo de 20 segundos, sem áudio: o "
        "interior com os sensores, o reservatório com a mangueira, um relé ligado com a ventoinha de fora girando e, num "
        "trecho do dia 14, a luz de cultivo acendendo. São duas ventoinhas: a do vídeo é a de fora da caixa; na "
        "foto, a marcada com 4 é a de dentro. Alguns avisos, para ninguém ler mais do que há. O DHT22 de fora, "
        "a pastilha Peltier e a ESP32 que serve de gateway não aparecem na foto. O relé do vídeo foi ligado pelo "
        "firmware da ESP32, num teste local; a imagem não mostra quem comandou, e não houve comando da plataforma. "
        "O vídeo também não mostra rega com água. No laboratório verificamos que as leituras dos sensores já chegam "
        "à plataforma, mas não temos captura disso nesta apresentação. O ensaio na caixa ainda não foi feito: as "
        "telas adiante usam a ESP simulada, e toda a avaliação é de simulação. Vamos ver por onde as medidas passam.",
    )
    mw, vao = 6.05, 0.31
    mh = mw * 9 / 16
    x0, y0, w0, h0 = d.imagem(IMG / "foto-bancada-interior-1612.jpg", ESQ, 1.55, mw, mh, nome="imagem:bancada", alinha="l")
    marcas = [(225, 300), (209, 585), (757, 929), (800, 498), (1118, 880), (1502, 597), (812, 85)]
    for i, (mx, my) in enumerate(marcas, start=1):
        d.selo(x0 + mx / 1920 * w0, y0 + my / 1080 * h0, i, diametro=0.32, tamanho=12)
    itens = [
        "ESP32 da caixa",
        "DHT22: ar de dentro",
        "Vaso com o sensor de solo",
        "Ventoinha de dentro",
        "Fita de LED: luz de cultivo",
        "Reservatório de água",
        "Módulo de relés",
    ]
    coluna = mw / 2
    for i, item in enumerate(itens):
        cx = ESQ + (i // 4) * coluna
        cy = 5.06 + (i % 4) * 0.31
        d.selo(cx + 0.15, cy + 0.13, i + 1, diametro=0.27, tamanho=11)
        d.texto(cx + 0.38, cy, coluna - 0.42, 0.3, item, 12.5, TINTA, nome=f"legenda:{i + 1}")
    d.texto(ESQ + coluna + 0.38, 5.06 + 3 * 0.31, coluna - 0.42, 0.5, "Fora da foto: DHT22 de fora, Peltier e ESP32 gateway", 12.5,
            TINTA, entre=1.0, nome="legenda:fora")
    vx = ESQ + mw + vao
    d.video(VIDEO / "bancada-demo.mp4", IMG / "bancada-demo-poster.jpg", vx, 1.55, mw)
    d.retangulo(vx, 5.08, mw, 1.28, CIANO_CLARO, nome="aviso")
    d.texto(vx + 0.22, 5.17, mw - 0.44, 1.12,
            [[("Ensaio na caixa: ainda não feito. ", {"negrito": True}),
              ("As telas e os resultados adiante são da ESP simulada e da simulação.", {})]],
            15.5, COBALTO, nome="aviso:texto")
    d.fonte_dado(f"Laboratório, 14 e 16/12/2026; nomes das peças pelo projeto. O vídeo (20{NB}s, sem áudio) não mostra rega com água nem quem comandou o relé.")


def arquitetura(d: Deck) -> None:
    d.novo(
        [("Medidas sobem e comandos descem ", False), ("pelo mesmo caminho FIWARE", True)],
        "Pelo projeto, a ESP32 da caixa fala por ESP-NOW com uma segunda ESP32, a gateway, ligada no USB do PC "
        "servidor. No PC, uma ponte serial entrega as mensagens ao Mosquitto. O IoT Agent traduz MQTT em entidades "
        "NGSI no Orion. O Orion notifica o Cygnus, que grava no MySQL, e o Grafana lê de lá. O gêmeo, que é o nosso "
        "serviço, lê o Orion a cada dez segundos e escreve os comandos no próprio Orion. "
        "Essas soluções respondem às limitações do projeto. Como o Wi-Fi da FEI isola os aparelhos, usamos ESP-NOW "
        "e uma segunda ESP32 como gateway. Os relés eram os componentes disponíveis; com eles a Peltier liga ou "
        "desliga e, nesta montagem, só aquece. Para acesso remoto, foi prevista uma ponte MQTT com conexão "
        "iniciada no laboratório e TLS, sem abrir porta para fora. Esse acesso ainda precisa ser testado. "
        "As caixas tracejadas não aparecem nas capturas desta apresentação: nelas, uma ESP simulada "
        "publica direto no Mosquitto. No Orion, cada uma dessas peças vira uma entidade; é o próximo slide.",
    )
    w, h, passo = 1.66, 1.05, 2.34
    colunas = [ESQ + i * passo for i in range(4)]
    linhas = [1.85, 3.45, 5.05]
    campo = (CIANO_CLARO, TINTA, None)
    aulas = (COBALTO, BRANCO, None)
    nosso = (ATLANTICO, BRANCO, None)
    nuvem = (BRANCO, TINTA, CINZA)
    nos = [
        (0, 0, "ESP32 da caixa", "sensores, relés e LEDs", campo, True),
        (1, 0, "ESP32 gateway", "no USB do PC", campo, True),
        (3, 0, "Gêmeo", "modelo + rotina", nosso, False),
        (0, 1, "HiveMQ Cloud", "MQTT na nuvem", nuvem, True),
        (1, 1, "Mosquitto", "broker MQTT", aulas, False),
        (2, 1, "IoT Agent", "MQTT ⇄ NGSI", aulas, False),
        (3, 1, "Orion", "estado atual", aulas, False),
        (0, 2, "Painel remoto", "celular ou casa", nosso, True),
        (1, 2, "Grafana", "painéis", aulas, False),
        (2, 2, "MySQL", "histórico", aulas, False),
        (3, 2, "Cygnus", "grava o histórico", aulas, False),
    ]
    for c, l, titulo, sub, (fundo, tinta, borda), fora in nos:
        d.caixa_diagrama(colunas[c], linhas[l], w, h, titulo, sub, fundo, tinta, TINTA if fora else borda, tracejado=fora)

    def horizontal(c, l, rotulo, pontas="ambas"):
        y = linhas[l] + h / 2
        d.seta(colunas[c] + w + 0.04, y, colunas[c + 1] - 0.04, y, pontas=pontas)
        meio = (colunas[c] + w + colunas[c + 1]) / 2
        if l == 0:  # primeira linha: o rótulo vai acima das caixas, onde há espaço livre
            d.texto(meio - 0.6, linhas[l] - 0.3, 1.2, 0.25, rotulo, 12, TINTA, alinha="c", nome="diagrama:rotulo")
        else:
            d.texto(meio - 0.4, y - 0.3, 0.8, 0.25, rotulo, 12, TINTA, alinha="c", nome="diagrama:rotulo")
        if l > 0 and largura_de(rotulo, 12) > passo - w - 0.04:
            d.problemas.append(f"slide {d.numero}: o rótulo '{rotulo}' não cabe no vão entre as caixas")
        return meio, y

    def vertical(c, l, rotulo, pontas="ambas", lado="d"):
        x = colunas[c] + w / 2
        d.seta(x, linhas[l] + h + 0.04, x, linhas[l + 1] - 0.04, pontas=pontas)
        d.texto(x + 0.1 if lado == "d" else x - 1.7, linhas[l] + h + 0.02, 1.6, 0.25, rotulo, 12, TINTA,
                alinha="l" if lado == "d" else "r", nome="diagrama:rotulo")

    m1, y1 = horizontal(0, 0, "ESP-NOW")
    vertical(1, 0, "USB, ponte serial")
    m3, y3 = horizontal(0, 1, "TLS")
    horizontal(1, 1, "MQTT")
    horizontal(2, 1, "NGSI v2")
    vertical(3, 0, "lê e comanda, 10 s", lado="e")
    vertical(3, 1, "notifica", pontas="fim", lado="e")
    vertical(0, 1, "estado e pedidos")
    y = linhas[2] + h / 2  # o histórico corre da direita para a esquerda: Cygnus -> MySQL -> Grafana
    d.seta(colunas[3] - 0.04, y, colunas[2] + w + 0.04, y, pontas="fim")
    d.seta(colunas[2] - 0.04, y, colunas[1] + w + 0.04, y, pontas="fim")
    d.selo(m1, y1 + 0.32, 1, diametro=0.32, tamanho=12)
    d.selo(colunas[0] + 0.02, linhas[0] + 0.02, 2, diametro=0.32, tamanho=12)
    d.selo(m3, y3 + 0.3, 3, diametro=0.32, tamanho=12)
    legenda = [(CIANO_CLARO, None, False, "bancada"), (COBALTO, None, False, "plataforma das aulas"),
               (ATLANTICO, None, False, "serviços do projeto"), (BRANCO, CINZA, False, "nuvem"),
               (BRANCO, TINTA, True, "tracejado: fora das capturas")]
    lx = ESQ
    for fundo, borda, traco, rotulo in legenda:
        d.retangulo(lx, 6.52, 0.22, 0.22, fundo, borda=borda, espessura=1.25, nome="diagrama:legenda", tracejado=traco)
        largura = largura_de(rotulo, 12) + 0.08
        d.texto(lx + 0.3, 6.49, largura, 0.28, rotulo, 12, TINTA, nome="diagrama:legenda:texto")
        lx += 0.3 + largura + 0.26
    if lx - 0.3 > DIR:
        d.problemas.append(f"slide {d.numero}: a legenda do diagrama vai até {lx - 0.3:.2f} pol")
    px = 9.35
    d.texto(px, 1.58, DIR - px, 0.35, "Limitações e soluções", 15.5, COBALTO, negrito=True, nome="decisoes:titulo")
    decisoes = [
        ("ESP-NOW até uma gateway no USB", "Wi-Fi da FEI isola aparelhos; ESP-NOW usa uma gateway USB."),
        ("Relés no lugar de MOSFET com PWM", f"Relés disponíveis: Peltier liga ou desliga e só aquece."),
        ("Ponte MQTT com a nuvem", "Acesso remoto por ponte com TLS; conexão iniciada no laboratório."),
    ]
    y = 2.08
    for i, (titulo, corpo) in enumerate(decisoes, start=1):
        d.selo(px + 0.16, y + 0.17, i, diametro=0.32, tamanho=12)
        larg = DIR - px - 0.46
        d.texto(px + 0.46, y, larg, 0.6, titulo, 14, TINTA, negrito=True, nome=f"decisoes:{i}")
        alto = linhas_de(titulo, 14, larg, True) * 14 * 1.4 / 72
        d.texto(px + 0.46, y + alto + 0.03, larg, 0.95, corpo, 14, TINTA, nome=f"decisoes:{i}:corpo")
        y += 1.44


def modelo_de_dados(d: Deck) -> None:
    d.novo(
        [("No Orion, ", False), ("cada sensor e atuador é representado por uma entidade", True)],
        "No Orion, cada sensor e cada atuador é um dispositivo do IoT Agent e uma entidade NGSI versão 2, ligada à "
        "caixa pelo atributo refGreenhouse, como na estufa das aulas. Os três sensores publicam a cada cinco "
        "segundos. Os quatro atuadores aceitam comandos; no Peltier o comando é uma porcentagem, mas com relé a "
        "placa só aplica zero ou cem. No centro ficam as duas entidades que a plataforma cria: a configuração da "
        "caixa, que qualquer interface pode editar, e a do gêmeo, que o nosso serviço escreve com a previsão, o "
        "resíduo e o alerta. Embaixo, um exemplo de medida e um de comando em MQTT. É essa entidade do gêmeo que "
        "explica o próximo slide.",
    )
    cw, vao = 3.35, 1.5
    alto, passo, y0 = 0.82, 0.94, 1.95
    cx, cwc = ESQ + cw + vao, LARG - 2 * cw - 2 * vao
    ax = DIR - cw

    def grupo(x, titulo, itens):
        d.texto(x, 1.55, cw, 0.3, titulo, 14, COBALTO, negrito=True, nome="grupo")
        meios = []
        for i, (nome, sub) in enumerate(itens):
            y = y0 + i * passo
            d.retangulo(x, y, cw, alto, CIANO_CLARO, nome="diagrama:entidade")
            d.texto(x + 0.16, y + 0.1, cw - 0.3, 0.3, nome, 13.5, COBALTO, negrito=True, fonte=MONO, nome="diagrama:id")
            d.texto(x + 0.16, y + 0.44, cw - 0.3, 0.3, sub, 12, TINTA, nome="diagrama:atributos")
            meios.append(y + alto / 2)
        return meios

    ys = grupo(ESQ, "Sensores · publicam a cada 5 s", [
        ("AirSensor:001", "ar de dentro · temperature, humidity"),
        ("AirSensor:002", "ar de fora · temperature, humidity"),
        ("SoilSensor:001", "solo · soilMoisture"),
    ])
    ya = grupo(ax, "Atuadores · recebem comandos", [
        ("Peltier:001", f"pwm, off · com relé, 0 ou 100{NB}%"),
        ("Fan:001", "on, off"),
        ("Pump:001", "regar (segundos), off"),
        ("GrowLight:001", "cor, off"),
    ])
    d.retangulo(cx, y0, cwc, 1.8, COBALTO, nome="diagrama:caixa")
    d.texto(cx + 0.08, y0 + 0.14, cwc - 0.16, 0.3, "MiniGreenhouse:001", 13, BRANCO, negrito=True, fonte=MONO, alinha="c", nome="diagrama:id")
    d.texto(cx + 0.15, y0 + 0.55, cwc - 0.3, 1.2, "configuração da caixa: faixas de dia e de noite, modo de controle, rega e luz",
            12, BRANCO, alinha="c", nome="diagrama:atributos")
    yt = 4.3
    d.retangulo(cx, yt, cwc, 1.29, ATLANTICO, nome="diagrama:caixa")
    d.texto(cx + 0.08, yt + 0.14, cwc - 0.16, 0.3, "DigitalTwin:001", 13, BRANCO, negrito=True, fonte=MONO, alinha="c", nome="diagrama:id")
    d.texto(cx + 0.15, yt + 0.52, cwc - 0.3, 0.75, "previsão, resíduo, esforço e alerta, escritos pelo gêmeo", 12, BRANCO,
            alinha="c", nome="diagrama:atributos")
    alvo = y0 + 0.9
    # uma chave por grupo e uma só seta até a caixa: todos apontam para ela por refGreenhouse
    xe = ESQ + cw + 0.1
    d.seta(xe, ys[0], xe, ys[-1], pontas="nenhuma")
    d.seta(xe, alvo, cx - 0.04, alvo, pontas="fim")
    d.texto(xe + 0.03, alvo - 0.3, cx - xe - 0.06, 0.26, "refGreenhouse", 12, TINTA, fonte=MONO, alinha="c", nome="diagrama:rotulo")
    xd = ax - 0.1
    d.seta(xd, ya[0], xd, ya[-1], pontas="nenhuma")
    d.seta(xd, alvo, cx + cwc + 0.04, alvo, pontas="fim")
    d.texto(cx + cwc + 0.03, alvo - 0.3, xd - cx - cwc - 0.06, 0.26, "refGreenhouse", 12, TINTA, fonte=MONO, alinha="c", nome="diagrama:rotulo")
    d.seta(cx + cwc / 2, yt - 0.04, cx + cwc / 2, y0 + 1.84, pontas="fim")
    meio = (LARG - 0.3) / 2
    d.retangulo(ESQ, 5.74, LARG, 0.66, GELO, nome="mqtt")
    exemplos = [("Medida, em MQTT", "/json/miniestufa/dhtin/attrs  {\"t\": 24.1, \"h\": 61.0}"),
                ("Comando, em MQTT", "/miniestufa/bomba/cmd  {\"regar\": 5}")]
    for i, (rotulo, exemplo) in enumerate(exemplos):
        x = ESQ + 0.2 + i * (meio + 0.1)
        d.texto(x, 5.79, meio - 0.2, 0.26, rotulo, 12, COBALTO, negrito=True, nome="mqtt:rotulo")
        d.texto(x, 6.07, meio - 0.2, 0.28, exemplo, 12, TINTA, fonte=MONO, nome="mqtt:exemplo")
    d.fonte_dado("Histórico: o Cygnus grava uma tabela por entidade no MySQL. Fonte: projeto_mini_estufa_pel220.pdf, Seção IV.B / Tabela III.")


def gemeo(d: Deck) -> None:
    d.novo(
        [("O gêmeo prevê a temperatura e ", False), ("acusa falha quando a medida foge da previsão", True)],
        "O gêmeo é um modelo térmico de primeira ordem: a temperatura da caixa tende à de fora e sobe com o esforço "
        "do Peltier. Os dois parâmetros ainda são provisórios; saem de um ensaio de degrau. O resíduo é a medida "
        "menos a previsão. Se ele passa de 1,2 grau, para cima ou para baixo, por um minuto seguido, vira alerta. "
        "Não usamos aprendizado de máquina: é um modelo físico com um limiar no resíduo. Pela classificação de Kritzinger é gêmeo digital, e "
        "não sombra, porque as medidas entram e os comandos saem sem ninguém no meio. Esse ciclo fechado foi mostrado "
        "com a ESP simulada. Na caixa real, o que temos hoje é a medida subindo; comando da plataforma chegando ao "
        "relé ainda não demonstramos, e até lá, pela mesma classificação, ela é uma sombra digital. À direita está a página do gêmeo num teste nosso: desligamos as ventoinhas com o Peltier "
        "ligado. A ESP simulada aceita porcentagem, por isso os 80 por cento; a placa com relé só liga ou desliga. "
        "A caixa aqueceu menos que o previsto, o resíduo chegou a menos 2,1 graus e o alerta apareceu em uns três "
        "minutos e meio. Foi um episódio só. Essa página faz parte da plataforma, que mostramos rodando agora.",
    )
    w = 5.2
    d.retangulo(ESQ, 1.55, w, 1.32, GELO, nome="formula")
    tau = ("τ", {"fonte": GREGO, "italico": True})
    d.texto(ESQ + 0.15, 1.64, w - 0.3, 0.55, [[
        ("dT/dt = (T", {}), ("fora", {"nivel": "sub"}), (" − T) / ", {}), tau, (" + K · u", {}),
    ]], 22, COBALTO, negrito=True, alinha="c", nome="numero:formula")
    d.texto(ESQ + 0.15, 2.26, w - 0.3, 0.55, [[
        tau, (f" = 600{NB}s e K = 1,7 × 10", {}), ("−4", {"nivel": "sobre"}),
        (f" °C/(s·%), provisórios até o ensaio de degrau; u = 0 ou 100{NB}% (relé; na simulada, 0–100{NB}%)", {}),
    ]], 12, TINTA, alinha="c", nome="formula:legenda")
    passos = [
        f"A cada 10{NB}s integra o modelo com a temperatura de fora e o esforço aplicado pela ESP.",
        "Calcula o resíduo: medida menos previsão.",
        f"|Resíduo| acima de 1,2{NB}°C por 1{NB}min seguido vira alerta: tampa aberta, ventoinha parada ou Peltier solto.",
    ]
    y = 3.02
    for i, passo in enumerate(passos, start=1):
        d.selo(ESQ + 0.18, y + 0.18, i, diametro=0.34, tamanho=12.5)
        linhas = linhas_de(passo, 14, w - 0.55)
        d.texto(ESQ + 0.5, y + (0.04 if linhas == 1 else 0), w - 0.55, 0.95, passo, 14, TINTA, nome=f"etapa:{i}")
        y += 0.24 + linhas * 0.275
    d.retangulo(ESQ, 5.5, w, 0.92, CIANO_CLARO, nome="classificacao")
    d.texto(ESQ + 0.18, 5.57, w - 0.36, 0.8,
            "Gêmeo digital, não sombra (Kritzinger et al., 2018): medidas entram e comandos saem sozinhos. "
            "Sem aprendizado de máquina: modelo físico e limiar.", 12, COBALTO, nome="classificacao:texto")
    ix = ESQ + w + 0.35
    iw = DIR - ix
    x, y, wi, hi = d.imagem(IMG / "recorte-gemeo-alerta-caixa.png", ix, 1.55, iw, 3.8, nome="imagem:tela-gemeo", alinha="l")
    d.retangulo(ix, y + hi + 0.1, iw, 0.85, ALERTA, nome="alerta")
    d.texto(ix + 0.2, y + hi + 0.1, iw - 0.4, 0.85, [
        [(f"Medida 29,7{NB}°C, gêmeo 31,8{NB}°C: resíduo −2,1{NB}°C", {"negrito": True, "tamanho": 16})],
        [(f"A página mostrou o alerta cerca de 3,5{NB}min depois de a falha começar", {})],
    ], 13, BRANCO, ancora="m", apos=2, nome="alerta:texto")
    d.fonte_dado(f"ESP simulada, 15/12/2026: ventoinhas desligadas e Peltier a 80{NB}% (a simulada aceita %; com relé, só 0 ou 100{NB}%). Um episódio.")


def plataforma(d: Deck) -> None:
    d.novo(
        [("A plataforma inteira ", False), ("sobe com um comando", True), (" e se opera pelo navegador", False)],
        "A implementação é reprodutível: um docker compose sobe Mosquitto, IoT Agent, Orion, Cygnus, MySQL, Grafana, "
        "o nosso serviço do gêmeo e uma ESP simulada, que publica no lugar da placa. Na partida o gêmeo provisiona "
        "sozinho os sete dispositivos, a entidade de configuração e a subscrição do histórico. O vídeo, sem áudio, "
        "mostra a plataforma em uso; os movimentos são de um roteiro automático. " + FALA_VIDEO + " "
        "O setpoint da página é o limite de baixo da faixa de dia. Com a placa de verdade o caminho é gravar o "
        "firmware nas duas ESP32 e rodar a ponte serial; isso não aparece nesta gravação. Junto com o vídeo da "
        "bancada, esta é a nossa demonstração. O que o Grafana mostra no fim merece um slide.",
    )
    x, y, w, h = d.video(VIDEO_PLATAFORMA, POSTER_PLATAFORMA, ESQ, 1.55, 7.75)
    px = ESQ + w + 0.38
    pw = DIR - px
    d.texto(px, 1.55, pw, 0.35, "O que a gravação mostra", 16, COBALTO, negrito=True, nome="passos:titulo")
    yy = 2.05
    for i, (titulo, sub) in enumerate(PASSOS_VIDEO, start=1):
        d.selo(px + 0.17, yy + 0.18, i, diametro=0.34, tamanho=12.5)
        d.texto(px + 0.5, yy, pw - 0.5, 0.32, titulo, 15, COBALTO, negrito=True, nome=f"etapa:{i}")
        linhas = linhas_de(sub, 13, pw - 0.5)
        d.texto(px + 0.5, yy + 0.31, pw - 0.5, 0.7, sub, 13, TINTA, nome=f"etapa:{i}:sub")
        yy += 0.45 + linhas * 0.255 + 0.1
    d.retangulo(ESQ, y + h + 0.08, LARG, 0.5, COBALTO, nome="comando")
    d.texto(ESQ + 0.2, y + h + 0.08, LARG - 0.4, 0.5, [[
        ("docker compose --profile simulado up -d --build", {"negrito": True, "fonte": MONO, "tamanho": 16}),
        ("    sobe a pilha inteira, com a ESP simulada", {}),
    ]], 14, BRANCO, ancora="m", nome="comando:texto")
    d.fonte_dado(f"Gravação de tela sem áudio ({DURACAO_VIDEO}{NB}s), ESP simulada, 15/12/2026, 13:21; roteiro automático. O Grafana mostra uma execução anterior.")


def grafana(d: Deck) -> None:
    d.novo(
        [("No Grafana, ", False), ("a previsão acompanha a caixa até a falha, e o resíduo vira alerta", True)],
        FALA_GRAFANA,
    )
    x, y, w, h = d.video(VIDEO_GRAFANA, POSTER_GRAFANA, ESQ, 1.55, 7.75)
    px = ESQ + w + 0.38
    pw = DIR - px
    d.texto(px, 1.55, pw, 0.35, "O que a gravação mostra", 16, COBALTO, negrito=True, nome="passos:titulo")
    yy = 2.0
    for i, (titulo, sub) in enumerate(PASSOS_GRAFANA, start=1):
        d.selo(px + 0.17, yy + 0.18, i, diametro=0.34, tamanho=12.5)
        d.texto(px + 0.5, yy, pw - 0.5, 0.32, titulo, 15, COBALTO, negrito=True, nome=f"etapa:{i}")
        linhas = linhas_de(sub, 13, pw - 0.5)
        d.texto(px + 0.5, yy + 0.31, pw - 0.5, 0.8, sub, 13, TINTA, nome=f"etapa:{i}:sub")
        yy += 0.42 + linhas * 0.255
    if yy - 0.11 > y + h + 0.08:
        d.problemas.append(f"slide {d.numero}: os passos vão até {yy - 0.11:.2f} pol e a faixa começa em {y + h + 0.08:.2f}")
    d.retangulo(ESQ, y + h + 0.08, LARG, 0.5, COBALTO, nome="faixa")
    d.texto(ESQ + 0.2, y + h + 0.08, LARG - 0.4, 0.5, [GRAFANA_FAIXA], 14, BRANCO, ancora="m", nome="faixa:texto")
    d.fonte_dado(f"Gravação sem áudio ({DURACAO_GRAFANA}{NB}s), 15/12/2026, {HORA_GRAFANA}; roteiro automático. "
                 "Gráficos: ESP simulada, 12:04 a 12:41. Cartões do topo: hora da gravação.")


def seguranca(d: Deck) -> None:
    d.novo(
        [("Pelo projeto, só há conexão de saída; ", False), ("o firmware limita Peltier e bomba. 1 de 7 itens validado", True)],
        "Segurança. O risco mais sério é alguém publicar comandos no broker da nuvem. A defesa é usuário, senha e TLS "
        "no HiveMQ, só dois tópicos atravessando a ponte e uma lista de comandos aceitos no nosso serviço. As senhas "
        "ficam fora do repositório, e esse é o único teste já feito. Se a plataforma cair com o Peltier ligado, o "
        "firmware desliga em dois minutos sem comando ou acima de 45 graus; esse corte por temperatura depende do "
        "DHT22 interno; o teste desse corte ainda não foi feito. A bomba roda no máximo dez segundos por comando. Se a internet "
        "cair, o controle continua local. Pelo projeto, o PC só abre conexão de saída, e os pedidos do painel remoto "
        "entram por ela, com TLS e lista de comandos; isso ainda não foi testado. E um ponto em aberto, que não está no nosso "
        "modelo de ameaças: quem está na rede do laboratório alcança o Mosquitto, o Orion e a página do gêmeo, que não pedem "
        "senha. Cinco testes estão por fazer ou não foram testados, além da exposição local em aberto. Com a plataforma apresentada, vamos ao experimento.",
    )
    dados = [
        ("Comando indevido pelo broker da nuvem", "Usuário, senha e TLS no HiveMQ Cloud; só dois tópicos na ponte; lista de comandos aceitos", "a fazer", CINZA_ESCURO),
        ("Senha vazada no repositório", "Segredos do firmware e da nuvem ficam fora do git", "feito", COBALTO),
        ("Plataforma cai com o Peltier ligado", f"O firmware desliga após 2{NB}min sem comando ou acima de 45{NB}°C (usa o DHT22 interno)", "a fazer", CINZA_ESCURO),
        ("Bomba presa ligada", f"No máximo 10{NB}s de bomba por comando, no firmware", "a fazer", CINZA_ESCURO),
        ("Internet cai", "O controle continua local; só o acesso remoto para", "a fazer", CINZA_ESCURO),
        ("PC exposto na internet", "Pelo projeto, só conexão de saída, com TLS; nenhuma porta aberta para fora", "não testado", CINZA_ESCURO),
        ("Comando vindo da rede do laboratório", "Mosquitto, Orion e a página do gêmeo, que tem comandos, não pedem senha na rede local", "em aberto", ALERTA),
    ]
    linhas = []
    for i, (ameaca, defesa, teste, tinta) in enumerate(dados):
        fundo = GELO if i % 2 == 0 else BRANCO
        linhas.append((fundo, [[(ameaca, TINTA, True, 14)], [(defesa, TINTA, False, 14)], [(teste, tinta, teste != "a fazer", 14)]]))
    tabela(d, ["Ameaça", "Defesa", "Teste"], linhas, [3.5, 6.6, LARG - 10.1], alto_cabeca=0.46, alto_linha=0.62,
           nome="tabela:ameacas")
    d.fonte_dado("Fonte: docs/modelo-ameacas.md. Última linha adicionada pela inspeção de docker-compose.yml e mosquitto.conf.")


def experimento(d: Deck) -> None:
    d.novo(
        [("Simulamos ", False), ("3 dias com o clima real de São Bernardo", True), (" em duas estratégias", False)],
        "A avaliação é simulada; o ensaio na caixa ainda não foi feito. Simulamos três dias com o clima real de São Bernardo do Campo, de "
        "12 a 14 de dezembro. Para o gêmeo não ser uma cópia perfeita, a planta simulada tem parâmetros diferentes "
        "dos do modelo e ruído nos sensores. Injetamos duas falhas à noite, com o aquecimento em uso, uma vez cada. "
        "As duas estratégias rodam sobre o mesmo clima e as mesmas falhas. A linha de base não tem controle térmico "
        "e rega por horário. A nossa liga o Peltier por histerese sobre a medida, rega por limiar e usa o resíduo do "
        "gêmeo para o alerta. São três dias seguidos de "
        "uma mesma rodada, com um clima e uma semente de ruído. Primeiro resultado: a temperatura.",
    )
    d.texto(ESQ, 1.55, LARG, 0.32, "O mesmo clima e as mesmas falhas para as duas", 15, COBALTO, negrito=True, nome="comum:titulo")
    comuns = [
        ("Clima real", "São Bernardo do Campo, de 12 a 14/12/2026, hora a hora\nFonte: Open-Meteo"),
        ("Planta diferente do gêmeo", f"constante de tempo de 700{NB}s contra 600{NB}s, ganho do Peltier 12{NB}% menor e ruído de 0,15{NB}°C"),
        ("Duas falhas, uma vez cada", f"à noite: tampa aberta por 20{NB}min e ventoinha parada por 40{NB}min"),
    ]
    largura, vao = 3.95, 0.28
    for i, (titulo, corpo) in enumerate(comuns):
        x = ESQ + i * (largura + vao)
        d.retangulo(x, 1.95, largura, 1.33, GELO, nome=f"cartao:{i + 1}")
        d.texto(x + 0.22, 2.04, largura - 0.44, 0.3, titulo, 15, COBALTO, negrito=True, nome=f"cartao:{i + 1}:titulo")
        d.texto(x + 0.22, 2.4, largura - 0.44, 0.84, corpo, 13.5, TINTA, nome=f"cartao:{i + 1}:corpo")
    meio = LARG / 2 - 0.14
    linhas_tabela = [  # (linha de base, gêmeo + rotina), uma linha por assunto para comparar lado a lado
        ("Sem controle térmico", f"Peltier por histerese: 24 a 27{NB}°C das 6 às 20{NB}h, 20 a 23{NB}°C à noite"),
        (f"Luz das 6 às 18{NB}h", f"Luz das 4h30 às 18{NB}h; antes das 6{NB}h, mais vermelha"),
        (f"Rega por horário: às 7 e às 17{NB}h, 250{NB}mL", f"Rega quando o solo cai abaixo de 40{NB}%: 250{NB}mL, no máximo uma a cada 30{NB}min"),
        ("Sem alerta", "Alerta pelo resíduo do gêmeo"),
    ]
    topo, tam, passo_linha = 3.45, 14, 0.29
    altos = [max(linhas_de(a, tam, meio - 0.75), linhas_de(b, tam, meio - 0.75)) for a, b in linhas_tabela]
    fim = topo + 0.62 + sum(0.12 + n * passo_linha for n in altos) + 0.05
    if fim > 6.42:
        d.problemas.append(f"slide {d.numero}: as caixas das estratégias vão até {fim:.2f} pol")
    for k, (x, titulo, acento) in enumerate([(ESQ, "Linha de base", LARANJA), (ESQ + meio + 0.28, "Gêmeo + rotina", COBALTO)]):
        d.retangulo(x, topo, meio, fim - topo, None, borda=acento, espessura=1.5, nome=f"comparacao:{titulo}")
        d.retangulo(x, topo, meio, 0.5, acento, nome=f"comparacao:{titulo}:faixa")
        d.texto(x + 0.22, topo, meio - 0.44, 0.5, titulo, 16, BRANCO, negrito=True, ancora="m", nome=f"comparacao:{titulo}:titulo")
        y = topo + 0.64
        for par, n in zip(linhas_tabela, altos):
            d.retangulo(x + 0.24, y + 0.1, 0.1, 0.1, acento, nome="marcador")
            d.texto(x + 0.5, y, meio - 0.75, n * passo_linha + 0.08, par[k], tam, TINTA, nome="item")
            y += 0.12 + n * passo_linha
    d.fonte_dado("n = 3: três dias seguidos de uma rodada, com um clima e uma semente de ruído. Gerado por simulacao/simular.py.")


def painel_numeros(d: Deck, itens, x=9.1, y=1.55, passo=1.62):
    for i, (valor, legenda, tinta) in enumerate(itens, start=1):
        d.numero_grande(x, y, DIR - x, valor, legenda, tinta, tamanho=36, tam_legenda=13, alto_legenda=0.85,
                        nome=f"numero:{i}")
        y += passo


def resultado_temperatura(d: Deck) -> None:
    d.novo(
        [("Na simulação, a caixa ficou na faixa ", False), (f"77{NB}% do tempo, contra 41{NB}%", True), (" da rotina por horário", False)],
        "A faixa azul clara é o alvo, mais alta de dia e mais baixa à noite. A linha laranja é a linha de base, que "
        "acompanha o clima de fora. A linha azul escura é a caixa com gêmeo e rotina. Na média dos três dias, 77 por "
        "cento do tempo na faixa contra 41. Nos dois primeiros dias a diferença passa de 46 pontos; no dia 14 cai "
        "para 7, porque a tarde chegou a 31 graus lá fora e o Peltier no relé só aquece. É a nossa principal "
        "limitação e explica o desvio padrão grande. E uma leitura honesta: esse ganho vem do controle pela medida, "
        "a histerese, comparado com uma linha de base que não aquece. O modelo do gêmeo não entra nessa conta; ele "
        "entra no alerta de falha. O segundo resultado é o solo.",
    )
    d.imagem(IMG / "fig-temperatura.png", ESQ, 1.55, 8.3, 4.55, borda=None, nome="figura:temperatura", alinha="l")
    painel_numeros(d, [
        (f"77{NB}%", f"do tempo na faixa com gêmeo + rotina (77,3 ± 20,9{NB}%)", COBALTO),
        (f"41{NB}%", "com a linha de base (40,6 ± 7,0)", LARANJA),
    ], passo=1.2)
    x = 9.1
    d.retangulo(x, 3.95, DIR - x, 1.42, GELO, nome="por-dia")
    d.texto(x + 0.16, 4.02, DIR - x - 0.32, 1.3, [
        [("Por dia: gêmeo × base", {"negrito": True, "tinta": COBALTO})],
        f"12/12: 89,8{NB}% × 32,8{NB}%",
        f"13/12: 89,0{NB}% × 42,5{NB}%",
        f"14/12: 53,2{NB}% × 46,4{NB}%",
    ], 14, TINTA, apos=1, nome="por-dia:texto")
    d.retangulo(x, 5.47, DIR - x, 0.92, CIANO_CLARO, nome="leitura:fundo")
    d.texto(x + 0.16, 5.53, DIR - x - 0.32, 0.82, [[
        ("O ganho vem do controle pela medida", {"negrito": True}), (" (histerese). O modelo do gêmeo entra no alerta.", {}),
    ]], 13, COBALTO, nome="leitura")
    d.fonte_dado("Simulação de 12 a 14/12/2026; média ± desvio padrão entre os 3 dias de uma rodada. Fonte: simulacao/resultados/metricas.md.")


def resultado_solo(d: Deck) -> None:
    d.novo(
        [("Na simulação, ", False), (f"o solo não secou; na rotina, secou 23{NB}% do tempo", True), (". Custou mais água e energia", False)],
        "A rega por limiar manteve a umidade sempre acima de 35 por cento, que é o que chamamos de solo seco. A linha "
        "de base, que rega às sete e às dezessete horas, passou em média 23 por cento do tempo com o solo seco, e "
        "mais da metade do dia 14, o dia quente. Isso tem custo, e ele é parte do resultado: 83 por cento mais água, "
        "2750 mililitros contra 1500 em três dias, e quase cinco vezes a energia, 690 watts-hora contra 144, quase "
        "toda do Peltier, que na simulação consome 60 watts. A energia é estimada com potências nominais, não medida. "
        "Falta o terceiro resultado, que é o que só o gêmeo faz: as falhas.",
    )
    d.imagem(IMG / "fig-solo.png", ESQ, 1.55, 8.3, 4.55, borda=None, nome="figura:solo", alinha="l")
    painel_numeros(d, [
        (f"0{NB}%", f"do tempo com o solo abaixo de 35{NB}%; na base, média de 22,9{NB}% (0, 14,7 e 54,0{NB}% nos 3 dias)", COBALTO),
        (f"+83{NB}%", f"de água: 2.750{NB}mL em 11 regas, contra 1.500{NB}mL em 6", ALERTA),
        ("4,8×", f"a energia: 690{NB}Wh contra 144{NB}Wh, estimada na simulação", ALERTA),
    ], passo=1.55)
    d.fonte_dado(f"Simulação de 12 a 14/12/2026. Água e energia: um total por estratégia; energia com Peltier de 60{NB}W, ventoinhas de 5{NB}W e LEDs de 4{NB}W.")


def resultado_falhas(d: Deck) -> None:
    d.novo(
        [("Na simulação, o gêmeo acusou ", False), ("as duas falhas em 4 e 8 minutos", True), (", sem alarme fora das falhas e recuperação", False)],
        "A rotina por horário não percebe falha nenhuma: ela não olha sensor. Aqui está o que o modelo do gêmeo "
        "acrescenta. O gráfico é o resíduo, a medida menos a previsão, nos três dias. Sem falha ele fica perto de "
        "zero: o erro do gêmeo foi de 0,43 grau, e o limiar de alerta, 1,2 grau, é cerca de três vezes isso. As "
        "faixas vermelhas são as duas falhas injetadas. Com a tampa aberta, o alerta saiu em quatro minutos. Com a "
        "ventoinha parada, em oito; demora mais provavelmente porque a histerese compensa parte da perda, deixando o "
        "Peltier ligado por mais tempo; com um evento só, não dá para confirmar. Cada falha aconteceu uma vez só, então esses tempos são uma medida, não uma média. E nos três "
        "dias, fora das falhas e da meia hora seguinte a cada uma, não houve nenhum minuto de alerta. Para fechar, o que isso tudo sustenta e o que falta.",
    )
    d.imagem(IMG / "fig-residuo.png", ESQ, 1.55, 8.3, 4.55, borda=None, nome="figura:residuo", alinha="l")
    painel_numeros(d, [
        (f"4{NB}min", "da tampa aberta até o alerta (um evento)", COBALTO),
        (f"8{NB}min", "da ventoinha parada até o alerta (um evento)", COBALTO),
        (f"0{NB}min", "de alerta nos 3 dias, fora das falhas e dos 30 min seguintes a cada uma", COBALTO),
    ], passo=1.55)
    d.fonte_dado(f"Uma ocorrência de cada falha, sem repetição. RMSE fora das falhas: 0,43 ± 0,08{NB}°C (3 dias); o limiar de 1,2{NB}°C é cerca de 3 vezes isso.")


def fecho(d: Deck) -> None:
    d.novo(
        [("Na simulação, gêmeo + rotina venceu a rotina por horário; ", False), ("falta isolar o modelo e repetir o ensaio na caixa", True)],
        "Para fechar. Na simulação, gêmeo + rotina respondeu sim às três perguntas do slide 2: mais tempo na faixa, "
        "solo sem secar e as duas falhas percebidas dentro da meta de dez minutos. Com uma ressalva: a faixa e o solo "
        "vêm do controle pela medida; o que é do modelo do gêmeo é perceber as falhas, coisa que a rotina por horário "
        "não faz. Os limites: são dados simulados, de três dias de uma rodada. "
        "A linha de base não aquece, então não separamos o efeito do modelo do efeito da histerese. O ganho custou "
        "83 por cento mais água e quase cinco vezes a energia. E o Peltier no relé só aquece. Ainda na simulação, dá para "
        "rodar várias sementes e uma linha de base que também aquece, para isolar o modelo. Depois, na "
        "caixa, comparar a previsão do gêmeo com as medidas reais e repetir o experimento: ensaio de degrau para ajustar o modelo, linha de base contra gêmeo por pelo "
        "menos 24 horas cada, falha provocada e a latência da medida ao comando. O código, os dados e o passo a "
        "passo estão no repositório. Obrigado; ficamos com as perguntas.",
    )
    largura, vao = 3.95, 0.28
    colunas = [
        ("O que a simulação mostrou", COBALTO, [
            f"Temperatura na faixa 77{NB}% do tempo, contra 41{NB}%",
            f"Solo nunca abaixo de 35{NB}%; na rotina, 23{NB}% do tempo",
            f"Falhas em 4 e 8{NB}min, uma vez cada, sem alarme fora das falhas e dos 30{NB}min seguintes",
        ]),
        ("Limites", ALERTA, [
            "Dados simulados: 3 dias de uma rodada, um clima",
            "A linha de base não aquece: o efeito do modelo não foi isolado",
            f"Custo: +83{NB}% de água e 4,8× a energia; o Peltier no relé só aquece",
            "Segurança: falta autenticação na rede local e 5 testes pendentes",
        ]),
        ("Próximos passos", ATLANTICO, [
            "Simular várias sementes e uma base que aquece",
            "Comparar a previsão do gêmeo com as medidas reais da caixa",
            f"Na caixa: ensaio de degrau e base vs. gêmeo (24{NB}h+)",
            "Falha provocada, latência e autenticação local",
        ]),
    ]
    for i, (titulo, acento, itens) in enumerate(colunas):
        x = ESQ + i * (largura + vao)
        d.retangulo(x, 1.55, largura, 4.2, GELO, nome=f"cartao:{i + 1}")
        d.retangulo(x, 1.55, largura, 0.09, acento, nome=f"cartao:{i + 1}:acento")
        d.texto(x + 0.25, 1.78, largura - 0.5, 0.7, titulo, 16.5, acento, negrito=True, nome=f"cartao:{i + 1}:titulo")
        y = 2.36
        for item in itens:
            d.retangulo(x + 0.27, y + 0.1, 0.1, 0.1, acento, nome="marcador")
            linhas = linhas_de(item, 14, largura - 0.8)
            d.texto(x + 0.52, y, largura - 0.8, 1.05, item, 14, TINTA, nome="item")
            y += 0.13 + linhas * 0.28
        if y > 5.75:
            d.problemas.append(f"slide {d.numero}: a coluna '{titulo}' vai até {y:.2f} pol")
    d.retangulo(ESQ, 5.92, LARG, 0.62, COBALTO, nome="repositorio")
    d.texto(ESQ + 0.25, 5.92, LARG - 0.5, 0.62, [[
        ("Código, dados e como rodar:  ", {}), ("github.com/lecarnevali/iot-estufa", {"negrito": True, "fonte": MONO, "tamanho": 18}),
        ("  ·  pasta MiniEstufa", {}),
    ]], 15, BRANCO, ancora="m", nome="repositorio:texto")


def conferir(d: Deck) -> list[str]:
    problemas = list(d.problemas)
    total = len(d.prs.slides)
    if total > 15:
        problemas.append(f"{total} slides; o teto é 15")
    if d.videos != 3:
        problemas.append(f"{d.videos} vídeos embutidos; eram esperados 3")
    fontes = set()
    for slide in d.prs.slides:
        for forma in slide.shapes:
            if forma.has_text_frame:
                for paragrafo in forma.text_frame.paragraphs:
                    for trecho in paragrafo.runs:
                        if trecho.font.name:
                            fontes.add(trecho.font.name)
    estranhas = fontes - {"Poppins", MONO, GREGO}
    if estranhas:
        problemas.append(f"fontes fora do padrão: {sorted(estranhas)}")
    return problemas


def exportar_notas(d: Deck) -> None:
    """Grava ../notas.md: o título e a fala de cada slide, para ensaio e para os revisores do laço."""
    linhas = ["# Notas do apresentador", "",
              "Cada nota é cerca de um minuto de fala e termina com a ponte para o slide seguinte.",
              "A rubrica pede que todos falem. Divisão sugerida em quatro blocos, a confirmar pelo grupo: "
              "slides 1 a 4 (pergunta, trabalhos relacionados e bancada); 5 a 7 (arquitetura, dados e gêmeo); "
              "8 a 10 (plataforma, Grafana e segurança); 11 a 15 (experimento, resultados e fecho).", ""]
    for numero, slide in enumerate(d.prs.slides, start=1):
        titulo = slide.shapes.title.text_frame.text if slide.shapes.title is not None else ""
        linhas += [f"## Slide {numero}: {titulo}", "", slide.notes_slide.notes_text_frame.text, ""]
    (RAIZ / "notas.md").write_text("\n".join(linhas), encoding="utf-8")


def main() -> int:
    d = Deck(AQUI / "FEI_TEMPLATE_2024.pptx", RODAPE)
    capa(d)
    pergunta(d)
    relacionados(d)
    bancada(d)
    arquitetura(d)
    modelo_de_dados(d)
    gemeo(d)
    plataforma(d)
    grafana(d)
    seguranca(d)
    experimento(d)
    resultado_temperatura(d)
    resultado_solo(d)
    resultado_falhas(d)
    fecho(d)
    d.salvar(SAIDA)
    exportar_notas(d)
    problemas = conferir(d)
    print(f"gravado {SAIDA} · {len(d.prs.slides)} slides · {d.videos} vídeos · {SAIDA.stat().st_size / 2**20:.1f} MiB")
    for problema in problemas:
        print("PROBLEMA:", problema)
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(main())
