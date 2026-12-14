---
title: "Estufas de morango com IoT"
subtitle: "Arquitetura, controle e análise de dados"
lang: pt-BR
---

## Objetivo e configuração

Na Fazenda Morangos da Mantiqueira, uma propriedade fictícia, o cultivo é feito em dois conjuntos de canteiros protegidos. A simulação demonstra como a ventilação e a irrigação reagem à temperatura do ar e à umidade do solo. As duas unidades partem de 27 °C e 34% de umidade do solo com os atuadores desligados. A Estufa 02 tem maior carga térmica e seca mais rápido, o que permite observar quando o segundo ventilador, o de reforço, passa a ser necessário.

| Componente | Por estufa | Total |
|---|---:|---:|
| Sensor de temperatura do ar | 1 | 2 |
| Sensor de umidade do solo | 1 | 2 |
| Ventilador com comando individual | 2 | 4 |
| Bomba de irrigação | 1 | 2 |

## Do sensor ao atuador

A aplicação roda em Docker Compose. Na inicialização, o provisionador cadastra os sensores e atuadores no IoT Agent JSON, cria as duas entidades `Estufa` no Orion e registra as três subscrições. O simulador de campo mantém um estado físico separado para cada estufa e publica leituras e estados por MQTT no Mosquitto. O IoT Agent traduz as mensagens para NGSI-v2 e atualiza o Orion Context Broker, que mantém o estado atual. Duas subscrições enviam ao Cygnus as medições dos sensores e os estados e confirmações dos atuadores, e o Cygnus grava esse histórico em MySQL. A terceira subscrição notifica o controlador a cada leitura. O Grafana consulta o histórico para comparar as duas estufas (Figura 1).

![Fluxo de dados entre os serviços da aplicação.](arquitetura.png)

O controlador é acionado pelas notificações do Orion, sem consulta periódica (polling). A cada notificação, ele consulta no Orion os atuadores da mesma estufa pela relação `refEstufa` e aplica a histerese sobre a medida: a temperatura comanda os ventiladores, e a umidade do solo, a bomba. Cada comando segue do Orion ao IoT Agent e chega ao simulador pelo MQTT. O dispositivo aplica o estado, publica-o e confirma o processamento. A leitura seguinte da planta já reflete a ventilação ou a irrigação, o que permite acompanhar tanto a confirmação do comando quanto o seu efeito simulado.

| Atuador | Condição para ligar | Condição para desligar |
|---|---|---|
| Ventilador 1 | Temperatura ≥ 29 °C | Temperatura ≤ 26 °C |
| Ventilador 2 (reforço) | Temperatura ≥ 31 °C | Temperatura ≤ 28 °C |
| Bomba de irrigação | Umidade do solo ≤ 30% | Umidade do solo ≥ 42% |

## Papel de cada componente

Cada serviço do Compose resolve uma parte do caminho entre o sensor e o painel. A tabela resume o que cada um faz e o que deixa de funcionar sem ele.

| Serviço | Papel no projeto | Sem ele |
|---|---|---|
| Campo simulado | Representa as duas estufas físicas: calcula temperatura e umidade a cada 2 s, publica as leituras e os estados dos atuadores por MQTT e aplica os comandos que recebe. | Não há dados nem efeito dos comandos; o resto da plataforma fica sem o que observar. |
| Mosquitto (broker MQTT) | Intermedia toda a troca de mensagens com os dispositivos por publicação e assinatura de tópicos. Desacopla quem publica de quem consome: o campo não precisa saber quem lê as leituras, e o IoT Agent não precisa conhecer o endereço de cada dispositivo. Também atende navegadores por WebSocket. | Leituras não chegam à plataforma e comandos não chegam aos atuadores. |
| IoT Agent JSON | Traduz entre o mundo dos dispositivos (MQTT com cargas curtas, como `{"v": 27.3}`) e o modelo de contexto (NGSI-v2). Guarda o cadastro de cada dispositivo, acrescenta atributos estáticos como `refEstufa` e a unidade, e encaminha os comandos do Orion ao tópico de cada atuador. | O Orion não entende as mensagens MQTT, e os comandos não têm por onde descer. |
| Orion Context Broker | É o centro do sistema: mantém o estado atual de cada estufa, sensor e atuador, responde a consultas e avisa os interessados quando algo muda, por meio das subscrições. Todo comando passa por ele. | Não existe uma visão única do estado atual, e nenhum serviço é notificado das mudanças. |
| MongoDB | Guarda o contexto atual do Orion e o cadastro de dispositivos do IoT Agent. Com o volume do Compose, esses dados sobrevivem a reinicializações. | Orion e IoT Agent não iniciam. |
| Provisionador | Executa uma vez na inicialização: cadastra os dispositivos no IoT Agent, cria as entidades `Estufa` no Orion e registra as três subscrições. É idempotente, então pode rodar de novo sem duplicar nada. | A plataforma sobe vazia, sem dispositivos, entidades nem subscrições. |
| Controlador | Fecha o laço de controle: recebe do Orion cada leitura, consulta os atuadores da estufa, aplica a histerese e envia o comando de volta pelo Orion. Em modo de observação, só registra o que faria. | Os atuadores nunca mudam de estado, e as estufas aquecem e secam sem resposta. |
| Cygnus | Transforma as notificações do Orion em histórico: cada atributo de cada notificação vira uma linha no MySQL. O Orion só guarda o valor atual, então é o Cygnus que preserva a série temporal. | Só existe o instante presente; não há gráficos, comparação entre rodadas nem análise. |
| MySQL | Armazena o histórico gravado pelo Cygnus e, depois de aplicado `modelo/mer-cygnus.sql`, as views do esquema em estrela para análise. O Grafana acessa com um usuário somente leitura. | O histórico não tem onde ficar. |
| Grafana | Apresenta o histórico em painéis de temperatura, umidade e estado dos atuadores para o operador e para quem acompanha o cultivo. | Os dados existem, mas só são consultados com SQL. |

Os serviços conversam pela rede interna do Compose e só expõem portas em `127.0.0.1`, para testes locais: Orion, IoT Agent, controlador, MQTT por WebSocket e Grafana. Os healthchecks do Compose garantem a ordem de inicialização: o provisionador espera Orion e Cygnus saudáveis e o IoT Agent iniciado, e repete o cadastro até o agente responder; o campo e o controlador esperam o provisionador terminar.

## Modelo de dados

O MER Orion descreve o contexto atual das entidades, armazenado no MongoDB. Cada sensor e cada atuador se vincula à sua estufa por `refEstufa`, e cada uma das 12 entidades tem uma URN própria. As consultas ao Orion usam o tenant `estufa` e o caminho `/estufa`.

O MER Cygnus organiza o histórico do MySQL em um esquema em estrela, formado por views que se aplicam com `modelo/mer-cygnus.sql` depois que o Cygnus cria a tabela bruta. O fato de amostras liga-se diretamente à estufa, à fazenda e ao cultivo, e o fato de estados, ao atuador, à estufa, à fazenda, ao cultivo e ao tipo de atuador. Como o fato de amostras tem uma coluna por grandeza (`temperatura_c` e `umidade_solo_pct`), a `dim_sensor` indica a coluna de cada sensor. As dimensões também se ligam entre si: estufa → fazenda e cultivo; atuador → estufa e tipo; sensor → estufa. Os painéis do Grafana leem a tabela bruta do Cygnus. Os dois MERs (Figuras 3 e 4) e o dicionário de dados estão no apêndice.

## Demonstração e resultados simulados

Duas rodadas separadas, uma com controle automático e outra em observação, partiram dos mesmos perfis e estados iniciais. A tabela compara as 30 primeiras amostras de cada estufa. Em observação, o controlador recebeu as leituras, mas não enviou comandos, e os atuadores ficaram desligados.

| Estufa | Pico térmico com controle | Pico térmico em observação | Umidade final com controle | Umidade final em observação |
|---|---:|---:|---:|---:|
| Estufa 01 | 30,35 °C | 33,94 °C | 35,00% | 12,25% |
| Estufa 02 | 31,24 °C | 40,87 °C | 29,50% | 5,00% |

Na rodada automática, as duas bombas receberam comandos. A Estufa 01 usou até um ventilador. A Estufa 02 usou os dois e confirmou o acionamento e o desligamento do reforço. As leituras podem ultrapassar os limiares antes da resposta do atuador. Na última amostra, a umidade da Estufa 02 voltou ao limite de acionamento (29,50%), e a bomba seria religada. A execução também confirmou os 12 exemplos por criação e leitura no Orion e o retorno das séries dos três painéis a partir do MySQL.

## Como testar

O MQTT pode ser testado pelo navegador. O Mosquitto também escuta MQTT sobre WebSocket na porta 9001, e a página `teste-mqtt/estufa-mqtt.html`, aberta no Chrome, assina os tópicos de leituras, comandos e confirmações, mostra o estado ao vivo dos dez dispositivos e publica leituras como se fosse um sensor. O teste de ponta a ponta publica 20 °C e, seis segundos depois, 32 °C em `temp01`; a leitura passa pelo IoT Agent, pelo Orion e pelo controlador, e o comando para ligar o reforço da Estufa 01 volta pelo MQTT. Na validação, feita no Chrome, o comando chegou entre 15 e 104 ms depois da publicação, seguido da confirmação `OK ON` do dispositivo.

![Teste do MQTT no Chrome: a leitura de 32 °C publicada em temp01, o comando ON para reforco01 e a confirmação OK ON, de baixo para cima.](teste-mqtt.png)

As demais situações estão na coleção `postman/estufa-iot.postman_collection.json`: ambiente, contexto provisionado, controle automático com leituras forçadas no Orion, comando manual, erros e robustez, os exemplos do modelo num caminho isolado e o histórico das views. São 72 requisições com 113 verificações, e a coleção também roda pela linha de comando com o Newman.

## Como ajustar

O README contém os comandos de instalação e comparação. Para alterar os perfis térmicos e de secagem ou o intervalo das amostras, edite `servicos/contrato.py`; o estado inicial fica em `servicos/campo.py`. Para mudar a dinâmica ou os limiares, edite `servicos/dinamica.py`. Use `CONTROLE_AUTOMATICO=false` para demonstrar o modo de observação.

Temperaturas de equilíbrio, taxas de secagem e faixas de controle são parâmetros didáticos. Uma aplicação real exigiria definir a cultivar e as condições de solo, calibrar os sensores, medir vazão e ventilação e comparar os resultados com uma bancada instrumentada.

## Referência de cultivo

Embrapa. [Produção de morango em estufa](https://www.infoteca.cnptia.embrapa.br/handle/doc/541947).
