#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow>=10"]
# ///
"""Recortes das capturas da plataforma (../img/tela-*.png, 2x) no que entra nos slides."""
from pathlib import Path

from PIL import Image

IMG = Path(__file__).resolve().parent.parent / "img"
RECORTES = {
    # arquivo de saída: (origem, (esquerda, topo, direita, base))
    "recorte-gemeo-alerta-selo.png": ("tela-gemeo-alerta.png", (1985, 12, 3176, 76)),
    "recorte-gemeo-alerta-caixa.png": ("tela-gemeo-alerta.png", (60, 140, 1300, 880)),
    "recorte-gemeo-alerta-medidas.png": ("tela-gemeo-alerta.png", (1350, 125, 3170, 720)),
    "recorte-grafana-topo.png": ("tela-grafana.png", (20, 20, 3180, 1012)),
    # janela fixa das 12:04 às 12:41, viewport de 1100 px em 3x: só a linha dos dois gráficos
    "recorte-grafana-graficos.png": ("tela-grafana-v2-falha.png", (48, 504, 3252, 1506)),
}
for destino, (origem, caixa) in RECORTES.items():
    with Image.open(IMG / origem) as imagem:
        imagem.crop(caixa).save(IMG / destino)
    print(destino, caixa[2] - caixa[0], "x", caixa[3] - caixa[1])
