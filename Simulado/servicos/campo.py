import json
import threading
import time

import paho.mqtt.client as mqtt

from contrato import ATUADORES, ESTUFAS, MQTT_HOST, PERIODO, topico
from dinamica import planta
from pulso import registrar

ESTADOS = {estufa: dict.fromkeys(ATUADORES, "OFF") for estufa in ESTUFAS}
TRAVA = threading.Lock()
COMANDOS = {
    topico(estufa.dispositivo(atuador), "cmd"): (estufa, atuador)
    for estufa in ESTUFAS
    for atuador in ATUADORES
}


def publicar(cliente, dispositivo, sufixo, dados):
    return cliente.publish(topico(dispositivo, sufixo), json.dumps(dados), qos=1)


def ao_conectar(cliente, _dados, _flags, motivo, _propriedades):
    if motivo.is_failure:
        print(f"MQTT recusou conexão: {motivo}")
        return
    cliente.subscribe([(topico, 1) for topico in COMANDOS])
    print("MQTT conectado, escutando os atuadores das duas estufas")


def ao_receber(cliente, _dados, mensagem):
    try:
        corpo = json.loads(mensagem.payload)
    except ValueError:
        return
    estado = corpo.get("setState") if isinstance(corpo, dict) else None
    if estado not in ("ON", "OFF"):
        print(f"Comando inválido em {mensagem.topic}")
        return
    estufa, atuador = COMANDOS[mensagem.topic]
    id_dispositivo = estufa.dispositivo(atuador)
    with TRAVA:
        ESTADOS[estufa][atuador] = estado
        publicar(cliente, id_dispositivo, "attrs", {"s": estado})
    publicar(cliente, id_dispositivo, "cmdexe", {"setState": f"OK {estado}"})
    print(f"comando aplicado {id_dispositivo} {estado}")


def publicar_amostra(cliente, estufa, estado, amostra):
    temperatura, solo = estado
    with TRAVA:
        atuadores = ESTADOS[estufa].copy()
        mensagens = [
            publicar(cliente, estufa.dispositivo(nome), "attrs", {"s": valor})
            for nome, valor in atuadores.items()
        ]
    mensagens.extend([
        publicar(cliente, estufa.dispositivo("temp"), "attrs", {"v": round(temperatura, 2), "amostra": amostra}),
        publicar(cliente, estufa.dispositivo("solo"), "attrs", {"v": round(solo, 2), "amostra": amostra}),
    ])
    try:
        for mensagem in mensagens:
            mensagem.wait_for_publish(timeout=1)
        if all(mensagem.is_published() for mensagem in mensagens):
            registrar()
            print(f"{estufa.nome} amostra {amostra}: {temperatura:.2f} °C / {solo:.2f} %; "
                  f"ventiladores {atuadores['vent']}/{atuadores['reforco']}, bomba {atuadores['bomba']}")
    except RuntimeError as erro:
        print(f"Publicação MQTT interrompida: {erro}")
    return planta(estufa, estado, atuadores)


def simular():
    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="estufas-campo")
    cliente.on_connect = ao_conectar
    cliente.on_message = ao_receber
    cliente.connect_async(MQTT_HOST, 1883)
    cliente.loop_start()
    estados = dict.fromkeys(ESTUFAS, (27.0, 34.0))
    try:
        while True:
            if cliente.is_connected():
                amostra = time.time_ns() // 1_000_000
                for estufa in ESTUFAS:
                    estados[estufa] = publicar_amostra(cliente, estufa, estados[estufa], amostra)
            time.sleep(PERIODO)
    finally:
        cliente.disconnect()
        cliente.loop_stop()


if __name__ == "__main__":
    simular()
