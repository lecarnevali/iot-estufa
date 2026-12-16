# Projeto PEL220 — Mini estufa com Peltier e gêmeo digital

Projeto em grupo da disciplina (Prof. Rafael). Seminário 15/12, Entrega Parcial 1 (modelo de dados) 16/12.

| Pasta | O que tem |
|---|---|
| `modelo/modelo-mini-estufa.pdf` | **Documentação do projeto**: hardware e pinos, arquitetura, ferramentas, modelo de dados NGSI, gêmeo, rotina, simulação, o que a disciplina pede |
| `simulacao/` | Simulação de 3 dias com o clima de SBC (`simular.py`), resultados e `exportar_mysql.py` |
| `docs/` | Arquitetura, decisões, gêmeo, experimentos e modelo de ameaças (o que a rubrica procura no repositório) |
| `plataforma/` | Tudo em contêineres: FIWARE (Orion, IoT Agent, Mosquitto, Cygnus, MySQL, Grafana) + `gemeo` + `esp_simulada` |
| `firmware/mini_estufa/` | Firmware da caixa, ESP8266 ou ESP32 (Arduino IDE); Wi-Fi, cabo USB ou ESP-NOW |
| `firmware/gateway_espnow/` | Gateway ESP-NOW ↔ USB do PC servidor (ESP8266 NodeMCU ou ESP32) |
| `plataforma/remoto/` | Serviço da ponte com a nuvem e `painel-remoto.html` (controle de casa) |
| `firmware/testes/` | Firmwares de teste de cada peça (ex.: `teste_fita_led`) |
| `plano.md` | Plano, prazos e decisões |

## Rodar a plataforma (Windows com Docker Desktop ou Linux)

```bash
cd plataforma
docker compose --profile simulado up -d --build   # com a caixa simulada
docker compose up -d --build                      # só a plataforma, para a placa de verdade
docker compose stop esp-simulada                  # trocar a simulada pela placa
docker compose --profile simulado down            # parar tudo (com -v apaga histórico)
```

- Gêmeo e controle: http://localhost:5000 (desenho da caixa, medidas, configuração e comandos manuais)
- Grafana: http://localhost:3000 (abre direto no painel "Mini estufa PEL220"; admin/admin para editar)
- Orion: http://localhost:1026 · IoT Agent: 4041 · MQTT: 1883
- Postman: importar `plataforma/postman/mini-estufa.postman_collection.json` (ver estado, ajustar setpoint/modo/luz/rega, comandos diretos). Cabeçalhos `fiware-service: fei`, `fiware-servicepath: /miniestufa` já vêm nela

O serviço `gemeo` provisiona tudo sozinho na partida (grupo de serviço, 7 dispositivos, entidade de configuração e subscrição do Cygnus). Não precisa rodar coleção do Postman.

Logs: `docker logs -f me-gemeo` (comandos enviados), `docker logs -f me-esp-simulada` (mensagens MQTT).
Painel do Grafana: editar `plataforma/grafana/gerar_painel.py` e rodar `python grafana/gerar_painel.py`.

## Gravar a ESP

1. Copiar `firmware/mini_estufa/segredos.h.exemplo` para `segredos.h` e pôr a rede (2,4 GHz) e o IP do PC (`ipconfig`).
2. Arduino IDE: placa "NodeMCU 1.0 (ESP-12E)" (ESP8266) ou "ESP32 Dev Module". Bibliotecas: PubSubClient, DHT sensor library e Adafruit NeoPixel.
3. `SIMULAR 1`: sensor que não responde vira valor simulado. `SOLO_LIGADO 1` quando o sensor de solo estiver no pino.
4. Com a placa no ar, parar a simulada (`docker compose stop esp-simulada`), senão as duas publicam nos mesmos dispositivos.

Firewall do Windows: a ESP precisa alcançar a porta 1883 do PC (liberar na primeira vez que o Docker pedir, rede privada).

## Montagem no lab e acesso remoto (arquitetura final)

```
ESP32 da caixa  --ESP-NOW-->  ESP8266 gateway  --USB-->  PC servidor (Docker: FIWARE + gemeo + remoto)
(sensores e atuadores,          (só repassa)           Mosquitto --ponte TLS--> HiveMQ Cloud <--> painel-remoto.html
 na fonte, sem Wi-Fi)                                   (só 2 tópicos)                          (celular/PC de casa)
```

1. **ESP32 da caixa:** `firmware/mini_estufa`, com `LIGACAO 2` (ESP-NOW). Alimentada pela fonte. Não usa roteador nem senha.
2. **ESP8266 gateway:** gravar `firmware/gateway_espnow` (placa `nodemcuv2`) e ligar no USB do PC servidor. Mesmo `CANAL_ESPNOW` (1) nas duas.
3. **PC servidor:** em `plataforma/`, `docker compose up -d --build`; depois `python ponte_serial.py COMx` (Linux: `/dev/ttyUSB0`). A ponte mostra as medidas (`->`) e os comandos (`<-`); a gateway imprime `== GATEWAY` a cada 30 s.
4. **Nuvem (HiveMQ Cloud, plano grátis):** criar o cluster em console.hivemq.cloud, criar um usuário/senha em *Access Management* e criar, **fora da pasta do projeto**, o arquivo `%USERPROFILE%\miniestufa-nuvem.env` (Linux: `~/miniestufa-nuvem.env`):
   ```
   NUVEM_HOST=xxxxxxxx.s1.eu.hivemq.cloud
   NUVEM_USUARIO=...
   NUVEM_SENHA=...
   NUVEM_PREFIXO=miniestufa
   ```
   Reiniciar o Mosquitto: `docker compose up -d --force-recreate mosquitto`. O log deve mostrar `ponte com a nuvem`.
5. **De casa:** abrir `plataforma/remoto/painel-remoto.html` (pode ser pelo celular), preencher host, usuário e senha do HiveMQ e conectar. Mostra medidas, gêmeo, alerta, gráfico das últimas 4 h e manda ajustes (setpoint, modo, luz, rega) e comandos diretos.

Como funciona: o serviço `remoto` publica a cada 10 s um resumo em `miniestufa/remoto/estado` (retido) e escuta `miniestufa/remoto/cmd`; o Mosquitto faz ponte só desses dois tópicos com a nuvem. Pedidos remotos passam pelo gêmeo e pelo Orion, então entram no histórico do Cygnus como qualquer comando. O PC não abre porta nenhuma: só conexão de saída (TLS 8883). Se a internet cair, a estufa continua sendo controlada no PC; só o acesso remoto para.

A ponte precisa de `notifications false` (o HiveMQ derruba a conexão com o aviso `$SYS` padrão do Mosquitto).

**HiveMQ self-managed (o que roda no servidor em 16/12).** Em vez do HiveMQ Cloud, um HiveMQ 4.57 em contêiner, ligado à plataforma HiveMQ (app.hivemq.com) pela chave de licença da conta:

```
docker run -d --name hivemq --restart unless-stopped -p 8080:8080 -p 1884:1883 -p 8000:8000 \
  -e HIVEMQ_LICENSE_KEY=<chave da conta> -e HIVEMQ_LOG_BASED_CLUSTERING_ENABLED=true hivemq/hivemq4:4.57.0
```

MQTT na 1884 (a 1883 é do Mosquitto), WebSocket na 8000, Control Center em `localhost:8080` (admin / hivemq). O `%USERPROFILE%\miniestufa-nuvem.env` fica com `NUVEM_HOST=host.docker.internal`, `NUVEM_PORTA=1884`, `NUVEM_TLS=0`. Painel: `painel-remoto.html?host=ws://<servidor>:8000/mqtt`. Testado em 16/12 com a caixa real: o estado chegou ao HiveMQ e o comando de acender a luz publicado no HiveMQ chegou à ESP32 da caixa (`cor OK`). Fora da rede do servidor, o acesso pelo painel depende de um broker público (HiveMQ Cloud) ou de abrir a porta 8000.

**Outras ligações (firmware `LIGACAO`):** `0` Wi-Fi direto no Mosquitto (a FEI-WIFI isola os aparelhos; só com roteador próprio), `1` cabo USB direto no PC com a `ponte_serial.py` (ESP8266 serve).

**Histórico completo e Grafana de casa (opcional):** Tailscale na máquina do lab e no PC de casa; de casa abre `http://<ip-tailscale>:3000`.

**Para não perder dados:** a máquina não pode suspender. O histórico fica no volume do MySQL; exportar no fim com
`docker exec me-mysql mysqldump -uroot -p123 fei > historico.sql`.

**Raspberry Pi 3:** não roda esta pilha (o MongoDB 6 não tem versão para o processador dela).
