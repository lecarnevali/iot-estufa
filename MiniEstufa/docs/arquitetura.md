# Arquitetura

Figura e texto completos: [modelo/modelo-mini-estufa.pdf](../modelo/modelo-mini-estufa.pdf), Seção 3.

```
ESP32 da caixa --ESP-NOW--> ESP8266 gateway --USB--> PC servidor (Docker)
 (DHT22 x2, solo,                                  Mosquitto -> IoT Agent JSON -> Orion <-> gêmeo (modelo + rotina)
  relés, LEDs)                                     Orion -> Cygnus -> MySQL -> Grafana
                                                   Mosquitto --ponte TLS--> HiveMQ Cloud <--> painel remoto
```

## Requisitos
| Requisito | Valor |
|---|---|
| Período de medida | 5 s (DHT22 pede ≥ 2 s) |
| Período de decisão do gêmeo | 10 s |
| Faixa de temperatura | dia 24–27 °C (6–20 h), noite 20–23 °C |
| Solo | fuzzy da rega (solo, temperatura e umidade do ar) decide a dose de 0 a 1,2 s, no máximo a cada 30 min |
| Falha (tampa, ventoinha) | alerta em menos de 10 min, sem alarme falso |
| Peltier sem comando | desliga em 2 min (firmware) |
| Acesso remoto | sem abrir porta no PC do laboratório |
