"""Gera grafana/paineis/mini_estufa.json (rodar de novo depois de mudar algo aqui).

O Cygnus grava uma tabela por entidade (miniestufa_<id>_<tipo>, ':' vira '_') e uma linha por
atributo, com o valor como texto: por isso o CAST.
"""
import json
import os

DS = {"type": "mysql", "uid": "mysql-fei"}


def tabela(ent_id, tipo):
    return f"`miniestufa_{ent_id.replace(':', '_')}_{tipo}`"


def serie(ent_id, tipo, attr, nome, ref):
    sql = (f"SELECT recvTimeTs/1000 AS \"time\", CAST(attrValue AS DECIMAL(10,2)) AS \"{nome}\"\n"
           f"FROM {tabela(ent_id, tipo)}\nWHERE attrName = '{attr}' AND $__unixEpochFilter(recvTimeTs/1000)\nORDER BY 1")
    return {"refId": ref, "datasource": DS, "rawQuery": True, "editorMode": "code", "format": "time_series", "rawSql": sql}


def liga(ent_id, tipo, nome, ref):
    sql = (f"SELECT recvTimeTs/1000 AS \"time\", IF(attrValue = 'ON', 1, 0) AS \"{nome}\"\n"
           f"FROM {tabela(ent_id, tipo)}\nWHERE attrName = 'state' AND $__unixEpochFilter(recvTimeTs/1000)\nORDER BY 1")
    return {"refId": ref, "datasource": DS, "rawQuery": True, "editorMode": "code", "format": "time_series", "rawSql": sql}


def ultimo(ent_id, tipo, attr, nome, ref, numero=True):
    v = "CAST(attrValue AS DECIMAL(10,1))" if numero else "attrValue"
    sql = (f"SELECT recvTimeTs/1000 AS \"time\", {v} AS \"{nome}\"\nFROM {tabela(ent_id, tipo)}\n"
           f"WHERE attrName = '{attr}'\nORDER BY recvTimeTs DESC\nLIMIT 1")
    return {"refId": ref, "datasource": DS, "rawQuery": True, "editorMode": "code",
            "format": "time_series" if numero else "table", "rawSql": sql}


TIN = ("urn:ngsi-ld:AirSensor:001", "AirSensor")
TEX = ("urn:ngsi-ld:WeatherObserved:SBC", "WeatherObserved")   # fora: Open-Meteo (nao ha DHT22 fora)
SOLO = ("urn:ngsi-ld:SoilSensor:001", "SoilSensor")
PELT = ("urn:ngsi-ld:Peltier:001", "Peltier")
FAN = ("urn:ngsi-ld:Fan:001", "Fan")
BOMBA = ("urn:ngsi-ld:Pump:001", "Pump")
GEM = ("urn:ngsi-ld:DigitalTwin:001", "DigitalTwin")

paineis = []


def painel(titulo, alvos, x, y, w, h, tipo="timeseries", unidade=None, extra=None):
    p = {"id": len(paineis) + 1, "type": tipo, "title": titulo, "datasource": DS,
         "gridPos": {"x": x, "y": y, "w": w, "h": h}, "targets": alvos,
         "fieldConfig": {"defaults": {"unit": unidade} if unidade else {}, "overrides": []},
         "options": {}}
    if tipo == "timeseries":
        p["fieldConfig"]["defaults"]["custom"] = {"spanNulls": True, "lineWidth": 2}
        p["options"] = {"legend": {"displayMode": "list", "placement": "bottom"}}
    if extra:
        p.update(extra)
    paineis.append(p)


painel("Dentro agora", [ultimo(*TIN, "temperature", "dentro", "A")], 0, 0, 4, 4, "stat", "celsius")
painel("Fora agora (Open-Meteo)", [ultimo(*TEX, "temperature", "fora", "A")], 4, 0, 4, 4, "stat", "celsius")
painel("Gêmeo (previsto)", [ultimo(*GEM, "predictedTemperature", "gemeo", "A")], 8, 0, 4, 4, "stat", "celsius")
painel("Solo agora", [ultimo(*SOLO, "soilMoisture", "solo", "A")], 12, 0, 4, 4, "stat", "percent")
painel("Alerta do gêmeo", [ultimo(*GEM, "alert", "alerta", "A", numero=False)], 16, 0, 8, 4, "table")

painel("Temperatura: dentro, fora, gêmeo e setpoint",
       [serie(*TIN, "temperature", "dentro", "A"), serie(*TEX, "temperature", "fora (Open-Meteo)", "B"),
        serie(*GEM, "predictedTemperature", "gemeo", "C"), serie(*GEM, "setpoint", "setpoint", "D")],
       0, 4, 16, 9, unidade="celsius")
painel("Resíduo (medida - gêmeo)", [serie(*GEM, "residual", "residuo", "A")], 16, 4, 8, 9, unidade="celsius")
painel("Peltier: pedido pelo controle x aplicado pela ESP",
       [serie(*GEM, "controlEffort", "pedido", "A"), serie(*PELT, "effort", "aplicado", "B")],
       0, 13, 12, 8, unidade="percent")
painel("Ventoinhas e bomba (1 = ligada)", [liga(*FAN, "ventoinhas", "A"), liga(*BOMBA, "bomba", "B")],
       12, 13, 12, 8)
painel("Umidade do ar: dentro x fora",
       [serie(*TIN, "humidity", "dentro", "A"), serie(*TEX, "relativeHumidity", "fora (Open-Meteo)", "B")], 0, 21, 12, 8, unidade="percent")
painel("Umidade do solo", [serie(*SOLO, "soilMoisture", "solo", "A")], 12, 21, 12, 8, unidade="percent")

painel_json = {
    "uid": "mini-estufa", "title": "Mini estufa PEL220", "schemaVersion": 39, "version": 1,
    "time": {"from": "now-1h", "to": "now"}, "refresh": "10s", "timezone": "browser",
    "panels": paineis, "tags": ["pel220"],
}
destino = os.path.join(os.path.dirname(os.path.abspath(__file__)), "paineis", "mini_estufa.json")
with open(destino, "w", encoding="utf-8") as f:
    json.dump(painel_json, f, ensure_ascii=False, indent=2)
print("gerado:", destino)
