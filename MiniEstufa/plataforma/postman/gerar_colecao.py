"""Gera postman/mini-estufa.postman_collection.json (importar no Postman: Import > arquivo)."""
import json, os

H = [{"key": "fiware-service", "value": "fei"}, {"key": "fiware-servicepath", "value": "/miniestufa"}]
HJ = H + [{"key": "Content-Type", "value": "application/json"}]


def req(nome, metodo, url, corpo=None, desc=""):
    host, caminho = url.split("/", 1)
    r = {"name": nome, "request": {"method": metodo, "header": HJ if corpo is not None else H,
         "url": {"raw": "http://{{" + host + "}}/" + caminho, "protocol": "http", "host": ["{{" + host + "}}"],
                 "path": caminho.split("?")[0].split("/")}, "description": desc}}
    if "?" in caminho:
        r["request"]["url"]["query"] = [dict(zip(("key", "value"), q.split("="))) for q in caminho.split("?")[1].split("&")]
    if corpo is not None:
        r["request"]["body"] = {"mode": "raw", "raw": json.dumps(corpo, indent=2, ensure_ascii=False)}
    return r


def cmd(dev, ent, nome, valor=""):
    return req(f"{dev}: {nome} {valor}".strip(), "PATCH", f"orion/v2/entities/urn:ngsi-ld:{ent}/attrs",
               {nome: {"type": "command", "value": valor}})


cfg = "orion/v2/entities/urn:ngsi-ld:MiniGreenhouse:001/attrs"
pastas = [
    ("1. Ver o estado", [
        req("Todas as entidades (resumo)", "GET", "orion/v2/entities?options=keyValues&limit=100"),
        req("Configuração da caixa", "GET", "orion/v2/entities/urn:ngsi-ld:MiniGreenhouse:001?options=keyValues"),
        req("Gêmeo digital", "GET", "orion/v2/entities/urn:ngsi-ld:DigitalTwin:001?options=keyValues"),
        req("Temperatura dentro", "GET", "orion/v2/entities/urn:ngsi-ld:AirSensor:001?options=keyValues"),
        req("Dispositivos no IoT Agent", "GET", "iota/iot/devices"),
        req("Subscrições", "GET", "orion/v2/subscriptions"),
    ]),
    ("2. Ajustar a configuração", [
        req("Setpoint", "POST", cfg, {"setpoint": {"type": "Number", "value": 24}}),
        req("Modo de controle (fuzzy, histerese, manual)", "POST", cfg, {"controlMode": {"type": "Text", "value": "manual"}},
            "manual: o gêmeo para de comandar; use a pasta 3"),
        req("Fios do Peltier (aquecer ou resfriar)", "POST", cfg, {"peltierMode": {"type": "Text", "value": "aquecer"}},
            "Mudar depois de trocar os fios à mão"),
        req("Rega (solo mínimo, segundos, intervalo)", "POST", cfg, {
            "soilMin": {"type": "Number", "value": 35}, "irrigationSeconds": {"type": "Number", "value": 3},
            "irrigationInterval": {"type": "Number", "value": 20}}),
        req("Luz (cor e horário)", "POST", cfg, {
            "lightColor": {"type": "Text", "value": "255,0,180"}, "lightOn": {"type": "Number", "value": 6},
            "lightOff": {"type": "Number", "value": 20}}),
    ]),
    ("3. Comandos diretos (melhor com controle manual)", [
        cmd("Peltier", "Peltier:001", "pwm", 50), cmd("Peltier", "Peltier:001", "off"),
        cmd("Ventoinhas", "Fan:001", "on"), cmd("Ventoinhas", "Fan:001", "off"),
        cmd("Bomba", "Pump:001", "regar", 3), cmd("Bomba", "Pump:001", "off"),
        cmd("LED", "GrowLight:001", "cor", "255,0,180"), cmd("LED", "GrowLight:001", "off"),
    ]),
]
col = {"info": {"name": "Mini estufa PEL220", "description": "Orion e IoT Agent da mini estufa. Peltier pwm: -100 a 100 (% do máximo do firmware).",
                "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
       "variable": [{"key": "orion", "value": "localhost:1026"}, {"key": "iota", "value": "localhost:4041"}],
       "item": [{"name": n, "item": i} for n, i in pastas]}
destino = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mini-estufa.postman_collection.json")
json.dump(col, open(destino, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("gerado:", destino)
