"""Gera os diagramas draw.io e PNG dos modelos DBML."""
from html import escape
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree as ET

base = Path(__file__).resolve().parent
field_pattern = r"^\s*(\w+) (\w+(?:\([\d,]+\))?) \[([^\]]+)\]"

# Paleta do projeto: cobalto e atlântico.
COBALTO = "#243574"     # cabeçalho das tabelas e título
ATLANTICO = "#006EAA"   # relacionamentos
TINTA = "#1F2933"       # texto dos campos
CINZA_TEXTO = "#55575A" # tipos e PK/FK
BORDA = "#B7C3D6"       # contorno das tabelas
CLARO = "#F2F6F8"       # faixa da nota

# Conversão das coordenadas do draw.io (px) para o PNG (pt). As tabelas do Graphviz são mais
# estreitas que as caixas de 360 px do draw.io, então o eixo x encolhe mais que o y.
ESCALA_X, ESCALA_Y = 0.62, 0.95


def gerar_drawio(nome, titulo, tabelas, referencias, posicoes, conexoes, largura=266):
    arquivo = ET.Element("mxfile", {"host": "app.diagrams.net"})
    diagrama = ET.SubElement(arquivo, "diagram", {"id": nome, "name": titulo})
    page_width = max(1050, max(x for x, _ in posicoes.values()) + largura + 32)
    page_height = max(620, max(posicoes[tabela][1] + 92 + 22 * len(re.findall(field_pattern, corpo, re.M))
                               for tabela, corpo in tabelas))
    grafo = ET.SubElement(diagrama, "mxGraphModel", {
        "page": "1", "pageWidth": str(page_width), "pageHeight": str(page_height),
    })
    raiz = ET.SubElement(grafo, "root")
    ET.SubElement(raiz, "mxCell", {"id": "0"})
    ET.SubElement(raiz, "mxCell", {"id": "1", "parent": "0"})
    fks = {(filho, campo) for _, _, _, filho, campo in referencias}

    def caixa(identificador, texto, estilo, x, y, largura, altura, pai="1"):
        celula = ET.SubElement(raiz, "mxCell", {
            "id": identificador, "value": texto, "style": estilo, "vertex": "1", "parent": pai,
        })
        ET.SubElement(celula, "mxGeometry", {
            "x": str(x), "y": str(y), "width": str(largura), "height": str(altura), "as": "geometry",
        })

    caixa("titulo", titulo, f"text;align=left;verticalAlign=middle;fontSize=24;fontStyle=1;fontColor={COBALTO};", 36, 20, 620, 34)
    for tabela, corpo in tabelas:
        campos = re.findall(field_pattern, corpo, flags=re.M)
        nota = re.search(r"^\s*Note: '([^']+)'", corpo, flags=re.M)
        chave_composta = re.search(r"^\s*\(([^)]+)\) \[pk\]", corpo, flags=re.M)
        pks = set(chave_composta[1].split(", ")) if chave_composta else set()
        x, y = posicoes[tabela]
        caixa(tabela, tabela, f"swimlane;startSize=34;rounded=0;fillColor={COBALTO};swimlaneFillColor=#ffffff;strokeColor={BORDA};fontColor=#ffffff;fontStyle=1;fontSize=15;collapsible=0;", x, y, largura, 34 + 22 * len(campos) + 26)
        for linha, (campo, tipo, opcoes) in enumerate(campos):
            chave = "PK " if "pk" in opcoes.split(", ") or campo in pks else ""
            if (tabela, campo) in fks:
                chave += "FK "
            caixa(f"{tabela}-{campo}", f"{chave}{campo}  ·  {tipo}", f"text;align=left;spacingLeft=10;verticalAlign=middle;fontSize=12;fontColor={TINTA};", 0, 34 + 22 * linha, largura, 22, tabela)
        if nota:
            caixa(f"{tabela}-nota", nota[1], f"align=left;spacingLeft=10;verticalAlign=middle;fontSize=11;fillColor={CLARO};strokeColor=none;fontColor={CINZA_TEXTO};", 0, 34 + 22 * len(campos), largura, 26, tabela)

    for pai, _, operador, filho, _ in referencias:
        portas = ""
        if (pai, filho) in conexoes:
            saida_x, saida_y, entrada_x, entrada_y = conexoes[pai, filho]
            portas = f"exitX={saida_x};exitY={saida_y};entryX={entrada_x};entryY={entrada_y};"
        # Notação pé de galinha: barra dupla no lado 1; círculo e pé de galinha (0..N) ou barra (0..1) no outro.
        marcador_fim = "ERzeroToMany" if operador == "<" else "ERzeroToOne"
        celula = ET.SubElement(raiz, "mxCell", {
            "id": f"ref-{pai}-{filho}", "value": "", "edge": "1", "parent": "1",
            "source": pai, "target": filho,
            "style": f"edgeStyle=orthogonalEdgeStyle;startArrow=ERmandOne;endArrow={marcador_fim};startFill=0;endFill=0;"
                     f"strokeColor={ATLANTICO};strokeWidth=2;"
                     f"{portas}"
                     "labelBackgroundColor=#ffffff;fontSize=12;",
        })
        ET.SubElement(celula, "mxGeometry", {"relative": "1", "as": "geometry"})
    ET.indent(arquivo, space="  ")
    ET.ElementTree(arquivo).write(base / f"{nome}.drawio", encoding="utf-8", xml_declaration=True)


def gerar_png(nome, titulo, tables, relations, posicoes):
    foreign_keys = {(child, fk) for _, _, _, child, fk in relations}
    dot = ['digraph {',
           # Mesmas posições do draw.io (centro de cada tabela, em pontos), com arestas ortogonais.
           'graph [layout=neato, inputscale=72, splines=ortho, bgcolor="white", pad=0.12, dpi=240];',
           # Linha vazia sob o título para afastá-lo das tabelas.
           f'graph [label=<<TABLE BORDER="0" CELLPADDING="0" CELLSPACING="0"><TR><TD>{escape(titulo)}</TD></TR>'
           f'<TR><TD HEIGHT="22"></TD></TR></TABLE>>, labelloc=t, fontname="Helvetica-Bold", fontsize=18, fontcolor="{COBALTO}"];',
           f'node [shape=plain, fontname="Helvetica", fontsize=12, fontcolor="{TINTA}"];',
           f'edge [dir=none, color="{ATLANTICO}", penwidth=1.7, fontname="Helvetica", fontsize=11, fontcolor="{TINTA}"];']
    for table, body in tables:
        rows = [f'<TR><TD COLSPAN="2" BGCOLOR="{COBALTO}"><FONT COLOR="white"><B>{table}</B></FONT></TD></TR>']
        composite = re.search(r"^\s*\(([^)]+)\) \[pk\]", body, flags=re.M)
        primary_keys = set(composite[1].split(", ")) if composite else set()
        for field, kind, settings in re.findall(field_pattern, body, flags=re.M):
            labels = []
            if "pk" in settings.split(", ") or field in primary_keys:
                labels.append("PK")
            if (table, field) in foreign_keys:
                labels.append("FK")
            key = "/".join(labels)
            field_text = "<B>" + field + "</B>" if key else field
            rows.append(f'<TR><TD ALIGN="LEFT">{field_text}</TD><TD ALIGN="RIGHT"><FONT POINT-SIZE="11" COLOR="{CINZA_TEXTO}">{escape(key or kind)}</FONT></TD></TR>')
        note = re.search(r"^\s*Note: '([^']+)'", body, flags=re.M)
        if note:
            rows.append(f'<TR><TD COLSPAN="2" ALIGN="LEFT" BGCOLOR="{CLARO}"><FONT POINT-SIZE="10" COLOR="{CINZA_TEXTO}">{escape(note[1])}</FONT></TD></TR>')
        label = f'<TABLE BORDER="1" COLOR="{BORDA}" CELLBORDER="0" CELLSPACING="0" CELLPADDING="4">' + ''.join(rows) + '</TABLE>'
        x, y = posicoes[table]
        altura = 34 + 22 * len(re.findall(field_pattern, body, flags=re.M)) + 26
        centro_x, centro_y = (x + 180) * ESCALA_X, -(y + altura / 2) * ESCALA_Y
        dot.append(f'{table} [label=<{label}>, pos="{centro_x:.0f},{centro_y:.0f}!"];')
    for parent, _, op, child, _ in relations:
        # Notação pé de galinha: barra dupla no lado 1; círculo e pé de galinha (0..N) ou barra (0..1) no outro.
        cabeca = "crowodot" if op == "<" else "teeodot"
        dot.append(f'{parent} -> {child} [dir=both, arrowtail=teetee, arrowhead={cabeca}, arrowsize=0.9];')
    dot.append("}")
    subprocess.run(["dot", "-Tpng", "-o", str(base / nome)],
                   input="\n".join(dot), text=True, check=True)


def gerar_modelo(nome, titulo, posicoes, conexoes, largura=266):
    dbml = (base / f"{nome}.dbml").read_text()
    tabelas = re.findall(r"^Table (\w+) \{\n(.*?)^\}", dbml, flags=re.M | re.S)
    referencias = re.findall(r"^Ref: (\w+)\.(\w+) ([<-]) (\w+)\.(\w+)$", dbml, flags=re.M)
    gerar_drawio(nome, titulo, tabelas, referencias, posicoes, conexoes, largura)
    gerar_png(f"{nome}.png", titulo, tabelas, referencias, posicoes)


gerar_modelo(
    "mer-orion", "MER Orion — contexto das estufas",
    {"Estufa": (214, 80), "Sensor": (36, 250), "Actuator": (392, 250)},
    {("Estufa", "Sensor"): (.25, 1, .5, 0), ("Estufa", "Actuator"): (.75, 1, .5, 0)},
)
gerar_modelo(
    "mer-cygnus", "MER Cygnus",
    # Fazenda e cultivo no alto, estufa no centro com sensores abaixo e atuadores à direita.
    {"dim_cultivo": (36, 90), "dim_fazenda": (428, 90),
     "fato_amostra_estufa": (36, 250), "dim_estufa": (428, 250), "dim_atuador": (820, 250),
     "dim_tipo_atuador": (1212, 250), "dim_sensor": (428, 480), "fato_estado_atuador": (820, 480)},
    {},  # o draw.io roteia as arestas do Cygnus sozinho
    largura=360,
)
