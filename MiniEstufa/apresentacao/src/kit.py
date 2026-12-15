"""Primitivas para montar o deck sobre o template FEI_TEMPLATE_2024.pptx com python-pptx.

Medidas em polegadas (slide de 13,33 x 7,5). Cada caixa de texto é medida com a fonte Poppins antes de ir para o
slide; o que não cabe entra em `Deck.problemas` e aparece na conferência mecânica.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.util import Emu, Pt

COBALTO = "223D7C"
ATLANTICO = "006EAC"
CIANO = "5BC0D0"
CIANO_CLARO = "D9F0F5"
GELO = "F2F5FA"
TINTA = "1F2937"
CINZA = "6B7280"
CINZA_ESCURO = "4B5563"
CINZA_CLARO = "D5DAE1"
LARANJA = "D9730D"
VERDE = "1B7F3B"
ALERTA = "B42318"  # custo, limite e alerta; o laranja fica só para a linha de base
BRANCO = "FFFFFF"

ESQ, DIR = 0.46, 12.87
LARG = DIR - ESQ
TOPO, BASE = 1.55, 6.8

FONTES = Path.home() / "Library" / "Fonts"
NS_A = "http://schemas.openxmlformats.org/drawingml/2006/main"
ALINHA = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}
ANCORA = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}


def pol(valor: float) -> Emu:
    return Emu(int(round(valor * 914400)))


def cor(hexa: str) -> RGBColor:
    return RGBColor.from_string(hexa)


_cache: dict[tuple[bool, float], ImageFont.FreeTypeFont] = {}


def _fonte(negrito: bool, tamanho: float) -> ImageFont.FreeTypeFont:
    chave = (negrito, tamanho)
    if chave not in _cache:
        arquivo = FONTES / ("Poppins-Bold.ttf" if negrito else "Poppins-Regular.ttf")
        _cache[chave] = ImageFont.truetype(str(arquivo), int(round(tamanho * 10)))
    return _cache[chave]


def linhas_de(texto: str, tamanho: float, largura: float, negrito: bool = False) -> int:
    """Quantas linhas o texto ocupa numa caixa com a largura dada (em polegadas)."""
    fonte = _fonte(negrito, tamanho)
    limite = largura * 72 * 10
    linhas, atual = 1, ""
    for palavra in texto.split(" "):
        tentativa = f"{atual} {palavra}".strip()
        if fonte.getlength(tentativa) <= limite or not atual:
            atual = tentativa
        else:
            linhas += 1
            atual = palavra
    return linhas


def largura_de(texto: str, tamanho: float, negrito: bool = False) -> float:
    """Largura do texto em polegadas, numa linha só."""
    return _fonte(negrito, tamanho).getlength(texto) / 720


def _normalizar(paragrafos) -> list[list[tuple[str, dict]]]:
    """Aceita texto, lista de textos ou lista de parágrafos com trechos (texto, estilo)."""
    if isinstance(paragrafos, str):
        paragrafos = [paragrafos]
    saida = []
    for paragrafo in paragrafos:
        if isinstance(paragrafo, str):
            saida.extend([(linha, {})] for linha in paragrafo.split("\n"))
        else:
            saida.append([(item, {}) if isinstance(item, str) else item for item in paragrafo])
    return saida


class Deck:
    def __init__(self, template: Path, rodape: str) -> None:
        self.prs = Presentation(str(template))
        lista = self.prs.slides._sldIdLst
        for item in list(lista):
            self.prs.part.drop_rel(item.rId)
            lista.remove(item)
        self.layouts = {layout.name: layout for layout in self.prs.slide_layouts}
        self.rodape = rodape
        self.numero = 0
        self.slide = None
        self.problemas: list[str] = []
        self.videos = 0

    # ------------------------------------------------------------------ slides

    def novo(self, titulo: list[tuple[str, bool]], notas: str, layout: str = "Conteúdo 2"):
        self.slide = self.prs.slides.add_slide(self.layouts[layout])
        self.numero += 1
        for ph in list(self.slide.placeholders):
            indice = ph.placeholder_format.idx
            if indice == 0:
                ph.left, ph.top, ph.width, ph.height = pol(0.36), pol(0.2), pol(10.75), pol(1.13)
                quadro = ph.text_frame
                paragrafo = quadro.paragraphs[0]
                for texto, negrito in titulo:
                    trecho = paragrafo.add_run()
                    trecho.text = texto
                    trecho.font.bold = negrito
                    trecho.font.size = Pt(26)
                inteiro = "".join(t for t, _ in titulo)
                if linhas_de(inteiro, 26, 10.55, negrito=True) > 2:
                    self.problemas.append(f"slide {self.numero}: título passa de duas linhas")
                if len(inteiro) > 110:
                    self.problemas.append(f"slide {self.numero}: título com {len(inteiro)} caracteres")
            elif indice == 19:
                ph.text_frame.text = self.rodape
            elif indice == 20:
                ph.text_frame.text = str(self.numero)
            else:
                ph._element.getparent().remove(ph._element)
        self.notas(notas)
        return self.slide

    def notas(self, texto: str) -> None:
        if not texto.strip():
            self.problemas.append(f"slide {self.numero}: sem notas")
        self.slide.notes_slide.notes_text_frame.text = texto.strip()

    # ------------------------------------------------------------------- texto

    def texto(self, x, y, w, h, paragrafos, tamanho=15, tinta=TINTA, negrito=False, alinha="l", ancora="t",
              entre=1.12, apos=6, fonte="Poppins", nome="texto"):
        caixa = self.slide.shapes.add_textbox(pol(x), pol(y), pol(w), pol(h))
        caixa.name = nome
        quadro = caixa.text_frame
        quadro.word_wrap = True
        quadro.margin_left = quadro.margin_right = quadro.margin_top = quadro.margin_bottom = 0
        quadro.vertical_anchor = ANCORA[ancora]
        altura = 0.0
        dados = _normalizar(paragrafos)
        for i, trechos in enumerate(dados):
            paragrafo = quadro.paragraphs[0] if i == 0 else quadro.add_paragraph()
            paragrafo.alignment = ALINHA[alinha]
            paragrafo.line_spacing = entre
            paragrafo.space_after = Pt(apos if i < len(dados) - 1 else 0)
            maior, algum_negrito = tamanho, negrito
            for conteudo, estilo in trechos:
                trecho = paragrafo.add_run()
                trecho.text = conteudo
                trecho.font.name = estilo.get("fonte", fonte)
                trecho.font.size = Pt(estilo.get("tamanho", tamanho))
                trecho.font.bold = estilo.get("negrito", negrito)
                trecho.font.color.rgb = cor(estilo.get("tinta", tinta))
                if estilo.get("italico"):
                    trecho.font.italic = True
                if estilo.get("nivel"):  # "sub" ou "sobre": índice ou expoente
                    trecho.font._element.set("baseline", "-25000" if estilo["nivel"] == "sub" else "30000")
                maior = max(maior, estilo.get("tamanho", tamanho))
                algum_negrito = algum_negrito or estilo.get("negrito", False)
            inteiro = "".join(c for c, _ in trechos)
            n = linhas_de(inteiro, maior, w, algum_negrito)
            altura += n * maior * entre * 1.25 / 72 + (apos / 72 if i < len(dados) - 1 else 0)
        if altura > h + 0.04:
            self.problemas.append(
                f"slide {self.numero}: texto '{nome}' pede {altura:.2f} pol e a caixa tem {h:.2f} "
                f"({''.join(c for c, _ in dados[0])[:40]}…)"
            )
        if y + max(altura, 0) > 7.0 and y < 6.95:
            self.problemas.append(f"slide {self.numero}: texto '{nome}' passa do rodapé")
        return caixa

    # ------------------------------------------------------------------ formas

    def retangulo(self, x, y, w, h, preenchimento=GELO, borda=None, espessura=1.0, nome="forma", forma=MSO_SHAPE.RECTANGLE,
                  tracejado=False):
        peca = self.slide.shapes.add_shape(forma, pol(x), pol(y), pol(w), pol(h))
        peca.name = nome
        peca.shadow.inherit = False
        if preenchimento is None:
            peca.fill.background()
        else:
            peca.fill.solid()
            peca.fill.fore_color.rgb = cor(preenchimento)
        if borda is None:
            peca.line.fill.background()
        else:
            peca.line.color.rgb = cor(borda)
            peca.line.width = Pt(espessura)
            if tracejado:
                peca.line.dash_style = MSO_LINE.DASH
        return peca

    def selo(self, x, y, numero, diametro=0.36, preenchimento=COBALTO, tinta=BRANCO, tamanho=13):
        """Círculo numerado; (x, y) é o centro."""
        peca = self.retangulo(x - diametro / 2, y - diametro / 2, diametro, diametro, preenchimento, borda=BRANCO,
                              espessura=1.25, nome=f"selo:{numero}", forma=MSO_SHAPE.OVAL)
        quadro = peca.text_frame
        quadro.margin_left = quadro.margin_right = quadro.margin_top = quadro.margin_bottom = 0
        quadro.vertical_anchor = MSO_ANCHOR.MIDDLE
        paragrafo = quadro.paragraphs[0]
        paragrafo.alignment = PP_ALIGN.CENTER
        trecho = paragrafo.add_run()
        trecho.text = str(numero)
        trecho.font.name = "Poppins"
        trecho.font.bold = True
        trecho.font.size = Pt(tamanho)
        trecho.font.color.rgb = cor(tinta)
        return peca

    def seta(self, x1, y1, x2, y2, tinta=CINZA, espessura=1.5, pontas="fim", tracejado=False):
        """Linha reta com ponta em 'fim', 'ambas' ou 'nenhuma'."""
        linha = self.slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, pol(x1), pol(y1), pol(x2), pol(y2))
        linha.name = "diagrama:seta"
        linha.line.color.rgb = cor(tinta)
        linha.line.width = Pt(espessura)
        if tracejado:
            linha.line.dash_style = MSO_LINE.DASH
        ln = linha.line._get_or_add_ln()
        if pontas == "ambas":
            ln.append(parse_xml(f'<a:headEnd xmlns:a="{NS_A}" type="triangle" w="med" len="med"/>'))
        if pontas in ("fim", "ambas"):
            ln.append(parse_xml(f'<a:tailEnd xmlns:a="{NS_A}" type="triangle" w="med" len="med"/>'))
        return linha

    def cartao(self, x, y, w, h, titulo, corpo, acento=COBALTO, tamanho=14, tam_titulo=16, fundo=GELO, nome="cartao:0"):
        self.retangulo(x, y, w, h, fundo, nome=nome)
        self.retangulo(x, y, 0.09, h, acento, nome=f"{nome}:acento")
        self.texto(x + 0.3, y + 0.2, w - 0.5, 0.4, titulo, tam_titulo, acento, negrito=True, nome=f"{nome}:titulo")
        alto_titulo = linhas_de(titulo, tam_titulo, w - 0.5, True) * tam_titulo * 1.4 / 72
        self.texto(x + 0.3, y + 0.25 + alto_titulo, w - 0.5, h - 0.4 - alto_titulo, corpo, tamanho, TINTA,
                   nome=f"{nome}:corpo")

    def numero_grande(self, x, y, w, valor, legenda, tinta=COBALTO, tamanho=40, tam_legenda=13, alto_legenda=0.9,
                      nome="numero:0"):
        self.texto(x, y, w, tamanho * 1.3 / 72, valor, tamanho, tinta, negrito=True, entre=1.0, nome=nome)
        self.texto(x, y + tamanho * 1.3 / 72 + 0.02, w, alto_legenda, legenda, tam_legenda, TINTA, nome=f"{nome}:legenda")

    def caixa_diagrama(self, x, y, w, h, titulo, sub, preenchimento, tinta, borda=None, tracejado=False):
        self.retangulo(x, y, w, h, preenchimento, borda=borda, espessura=1.5, nome="diagrama:caixa", tracejado=tracejado)
        self.texto(x + 0.06, y + 0.13, w - 0.12, 0.32, titulo, 14, tinta, negrito=True, alinha="c", nome="diagrama:titulo")
        if sub:
            self.texto(x + 0.06, y + 0.5, w - 0.12, h - 0.54, sub, 12, tinta, alinha="c", entre=1.05,
                       nome="diagrama:sub")

    # ------------------------------------------------------------------ imagem

    def imagem(self, caminho: Path, x, y, w, h, borda=CINZA_CLARO, nome="imagem", alinha="c"):
        """Encaixa a imagem na caixa, sem distorcer; devolve (x, y, w, h) ocupados."""
        if not Path(caminho).exists():
            self.problemas.append(f"slide {self.numero}: falta a imagem {Path(caminho).name}")
            self.retangulo(x, y, w, h, CINZA_CLARO, nome="imagem:faltando")
            return x, y, w, h
        with Image.open(caminho) as figura:
            razao = figura.width / figura.height
        if w / h > razao:
            novo_w, novo_h = h * razao, h
        else:
            novo_w, novo_h = w, w / razao
        novo_x = x if alinha == "l" else x + (w - novo_w) / 2
        novo_y = y + (h - novo_h) / 2 if alinha != "t" else y
        if alinha in ("l", "t"):
            novo_y = y
        peca = self.slide.shapes.add_picture(str(caminho), pol(novo_x), pol(novo_y), pol(novo_w), pol(novo_h))
        peca.name = nome
        if borda:
            peca.line.color.rgb = cor(borda)
            peca.line.width = Pt(0.75)
        return novo_x, novo_y, novo_w, novo_h

    def video(self, caminho: Path, poster: Path, x, y, w, nome="imagem:video"):
        h = w * 9 / 16
        if not Path(caminho).exists() or not Path(poster).exists():
            self.problemas.append(f"slide {self.numero}: falta o vídeo {Path(caminho).name} ou o pôster")
            self.retangulo(x, y, w, h, CINZA_CLARO, nome="imagem:faltando")
            return x, y, w, h
        peca = self.slide.shapes.add_movie(str(caminho), pol(x), pol(y), pol(w), pol(h),
                                           poster_frame_image=str(poster), mime_type="video/mp4")
        peca.name = nome
        for no in self.slide.element.iter("{http://schemas.openxmlformats.org/presentationml/2006/main}video"):
            no.set("fullScrn", "1")
        self.videos += 1
        return x, y, w, h

    def fonte_dado(self, texto: str) -> None:
        """Linha de fonte do dado: uma linha, 12 pt, sempre na mesma altura, acima do rodapé."""
        if linhas_de(texto, 12, LARG) > 1:
            self.problemas.append(f"slide {self.numero}: a linha de fonte não cabe em uma linha ({texto[:40]}…)")
        self.texto(ESQ, 6.5, LARG, 0.3, texto, 12, CINZA_ESCURO, nome="fonte")

    def salvar(self, destino: Path) -> None:
        self.prs.save(str(destino))
