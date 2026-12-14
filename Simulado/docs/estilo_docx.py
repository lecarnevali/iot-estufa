"""Aplica a identidade visual do projeto ao DOCX gerado pelo Pandoc.

Uso: python estilo_docx.py <arquivo.docx>. O script é idempotente: reaplicá-lo dá o mesmo resultado,
então o próprio DOCX pode servir de referência de estilos na geração seguinte.
"""
import sys
from copy import deepcopy

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.text.run import Run

# Paleta do projeto (a mesma dos diagramas).
COBALTO, ATLANTICO, TINTA, CINZA, BORDA, CLARO = "243574", "006EAA", "1F2933", "55575A", "B7C3D6", "F2F6F8"
FONTE, FONTE_CODIGO = "Calibri", "Consolas"
RODAPE = "Estufas de morango com IoT"
TWIPS_POR_CM = 1440 / 2.54
TEXTO_RETRATO, TEXTO_PAISAGEM = 16.0, 25.7  # largura útil da página, em cm
TEMA = ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme")


def definir_fonte(rpr, nome):
    fontes = rpr.find(qn("w:rFonts"))
    if fontes is None:
        fontes = OxmlElement("w:rFonts")
        rpr.insert(0, fontes)
    for atributo in TEMA:
        fontes.attrib.pop(qn(atributo), None)
    for atributo in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        fontes.set(qn(atributo), nome)


def estilo(doc, nome, tamanho=None, cor=None, negrito=None, italico=False, antes=None, depois=None,
           alinhamento=None, fonte=FONTE):
    if nome not in [s.name for s in doc.styles]:
        return None
    s = doc.styles[nome]
    definir_fonte(s.element.get_or_add_rPr(), fonte)
    if tamanho:
        s.font.size = Pt(tamanho)
    if cor:
        s.font.color.rgb = RGBColor.from_string(cor)
    if negrito is not None:
        s.font.bold = negrito
    s.font.italic = italico
    formato = getattr(s, "paragraph_format", None)
    if formato is not None:
        if antes is not None:
            formato.space_before = Pt(antes)
        if depois is not None:
            formato.space_after = Pt(depois)
        if alinhamento is not None:
            formato.alignment = alinhamento
    return s


def borda(pai, lado, valor="single", tamanho=4, cor=BORDA):
    el = pai.find(qn(f"w:{lado}"))
    if el is None:
        el = OxmlElement(f"w:{lado}")
        pai.append(el)
    el.set(qn("w:val"), valor)
    el.set(qn("w:sz"), str(tamanho))
    el.set(qn("w:space"), "0")
    el.set(qn("w:color"), cor)


def substituir(pai, tag):
    antigo = pai.find(qn(tag))
    if antigo is not None:
        pai.remove(antigo)
    novo = OxmlElement(tag)
    pai.append(novo)
    return novo


def sombrear(celula, cor):
    tcpr = celula._tc.get_or_add_tcPr()
    antigo = tcpr.find(qn("w:shd"))
    if antigo is not None:
        tcpr.remove(antigo)
    if cor:
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), cor)
        tcpr.append(shd)


def marcar_linha(linha, tag):
    trpr = linha._tr.get_or_add_trPr()
    if trpr.find(qn(tag)) is None:
        trpr.append(OxmlElement(tag))


def formatar_estilos(doc):
    padrao = doc.styles.element.find(qn("w:docDefaults")).find(qn("w:rPrDefault")).find(qn("w:rPr"))
    definir_fonte(padrao, FONTE)
    for nome in ("Normal", "Body Text", "First Paragraph", "Compact"):
        estilo(doc, nome, tamanho=10.5, cor=TINTA)
    for nome in ("Body Text", "First Paragraph"):
        s = doc.styles[nome] if nome in [x.name for x in doc.styles] else None
        if s is not None:
            s.paragraph_format.space_after = Pt(6)
            s.paragraph_format.line_spacing = 1.15
    estilo(doc, "Title", tamanho=24, cor=COBALTO, negrito=True, antes=0, depois=2, alinhamento=WD_ALIGN_PARAGRAPH.LEFT)
    subtitulo = estilo(doc, "Subtitle", tamanho=13, cor=CINZA, negrito=False, antes=0, depois=16,
                       alinhamento=WD_ALIGN_PARAGRAPH.LEFT)
    if subtitulo is not None:
        ppr = subtitulo.element.get_or_add_pPr()
        bordas = substituir(ppr, "w:pBdr")
        borda(bordas, "bottom", tamanho=12, cor=ATLANTICO)
        bordas.find(qn("w:bottom")).set(qn("w:space"), "6")
    estilo(doc, "Heading 1", tamanho=17, cor=COBALTO, negrito=True, antes=18, depois=6)
    estilo(doc, "Heading 2", tamanho=15, cor=COBALTO, negrito=True, antes=16, depois=4)
    estilo(doc, "Heading 3", tamanho=14, cor=ATLANTICO, negrito=True, antes=12, depois=3)
    estilo(doc, "Heading 4", tamanho=12, cor=COBALTO, negrito=True, antes=10, depois=2)
    estilo(doc, "Verbatim Char", tamanho=9.5, cor=TINTA, fonte=FONTE_CODIGO)
    estilo(doc, "Hyperlink", cor=ATLANTICO)
    estilo(doc, "Image Caption", tamanho=9, cor=CINZA, italico=True, antes=2, depois=12,
           alinhamento=WD_ALIGN_PARAGRAPH.CENTER)
    estilo(doc, "Captioned Figure", alinhamento=WD_ALIGN_PARAGRAPH.CENTER, antes=6, depois=0)


def inicio_paisagem(doc):
    """Primeiro parágrafo da parte em paisagem: o título "Orion" depois do "Apêndice"."""
    no_apendice = False
    for paragrafo in doc.paragraphs:
        if paragrafo.text.startswith("Apêndice"):
            no_apendice = True
        elif no_apendice and paragrafo.style.name.startswith("Heading") and paragrafo.text == "Orion":
            return paragrafo._p
    return None


def em_paisagem(doc, elemento):
    inicio = inicio_paisagem(doc)
    if inicio is None:
        return False
    corpo = list(doc.element.body)
    while elemento.getparent() is not doc.element.body:
        elemento = elemento.getparent()
    return corpo.index(elemento) >= corpo.index(inicio)


def sem_quebra_em_ngsi_ld(r):
    """Troca o hífen de "ngsi-ld" por um hífen inseparável, para a URN não quebrar ali."""
    for t in r.findall(qn("w:t")):
        if "ngsi-ld" not in (t.text or ""):
            continue
        partes = t.text.split("ngsi-ld")
        novos = []
        for k, parte in enumerate(partes):
            if k:
                novos += [("w:t", "ngsi"), ("w:noBreakHyphen", None), ("w:t", "ld")]
            if parte:
                novos.append(("w:t", parte))
        posicao = list(r).index(t)
        r.remove(t)
        for deslocamento, (tag, texto) in enumerate(novos):
            el = OxmlElement(tag)
            if texto is not None:
                el.text = texto
                el.set(qn("xml:space"), "preserve")
            r.insert(posicao + deslocamento, el)


def fixar_larguras(tabela, largura_cm):
    """Largura total fixa, com as proporções de coluna que o Pandoc calculou."""
    alvo = round(largura_cm * TWIPS_POR_CM)
    grade = tabela._tbl.tblGrid
    colunas = grade.findall(qn("w:gridCol"))
    pesos = [int(c.get(qn("w:w")) or 0) for c in colunas]
    if not all(pesos):
        pesos = [1] * len(colunas)
    larguras = [round(alvo * w / sum(pesos)) for w in pesos]
    for coluna, largura in zip(colunas, larguras):
        coluna.set(qn("w:w"), str(largura))
    tblpr = tabela._tbl.tblPr
    tblw = substituir(tblpr, "w:tblW")
    tblw.set(qn("w:w"), str(alvo))
    tblw.set(qn("w:type"), "dxa")
    substituir(tblpr, "w:tblLayout").set(qn("w:type"), "fixed")
    for linha in tabela.rows:
        for celula, largura in zip(linha._tr.findall(qn("w:tc")), larguras):
            tcpr = celula.get_or_add_tcPr()
            tcw = substituir(tcpr, "w:tcW")
            tcw.set(qn("w:w"), str(largura))
            tcw.set(qn("w:type"), "dxa")


def formatar_tabelas(doc):
    for tabela in doc.tables:
        colunas = len(tabela._tbl.tblGrid.findall(qn("w:gridCol")))
        if em_paisagem(doc, tabela._tbl):
            # Tabelas curtas de três colunas não precisam da largura toda da página paisagem.
            fixar_larguras(tabela, TEXTO_PAISAGEM * (0.65 if colunas == 3 else 1))
        else:
            fixar_larguras(tabela, TEXTO_RETRATO)
        tblpr = tabela._tbl.tblPr
        bordas = substituir(tblpr, "w:tblBorders")
        borda(bordas, "top", tamanho=8, cor=COBALTO)
        borda(bordas, "bottom", tamanho=8, cor=COBALTO)
        borda(bordas, "insideH", tamanho=2, cor=BORDA)
        for lado in ("left", "right", "insideV"):
            borda(bordas, lado, valor="nil", tamanho=0)
        margens = substituir(tblpr, "w:tblCellMar")
        for lado, valor in (("top", 45), ("bottom", 45), ("left", 85), ("right", 85)):
            el = OxmlElement(f"w:{lado}")
            el.set(qn("w:w"), str(valor))
            el.set(qn("w:type"), "dxa")
            margens.append(el)
        linhas = tabela.rows
        manter_junta = len(linhas) <= 14  # tabelas curtas não se partem entre páginas
        seguinte = tabela._tbl.getnext()
        estilo_seguinte = seguinte.find(qn("w:pPr") + "/" + qn("w:pStyle")) if seguinte is not None else None
        # Uma nota logo depois da tabela fica com ela; um rótulo que abre outra tabela, não.
        nota_depois = (seguinte is not None and seguinte.tag == qn("w:p")
                       and (estilo_seguinte is None or "Heading" not in estilo_seguinte.get(qn("w:val")))
                       and (seguinte.getnext() is None or seguinte.getnext().tag != qn("w:tbl")))
        for i, linha in enumerate(linhas):
            marcar_linha(linha, "w:cantSplit")
            if i == 0:
                marcar_linha(linha, "w:tblHeader")
            for celula in linha.cells:
                sombrear(celula, COBALTO if i == 0 else (CLARO if i % 2 == 0 else None))
                celula.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                for paragrafo in celula.paragraphs:
                    formato = paragrafo.paragraph_format
                    formato.space_before = Pt(1)
                    formato.space_after = Pt(1)
                    formato.line_spacing = 1.0
                    formato.keep_with_next = manter_junta and (i < len(linhas) - 1 or nota_depois)
                    for r in paragrafo._p.iter(qn("w:r")):
                        run = Run(r, paragrafo)
                        rstyle = r.rPr.find(qn("w:rStyle")) if r.rPr is not None else None
                        codigo = rstyle is not None and rstyle.get(qn("w:val")) == "VerbatimChar"
                        run.font.size = Pt(8.5 if codigo else 9)
                        if codigo:
                            sem_quebra_em_ngsi_ld(r)
                        if i == 0:
                            run.font.bold = True
                            run.font.color.rgb = RGBColor.from_string("FFFFFF")
        anterior = tabela._tbl.getprevious()
        texto_anterior = "".join(t.text or "" for t in anterior.iter(qn("w:t"))) if anterior is not None else ""
        if anterior is not None and anterior.tag == qn("w:p") and len(texto_anterior) < 150:  # só rótulos curtos
            ppr = anterior.get_or_add_pPr()
            if ppr.find(qn("w:keepNext")) is None:
                ppr.append(OxmlElement("w:keepNext"))


def formatar_imagens(doc):
    for forma in doc.inline_shapes:
        if em_paisagem(doc, forma._inline):
            largura_max, altura_max = Cm(24), Cm(13)  # cabe com o título e o parágrafo da seção
        else:
            largura_max, altura_max = Cm(TEXTO_RETRATO), Cm(9)
        escala = min(largura_max / forma.width, altura_max / forma.height)
        forma.width, forma.height = int(forma.width * escala), int(forma.height * escala)


def pagina(secao, paisagem):
    secao.orientation = WD_ORIENT.LANDSCAPE if paisagem else WD_ORIENT.PORTRAIT
    largura, altura = Cm(21), Cm(29.7)
    secao.page_width, secao.page_height = (altura, largura) if paisagem else (largura, altura)
    margem = Cm(2) if paisagem else Cm(2.5)
    secao.top_margin = secao.bottom_margin = Cm(2)
    secao.left_margin = secao.right_margin = margem
    secao.header_distance = secao.footer_distance = Cm(1)


def formatar_paginas(doc):
    """Texto principal em retrato e apêndice em paisagem, com numeração no rodapé."""
    for secao in doc.sections[:-1]:  # desfaz seções de uma execução anterior
        secao._sectPr.getparent().remove(secao._sectPr)
    final = doc.sections[-1]
    for referencia in final._sectPr.findall(qn("w:headerReference")) + final._sectPr.findall(qn("w:footerReference")):
        final._sectPr.remove(referencia)  # o rodapé é recriado abaixo
    for rid, relacao in list(doc.part.rels.items()):  # descarta cabeçalhos e rodapés herdados da referência
        if relacao.reltype.endswith(("/header", "/footer")):
            del doc.part.rels[rid]
    pagina(final, paisagem=False)
    inicio = inicio_paisagem(doc)
    if inicio is not None:  # a abertura do apêndice fica em retrato; as tabelas e os MERs, em paisagem
        anterior = inicio.getprevious()
        if anterior is None or anterior.tag != qn("w:p"):
            anterior = OxmlElement("w:p")
            inicio.addprevious(anterior)
        anterior.get_or_add_pPr().append(deepcopy(final._sectPr))
        pagina(doc.sections[-1], paisagem=True)
        apendice = next((p for p in doc.paragraphs if p.text.startswith("Apêndice") and p.style.name.startswith("Heading")), None)
        if apendice is not None:
            apendice.paragraph_format.page_break_before = True  # o apêndice abre página com as convenções juntas
        cygnus = next((p for p in doc.paragraphs if p.text == "Cygnus" and p.style.name.startswith("Heading")), None)
        if cygnus is not None:
            cygnus.paragraph_format.page_break_before = True  # o MER Cygnus abre a página com o seu título
    doc.sections[0].footer.is_linked_to_previous = False  # as seções seguintes herdam este rodapé
    rodape = doc.sections[0].footer
    for paragrafo in rodape.paragraphs[1:]:
        paragrafo._p.getparent().remove(paragrafo._p)
    paragrafo = rodape.paragraphs[0]
    for filho in list(paragrafo._p):
        if filho.tag != qn("w:pPr"):
            paragrafo._p.remove(filho)
    paragrafo.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    trechos = [paragrafo.add_run(f"{RODAPE}  ·  ")]
    for tipo, conteudo in (("begin", None), ("instr", " PAGE "), ("separate", None), ("texto", "1"), ("end", None)):
        trecho = paragrafo.add_run("1" if tipo == "texto" else None)
        if tipo == "instr":
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = conteudo
            trecho._r.append(el)
        elif tipo != "texto":
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tipo)
            trecho._r.append(el)
        trechos.append(trecho)
    for trecho in trechos:
        trecho.font.size = Pt(8.5)
        trecho.font.color.rgb = RGBColor.from_string(CINZA)


def descartar_imagens_sem_uso(doc):
    """Remove as imagens herdadas do DOCX de referência que o documento não usa."""
    usadas = {blip.get(qn("r:embed")) for blip in doc.element.body.iter(qn("a:blip"))}
    for rid, relacao in list(doc.part.rels.items()):
        if relacao.reltype.endswith("/image") and rid not in usadas:
            del doc.part.rels[rid]


if __name__ == "__main__":
    caminho = sys.argv[1]
    documento = Document(caminho)
    formatar_estilos(documento)
    formatar_tabelas(documento)
    formatar_imagens(documento)
    formatar_paginas(documento)
    descartar_imagens_sem_uso(documento)
    documento.save(caminho)
