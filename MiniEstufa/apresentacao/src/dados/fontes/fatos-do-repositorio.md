# Fatos conferidos no código do repositório (15/12/2026)

Repositório `lecarnevali/iot-estufa`, pasta `MiniEstufa/`, lido em 15/12/2026. Servem de fonte para afirmações do
deck que não estão nos documentos.

- `firmware/mini_estufa/mini_estufa.ino`: `#define RELES 1` (placa de relés HW-316); com relés, `digitalWrite(P_PELTIER, peltier != 0 ? LOW : HIGH)` e o comentário "rele: liga/desliga, sem PWM". Qualquer valor de `pwm` diferente de zero liga o Peltier inteiro.
- Mesmo arquivo: `TIMEOUT_PELTIER_MS = 120000` e `T_CORTE = 45.0`; o corte é `if (okIn && ti > T_CORTE && peltier != 0) aplicarPeltier(0)`, com `ti` lido de `dhtIn` (o DHT22 interno).
- `plataforma/esp_simulada/esp_simulada.py`: aceita `{"pwm": N}` com qualquer porcentagem; "com ventoinha desligada o Peltier rende 30 %"; estado inicial `tin 22.0`, `solo 55.0`.
- `plataforma/gemeo/app.py`: o serviço "decide os atuadores (Peltier por fuzzy ou histerese, ventoinhas, bomba e LEDs)" a partir das medidas; o modelo calcula a previsão e o resíduo (`LIMIAR = 1.2`), usados no alerta. A histerese não usa a previsão.
- `plataforma/docker-compose.yml`: publica no host as portas 1026 (Orion), 1883 (Mosquitto), 4041 (IoT Agent), 3306 (MySQL), 3000 (Grafana) e 5000 (gêmeo).
- `plataforma/mosquitto/mosquitto.conf`: `listener 1883` e `allow_anonymous true`. O Orion não tem autenticação configurada. Por isso quem está na mesma rede alcança os dois sem senha; essa ameaça não está em `docs/modelo-ameacas.md`.
