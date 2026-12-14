"""
PEL220 - Mini estufa - ESP simulada

Faz o mesmo que o firmware (firmware/mini_estufa) com SIMULAR 1, nos mesmos topicos MQTT,
para testar a plataforma sem placa. Fisica da caixa (de proposito um pouco diferente do gemeo):
  dT/dt = (Text - T)/TAU + K*u     com ventoinha desligada o Peltier rende 30 %
  solo seca devagar; cada segundo de bomba sobe ~5 %

Topicos (chave = APIKEY):
  medidas    /json/<chave>/<dev>/attrs
  comandos   /<chave>/<dev>/cmd      ex.: {"pwm": 40}  {"off": ""}  {"regar": 3}  {"cor": "255,0,180"}
  resultado  /json/<chave>/<dev>/cmdexe
"""

import json
import math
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

caixa = {"tin": 23.0, "hin": 60.0, "solo": 50.0}
atuador = {"u": 0, "fan": "OFF", "cor": "0,0,0", "bomba_ate": 0.0, "ult_cmd_peltier": 0.0}


def t_externa(t):
    return 23.0 + 2.0 * math.sin(2 * math.pi * t / 86400)  # varia devagar ao longo do dia


def fisica(dt):
    t = time.time()
    tex = t_externa(t)
    u = atuador["u"]
    k = K_AQ if u >= 0 else K_RES
    if atuador["fan"] != "ON":
        k *= 0.3
    caixa["tin"] += dt * ((tex - caixa["tin"]) / TAU + k * u)
    caixa["solo"] -= dt * 0.002  # ~7 %/h
    if time.time() < atuador["bomba_ate"]:
        caixa["solo"] = min(95.0, caixa["solo"] + 5.0 * dt / ACEL)
    caixa["hin"] = max(30.0, min(95.0, caixa["hin"] + random.uniform(-0.3, 0.3)))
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
        tex = fisica((agora - t_ant) * ACEL)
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
                "dhtext": {"t": r(tex), "h": r(55.0, 1.0)},
                "solo": {"m": r(caixa["solo"], 0.5), "a": int(3000 - 15 * caixa["solo"])},
                **estados(),
            }
            for dev, m in medidas.items():
                cli.publish(f"/json/{CHAVE}/{dev}/attrs", json.dumps(m))
            print("->", json.dumps(medidas), flush=True)


if __name__ == "__main__":
    main()
