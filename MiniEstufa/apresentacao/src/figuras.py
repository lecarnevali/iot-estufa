#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["matplotlib>=3.8", "pandas>=2.0"]
# ///
"""Figuras de resultado do seminário, a partir das séries da simulação de 3 dias.

Lê `dados/serie_gemeo.csv` e `dados/serie_linha_de_base.csv` (cópias de
`MiniEstufa/simulacao/resultados/`) e grava três PNG em `../img/`, no tamanho em que entram no slide.

    uv run figuras.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib import font_manager

AQUI = Path(__file__).resolve().parent
SAIDA = AQUI.parent / "img"

COBALTO = "#223D7C"
ATLANTICO = "#006EAC"
CIANO = "#5BC0D0"
LARANJA = "#D9730D"
CINZA = "#8892A0"
TINTA = "#1F2937"
VERMELHO = "#C62828"

LARGURA, ALTURA, DPI = 8.3, 4.55, 220


def preparar() -> None:
    for fonte in font_manager.findSystemFonts():
        if "Poppins" in fonte:
            font_manager.fontManager.addfont(fonte)
    plt.rcParams.update(
        {
            "font.family": ["Poppins", "DejaVu Sans"],
            "font.size": 12.5,
            "axes.edgecolor": "#B8C0CC",
            "axes.labelcolor": TINTA,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "xtick.color": TINTA,
            "ytick.color": TINTA,
            "grid.color": "#E3E7EE",
            "grid.linewidth": 0.8,
            "legend.frameon": False,
            "legend.fontsize": 12,
            "figure.dpi": DPI,
        }
    )


def eixo_dias(ax) -> None:
    ax.xaxis.set_major_locator(mdates.HourLocator(byhour=[0, 12]))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m %Hh"))
    ax.grid(True, axis="y")
    ax.margins(x=0.01)


def salvar(fig, nome: str) -> None:
    SAIDA.mkdir(exist_ok=True)
    fig.savefig(SAIDA / nome, dpi=DPI, facecolor="white")
    plt.close(fig)
    print("gravado", SAIDA / nome)


def figura_temperatura(g: pd.DataFrame, b: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(LARGURA, ALTURA), layout="constrained")
    ax.fill_between(g.hora, g.faixa_min, g.faixa_max, step="post", color=CIANO, alpha=0.28, lw=0, label="faixa alvo")
    ax.plot(g.hora, g.t_fora, color=CINZA, lw=1.4, label="fora (clima)")
    ax.plot(g.hora, g.t_dentro, color=COBALTO, lw=1.3, label="gêmeo + rotina", zorder=3)
    ax.plot(b.hora, b.t_dentro, color=LARANJA, lw=1.7, label="linha de base", zorder=4)
    ax.set_ylabel("temperatura (°C)")
    ax.set_ylim(18, 33)
    eixo_dias(ax)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncols=4, columnspacing=1.1, handlelength=1.4, handletextpad=0.5, borderaxespad=0.2)
    pico = g.loc[g.t_dentro.idxmax()]
    ax.annotate(
        "14/12: 31 °C fora;\no Peltier só aquece",
        xy=(pico.hora, pico.t_dentro),
        xytext=(pd.Timestamp("2026-12-14T07:30"), 31.0),
        ha="right",
        va="center",
        fontsize=13,
        color=TINTA,
        arrowprops={"arrowstyle": "-", "color": TINTA, "lw": 0.9},
    )
    salvar(fig, "fig-temperatura.png")


def figura_solo(g: pd.DataFrame, b: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(LARGURA, ALTURA), layout="constrained")
    ax.axhspan(0, 35, color=VERMELHO, alpha=0.07, lw=0)
    ax.plot(b.hora, b.solo, color=LARANJA, lw=1.8, label="linha de base: rega às 7 h e às 17 h")
    ax.plot(g.hora, g.solo, color=COBALTO, lw=1.8, label="gêmeo + rotina: rega abaixo de 40 %")
    ax.axhline(40, color=ATLANTICO, lw=1.3, ls=(0, (5, 4)), label="limiar da rega, 40 %")
    ax.set_ylabel("umidade do solo (%)")
    ax.set_ylim(15, 70)
    eixo_dias(ax)
    ax.legend(loc="upper right")
    inicio = g.hora.iloc[0]
    ax.text(inicio, 16.2, " solo seco, abaixo de 35 %", color=VERMELHO, fontsize=12.5, va="bottom")
    salvar(fig, "fig-solo.png")


def figura_residuo(g: pd.DataFrame) -> None:
    residuo = g.t_dentro - g.t_gemeo
    fig, ax = plt.subplots(figsize=(LARGURA, ALTURA), layout="constrained")
    for nome in ("tampa aberta", "ventoinha parada"):
        trecho = g[g.evento == nome]
        ax.axvspan(trecho.hora.iloc[0], trecho.hora.iloc[-1], color=VERMELHO, alpha=0.22, lw=0)
    ax.axhline(1.2, color=VERMELHO, lw=1.1, ls=(0, (5, 4)))
    ax.axhline(-1.2, color=VERMELHO, lw=1.1, ls=(0, (5, 4)))
    ax.plot(g.hora, residuo, color=COBALTO, lw=1.1, label="resíduo = medida − previsão do gêmeo")
    ax.set_ylabel("resíduo (°C)")
    ax.set_ylim(-7, 3.4)
    eixo_dias(ax)
    ax.legend(loc="upper right")
    ax.text(g.hora.iloc[-1], -1.35, "limiar de alerta, ±1,2 °C ", color=VERMELHO, fontsize=12.5, ha="right", va="top")
    pico = {}
    for nome in ("tampa aberta", "ventoinha parada"):
        trecho = g[g.evento == nome]
        i = residuo[trecho.index].abs().idxmax()
        pico[nome] = (g.hora[i], residuo[i])
        print(nome, "| pico do resíduo", round(residuo[i], 2), "em", g.hora[i])
    tampa = g[g.evento == "tampa aberta"].hora.iloc[0]
    vento = g[g.evento == "ventoinha parada"].hora.iloc[0]
    ax.annotate(
        "tampa aberta\nalerta em 4 min",
        xy=pico["tampa aberta"],
        xytext=(tampa - pd.Timedelta(hours=2.5), -5.2),
        ha="right",
        va="center",
        fontsize=13,
        color=TINTA,
        arrowprops={"arrowstyle": "->", "color": TINTA, "lw": 1.0},
    )
    ax.annotate(
        "ventoinha parada\nalerta em 8 min",
        xy=pico["ventoinha parada"],
        xytext=(vento + pd.Timedelta(hours=3.5), -5.2),
        ha="left",
        va="center",
        fontsize=13,
        color=TINTA,
        arrowprops={"arrowstyle": "->", "color": TINTA, "lw": 1.0},
    )
    salvar(fig, "fig-residuo.png")


def conferir(g: pd.DataFrame, b: pd.DataFrame) -> None:
    """Imprime os números que os slides citam, para conferência contra metricas.md."""
    for nome, serie in (("linha de base", b), ("gêmeo + rotina", g)):
        na_faixa = (serie.t_dentro >= serie.faixa_min) & (serie.t_dentro <= serie.faixa_max)
        por_dia = na_faixa.groupby(serie.hora.dt.date).mean() * 100
        seco = (serie.solo < 35).groupby(serie.hora.dt.date).mean() * 100
        print(nome, "| na faixa por dia:", [round(v, 1) for v in por_dia], "média", round(por_dia.mean(), 1), "dp", round(por_dia.std(), 1))
        print(nome, "| solo < 35 % por dia:", [round(v, 1) for v in seco], "média", round(seco.mean(), 1), "| solo mínimo", serie.solo.min())
    for nome in ("tampa aberta", "ventoinha parada"):
        inicio = g[g.evento == nome].hora.iloc[0]
        alerta = g[(g.alerta.notna()) & (g.hora >= inicio)].hora.iloc[0]
        print(nome, "| início", inicio, "| primeiro alerta", alerta, "| atraso (min)", (alerta - inicio).seconds // 60)


def main() -> None:
    preparar()
    g = pd.read_csv(AQUI / "dados" / "serie_gemeo.csv", parse_dates=["hora"])
    b = pd.read_csv(AQUI / "dados" / "serie_linha_de_base.csv", parse_dates=["hora"])
    conferir(g, b)
    figura_temperatura(g, b)
    figura_solo(g, b)
    figura_residuo(g)


if __name__ == "__main__":
    main()
