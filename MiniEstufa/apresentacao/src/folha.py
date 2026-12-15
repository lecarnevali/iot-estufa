#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow>=10"]
# ///
"""Folhas de contato dos PNG de ../render (6 slides por folha), para a leitura rápida do layout."""
from pathlib import Path

from PIL import Image, ImageDraw

RENDER = Path(__file__).resolve().parent.parent / "render"
arquivos = sorted(RENDER.glob("slide-*.png"))
por_folha, colunas, largura = 6, 2, 1180
for inicio in range(0, len(arquivos), por_folha):
    grupo = arquivos[inicio:inicio + por_folha]
    imagens = [Image.open(a) for a in grupo]
    altura = int(imagens[0].height * largura / imagens[0].width)
    linhas = -(-len(grupo) // colunas)
    folha = Image.new("RGB", (colunas * (largura + 8), linhas * (altura + 8)), "#444444")
    desenho = ImageDraw.Draw(folha)
    for i, imagem in enumerate(imagens):
        x, y = (i % colunas) * (largura + 8), (i // colunas) * (altura + 8)
        folha.paste(imagem.resize((largura, altura), Image.LANCZOS), (x, y))
        desenho.rectangle([x, y, x + 46, y + 26], fill="#C62828")
        desenho.text((x + 8, y + 6), str(inicio + i + 1), fill="white")
    destino = RENDER / f"folha-{inicio // por_folha + 1}.png"
    folha.save(destino)
    print(destino, folha.size)
