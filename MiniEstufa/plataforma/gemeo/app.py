"""
PEL220 - Mini estufa com Peltier - servico "gemeo"

Faz tres coisas, a cada PERIODO segundos:
  1. le do Orion as medidas da caixa (os dispositivos que a ESP publica pelo IoT Agent);
  2. roda o gemeo digital: um modelo termico de primeira ordem que preve a temperatura
     interna a partir da externa e do esforco do Peltier, e compara com a medida (residuo);
  3. decide os atuadores (Peltier por fuzzy ou histerese, ventoinhas, bomba e LED) e manda
     os comandos pelo Orion (Orion -> IoT Agent -> MQTT -> ESP).

Na partida provisiona tudo (grupo de servico, dispositivos, entidades e subscricao do Cygnus).
Serve a pagina do gemeo em http://localhost:5000 e o estado em /estado.

So biblioteca padrao.
"""

import json
import math
import os
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ORION = os.getenv("ORION", "http://localhost:1026")
IOTA = os.getenv("IOTA", "http://localhost:4041")
CYGNUS = os.getenv("CYGNUS", "http://cygnus:5050/notify")
SERVICE = os.getenv("SERVICE", "fei")
SERVICEPATH = os.getenv("SERVICEPATH", "/miniestufa")
APIKEY = os.getenv("APIKEY", "miniestufa")
PERIODO = float(os.getenv("PERIODO", "10"))
PORTA = int(os.getenv("PORTA", "5000"))
FUSO = timezone(timedelta(hours=-3))
PASTA = os.path.dirname(os.path.abspath(__file__))

ESTUFA = "urn:ngsi-ld:MiniGreenhouse:001"
GEMEO = "urn:ngsi-ld:DigitalTwin:001"
CLIMA = "urn:ngsi-ld:WeatherObserved:SBC"   # tempo de fora: Open-Meteo (a caixa so tem o DHT22 de dentro)
URL_CLIMA = ("https://api.open-meteo.com/v1/forecast?latitude=-23.69&longitude=-46.565"
             "&current=temperature_2m,relative_humidity_2m&timezone=America%2FSao_Paulo")

# --- 1. Dispositivos (o mesmo que esta no modelo de dados) -------------------------
# device_id, entidade, tipo, atributos (object_id, nome, tipo), estaticos extras, comandos
DISPOSITIVOS = [
    ("dhtin", "urn:ngsi-ld:AirSensor:001", "AirSensor",
     [("t", "temperature", "Number"), ("h", "humidity", "Number")],
     {"location": "interno", "deviceModel": "DHT22"}, []),
    ("solo", "urn:ngsi-ld:SoilSensor:001", "SoilSensor",
     [("m", "soilMoisture", "Number"), ("a", "adc", "Number")],
     {"deviceModel": "sensor resistivo YL, 2 pinos"}, []),
    ("peltier", "urn:ngsi-ld:Peltier:001", "Peltier",
     [("p", "effort", "Number")],
     {"deviceModel": "TEC1-12706"}, ["pwm", "off"]),
    ("fan", "urn:ngsi-ld:Fan:001", "Fan",
     [("s", "state", "Text")],
     {"deviceModel": "2 x cooler 12 V"}, ["on", "off"]),
    ("led", "urn:ngsi-ld:GrowLight:001", "GrowLight",
     [("c", "color", "Text")],
     {"deviceModel": "Fita WS2812B 30 LEDs"}, ["cor", "off"]),
    ("bomba", "urn:ngsi-ld:Pump:001", "Pump",
     [("s", "state", "Text")],
     {"deviceModel": "bomba 12 V"}, ["regar", "off"]),
]
ID = {d[0]: d[1] for d in DISPOSITIVOS}

# Configuracao da caixa: entidade no Orion, editavel pela pagina ou pelo Postman.
CONFIG_PADRAO = {
    "name": ("Text", "Mini estufa PEL220"),
    "crop": ("Text", "feijao"),
    "setpoint": ("Number", 24.0),          # degC: limite de baixo da faixa de dia (24 a 27)
    "setpointNight": ("Number", 20.0),     # degC: limite de baixo da faixa da noite (descanso, 20 a 23)
    "dayStart": ("Number", 6),             # h: comeca a faixa de dia
    "nightStart": ("Number", 20),          # h: comeca o descanso
    "controlMode": ("Text", "fuzzy"),      # fuzzy (padrao), histerese ou manual
    "peltierMode": ("Text", "aquecer"),    # lado quente para dentro (aquecer) ou fios invertidos (resfriar)
    "soilMin": ("Number", 40.0),           # % abaixo do qual rega
    "irrigationSeconds": ("Number", 0.6),  # s de bomba por rega (600 ms, definido na bancada)
    "irrigationInterval": ("Number", 30),  # min entre regas
    "lightColor": ("Text", "255,0,120"),   # R,G,B de dia (o Orion nao aceita parenteses nem ponto e virgula)
    "preDawn": ("Number", 4.5),            # h: LEDs antes do sol
    "preDawnColor": ("Text", "255,0,60"),  # vermelho com pouco azul
    "lightOn": ("Number", 18),             # hora que acende (complementa a luz do dia)
    "lightOff": ("Number", 22),            # hora que apaga (depois, descanso)
}

# --- 2. HTTP ------------------------------------------------------------------------
CAB = {"fiware-service": SERVICE, "fiware-servicepath": SERVICEPATH}


def http(metodo, url, corpo=None, cab=None):
    h = dict(CAB, **(cab or {}))
    dados = None
    if corpo is not None:
        dados = json.dumps(corpo).encode()
        h["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=dados, headers=h, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            txt = r.read().decode()
            return r.status, (json.loads(txt) if txt else None)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def esperar(url, nome):
    while True:
        try:
            urllib.request.urlopen(url, timeout=5)
            return
        except urllib.error.HTTPError:
            return  # respondeu, mesmo que com erro: esta no ar
        except Exception:
            print(f"esperando {nome}...", flush=True)
            time.sleep(3)


# --- 3. Provisionamento ---------------------------------------------------------------
def provisionar():
    esperar(f"{ORION}/version", "Orion")
    esperar(f"{IOTA}/iot/about", "IoT Agent")

    grupo = {"apikey": APIKEY, "cbroker": ORION, "entity_type": "Thing", "resource": "/iot/json"}
    s, r = http("POST", f"{IOTA}/iot/services", {"services": [grupo]})
    print("grupo de servico:", s, flush=True)

    for dev, ent, tipo, attrs, estat, cmds in DISPOSITIVOS:
        corpo = {
            "device_id": dev, "apikey": APIKEY, "entity_name": ent, "entity_type": tipo,
            "transport": "MQTT",
            "attributes": [{"object_id": o, "name": n, "type": t} for o, n, t in attrs],
            "static_attributes": [{"name": "refGreenhouse", "type": "Relationship", "value": ESTUFA}]
            + [{"name": k, "type": "Text", "value": v} for k, v in estat.items()],
        }
        if cmds:
            corpo["commands"] = [{"name": c, "type": "command"} for c in cmds]
        s, r = http("POST", f"{IOTA}/iot/devices", {"devices": [corpo]})
        print(f"dispositivo {dev}:", s, "" if s in (201, 409) else r, flush=True)

    # Estufa (configuracao): so cria o que falta, para nao apagar o que foi ajustado
    s, atual = http("GET", f"{ORION}/v2/entities/{ESTUFA}?options=keyValues")
    atual = atual if s == 200 else {}
    novos = {k: {"type": t, "value": v} for k, (t, v) in CONFIG_PADRAO.items() if k not in atual}
    if s != 200:
        http("POST", f"{ORION}/v2/entities", dict(id=ESTUFA, type="MiniGreenhouse", **novos))
    elif novos:
        http("POST", f"{ORION}/v2/entities/{ESTUFA}/attrs", novos)

    # Historico: tudo do /miniestufa vai para o Cygnus (MySQL)
    s, subs = http("GET", f"{ORION}/v2/subscriptions")
    if not any(x.get("description") == "miniestufa para cygnus" for x in (subs or [])):
        sub = {
            "description": "miniestufa para cygnus",
            "subject": {"entities": [{"idPattern": ".*"}]},
            "notification": {"http": {"url": CYGNUS}, "attrsFormat": "normalized",
                             "attrs": ["temperature", "humidity", "soilMoisture", "adc", "effort",
                                       "state", "color", "predictedTemperature", "residual",
                                       "controlEffort", "setpoint", "alert"]},
        }
        s, r = http("POST", f"{ORION}/v2/subscriptions", sub)
        print("subscricao cygnus:", s, "" if s == 201 else r, flush=True)


# --- 4. Gemeo digital: modelo termico de primeira ordem -------------------------------
# dT/dt = (Text - T) / TAU + K * u        u = esforco do Peltier, -100 (resfria) a +100 (aquece)
# Valores iniciais chutados; o ensaio de degrau (experimento a) da os valores da nossa caixa.
MODELO = {"tau": 600.0, "k_aquece": 1.7e-4, "k_resfria": 1.0e-4}
LIMIAR = 1.2    # degC: ~3 x RMSE do gemeo sem falha (simulacao/simular.py); 6 ciclos seguidos = alerta


class Gemeo:
    def __init__(self):
        self.t_prev = None
        self.residuo = 0.0
        self.fora = 0           # ciclos seguidos com |residuo| > 2
        self.ultimo_sync = 0.0

    def passo(self, t_med, t_ext, u, dt):
        if self.t_prev is None or time.time() - self.ultimo_sync > 1800:
            self.sincronizar(t_med)
        k = MODELO["k_aquece"] if u >= 0 else MODELO["k_resfria"]
        self.t_prev += dt * ((t_ext - self.t_prev) / MODELO["tau"] + k * u)
        self.residuo = t_med - self.t_prev
        self.fora = self.fora + 1 if abs(self.residuo) > LIMIAR else 0

    def sincronizar(self, t_med):
        self.t_prev = t_med
        self.ultimo_sync = time.time()
        self.fora = 0


# --- 5. Controle fuzzy (Sugeno de ordem zero) -----------------------------------------
RELE = os.environ.get("RELE", "1") == "1"      # Peltier no rele (liga/desliga) ou em MOSFET (PWM)
JANELA = float(os.environ.get("JANELA_RELE", "120"))   # s: janela do PWM lento do rele
def tri(x, a, b, c):
    """Pertinencia triangular; a == b ou b == c fazem ombro."""
    if x <= a:
        return 1.0 if a == b else 0.0
    if x >= c:
        return 1.0 if b == c else 0.0
    return (x - a) / (b - a) if x < b else (c - x) / (c - b)


# erro = setpoint - T (degC): positivo = caixa fria, precisa aquecer
ERRO = {-2: (-4, -4, -2), -1: (-4, -2, 0), 0: (-1, 0, 1), 1: (0, 2, 4), 2: (2, 4, 4)}
# variacao do erro (degC/min): positivo = esfriando
DERRO = {-1: (-0.3, -0.3, 0), 0: (-0.3, 0, 0.3), 1: (0, 0.3, 0.3)}
SAIDA = {-2: -100, -1: -50, 0: 0, 1: 50, 2: 100}   # esforco do Peltier, %


def fuzzy(erro, derro):
    """Regra: nivel da saida = nivel do erro + nivel da variacao (limitado a -2..2)."""
    num = den = 0.0
    for ie, fe in ERRO.items():
        me = tri(erro, *fe)
        for idd, fd in DERRO.items():
            w = min(me, tri(derro, *fd))
            if w > 0:
                num += w * SAIDA[max(-2, min(2, ie + idd))]
                den += w
    return num / den if den else 0.0


# --- 5b. Fuzzy da rega (Sugeno de ordem zero, 3 entradas, 27 regras) -------------------
# Entradas: umidade do solo (%), temperatura do ar dentro (degC) e umidade do ar dentro (%).
# Saida: dose de bomba em s (0; 0,3; 0,6; 0,9; 1,2). Regra: nivel = base do solo
# (seco 2, ok -1, umido sem rega) + temperatura (fria -1, ok 0, quente +1)
# + ar (seco +1, ok 0, umido -1); solo seco rega pelo menos o nivel 1, solo umido nunca.
DOSE = [0.0, 0.3, 0.6, 0.9, 1.2]


def fuzzy_rega(solo, t, ur, solo_min, sp):
    S = {"seco": tri(solo, solo_min - 10, solo_min - 10, solo_min + 5),
         "ok": tri(solo, solo_min - 5, solo_min + 10, solo_min + 25),
         "umido": tri(solo, solo_min + 15, solo_min + 30, solo_min + 30)}
    T = {-1: tri(t, sp - 4, sp - 4, sp), 0: tri(t, sp - 2, sp + 1.5, sp + 5), 1: tri(t, sp + 3, sp + 7, sp + 7)}
    A = {1: tri(ur, 40, 40, 60), 0: tri(ur, 50, 65, 80), -1: tri(ur, 70, 85, 85)}
    num = den = 0.0
    for ns, ms in S.items():
        for dt_, mt in T.items():
            for da, ma in A.items():
                w = min(ms, mt, ma)
                if w <= 0:
                    continue
                if ns == "umido":
                    nivel = 0
                elif ns == "seco":
                    nivel = max(1, min(4, 2 + dt_ + da))
                else:
                    nivel = max(0, min(4, -1 + dt_ + da))
                num += w * DOSE[nivel]
                den += w
    return num / den if den else 0.0


# --- 6. Tempo de fora (Open-Meteo, Sao Bernardo do Campo) ------------------------------
# Nao ha DHT22 fora da caixa: a temperatura externa do modelo vem da previsao "atual" do
# Open-Meteo (atualiza a cada 15 min na fonte; aqui, consulta a cada 10 min). Vira a
# entidade WeatherObserved no Orion, que o Cygnus grava como as outras.
clima = {"t": None, "ur": None, "quando": 0.0}


def tempo_fora():
    if time.time() - clima["quando"] > 600:
        try:
            with urllib.request.urlopen(URL_CLIMA, timeout=10) as r:
                c = json.loads(r.read())["current"]
            clima.update(t=float(c["temperature_2m"]), ur=float(c["relative_humidity_2m"]), quando=time.time())
            http("POST", f"{ORION}/v2/entities?options=upsert", {
                "id": CLIMA, "type": "WeatherObserved",
                "temperature": {"type": "Number", "value": clima["t"]},
                "relativeHumidity": {"type": "Number", "value": clima["ur"]},
                "dataProvider": {"type": "Text", "value": "Open-Meteo"},
                "address": {"type": "Text", "value": "Sao Bernardo do Campo SP"},
            })
        except Exception as e:  # sem internet: segue com o ultimo valor
            print("sem tempo de fora (Open-Meteo):", repr(e), flush=True)
            clima["quando"] = time.time() - 480   # tenta de novo em 2 min
    return clima["t"]


# --- 7. Laco principal ------------------------------------------------------------------
estado = {"inicio": time.time()}
trava = threading.Lock()
gemeo = Gemeo()


def ler_tudo():
    s, ents = http("GET", f"{ORION}/v2/entities?options=keyValues&limit=100")
    return {e["id"]: e for e in ents} if s == 200 else {}


def comando(dev, nome, valor=""):
    s, r = http("PATCH", f"{ORION}/v2/entities/{ID[dev]}/attrs",
                {nome: {"type": "command", "value": valor}})
    print(f"comando {dev}.{nome}={valor!r}: {s}", flush=True)
    return s


def num(e, attr):
    try:
        return float(e.get(attr))
    except (TypeError, ValueError, AttributeError):
        return None


def idade(e):
    """Segundos desde a ultima medida (TimeInstant do IoT Agent)."""
    ti = (e or {}).get("TimeInstant")
    if not ti:
        return 1e9
    try:
        return time.time() - datetime.fromisoformat(ti.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 1e9


class Controle:
    def __init__(self):
        self.ult = {}           # ultimo comando enviado: (valor, instante)
        self.ult_rega = 0.0
        self.hist = []          # (instante, temperatura) dos ultimos 2 min, para a derivada
        self.u = 0.0
        self.troca = 0.0
        self.uf = 0             # saida do fuzzy antes do rele (%)
        self.dose = 0.0         # dose de rega pedida pelo fuzzy (s)
        self.manual = {}        # atuadores com comando manual valendo
        self.decisao = {}       # ultima decisao do controle por atuador

    def manda(self, dev, nome, valor, refresco=60):
        """Envia so quando muda ou a cada 'refresco' s.
        Comando manual (painel, /comando) vale ate o operador mudar ou ate a decisao do
        controle mudar: enquanto o controle quer o mesmo de antes, nao sobrescreve o manual."""
        quer = (nome, valor)
        if dev in self.manual:
            if self.decisao.get(dev, quer) == quer:
                self.decisao[dev] = quer
                m_nome, m_valor, m_t = self.manual[dev]
                if time.time() - m_t > 60:   # renova o manual (firmware antigo desliga o Peltier em 2 min)
                    comando(dev, m_nome, m_valor)
                    self.manual[dev] = (m_nome, m_valor, time.time())
                return
            del self.manual[dev]      # o controle mudou de ideia: retoma o atuador
            print(f"controle retoma {dev}: {nome}={valor!r}", flush=True)
        self.decisao[dev] = quer
        chave = dev
        v_ant, quando = self.ult.get(chave, (None, 0))
        if v_ant != (nome, valor) or time.time() - quando > refresco:
            if comando(dev, nome, valor) in (200, 204):
                self.ult[chave] = ((nome, valor), time.time())

    def ciclo(self, ents, dt):
        cfg = ents.get(ESTUFA, {})
        tin = num(ents.get(ID["dhtin"], {}), "temperature")
        tex = tempo_fora()
        solo = num(ents.get(ID["solo"], {}), "soilMoisture")
        agora_l = datetime.now(FUSO)
        hora_f = agora_l.hour + agora_l.minute / 60
        de_dia = float(cfg.get("dayStart", 6)) <= hora_f < float(cfg.get("nightStart", 20))
        sp = float(cfg.get("setpoint", 24)) if de_dia else float(cfg.get("setpointNight", 20))
        modo = cfg.get("controlMode", "histerese")
        sentido = cfg.get("peltierMode", "aquecer")
        avisos = []

        sem_dado = [n for n in ("dhtin", "solo") if idade(ents.get(ID[n])) > 60]
        if sem_dado:
            avisos.append("sem dados de " + ", ".join(sem_dado))

        # Peltier
        u = 0.0
        if tin is not None and "dhtin" not in sem_dado:
            # derivada pela reta dos ultimos 2 min: o DHT22 tem ruido de +-0,2 degC, e a
            # diferenca entre duas leituras de 10 s daria +-1 degC/min de mentira
            agora = time.time()
            self.hist = [(a, b) for a, b in self.hist if agora - a < 120] + [(agora, tin)]
            erro = sp - sum(b for _, b in self.hist[-3:]) / len(self.hist[-3:])
            derro = 0.0
            if len(self.hist) >= 4:
                ma = sum(a for a, _ in self.hist) / len(self.hist)
                mb = sum(b for _, b in self.hist) / len(self.hist)
                sxx = sum((a - ma) ** 2 for a, _ in self.hist)
                derro = -60 * sum((a - ma) * (b - mb) for a, b in self.hist) / sxx
            if modo == "fuzzy":
                uf = fuzzy(erro, derro)
                if RELE:
                    # rele so liga/desliga: o esforco fuzzy vira fracao de tempo ligado numa
                    # janela de JANELA s (proporcional no tempo); abaixo de 15 % nao liga
                    fase = (time.time() % JANELA) / JANELA
                    u = 100.0 if uf >= 15 and fase < uf / 100 else (-100.0 if uf <= -15 and fase < -uf / 100 else 0.0)
                else:
                    u = uf if abs(uf) >= 5 else 0.0   # zona morta: nao liga o Peltier a 2 %, 3 %
                self.uf = round(uf)
            elif modo == "histerese":
                # rele (liga/desliga): liga abaixo de sp + 0,5; desliga acima de sp + 2;
                # no minimo 60 s em cada estado para poupar o rele
                t_med = sp - erro
                quer = self.u
                if t_med < sp + 0.5:
                    quer = 100.0
                elif t_med > sp + 2.0:
                    quer = 0.0
                if quer != self.u and time.time() - self.troca < 60:
                    quer = self.u
                if quer != self.u:
                    self.troca = time.time()
                u = quer
            if modo != "manual":
                if sentido == "aquecer" and u < 0:
                    if erro < -1:
                        avisos.append("caixa quente demais: inverter os fios do Peltier para resfriar")
                    u = 0.0
                elif sentido == "resfriar" and u > 0:
                    if erro > 1:
                        avisos.append("caixa fria demais: inverter os fios do Peltier para aquecer")
                    u = 0.0
        if modo != "manual":
            u = round(u)
            self.u = u
            if u == 0:
                self.manda("peltier", "off", "", refresco=60)
            else:
                self.manda("peltier", "pwm", u, refresco=30)
            self.manda("fan", "on" if u != 0 else "off", "", refresco=120)

        # Irrigacao: no modo fuzzy, dose pelo fuzzy da rega (solo, temperatura, umidade do ar);
        # no modo histerese, dose fixa quando o solo cai abaixo de soilMin
        hin = num(ents.get(ID["dhtin"], {}), "humidity")
        self.dose = 0.0
        if solo is not None and "solo" not in sem_dado and modo != "manual":
            pode = time.time() - self.ult_rega > 60 * float(cfg.get("irrigationInterval", 30))
            if modo == "fuzzy" and tin is not None and hin is not None:
                self.dose = round(fuzzy_rega(solo, tin, hin, float(cfg.get("soilMin", 40)),
                                             float(cfg.get("setpoint", 24))), 1)
                if pode and self.dose >= 0.2:
                    comando("bomba", "regar", self.dose)
                    self.ult_rega = time.time()
            elif solo < float(cfg.get("soilMin", 40)) and pode:
                comando("bomba", "regar", round(float(cfg.get("irrigationSeconds", 0.6)), 1))
                self.ult_rega = time.time()

        # Luz: fotoperiodo
        pre = float(cfg.get("preDawn", 4.5)) <= hora_f < float(cfg.get("dayStart", 6))   # antes do sol
        l_on, l_off = float(cfg.get("lightOn", 18)), float(cfg.get("lightOff", 22))
        # janela pode passar da meia-noite (ex.: liga 18 h, desliga 2 h)
        acesa = l_on <= hora_f < l_off if l_on <= l_off else (hora_f >= l_on or hora_f < l_off)
        if modo != "manual":
            if pre:
                self.manda("led", "cor", cfg.get("preDawnColor", "255,0,60"), refresco=300)
            elif acesa:
                self.manda("led", "cor", cfg.get("lightColor", "255,0,120"), refresco=300)
            else:
                self.manda("led", "off", "", refresco=300)

        # Gemeo: usa o esforco que a ESP diz que aplicou (e nao o pedido)
        u_real = num(ents.get(ID["peltier"], {}), "effort") or 0.0
        if tin is not None and tex is not None:
            gemeo.passo(tin, tex, u_real, dt)
            if gemeo.fora >= 6:
                avisos.append("caixa fora do previsto pelo gemeo ha mais de 1 min: ventoinha, tampa aberta ou Peltier?")

        alerta = " | ".join(avisos) if avisos else "ok"
        twin = {
            "id": GEMEO, "type": "DigitalTwin",
            "refGreenhouse": {"type": "Relationship", "value": ESTUFA},
            "predictedTemperature": {"type": "Number", "value": round(gemeo.t_prev, 2) if gemeo.t_prev is not None else None},
            "residual": {"type": "Number", "value": round(gemeo.residuo, 2)},
            "controlEffort": {"type": "Number", "value": self.u},
            "fuzzyEffort": {"type": "Number", "value": self.uf},
            "irrigationDose": {"type": "Number", "value": self.dose},
            "setpoint": {"type": "Number", "value": sp},
            "alert": {"type": "Text", "value": alerta.replace("(", "").replace(")", "")},
        }
        http("POST", f"{ORION}/v2/entities?options=upsert,forcedUpdate", twin)
        with trava:
            estado.update(entidades=ents, gemeo={k: v["value"] for k, v in twin.items() if isinstance(v, dict)},
                          modelo=MODELO, atualizado=time.time())


ctl = None


def laco():
    global ctl
    provisionar()
    ctl = Controle()
    t0 = time.time()
    while True:
        time.sleep(PERIODO)
        dt = time.time() - t0
        t0 = time.time()
        try:
            ctl.ciclo(ler_tudo(), dt)
        except Exception as e:  # nao derrubar o servico por um ciclo ruim
            print("erro no ciclo:", repr(e), flush=True)


# --- 8. Pagina --------------------------------------------------------------------------
class Pagina(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def responde(self, codigo, corpo, tipo="application/json"):
        b = corpo if isinstance(corpo, bytes) else corpo.encode()
        self.send_response(codigo)
        self.send_header("Content-Type", tipo + "; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        # Atalhos de leitura para o navegador (o Orion pede os cabecalhos fiware-service)
        atalhos = {"/orion": f"{ORION}/v2/entities?options=keyValues&limit=100",
                   "/orion/completo": f"{ORION}/v2/entities?limit=100",
                   "/orion/subscricoes": f"{ORION}/v2/subscriptions",
                   "/iota": f"{IOTA}/iot/devices", "/iota/grupos": f"{IOTA}/iot/services"}
        if self.path in atalhos:
            s, r = http("GET", atalhos[self.path])
            self.responde(200, json.dumps(r, indent=2, ensure_ascii=False))
        elif self.path.startswith("/estado"):
            with trava:
                self.responde(200, json.dumps(estado, default=str))
        else:
            with open(os.path.join(PASTA, "web", "index.html"), "rb") as f:
                self.responde(200, f.read(), "text/html")

    def do_POST(self):
        corpo = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if self.path == "/config":       # {"setpoint": 22, "controlMode": "manual", ...}
            attrs = {k: {"type": CONFIG_PADRAO[k][0], "value": v} for k, v in corpo.items() if k in CONFIG_PADRAO}
            s, r = http("POST", f"{ORION}/v2/entities/{ESTUFA}/attrs", attrs)
            self.responde(200, json.dumps({"orion": s}))
        elif self.path == "/comando":    # {"dev": "bomba", "nome": "regar", "valor": 3}
            s = comando(corpo["dev"], corpo["nome"], corpo.get("valor", ""))
            if ctl is not None and corpo["dev"] != "bomba":
                # vale ate o operador ou o controle mudar
                ctl.manual[corpo["dev"]] = (corpo["nome"], corpo.get("valor", ""), time.time())
                if corpo["dev"] == "peltier":
                    ctl.manual["fan"] = ("on" if corpo["nome"] != "off" else "off", "", time.time())
            self.responde(200, json.dumps({"orion": s}))
        elif self.path == "/sincronizar":
            gemeo.t_prev = None
            self.responde(200, "{}")
        else:
            self.responde(404, "{}")


if __name__ == "__main__":
    threading.Thread(target=laco, daemon=True).start()
    print(f"gemeo: pagina em http://localhost:{PORTA}", flush=True)
    ThreadingHTTPServer(("", PORTA), Pagina).serve_forever()
