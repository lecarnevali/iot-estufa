"""
PEL220 - Mini estufa - ESP simulada

Faz o mesmo que o firmware (firmware/mini_estufa) com SIMULAR 1, nos mesmos topicos MQTT,
para testar a plataforma sem placa. Fisica da caixa (de proposito um pouco diferente do gemeo):
  dT/dt = (Text - T)/TAU + K*u + LED     com ventoinha desligada o Peltier rende 30 %
  Text e UR de fora: clima de agora em Sao Bernardo do Campo (Open-Meteo, por hora);
  sem internet, uma senoide de 20 a 28 degC.
  solo: evapotranspiracao (base + luz + deficit de vapor); bomba a 50 mL/s, 250 mL ~ +12 %

Topicos (chave = APIKEY):
  medidas    /json/<chave>/<dev>/attrs
  comandos   /<chave>/<dev>/cmd      ex.: {"pwm": 40}  {"off": ""}  {"regar": 3}  {"cor": "255,0,180"}
  resultado  /json/<chave>/<dev>/cmdexe
"""

import json
import math
import urllib.request
from datetime import datetime, timedelta, timezone
import os
import random
import time

import paho.mqtt.client as mqtt

HOST = os.getenv("MQTT_HOST", "localhost")
CHAVE = os.getenv("APIKEY", "miniestufa")
INTERVALO = float(os.getenv("INTERVALO", "5"))
ACEL = float(os.getenv("ACELERACAO", "1"))
TIMEOUT_PELTIER = 120  # s sem comando -> desliga (igual ao firmware)

TAU, K_AQ, K_RES = 700.0, 1.5e-4, 0.9e-4

caixa = {"tin": 22.0, "hin": 70.0, "solo": 55.0}
atuador = {"u": 0, "fan": "OFF", "cor": "0,0,0", "bomba_ate": 0.0, "ult_cmd_peltier": 0.0}


URL_CLIMA = ("https://api.open-meteo.com/v1/forecast?latitude=-23.69&longitude=-46.565"
             "&hourly=temperature_2m,relative_humidity_2m&past_days=1&forecast_days=2"
             "&timezone=America%2FSao_Paulo")
clima = {"t": [], "ts": [], "ur": [], "baixado": 0.0}


def atualizar_clima():
    if time.time() - clima["baixado"] < 3600:
        return
    clima["baixado"] = time.time()
    try:
        with urllib.request.urlopen(URL_CLIMA, timeout=15) as r:
            h = json.loads(r.read())["hourly"]
        clima["ts"] = [datetime.fromisoformat(x).replace(tzinfo=timezone(timedelta(hours=-3))).timestamp() for x in h["time"]]
        clima["t"], clima["ur"] = h["temperature_2m"], h["relative_humidity_2m"]
        print("clima de SBC atualizado (Open-Meteo)", flush=True)
    except Exception as e:
        print("sem clima da internet, usando senoide:", e, flush=True)


def fora(t):
    """(temperatura, UR) de fora no instante t, interpolando o clima horario."""
    ts = clima["ts"]
    if ts and ts[0] <= t <= ts[-1]:
        i = max(0, min(len(ts) - 2, int((t - ts[0]) // 3600)))
        f = (t - ts[i]) / 3600
        return (clima["t"][i] + f * (clima["t"][i + 1] - clima["t"][i]),
                clima["ur"][i] + f * (clima["ur"][i + 1] - clima["ur"][i]))
    h = (t / 3600 - 3) % 24
    return 24.0 - 4.0 * math.cos(2 * math.pi * (h - 3) / 24), 75.0


def t_externa(t):
    return fora(t)[0]


def psat(t):
    return 0.6108 * math.exp(17.27 * t / (t + 237.3))


def fisica(dt):
    t = time.time()
    tex = t_externa(t)
    u = atuador["u"]
    k = K_AQ if u >= 0 else K_RES
    if atuador["fan"] != "ON":
        k *= 0.3
    luz = atuador["cor"] != "0,0,0"
    caixa["tin"] += dt * ((tex - caixa["tin"]) / TAU + k * u + (0.6 / TAU if luz else 0.0))
    ure = fora(t)[1]
    e_out = psat(tex) * ure / 100
    e_in = psat(caixa["tin"]) * caixa["hin"] / 100
    vpd = max(0.0, psat(caixa["tin"]) - e_in)
    et = (0.25 + (1.6 if luz else 0.0) + 0.9 * vpd) / 3600.0            # %/s
    caixa["solo"] = max(5.0, caixa["solo"] - et * dt * caixa["solo"] / 60.0)
    if time.time() < atuador["bomba_ate"]:
        caixa["solo"] = min(95.0, caixa["solo"] + 2.4 * dt / ACEL)       # 50 mL/s, 250 mL ~ 12 %
    e_in += dt * ((e_out - e_in) / (TAU * 3) + 0.004 * et)
    caixa["hin"] = max(20.0, min(99.0, 100 * e_in / psat(caixa["tin"])))
    caixa["ure"] = ure
    return tex


def executar(dev, nome, valor):
    if dev == "peltier":
        if nome == "pwm":
            atuador["u"] = max(-100, min(100, int(float(valor))))
            atuador["ult_cmd_peltier"] = time.time()
            return f"OK {atuador['u']}"
        atuador["u"] = 0
        return "OK desligado"
    if dev == "fan":
        atuador["fan"] = "ON" if nome == "on" else "OFF"
        return "OK " + atuador["fan"]
    if dev == "bomba":
        if nome == "regar":
            s = max(0.0, min(10.0, float(valor or 0)))  # no maximo 10 s por comando
            atuador["bomba_ate"] = time.time() + s
            return f"OK regando {s:g} s"
        atuador["bomba_ate"] = 0
        return "OK desligada"
    if dev == "led":
        atuador["cor"] = valor if nome == "cor" else "0,0,0"
        return "OK " + atuador["cor"]
    return "ERRO comando desconhecido"


def estados():
    return {
        "peltier": {"p": atuador["u"]},
        "fan": {"s": atuador["fan"]},
        "bomba": {"s": "ON" if time.time() < atuador["bomba_ate"] else "OFF"},
        "led": {"c": atuador["cor"]},
    }


def ao_receber(cli, _u, msg):
    dev = msg.topic.split("/")[2]
    carga = json.loads(msg.payload or b"{}")
    print("<-", msg.topic, carga, flush=True)
    for nome, valor in carga.items():
        res = executar(dev, nome, valor)
        cli.publish(f"/json/{CHAVE}/{dev}/cmdexe", json.dumps({nome: res}))
    cli.publish(f"/json/{CHAVE}/{dev}/attrs", json.dumps(estados()[dev]))


def main():
    cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="esp-simulada")
    cli.on_message = ao_receber
    cli.on_connect = lambda c, *a: [c.subscribe(f"/{CHAVE}/{d}/cmd") for d in ("peltier", "fan", "bomba", "led")]
    while True:
        try:
            cli.connect(HOST, 1883)
            break
        except OSError:
            print("esperando o Mosquitto...", flush=True)
            time.sleep(3)
    cli.loop_start()
    print(f"ESP simulada no ar (aceleracao {ACEL:g}x)", flush=True)

    t_ant = time.time()
    prox = 0.0
    bomba_antes = "OFF"
    while True:
        time.sleep(0.5)
        agora = time.time()
        atualizar_clima()
        tex = fisica(min(agora - t_ant, 2.0) * ACEL)   # PC suspenso: nao dar um passo de horas
        t_ant = agora
        if atuador["u"] and agora - atuador["ult_cmd_peltier"] > TIMEOUT_PELTIER:
            atuador["u"] = 0  # seguranca: plataforma calada, Peltier desliga
            print("Peltier desligado por falta de comando", flush=True)
        b = estados()["bomba"]["s"]
        if b != bomba_antes:  # fim da rega aparece na hora
            cli.publish(f"/json/{CHAVE}/bomba/attrs", json.dumps({"s": b}))
            bomba_antes = b
        if agora >= prox:
            prox = agora + INTERVALO
            r = lambda x, d=0.2: round(x + random.uniform(-d, d), 1)
            medidas = {
                "dhtin": {"t": r(caixa["tin"]), "h": r(caixa["hin"], 0.5)},
                "dhtext": {"t": r(tex), "h": r(caixa.get("ure", 70.0), 1.0)},
                "solo": {"m": r(caixa["solo"], 0.5), "a": int(3000 - 15 * caixa["solo"])},
                **estados(),
            }
            for dev, m in medidas.items():
                cli.publish(f"/json/{CHAVE}/{dev}/attrs", json.dumps(m))
            print("->", json.dumps(medidas), flush=True)


if __name__ == "__main__":
    main()
