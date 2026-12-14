"""Controlador das estufas, acionado por subscrição do Orion.

O Orion notifica cada leitura de sensor (subscrição criada pelo provisionador). O controlador
consulta os atuadores da mesma estufa, aplica a histerese sobre a medida e devolve o comando
pelo Orion, que o encaminha ao IoT Agent e daí ao dispositivo por MQTT.
"""
import json
import os
import threading
import time
from collections import deque
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from contrato import ATUADORES, ESTUFAS, SENSORES, atributo
from dinamica import comandos
from ngsi import FalhaHTTP, orion
from pulso import registrar

CONTROLE_AUTOMATICO = os.getenv("CONTROLE_AUTOMATICO", "true").lower() == "true"
MODO = "automático" if CONTROLE_AUTOMATICO else "observação"
PORTA = 5001
ESPERA = 5  # segundos sem repetir o mesmo comando para o mesmo atuador

POR_URN = {estufa.urn("Estufa"): estufa for estufa in ESTUFAS}
POR_SUFIXO = {sufixo: nome for nome, (sufixo, _) in ATUADORES.items()}
ultimo_comando = {}
contadores = {"notificacoes": 0, "comandos": 0, "erros": 0}
decisoes = deque(maxlen=50)  # últimas decisões, expostas no GET /status
trava = threading.Lock()


def estados_atuadores(estufa):
    """Estado atual dos atuadores da estufa, pela relação refEstufa."""
    urn = estufa.urn("Estufa")
    entidades = orion("GET", f"/v2/entities?type=Actuator&q=refEstufa=={urn}&attrs=state&options=keyValues")
    estados = {POR_SUFIXO.get(e["id"].removeprefix(estufa.urn("Actuator"))): e.get("state") for e in entidades}
    return estados if all(estados.get(nome) in ("ON", "OFF") for nome in ATUADORES) else None


def acionar(estufa, atuador, estado, medida):
    chave = (estufa, atuador, estado)
    with trava:
        if time.monotonic() - ultimo_comando.get(chave, -ESPERA) < ESPERA:
            return  # já foi pedido há pouco: o estado ainda não voltou
        ultimo_comando[chave] = time.monotonic()
        decisoes.appendleft({
            "instante": datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "dispositivo": estufa.dispositivo(atuador), "estado": estado, "medida": medida,
            "enviado": CONTROLE_AUTOMATICO,
        })
    if not CONTROLE_AUTOMATICO:
        print(f"observação: {estufa.dispositivo(atuador)} pediria {estado}")
        return
    urn = estufa.urn("Actuator", ATUADORES[atuador][0])
    orion("PATCH", f"/v2/entities/{urn}/attrs?type=Actuator", {"setState": atributo(estado, "command")})
    with trava:
        contadores["comandos"] += 1
    print(f"comando solicitado {estufa.dispositivo(atuador)} {estado}")


def tratar(sensor):
    estufa = POR_URN.get(sensor.get("refEstufa"))
    valor = sensor.get("value")
    if estufa is None or type(valor) not in (int, float):
        return
    atuadores = estados_atuadores(estufa)
    if atuadores is None:
        return
    if sensor["id"] == estufa.urn("Sensor", SENSORES["temp"][0]):
        pedidos = comandos(atuadores, temperatura=valor)
    elif sensor["id"] == estufa.urn("Sensor", SENSORES["solo"][0]):
        pedidos = comandos(atuadores, umidade=valor)
    else:
        return
    for atuador, estado in pedidos:
        acionar(estufa, atuador, estado, valor)


class Notificacoes(BaseHTTPRequestHandler):
    def _json(self, status, corpo):
        bruto = json.dumps(corpo, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(bruto)))
        self.end_headers()
        self.wfile.write(bruto)

    def do_POST(self):
        try:
            notificacao = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        except ValueError:
            self._json(400, {"erro": "corpo não é JSON"})
            return
        self._json(200, {"recebido": True})  # responde rápido: o Orion espera
        with trava:
            contadores["notificacoes"] += 1
        registrar()
        for sensor in notificacao.get("data", []):
            try:
                tratar(sensor)
            except (FalhaHTTP, OSError) as erro:
                with trava:
                    contadores["erros"] += 1
                print(f"falha no ciclo NGSI: {erro}")

    def do_GET(self):
        with trava:
            self._json(200, {"modo": MODO, "contadores": dict(contadores), "decisoes": list(decisoes)[:20]})

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    print(f"Controlador em modo {MODO}, notificações na porta {PORTA}")
    ThreadingHTTPServer(("0.0.0.0", PORTA), Notificacoes).serve_forever()
