"""
PEL220 - Mini estufa - ponte cabo USB <-> MQTT

Para quando a ESP nao alcanca o PC pelo Wi-Fi (a FEI-WIFI isola os aparelhos).
A ESP fica ligada no PC pelo USB, com LIGACAO_SERIAL 1 no firmware:
  ESP -> PC   "@MQTT <topico> <json>"   a ponte publica no Mosquitto
  PC  -> ESP  "@CMD <topico> <json>"    todo comando de /miniestufa/+/cmd vai para a placa
O resto do que a placa escreve (STATUS, avisos) aparece aqui no terminal.

Roda no PC (fora do Docker, que no Windows nao enxerga a porta COM):
  pip install pyserial paho-mqtt
  python ponte_serial.py COM7            (Linux: python3 ponte_serial.py /dev/ttyUSB0)
Feche o Serial Monitor do Arduino IDE antes: a porta so abre em um programa por vez.
"""
import sys
import time

import paho.mqtt.client as mqtt
import serial

PORTA = sys.argv[1] if len(sys.argv) > 1 else "COM7"
MQTT_HOST = sys.argv[2] if len(sys.argv) > 2 else "localhost"
CHAVE = "miniestufa"


def abrir_serial():
    while True:
        try:
            s = serial.serial_for_url(PORTA, baudrate=115200, timeout=1)
            print(f"serial {PORTA} aberta", flush=True)
            return s
        except serial.SerialException as e:
            print(f"esperando {PORTA} ({e})", flush=True)
            time.sleep(3)


placa = abrir_serial()

cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="ponte-serial")


def ao_conectar(c, *_):
    c.subscribe(f"/{CHAVE}/+/cmd")
    print(f"MQTT {MQTT_HOST}:1883 ok, escutando /{CHAVE}/+/cmd", flush=True)


def ao_receber(_c, _u, msg):
    linha = f"@CMD {msg.topic} {msg.payload.decode()}\n"
    try:
        placa.write(linha.encode())
        print("<-", linha.strip(), flush=True)
    except serial.SerialException as e:
        print("falha ao mandar para a placa:", e, flush=True)


cli.on_connect = ao_conectar
cli.on_message = ao_receber
cli.reconnect_delay_set(1, 10)
while True:
    try:
        cli.connect(MQTT_HOST, 1883)
        break
    except OSError:
        print("esperando o Mosquitto (docker compose up -d)...", flush=True)
        time.sleep(3)
cli.loop_start()

while True:
    try:
        linha = placa.readline().decode(errors="replace").strip()
    except serial.SerialException:
        print("placa desconectada, tentando de novo", flush=True)
        placa.close()
        placa = abrir_serial()
        continue
    if not linha:
        continue
    if linha.startswith("@MQTT "):
        try:
            _, topico, json_ = linha.split(" ", 2)
        except ValueError:
            continue
        cli.publish(topico, json_)
        print("->", topico, json_, flush=True)
    else:
        print("  ", linha, flush=True)
