"""
PEL220 - Mini estufa - ligacao com a nuvem (controle remoto)

O PC servidor nao abre porta nenhuma: o Mosquitto local faz ponte (bridge) com um broker
na nuvem (HiveMQ Cloud), e so dois topicos atravessam:
  miniestufa/remoto/estado   (sai)    resumo publicado aqui a cada PERIODO s, retido
  miniestufa/remoto/cmd      (entra)  pedidos vindos da pagina remota
Pedidos aceitos (JSON):
  {"tipo": "config", "setpoint": 22, "controlMode": "manual", ...}
  {"tipo": "comando", "dev": "bomba", "nome": "regar", "valor": 3}
  {"tipo": "sincronizar"}
Tudo passa pelo gemeo (que escreve no Orion), entao fica no historico do Cygnus igual
a um comando local.
"""
import json
import os
import time
import urllib.request
from collections import deque

import paho.mqtt.client as mqtt

MQTT_HOST = os.environ.get("MQTT_HOST", "mosquitto")
GEMEO = os.environ.get("GEMEO", "http://gemeo:5000")
PERIODO = float(os.environ.get("PERIODO", "10"))
T_ESTADO, T_CMD = "miniestufa/remoto/estado", "miniestufa/remoto/cmd"
CONFIG = {"setpoint", "setpointNight", "dayStart", "nightStart", "preDawn", "preDawnColor", "controlMode", "peltierMode", "soilMin", "irrigationSeconds",
          "irrigationInterval", "lightColor", "lightOn", "lightOff"}
historico = deque(maxlen=int(os.environ.get("HISTORICO", "240")))   # 1 ponto/min: 4 h
ult_hist = 0.0
COMANDOS = {("peltier", "pwm"), ("peltier", "off"), ("fan", "on"), ("fan", "off"),
            ("bomba", "regar"), ("bomba", "off"), ("led", "cor"), ("led", "off")}


def http(metodo, caminho, corpo=None):
    dados = json.dumps(corpo).encode() if corpo is not None else None
    req = urllib.request.Request(GEMEO + caminho, data=dados, method=metodo,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read() or b"{}")


def resumo():
    """Estado do gemeo reduzido ao que a pagina remota mostra (mensagem pequena)."""
    e = http("GET", "/estado")
    ents = e.get("entidades", {})

    def ent(tipo, n="001"):
        return ents.get(f"urn:ngsi-ld:{tipo}:{n}", {})

    cfg = ent("MiniGreenhouse")
    global ult_hist
    g = e.get("gemeo", {})
    if time.time() - ult_hist >= 60:
        ult_hist = time.time()
        historico.append([int(ult_hist), ent("AirSensor").get("temperature"), ent("WeatherObserved", "SBC").get("temperature"),
                          g.get("predictedTemperature"), g.get("setpoint"), g.get("controlEffort")])
    return {
        "hora": time.time(),
        "atualizado": e.get("atualizado"),
        "dentro": {k: ent("AirSensor").get(k) for k in ("temperature", "humidity", "TimeInstant")},
        "fora": {"temperature": ent("WeatherObserved", "SBC").get("temperature"),   # Open-Meteo
                 "humidity": ent("WeatherObserved", "SBC").get("relativeHumidity")},
        "solo": ent("SoilSensor").get("soilMoisture"),
        "peltier": ent("Peltier").get("effort"),
        "fan": ent("Fan").get("state"),
        "bomba": ent("Pump").get("state"),
        "luz": ent("GrowLight").get("color"),
        "config": {k: cfg.get(k) for k in CONFIG},
        "gemeo": g,
        "historico": list(historico),   # [hora, dentro, fora, previsto, setpoint, esforco]
    }


def ao_receber(_c, _u, msg):
    try:
        p = json.loads(msg.payload)
        tipo = p.get("tipo")
        if tipo == "config":
            corpo = {k: v for k, v in p.items() if k in CONFIG}
            r = http("POST", "/config", corpo)
        elif tipo == "comando" and (p.get("dev"), p.get("nome")) in COMANDOS:
            r = http("POST", "/comando", {k: p.get(k, "") for k in ("dev", "nome", "valor")})
        elif tipo == "sincronizar":
            r = http("POST", "/sincronizar", {})
        else:
            print("pedido ignorado:", p, flush=True)
            return
        print("remoto:", p, "->", r, flush=True)
    except Exception as ex:  # pedido mal formado nao derruba o servico
        print("erro no pedido remoto:", repr(ex), msg.payload[:200], flush=True)


cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="miniestufa-remoto")
cli.on_connect = lambda c, *_: (c.subscribe(T_CMD, 1), print("MQTT ok, escutando", T_CMD, flush=True))
cli.on_message = ao_receber
cli.reconnect_delay_set(1, 10)
while True:
    try:
        cli.connect(MQTT_HOST, 1883)
        break
    except OSError:
        time.sleep(3)
cli.loop_start()

while True:
    try:
        cli.publish(T_ESTADO, json.dumps(resumo(), default=str), qos=1, retain=True)
    except Exception as ex:
        print("sem estado do gemeo ainda:", repr(ex), flush=True)
    time.sleep(PERIODO)
