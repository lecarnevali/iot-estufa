#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["imageio-ffmpeg>=0.5"]
# ///
"""Junta os cinco clipes da bancada num vídeo só, sem áudio, com a legenda de cada trecho.

    uv run montar_video_bancada.py

Entrada: `../video/bancada-0N-*.mp4` (cortes de IMG_0913 e IMG_0914, ver `../video/cortes.md`).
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
    ("bancada-01-vista-geral.mp4", "1  A bancada: caixa, ESP32, relés, ventoinha, fita de LED e reservatório"),
    ("bancada-02-luz-acendendo.mp4", "2  A luz de cultivo acende"),
    ("bancada-03-planta-mangueira.mp4", "3  A planta e o bico da mangueira de rega"),
    ("bancada-04-interior-luz-ventoinha.mp4", "4  Por dentro: luz de cultivo, ESP32 e ventoinha"),
    ("bancada-05-tampa.mp4", "5  Fechando a tampa da caixa"),
]


def main() -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    entradas, filtros = [], []
    for i, (arquivo, legenda) in enumerate(TRECHOS):
        entradas += ["-i", str(VIDEO / arquivo)]
        texto = legenda.replace(":", r"\:").replace(",", r"\,")
        filtros.append(
            f"[{i}:v]drawtext=fontfile='{FONTE}':text='{texto}':fontsize=34:fontcolor=white:"
            f"x=36:y=h-92:box=1:boxcolor=0x223D7C@0.88:boxborderw=18[v{i}]"
        )
    filtros.append("".join(f"[v{i}]" for i in range(len(TRECHOS))) + f"concat=n={len(TRECHOS)}:v=1:a=0[v]")
    saida = VIDEO / "bancada-demo.mp4"
    subprocess.run(
        [ffmpeg, "-y", "-v", "error", *entradas, "-filter_complex", ";".join(filtros), "-map", "[v]", "-an",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-crf", "23", "-movflags", "+faststart", str(saida)],
        check=True,
    )
    subprocess.run(
        [ffmpeg, "-y", "-v", "error", "-ss", "5", "-i", str(saida), "-frames:v", "1", "-q:v", "2",
         str(IMG / "bancada-demo-poster.jpg")],
        check=True,
    )
    info = subprocess.run([ffmpeg, "-i", str(saida)], capture_output=True, text=True).stderr
    print([linha.strip() for linha in info.splitlines() if "Duration" in linha or "Stream" in linha])
    print(saida, round(saida.stat().st_size / 2**20, 2), "MiB")


if __name__ == "__main__":
    main()
