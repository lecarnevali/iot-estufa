# Estufas de morango com IoT

Plataforma IoT para simular e monitorar duas estufas independentes da **Fazenda Morangos da Mantiqueira**, uma propriedade fictícia com cultivo em canteiros protegidos. Cada estufa tem dois ventiladores, uma bomba de irrigação, um sensor de temperatura do ar e um sensor de umidade do solo. Um controlador recebe as leituras pelo Orion e comanda os atuadores de cada estufa por histerese sobre a medida. O simulador devolve o estado aplicado e calcula a próxima leitura. [Embrapa, Produção de morango em estufa](https://www.infoteca.cnptia.embrapa.br/handle/doc/541947)

## Executar

Use Docker com Compose 2 ou posterior e emulação amd64 habilitada se o computador for ARM. Na raiz do projeto, execute:

```sh
cp .env.example .env
docker build -t estufa-iot-app:local ./servicos
docker compose up -d --no-build --wait
```

O primeiro comando é necessário apenas na configuração inicial. No Windows PowerShell, use `Copy-Item .env.example .env`. A construção direta da imagem também funciona em caminhos com acentos no ambiente testado.

Abra [Estufa IoT no Grafana](http://127.0.0.1:3000/d/estufa-iot/estufa-iot). As séries aparecem assim que o Cygnus recebe as primeiras notificações. Deixe a simulação rodar por cerca de um minuto para observar o ventilador de reforço da Estufa 02 e a irrigação de ambas. Orion, IoT Agent, controlador, MQTT por WebSocket e Grafana usam portas locais (1026, 4041, 5001, 9001 e 3000). Se estiverem ocupadas, ajuste `ORION_PORT`, `IOTA_PORT`, `CONTROLADOR_PORT`, `MQTT_WS_PORT` e `GRAFANA_PORT` no `.env`.

```sh
docker compose ps -a
docker compose logs -f campo controlador
```

O provisionador é um serviço de execução única. O estado esperado após o cadastro é `Exited (0)`. Para parar, use `docker compose down`. Os volumes do histórico e do contexto são preservados.

## Entender o fluxo

```mermaid
flowchart LR
    Campo[Estufa simulada] <-->|Telemetria e comandos MQTT| MQTT[Mosquitto]
    MQTT <--> Agent[IoT Agent JSON]
    Agent <--> Orion[Orion NGSI-v2]
    Orion <-->|Notificações e comandos| Controlador
    Orion -->|Subscrições| Cygnus
    Cygnus --> MySQL
    MySQL --> Grafana
```

O controlador é acionado por subscrição: o Orion o notifica a cada leitura de sensor. O controlador consulta os atuadores da mesma estufa pela relação `refEstufa`, aplica a histerese de cada atuador e devolve o comando ao Orion, que o encaminha ao IoT Agent e ao dispositivo. As duas estufas partem de 27 °C e 34% de umidade, com os atuadores desligados. A Estufa 02 simula maior carga térmica e secagem do solo.

| Atuador | Liga quando | Desliga quando |
|---|---|---|
| Ventilador 1 | Temperatura ≥ 29 °C | Temperatura ≤ 26 °C |
| Ventilador 2, de reforço | Temperatura ≥ 31 °C | Temperatura ≤ 28 °C |
| Bomba | Umidade do solo ≤ 30% | Umidade do solo ≥ 42% |

Os parâmetros são didáticos.

O papel de cada serviço (broker MQTT, IoT Agent, Orion, Cygnus e os demais) e o que deixa de funcionar sem ele estão na seção "Papel de cada componente" do [documento técnico](docs/solucao.docx) ([fonte em Markdown](docs/solucao.md)).

| Pergunta | Público | Visualização |
|---|---|---|
| A ventilação mantém a temperatura do ar na faixa de controle? | Operador da estufa | Séries em °C |
| Como a umidade do solo responde à irrigação? | Responsável pelo cultivo | Séries em % |
| Quando cada estufa ligou seus ventiladores e sua bomba? | Operador da automação | Séries em degraus para os seis atuadores |

Cada consulta SQL está em `targets[].rawSql` na [configuração do painel](config/grafana/paineis/estufa.json). As consultas usam as notificações persistidas pelo Cygnus em MySQL.

## Ajustar e validar

- Edite [dinamica.py](servicos/dinamica.py) para mudar as regras ou [contrato.py](servicos/contrato.py) para ajustar o intervalo e os perfis térmicos e de secagem. Reconstrua a imagem e suba o Compose novamente após editar o código.
- Para comparar com o modo de observação, ajuste `CONTROLE_AUTOMATICO=false` no `.env` e execute `docker compose up -d --no-build --force-recreate campo controlador`. Isso reinicia a planta simulada e o controlador, que passa a só registrar os comandos que enviaria. Use um intervalo de tempo distinto no Grafana para cada rodada. Use o mesmo tempo de execução e compare as séries. Volte o parâmetro para `true` para retomar o controle.
- Rode `python3 servicos/dinamica.py` para conferir a dinâmica e as regras. Com a pilha no ar, rode `python3 modelo/verificar-exemplos.py` para enviar e reler as entidades de exemplo. O verificador aceita `--orion http://127.0.0.1:PORTA`.
- Para testar o MQTT pelo navegador, abra [teste-mqtt/estufa-mqtt.html](teste-mqtt/estufa-mqtt.html) no Chrome com a pilha no ar. A página conecta ao Mosquitto por WebSocket (`ws://127.0.0.1:9001`, porta ajustável em `MQTT_WS_PORT`), mostra ao vivo as leituras, os comandos e as confirmações e publica leituras como se fosse um sensor. O botão de teste publica 32 °C em `temp01` e confere que o comando para ligar o reforço chega pelo MQTT, depois de passar por IoT Agent, Orion e controlador.
- Para testar as situações no Postman, importe [postman/estufa-iot.postman_collection.json](postman/estufa-iot.postman_collection.json) e rode as pastas em ordem. Elas cobrem o ambiente, o contexto provisionado, o controle automático (leituras forçadas no Orion), o comando manual, erros e robustez, os exemplos do modelo num caminho isolado e o histórico das views. Cada requisição traz testes. Pela linha de comando: `npx newman run postman/estufa-iot.postman_collection.json`. A pasta de controle exige `CONTROLE_AUTOMATICO=true`, e a de histórico, as views de `modelo/mer-cygnus.sql`. Depois de mudar os exemplos, regenere a coleção com `python3 postman/gerar-colecao.py`.

## Documentação

- **MER Orion**. Entidades e relações do contexto atual armazenado no MongoDB. [PNG](modelo/mer-orion.png) · [draw.io](modelo/mer-orion.drawio) · [DBML](modelo/mer-orion.dbml)
- **MER Cygnus**. Esquema em estrela em views MySQL para análise do histórico. [PNG](modelo/mer-cygnus.png) · [draw.io](modelo/mer-cygnus.drawio) · [DBML](modelo/mer-cygnus.dbml) · [Guia de consultas](modelo/README.md#mer-cygnus)
- [Dicionário de dados do Orion e do Cygnus](modelo/dicionario-de-dados.md).
- [Guia dos modelos, diagramas e exemplos](modelo/README.md).
- [Documento técnico em Word](docs/solucao.docx).
- [Evidências da validação](docs/validacao.md).
- [Ponto de retomada para agentes](HANDOFF.md).
