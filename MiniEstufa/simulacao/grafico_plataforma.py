"""
Grafico do historico da plataforma (exportado do MySQL por exportar_mysql.py).
Uso: python grafico_plataforma.py dados_plataforma "2026-12-15T03:40"   (inicio em UTC)
"""
import csv
import os
import sys
from datetime import datetime, timedelta

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

PASTA = sys.argv[1] if len(sys.argv) > 1 else "dados_plataforma"
INI = datetime.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else datetime(2000, 1, 1)
FUSO = timedelta(hours=-3)


def serie(arq, attr, num=True):
    out = []
    for r in csv.DictReader(open(os.path.join(PASTA, arq + ".csv"), encoding="utf-8")):
        if r["attrName"] != attr:
            continue
        t = datetime.fromisoformat(r["recvTime"].replace("Z", "")[:19])
        if t < INI:
            continue
        v = r["attrValue"]
        if num:
            try:
                v = float(v)
            except ValueError:
                continue
        out.append((t + FUSO, v))
    return out


tin, tex = serie("AirSensor_001", "temperature"), serie("AirSensor_002", "temperature")
prev, solo = serie("DigitalTwin_001", "predictedTemperature"), serie("SoilSensor_001", "soilMoisture")
pel = serie("Peltier_001", "effort")
led = serie("GrowLight_001", "color", num=False)
bomba = serie("Pump_001", "state", num=False)

fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(7.2, 5.4), sharex=True, gridspec_kw={"height_ratios": [2, 0.8, 1.4]})
a1.plot(*zip(*tex), color="#888", lw=1, label="fora (clima de agora em SBC)")
a1.plot(*zip(*tin), color="#2f6f3a", lw=0.9, label="dentro (medida)")
a1.plot(*zip(*prev), color="#1f5fa8", lw=0.9, ls="--", label="gêmeo (previsão)")
a1.set_ylabel("°C"); a1.legend(fontsize=7); a1.grid(alpha=0.3)
a2.step([t for t, _ in pel], [v > 0 for _, v in pel], where="post", color="#c0392b", lw=0.8, label="Peltier + ventoinhas")
a2.step([t for t, _ in led], [0.5 * (v != "0,0,0") + 0.4 * (v == "255,0,120") for _, v in led], where="post",
        color="#9b59b6", lw=1, label="LED (pré-amanhecer / dia)")
a2.set_yticks([0, 1]); a2.set_yticklabels(["off", "on"]); a2.legend(fontsize=7, loc="upper left"); a2.grid(alpha=0.3)
a3.plot(*zip(*solo), color="#1f5fa8", lw=0.9, label="umidade do solo")
for t, v in bomba:
    if v == "ON":
        a3.axvline(t, color="#2980b9", alpha=0.5, lw=0.8)
a3.axhline(40, color="#1f5fa8", ls="--", lw=0.8, label="limiar de rega (40 %)")
a3.set_ylabel("%"); a3.legend(fontsize=7); a3.grid(alpha=0.3)
a3.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m %Hh"))
fig.tight_layout()
saida = os.path.join(PASTA, "fig_plataforma.png")
fig.savefig(saida, dpi=200)
print(saida, len(tin), "medidas de dentro")
