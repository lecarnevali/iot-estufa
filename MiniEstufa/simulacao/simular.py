"""
PEL220 - Mini estufa - simulacao de 3 dias com o clima real de Sao Bernardo do Campo

Entrada: clima_sbc.json (Open-Meteo, horario, 12 a 14/12/2026; baixar de novo com --baixar).
Planta "real" simulada (caixa + Peltier no rele + ventoinhas + LED + solo + bomba) e duas
estrategias rodando sobre o mesmo clima e os mesmos eventos:

  linha de base  sem controle termico; luz por horario; rega por horario (07h e 17h, 250 mL)
  gemeo          rotina do projeto: histerese com faixa de dia e de noite (descanso),
                 LEDs antes do amanhecer, rega quando o solo cai abaixo de SOLO_MIN,
                 gemeo digital prevendo a temperatura e acusando falha (residuo)

Eventos injetados (iguais nas duas): tampa aberta 20 min (12/12 23:00) e ventoinha
parada 40 min (13/12 03:00), de noite, com o aquecimento em uso. Cada dia e uma repeticao (n = 3).

Saidas em resultados/: serie_<estrategia>.csv (1 ponto/min), metricas.csv, metricas.md e figuras.
Uso: python simular.py            (python simular.py --baixar  para atualizar o clima)
"""
import csv
import json
import math
import os
import random
import sys
import urllib.request
from datetime import datetime, timedelta

PASTA = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(PASTA, "resultados")
CLIMA = os.path.join(PASTA, "clima_sbc.json")
URL = ("https://api.open-meteo.com/v1/forecast?latitude=-23.69&longitude=-46.565"
       "&hourly=temperature_2m,relative_humidity_2m,shortwave_radiation"
       "&past_days=3&forecast_days=1&timezone=America%2FSao_Paulo")
INICIO, DIAS = datetime(2026, 12, 12), 3
DT = 5.0                         # s por passo da planta
PERIODO_CTL = 10.0               # s entre decisoes (igual ao servico gemeo)

# --- planta (caixa real, parametros "verdadeiros") -------------------------------------
TAU, K_PELTIER, DT_LED = 700.0, 1.5e-4, 0.6    # s; degC/s por % de esforco; aquecimento do LED aceso (degC)
P_PELTIER, P_FANS, P_LED = 60.0, 5.0, 4.0       # W
ML_DOSE, PCT_POR_ML = 250.0, 12.0 / 250.0       # dose da bomba; % de umidade do solo por mL
# --- gemeo (modelo do servico, parametros chutados antes do ensaio de degrau) -----------
TAU_G, K_G = 600.0, 1.7e-4
LIMIAR = 1.2                     # degC: ~3 x RMSE do gemeo sem falha; 6 ciclos seguidos = alerta
# --- rotina ----------------------------------------------------------------------------
DIA = (6, 20)                     # h: fora disso a planta descansa
FAIXA_DIA, FAIXA_NOITE = (24.0, 27.0), (20.0, 23.0)
LIGA_ABAIXO, DESLIGA_ACIMA = 0.5, 2.0   # histerese dentro da faixa: liga < min+0,5; desliga > min+2
MIN_RELE_S = 60                    # tempo minimo em cada estado do rele
PRE_AMANHECER = (4.5, 6.0)         # h: LEDs vermelho + azul antes do sol
COR_PRE, COR_DIA = "255,0,60", "255,0,120"
LUZ_DIA = (6, 18)
SOLO_MIN, INTERVALO_REGA = 40.0, 30 * 60


def baixar():
    with urllib.request.urlopen(URL, timeout=30) as r:
        open(CLIMA, "wb").write(r.read())


def carregar_clima():
    h = json.load(open(CLIMA, encoding="utf-8"))["hourly"]
    t = [datetime.fromisoformat(x) for x in h["time"]]
    return t, h["temperature_2m"], h["relative_humidity_2m"], h["shortwave_radiation"]


def interp(tempos, valores, quando):
    """Interpolacao linear horaria."""
    i = int((quando - tempos[0]).total_seconds() // 3600)
    i = max(0, min(i, len(tempos) - 2))
    f = ((quando - tempos[i]).total_seconds()) / 3600.0
    return valores[i] + (valores[i + 1] - valores[i]) * max(0.0, min(1.0, f))


def psat(t):          # kPa, Tetens
    return 0.6108 * math.exp(17.27 * t / (t + 237.3))


def faixa(hora):
    return FAIXA_DIA if DIA[0] <= hora < DIA[1] else FAIXA_NOITE


def evento(quando):
    if datetime(2026, 12, 12, 23, 0) <= quando < datetime(2026, 12, 12, 23, 20):
        return "tampa aberta"
    if datetime(2026, 12, 13, 3, 0) <= quando < datetime(2026, 12, 13, 3, 40):
        return "ventoinha parada"
    return ""


def simular(estrategia, clima, semente=1):
    rnd = random.Random(semente)
    tempos, text, urext, rad = clima
    t_in, solo = interp(tempos, text, INICIO), 60.0
    # umidade: densidade de vapor dentro (kPa de pressao parcial)
    e_in = psat(t_in) * interp(tempos, urext, INICIO) / 100
    rele, rele_desde = False, -1e9
    luz, cor = False, "0,0,0"
    bomba_ate, ult_rega = -1.0, -1e9
    t_g, ult_sync, fora_seq, alerta = None, -1e9, 0, ""
    linhas, prox_ctl, agua, energia, trocas = [], 0.0, 0.0, 0.0, 0
    regas = []
    n = int(DIAS * 86400 / DT)
    for k in range(n):
        s = k * DT
        quando = INICIO + timedelta(seconds=s)
        h = quando.hour + quando.minute / 60
        te, ure, sw = interp(tempos, text, quando), interp(tempos, urext, quando), interp(tempos, rad, quando)
        ev = evento(quando)

        # medidas (DHT22: +-0,2 degC, +-1 %; solo: +-1 %)
        m_tin = t_in + rnd.gauss(0, 0.15)
        m_tex = te + rnd.gauss(0, 0.15)
        m_solo = solo + rnd.gauss(0, 0.7)

        # --- controle, a cada PERIODO_CTL ---
        if s >= prox_ctl:
            prox_ctl += PERIODO_CTL
            if estrategia == "gemeo":
                lo, _ = faixa(quando.hour)
                quer = rele
                if m_tin < lo + LIGA_ABAIXO:
                    quer = True
                elif m_tin > lo + DESLIGA_ACIMA:
                    quer = False
                if quer != rele and s - rele_desde >= MIN_RELE_S:
                    rele, rele_desde, trocas = quer, s, trocas + 1
                if PRE_AMANHECER[0] <= h < PRE_AMANHECER[1]:
                    luz, cor = True, COR_PRE
                elif LUZ_DIA[0] <= h < LUZ_DIA[1]:
                    luz, cor = True, COR_DIA
                else:
                    luz, cor = False, "0,0,0"
                if m_solo < SOLO_MIN and s - ult_rega >= INTERVALO_REGA:
                    bomba_ate, ult_rega = s + ML_DOSE / 50.0, s
                    agua += ML_DOSE
                    regas.append(quando)
                # gemeo: previsao com o esforco aplicado, ressincroniza a cada 30 min
                if t_g is None or s - ult_sync >= 1800:
                    t_g, ult_sync, fora_seq = m_tin, s, 0
                u = 100.0 if rele else 0.0
                t_g += PERIODO_CTL * ((m_tex - t_g) / TAU_G + K_G * u)
                res = m_tin - t_g
                fora_seq = fora_seq + 1 if abs(res) > LIMIAR else 0
                alerta = "falha" if fora_seq >= 6 else ""
            else:   # linha de base: sem controle termico, luz e rega por horario
                luz = LUZ_DIA[0] <= h < LUZ_DIA[1]
                cor = COR_DIA if luz else "0,0,0"
                if quando.minute == 0 and quando.second < PERIODO_CTL and quando.hour in (7, 17) \
                        and s - ult_rega > 3600:
                    bomba_ate, ult_rega = s + ML_DOSE / 50.0, s
                    agua += ML_DOSE
                    regas.append(quando)

        # --- planta ---
        tau = 150.0 if ev == "tampa aberta" else TAU
        kp = K_PELTIER * (0.3 if ev == "ventoinha parada" else 1.0)
        u = 100.0 if rele else 0.0
        t_in += DT * ((te - t_in) / tau + kp * u + (DT_LED / tau if luz else 0.0))
        if s < bomba_ate:
            solo = min(95.0, solo + PCT_POR_ML * 50.0 * DT)
        # evapotranspiracao: base + luz + deficit de pressao de vapor
        vpd = max(0.0, psat(t_in) - e_in)
        et = (0.25 + (1.6 if luz else 0.0) + 0.9 * vpd + 0.002 * sw) / 3600.0   # %/s
        solo = max(5.0, solo - et * DT * (solo / 60.0))
        e_out = psat(te) * ure / 100
        e_in += DT * ((e_out - e_in) / (tau * 3) + 0.004 * et * 3600 / 3600)
        e_in = min(e_in, psat(t_in))
        energia += DT * ((P_PELTIER + P_FANS) * (u > 0) + P_LED * luz) / 3600.0

        if k % int(60 / DT) == 0:
            lo, hi = faixa(quando.hour)
            linhas.append({
                "hora": quando.isoformat(timespec="minutes"), "t_fora": round(te, 2), "ur_fora": round(ure, 1),
                "t_dentro": round(m_tin, 2), "ur_dentro": round(100 * e_in / psat(t_in), 1),
                "t_gemeo": round(t_g, 2) if estrategia == "gemeo" and t_g is not None else "",
                "faixa_min": lo, "faixa_max": hi, "solo": round(m_solo, 1), "peltier_fans": int(rele),
                "bomba": int(s < bomba_ate), "luz": cor, "evento": ev, "alerta": alerta,
            })
    return linhas, {"agua_mL": agua, "energia_Wh": energia, "trocas_rele": trocas, "regas": regas}


def metricas_por_dia(linhas):
    out = []
    for d in range(DIAS):
        dia = (INICIO + timedelta(days=d)).date().isoformat()
        L = [x for x in linhas if x["hora"].startswith(dia)]
        dentro = [x for x in L if x["faixa_min"] <= x["t_dentro"] <= x["faixa_max"]]
        desvio = [max(0, x["faixa_min"] - x["t_dentro"], x["t_dentro"] - x["faixa_max"]) for x in L]
        g = [(x["t_dentro"] - x["t_gemeo"]) for x in L if x["t_gemeo"] != "" and not x["evento"]]
        out.append({
            "dia": dia,
            "na_faixa_pct": 100 * len(dentro) / len(L),
            "desvio_medio_C": sum(desvio) / len(L),
            "solo_abaixo_35_pct": 100 * sum(x["solo"] < 35 for x in L) / len(L),
            "solo_min_pct": min(x["solo"] for x in L),
            "peltier_on_h": sum(x["peltier_fans"] for x in L) / 60,
            "rmse_gemeo_C": math.sqrt(sum(e * e for e in g) / len(g)) if g else float("nan"),
        })
    return out


def media_dp(v):
    m = sum(v) / len(v)
    return m, math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1)) if len(v) > 1 else 0.0


def figuras(series, extras):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9})
    g, b = series["gemeo"], series["linha_de_base"]
    th = [datetime.fromisoformat(x["hora"]) for x in g]

    def fmt(ax):
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d/%m %Hh"))
        ax.xaxis.set_major_locator(mdates.HourLocator(byhour=[0, 12]))
        ax.grid(alpha=0.3)

    # 1. temperaturas
    fig, ax = plt.subplots(figsize=(7.2, 3.0))
    ax.fill_between(th, [x["faixa_min"] for x in g], [x["faixa_max"] for x in g], color="#4caf50", alpha=0.15,
                    step="post", label="faixa alvo (dia/noite)")
    ax.plot(th, [x["t_fora"] for x in g], color="#888", lw=1, label="fora (clima SBC)")
    ax.plot(th, [x["t_dentro"] for x in b], color="#e08a2c", lw=0.9, label="dentro, linha de base")
    ax.plot(th, [x["t_dentro"] for x in g], color="#2f6f3a", lw=0.9, label="dentro, gêmeo + rotina")
    ax.set_ylabel("°C")
    fmt(ax)
    ax.legend(ncol=2, fontsize=7, loc="upper left")
    fig.tight_layout()
    fig.savefig(os.path.join(SAIDA, "fig_temperatura.png"), dpi=200)
    plt.close(fig)

    # 2. atuadores e solo (gemeo)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.2, 3.6), sharex=True, gridspec_kw={"height_ratios": [1, 1.6]})
    a1.step(th, [x["peltier_fans"] for x in g], where="post", color="#c0392b", lw=0.8, label="Peltier + ventoinhas (relé 2)")
    luz = [0.5 if x["luz"] == COR_PRE else (1 if x["luz"] != "0,0,0" else 0) for x in g]
    a1.fill_between(th, 0, [v * 0.9 for v in luz], step="post", color="#9b59b6", alpha=0.25, label="LED (pré-amanhecer / dia)")
    a1.set_yticks([0, 1]); a1.set_yticklabels(["off", "on"])
    a1.legend(fontsize=7, loc="upper right", ncol=2)
    fmt(a1)
    a2.plot(th, [x["solo"] for x in b], color="#e08a2c", lw=0.9, label="solo, linha de base (rega 07h e 17h)")
    a2.plot(th, [x["solo"] for x in g], color="#1f5fa8", lw=0.9, label="solo, gêmeo (rega < 40 %)")
    a2.axhline(SOLO_MIN, color="#1f5fa8", ls="--", lw=0.8)
    a2.axhline(35, color="#a33", ls=":", lw=0.8, label="estresse hídrico (35 %)")
    a2.set_ylabel("umidade do solo (%)")
    a2.legend(fontsize=7, loc="lower left", ncol=2)
    fmt(a2)
    fig.tight_layout()
    fig.savefig(os.path.join(SAIDA, "fig_atuadores_solo.png"), dpi=200)
    plt.close(fig)

    # 3. gemeo: previsto x medido e residuo com os eventos
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(7.2, 3.4), sharex=True)
    a1.plot(th, [x["t_dentro"] for x in g], color="#2f6f3a", lw=0.8, label="medida")
    a1.plot(th, [x["t_gemeo"] for x in g], color="#1f5fa8", lw=0.8, ls="--", label="gêmeo (previsão)")
    a1.set_ylabel("°C"); a1.legend(fontsize=7, loc="upper left"); fmt(a1)
    res = [x["t_dentro"] - x["t_gemeo"] for x in g]
    a2.plot(th, res, color="#555", lw=0.7, label="resíduo (medida - gêmeo)")
    a2.axhline(LIMIAR, color="#a33", ls="--", lw=0.8); a2.axhline(-LIMIAR, color="#a33", ls="--", lw=0.8, label=f"limiar ±{LIMIAR} °C")
    for x, t in zip(g, th):
        if x["alerta"]:
            a2.axvspan(t, t + timedelta(minutes=1), color="#e74c3c", alpha=0.35, lw=0)
    a2.annotate("tampa aberta", (datetime(2026, 12, 12, 22, 30), -5.5), fontsize=7, ha="right", color="#a33")
    a2.annotate("ventoinha parada", (datetime(2026, 12, 13, 3, 50), -5.5), fontsize=7, ha="left", color="#a33")
    a2.set_ylabel("°C"); a2.set_ylim(-7, 3); a2.legend(fontsize=7, loc="upper left"); fmt(a2)
    fig.tight_layout()
    fig.savefig(os.path.join(SAIDA, "fig_gemeo_residuo.png"), dpi=200)
    plt.close(fig)

    # 4. umidade do ar
    fig, ax = plt.subplots(figsize=(7.2, 2.4))
    ax.plot(th, [x["ur_fora"] for x in g], color="#888", lw=0.9, label="fora (clima SBC)")
    ax.plot(th, [x["ur_dentro"] for x in g], color="#1f5fa8", lw=0.9, label="dentro, gêmeo + rotina")
    ax.set_ylabel("UR (%)"); ax.legend(fontsize=7); fmt(ax)
    fig.tight_layout()
    fig.savefig(os.path.join(SAIDA, "fig_umidade_ar.png"), dpi=200)
    plt.close(fig)


def deteccao(linhas):
    """Atraso entre o inicio de cada evento e o primeiro alerta do gemeo."""
    out = {}
    for nome in ("tampa aberta", "ventoinha parada"):
        ini = next((x["hora"] for x in linhas if x["evento"] == nome), None)
        al = next((x["hora"] for x in linhas if x["alerta"] and ini and x["hora"] >= ini), None)
        if ini and al:
            out[nome] = (datetime.fromisoformat(al) - datetime.fromisoformat(ini)).total_seconds() / 60
        else:
            out[nome] = None
    # alerta que continua ate a ressincronizacao (ate 30 min depois do fim do evento) nao conta como falso
    fim = {}
    for x in linhas:
        if x["evento"]:
            fim[x["evento"]] = datetime.fromisoformat(x["hora"])
    def perto(h):
        t = datetime.fromisoformat(h)
        return any(timedelta(0) <= t - f <= timedelta(minutes=30) for f in fim.values())
    falsos = sum(1 for x in linhas if x["alerta"] and not x["evento"] and not perto(x["hora"]))
    return out, falsos


def main():
    if "--baixar" in sys.argv or not os.path.exists(CLIMA):
        baixar()
    os.makedirs(SAIDA, exist_ok=True)
    clima = carregar_clima()
    series, extras, mets = {}, {}, {}
    for est in ("linha_de_base", "gemeo"):
        linhas, ext = simular(est, clima)
        series[est], extras[est] = linhas, ext
        mets[est] = metricas_por_dia(linhas)
        with open(os.path.join(SAIDA, f"serie_{est}.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
            w.writeheader(); w.writerows(linhas)
    det, falsos = deteccao(series["gemeo"])

    chaves = ["na_faixa_pct", "desvio_medio_C", "solo_abaixo_35_pct", "solo_min_pct", "peltier_on_h"]
    nomes = {"na_faixa_pct": "Tempo na faixa (%)", "desvio_medio_C": "Desvio médio fora da faixa (°C)",
             "solo_abaixo_35_pct": "Tempo com solo < 35 % (%)", "solo_min_pct": "Solo mínimo (%)",
             "peltier_on_h": "Peltier ligado (h/dia)"}
    with open(os.path.join(SAIDA, "metricas.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["estrategia"] + list(mets["gemeo"][0].keys()))
        for est, L in mets.items():
            for m in L:
                w.writerow([est] + [round(v, 3) if isinstance(v, float) else v for v in m.values()])
    md = ["| Métrica (média ± desvio, n = 3 dias) | Linha de base | Gêmeo + rotina |", "|---|---|---|"]
    for c in chaves:
        a, b = media_dp([m[c] for m in mets["linha_de_base"]]), media_dp([m[c] for m in mets["gemeo"]])
        md.append(f"| {nomes[c]} | {a[0]:.1f} ± {a[1]:.1f} | {b[0]:.1f} ± {b[1]:.1f} |")
    for est, rot in (("linha_de_base", "Linha de base"), ("gemeo", "Gêmeo + rotina")):
        e = extras[est]
        md.append(f"| Água total, {rot} (mL, 3 dias) | {e['agua_mL']:.0f} ({len(e['regas'])} regas) | |" if est == "linha_de_base"
                  else f"| Água total (mL, 3 dias) | {extras['linha_de_base']['agua_mL']:.0f} ({len(extras['linha_de_base']['regas'])} regas) | {e['agua_mL']:.0f} ({len(e['regas'])} regas) |")
    md = [l for l in md if not l.startswith("| Água total, Linha")]
    md.append(f"| Energia (Wh, 3 dias) | {extras['linha_de_base']['energia_Wh']:.0f} | {extras['gemeo']['energia_Wh']:.0f} |")
    md.append(f"| Trocas do relé (3 dias) | 0 | {extras['gemeo']['trocas_rele']} |")
    rm = media_dp([m["rmse_gemeo_C"] for m in mets["gemeo"]])
    md.append(f"| RMSE do gêmeo fora dos eventos (°C) | — | {rm[0]:.2f} ± {rm[1]:.2f} |")
    md.append(f"| Atraso de detecção: tampa aberta / ventoinha parada (min) | — | "
              f"{det['tampa aberta'] if det['tampa aberta'] is not None else 'não detectou'} / "
              f"{det['ventoinha parada'] if det['ventoinha parada'] is not None else 'não detectou'} |")
    md.append(f"| Minutos de alerta falso (sem evento nem fim de evento) | — | {falsos} |")
    txt = "\n".join(md)
    open(os.path.join(SAIDA, "metricas.md"), "w", encoding="utf-8").write(txt + "\n")
    print(txt)
    figuras(series, extras)
    print("figuras e CSV em", SAIDA)


if __name__ == "__main__":
    main()
