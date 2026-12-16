# Decisões

| # | Decisão | Alternativas | Por quê | Custo |
|---|---|---|---|---|
| 1 | ESP-NOW até uma ESP8266 gateway no USB do PC | Wi-Fi da FEI; roteador próprio; cabo USB direto | a FEI-WIFI isola os aparelhos; ESP-NOW não precisa de roteador nem senha | uma ESP32 a mais e a `ponte_serial.py` rodando no PC |
| 2 | Relés HW-316 para Peltier/ventoinhas e bomba | MOSFET com PWM (fuzzy) | já disponível, isola o 12 V, simples | só liga/desliga: o fuzzy vira fração de tempo ligado em janela de 120 s; não inverte o Peltier (não resfria) |
| 3 | Ponte Mosquitto → HiveMQ Cloud + página web | Tailscale; Cloudflare Tunnel; abrir porta | só conexão de saída; TLS; funciona no celular; visto nas Aulas 4 e 5 | conta no HiveMQ; só um resumo do estado vai para a nuvem |
| 4 | Gêmeo como serviço próprio em Python lendo o Orion | lógica dentro do firmware; Node-RED | modelo, regras e alertas num lugar só, com histórico no Cygnus | depende do PC servidor estar no ar |
| 5 | Um dispositivo do IoT Agent por sensor/atuador | um dispositivo só com todos os atributos | mesma modelagem da estufa da Aula 8; comandos por entidade | mais entidades e tabelas no MySQL |
| 6 | Pino 15 para o relé 2 e 23 para o relé 1 | pino 12 | o módulo puxa o pino 12 para alto e o ESP32 não inicia | -- |
