import time

from contrato import APIKEY, ATUADORES, ESTUFAS, IOT_AGENT, ORION, SENSORES, atributo
from ngsi import FalhaHTTP, orion, pedir


def iota(metodo, caminho, corpo=None):
    return pedir(IOT_AGENT, metodo, caminho, corpo)


def garantir_entidade(urn, tipo, atributos):
    try:
        orion("GET", f"/v2/entities/{urn}?type={tipo}")
    except FalhaHTTP as erro:
        if erro.status != 404:
            raise
        orion("POST", "/v2/entities", {"id": urn, "type": tipo, **atributos})


def mapeamento(alias, nome, tipo):
    return {"object_id": alias, "name": nome, "type": tipo}


def estatico(nome, valor, tipo="Text"):
    return {"name": nome, **atributo(valor, tipo)}


def dispositivo(estufa, nome, sufixo, tipo, ativos, estaticos, comandos):
    return {
        "device_id": estufa.dispositivo(nome),
        "apikey": APIKEY,
        "entity_name": estufa.urn(tipo, sufixo),
        "entity_type": tipo,
        "transport": "MQTT",
        "attributes": ativos,
        "static_attributes": [estatico("refEstufa", estufa.urn("Estufa"), "Relationship"), *estaticos],
        "commands": comandos,
    }


def garantir_dispositivo(configuracao):
    id_mqtt = configuracao["device_id"]
    try:
        iota("GET", f"/iot/devices/{id_mqtt}")
    except FalhaHTTP as erro:
        if erro.status != 404:
            raise
        iota("POST", "/iot/devices", {"devices": [configuracao]})


def garantir_historico(tipo, gatilhos, atributos):
    descricao = f"Historico estufa - {tipo}"
    existentes = orion("GET", "/v2/subscriptions")
    subscricao = {
        "description": descricao,
        "subject": {
            "entities": [{"idPattern": ".*", "type": tipo}],
            "condition": {"attrs": gatilhos},
        },
        "notification": {
            "http": {"url": "http://cygnus:5050/notify"},
            "attrs": atributos,
            "attrsFormat": "normalized",
        },
    }
    existente = next((item for item in existentes if item["description"] == descricao), None)
    if existente is None:
        orion("POST", "/v2/subscriptions?options=skipInitialNotification", subscricao)
    elif set(existente["notification"].get("attrs", [])) != set(atributos):
        orion("PATCH", f"/v2/subscriptions/{existente['id']}", {"notification": subscricao["notification"]})


def garantir_controle():
    """Subscrição de controle: cada leitura de sensor notifica o controlador."""
    descricao = "Controle estufa - Sensor"
    if not any(item["description"] == descricao for item in orion("GET", "/v2/subscriptions")):
        orion("POST", "/v2/subscriptions", {
            "description": descricao,
            "subject": {
                "entities": [{"idPattern": ".*", "type": "Sensor"}],
                "condition": {"attrs": ["value"]},
            },
            "notification": {
                "http": {"url": "http://controlador:5001/notify"},
                "attrs": ["value", "refEstufa"],
                "attrsFormat": "keyValues",
            },
        })


def cadastrar_estufa(estufa):
    urn_estufa = estufa.urn("Estufa")
    garantir_entidade(urn_estufa, "Estufa", {"name": atributo(estufa.nome, "Text")})
    for nome, (sufixo, grandeza, unidade) in SENSORES.items():
        garantir_dispositivo(dispositivo(
            estufa, nome, sufixo, "Sensor",
            [mapeamento("v", "value", "Number"), mapeamento("amostra", "sample", "Number")],
            [estatico("measures", grandeza), estatico("unit", unidade)],
            [],
        ))
    for nome, (sufixo, classe) in ATUADORES.items():
        garantir_dispositivo(dispositivo(
            estufa, nome, sufixo, "Actuator",
            [mapeamento("s", "state", "Text")],
            [estatico("kind", classe)],
            [{"name": "setState", "type": "command"}],
        ))


def provisionar():
    grupos = iota("GET", "/iot/services")["services"]
    if not any(grupo["apikey"] == APIKEY and grupo["resource"] == "/iot/json" for grupo in grupos):
        iota("POST", "/iot/services", {
            "services": [{
                "apikey": APIKEY,
                "cbroker": ORION,
                "entity_type": "Thing",
                "resource": "/iot/json",
            }],
        })

    for estufa in ESTUFAS:
        cadastrar_estufa(estufa)

    garantir_historico("Sensor", ["sample"], ["value", "sample", "TimeInstant"])
    garantir_historico("Actuator", ["state", "setState_status"], ["state", "setState_status", "setState_info"])
    garantir_controle()


if __name__ == "__main__":
    for tentativa in range(30):
        try:
            provisionar()
            print("Entidades, dispositivos e subscrições provisionados")
            break
        except FalhaHTTP as erro:
            if erro.status < 500 or tentativa == 29:
                raise
            print(f"Aguardando FIWARE: {erro}")
        except OSError as erro:
            if tentativa == 29:
                raise
            print(f"Aguardando FIWARE: {erro}")
        time.sleep(2)
