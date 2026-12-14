from dataclasses import dataclass


TENANT = {"Fiware-Service": "estufa", "Fiware-ServicePath": "/estufa"}
ORION = "http://orion:1026"
IOT_AGENT = "http://iot-agent:4041"
MQTT_HOST = "mosquitto"
APIKEY = "estufa"
PERIODO = 2


@dataclass(frozen=True)
class Estufa:
    numero: str
    equilibrio_sem_ventilacao: float
    secagem: float

    @property
    def nome(self):
        return f"Estufa {self.numero}"

    def urn(self, tipo, sufixo=""):
        return f"urn:ngsi-ld:{tipo}:Estufa{self.numero}{sufixo}"

    def dispositivo(self, nome):
        return f"{nome}{self.numero}"


ESTUFAS = (Estufa("01", 34.0, 0.75), Estufa("02", 41.0, 1.0))

SENSORES = {
    "temp": ("-Temperature", "temperature", "CEL"),
    "solo": ("-SoilMoisture", "soilMoisture", "P1"),
}
ATUADORES = {
    "vent": ("-Fan", "fan"),
    "reforco": ("-Fan2", "fan"),
    "bomba": ("-Irrigation", "irrigation"),
}


def atributo(valor, tipo="Number"):
    return {"type": tipo, "value": valor}


def topico(dispositivo, sufixo):
    prefixo = "" if sufixo == "cmd" else "/json"
    return f"{prefixo}/{APIKEY}/{dispositivo}/{sufixo}"
