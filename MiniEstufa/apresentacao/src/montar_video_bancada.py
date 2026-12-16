#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["imageio-ffmpeg>=0.5"]
# ///
"""Junta os clipes da bancada num vídeo só, sem áudio, com a legenda de cada trecho.

    uv run montar_video_bancada.py

Entrada: `../video/bancada-NN-*.mp4` (cortes de IMG_0914, IMG_0917 e IMG_0918, ver `../video/cortes.md`).
Saída: `../video/bancada-demo.mp4` e `../img/bancada-demo-poster.jpg`.
"""

import subprocess
from pathlib import Path

import imageio_ffmpeg

AQUI = Path(__file__).resolve().parent
VIDEO = AQUI.parent / "video"
IMG = AQUI.parent / "img"
FONTE = Path.home() / "Library/Fonts/Poppins-SemiBold.ttf"

TRECHOS = [
    ("bancada-11-interior-sensores.mp4", "Na caixa: ESP32, DHT22 e vaso com sensor de solo"),
    ("bancada-12-reservatorio.mp4", "O reservatório e a mangueira"),
    ("bancada-13-rele-ventoinha.mp4", "Relé ligado: a ventoinha de fora gira"),
    ("bancada-02-luz-acendendo.mp4", "A luz de cultivo acende (14/12)"),
]


def main() -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    entradas, filtros = [], []
    for i, (arquivo, legenda) in enumerate(TRECHOS):
        entradas += ["-i", str(VIDEO / arquivo)]
        texto = legenda.replace(":", r"\:").replace(",", r"\,")
        filtros.append(
            f"[{i}:v]drawtext=fontfile='{FONTE}':text='{texto}':fontsize=40:fontcolor=white:"
            f"x=40:y=h-100:box=1:boxcolor=0x223D7C@0.88:boxborderw=18[v{i}]"
        )
    filtros.append("".join(f"[v{i}]" for i in range(len(TRECHOS))) + f"concat=n={len(TRECHOS)}:v=1:a=0[v]")
    saida = VIDEO / "bancada-demo.mp4"
    subprocess.run(
        [ffmpeg, "-y", "-v", "error", *entradas, "-filter_complex", ";".join(filtros), "-map", "[v]", "-an",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-crf", "23", "-movflags", "+faststart", str(saida)],
        check=True,
    )
    subprocess.run(
        [ffmpeg, "-y", "-v", "error", "-ss", "2.5", "-i", str(saida), "-frames:v", "1", "-q:v", "2",
         str(IMG / "bancada-demo-poster.jpg")],
        check=True,
    )
    info = subprocess.run([ffmpeg, "-i", str(saida)], capture_output=True, text=True).stderr
    print([linha.strip() for linha in info.splitlines() if "Duration" in linha or "Stream" in linha])
    print(saida, round(saida.stat().st_size / 2**20, 2), "MiB")


if __name__ == "__main__":
    main()
