# Projeto PEL220 — câmara de cultivo com Peltier + ESP32 + gêmeo digital

Plano de trabalho (09/12/2026). Professor: Rafael Gomes Alves.

## Prazos (Moodle)
| Data | Entrega |
|---|---|
| 15/12 23:59 | Seminário final (envio): artigo de 6 a 8 páginas no modelo INOVA FEI + slides no template FEI |
| 16/12 | Apresentação (15 min + 5 min de perguntas), com vídeo da demonstração como reserva |
| 16/12 23:59 | Entrega Parcial 1 — Modelo de Dados (formato livre, PDF) |
| ⚠️ | Formalização do grupo nunca foi enviada (venceu em 22/10): falar com o Rafael |

A rubrica tem 8 critérios (Aula 9, slide 5): literatura, arquitetura e decisões, implementação/reprodutibilidade (repositório com `docker compose up`), dados e visualização, gêmeo digital e IA, avaliação experimental com linha de base, segurança, comunicação.

## Ideia
Uma câmara pequena (caixa de isopor ou acrílico) com temperatura controlada por pastilha Peltier. Uma ESP32 lê os sensores, publica por MQTT na plataforma FIWARE das aulas (IoT Agent → Orion → Cygnus/MySQL → Grafana) e recebe o comando do Peltier e da ventoinha. O gêmeo digital compara o que a câmara faz com o que um modelo térmico simples prevê, e acusa desvio (falha de ventoinha, tampa aberta).

Pergunta para o artigo (exemplo): *o controle pela plataforma mantém a câmara em X ± Y °C, com que atraso e consumo, comparado com a câmara sem controle (linha de base)?*

Ligação com a tese: mesma ideia de bancada controlada, com dados de planta ao longo do tempo. Pode virar a base da coleta RGB e profundidade depois.

## Semente: feijão ou tomate-cereja?
**Recomendação: feijão para o projeto da disciplina; tomate-cereja em paralelo para a tese.**
- Faltam 6 dias. O feijão germina em poucos dias e cresce visivelmente em uma semana, então dá tempo de ter dado de planta para mostrar.
- O tomate demora mais para germinar e, até 15/12, mal sai da terra.
- O tomate é a cultura da tese. Vale semear já, na mesma câmara ou ao lado, para não perder tempo.
- Para o artigo, a planta é secundária: o resultado principal é o controle térmico e o gêmeo. O crescimento entra como ilustração.

Os tempos de germinação acima são conhecimento geral, sem fonte. Se entrarem no artigo, precisam de referência.

## Hardware (definido em 11/12)
Lista final do Lucas. Modelo completo, pinos e dados em `modelo/modelo-mini-estufa.pdf`; como rodar em `README.md`.

| Item | Para quê |
|---|---|
| ESP8266 (casa) / ESP32 (lab) | nó IoT; mesmo firmware (`firmware/mini_estufa`) |
| Peltier TEC1-12706 + MOSFET (PWM, máx. 40 %) | aquecer ou resfriar; sentido trocado à mão nos fios |
| 2 ventoinhas nos dissipadores + MOSFET | circular o ar dos dois lados da pastilha |
| DHT22 dentro e DHT22 fora | temperatura e umidade; a diferença é a entrada do gêmeo |
| Sensor de solo capacitivo v1.2 | umidade do substrato |
| Fita LED WS2812B 5 V (5 LEDs), dados no D8 (ESP32: 13) | luz de cultivo, cor ajustável |
| Bomba 12 V + MOSFET | rega a partir do reservatório |
| Fonte de bancada 12 V | todas as cargas; GND comum com a ESP |
| Raspberry Pi 3 | reserva (pode rodar parte da plataforma no lab, se precisar) |

Sem sensor de nível (decisão 11/12). Cultivo: feijão no algodão ou mini tomate na terra, tanto faz; o foco é o gêmeo e o experimento.

## Faixas de temperatura (fontes)
- Feijão: média ótima de 18 a 24 °C, ideal 21 °C (Epamig/Embrapa Arroz e Feijão, https://www.agenciaminas.mg.gov.br/news/pdf/107440.pdf); 25 °C foi a melhor germinação num ensaio de 10 a 35 °C (https://cultivandosaber.fag.edu.br/index.php/cultivando/article/download/814/739).
- Tomate: germinação ótima de 65 a 85 °F (18 a 29 °C), 6 a 8 dias (UC Master Gardener, https://ucanr.edu/program/uc-master-gardener-program/seed-germination-temperature-and-timing).
- Conferir as fontes antes de citar no artigo.

## Montagem da Peltier na parede (09/12)
Dentro: ventoinha → dissipador → [Peltier na parede] ← dissipador ← ventoinha: fora.
- Simétrico: dissipador + ventoinha dos dois lados, porque o lado quente e o frio trocam quando inverte.
- Pasta térmica fina nas duas faces; os dois dissipadores apertados um contra o outro com parafusos e porca, aperto por igual, sem trincar a cerâmica.
- Isopor em volta da pastilha, entre os dissipadores, para o calor não voltar pela parede; dissipador sem encostar no papelão.
- Ventoinhas sempre ligadas quando a Peltier liga; o sentido delas não precisa mudar.
- Elétrica (simplificada em 10/12): fonte 12 V → MOSFET (PWM limitado no código) → Peltier; sentido trocado à mão nos fios. Ventoinhas, bomba e luzes nos 12 V, um MOSFET cada, diodo nas cargas com motor. GND comum com a ESP32.
- Proteção no software: sensor de temperatura em cada dissipador (DS18B20), desliga acima de ~60 °C (a pastilha vai até 83 °C); desliga se um sensor parar de responder; PWM em 0 e espera alguns segundos antes de trocar o relé; tempo mínimo entre inversões.
- Caixa: papelão absorve água da rega e isola mal; forrar por dentro com isopor ou usar caixa de isopor; bandeja embaixo do vaso.

## Controle
- **Proposto:** fuzzy na ESP32 (ou no controlador da plataforma). Entradas: erro de temperatura, umidade do solo e umidade do ar. Saídas: Peltier (−100…+100 %), bomba e ventilação.
- **Linha de base:** liga/desliga com histerese (o mesmo do nó da estufa da Aula 3). A comparação dos dois é o experimento do artigo.

## Etapas
1. **Hoje/amanhã:** listar o material comprado; semear o feijão (e o tomate); montar a caixa.
2. **Firmware:** partir de `02-Aulas/Aula-06/esp32_real-lucas`; acrescentar o PWM do Peltier, o DS18B20 e o corte de segurança.
3. **Plataforma:** a `plataforma/` da Aula 10 (Orion, IoT Agent, Cygnus, MySQL, Grafana), com a entidade da câmara no lugar da estufa simulada.
4. **Modelo de dados (Entrega Parcial 1):** entidades NGSI-v2 `Camara`, `Sensor`, `Atuador`, `Planta`; atributos, unidades, tópicos MQTT e taxa de envio.
5. **Gêmeo:** modelo térmico de 1ª ordem, `dT/dt = (P_peltier − (T − T_amb)/R) / C`, com R e C ajustados por um degrau. O gêmeo prevê T e marca desvio.
6. **Experimentos:** (a) degrau em malha aberta para identificar R e C; (b) liga/desliga com histerese × fuzzy; (c) linha de base sem controle; (d) falha provocada (ventoinha desligada). Métricas: erro médio, sobressinal, latência sensor→Orion→atuador, consumo.
7. **Artigo + slides:** modelo `04-ApresentacoesProjeto/artigo-modelo-pel220/` e `FEI_TEMPLATE_2024.pptx`.

## Pendências de informação
- Modelos dos MOSFETs e transistores; corrente máxima da fonte de bancada.
- Integrantes do grupo (o projeto é em grupo; Moodle ainda sem grupo).
