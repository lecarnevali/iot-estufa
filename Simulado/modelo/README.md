# Modelos de dados da estufa

Campo a campo, o que se espera em cada estrutura está no [dicionário de dados](dicionario-de-dados.md).

A **Fazenda Morangos da Mantiqueira** é o cenário fictício do projeto. As duas estufas simulam a ventilação e a irrigação de canteiros de morango com condições diferentes. Os limiares do simulador são didáticos. [Embrapa, Produção de morango em estufa](https://www.infoteca.cnptia.embrapa.br/handle/doc/541947)

## MER Cygnus

O Cygnus grava notificações no MySQL. As views de análise seguem um esquema em estrela com dois fatos e seis dimensões. Os fatos carregam as chaves das dimensões que os filtram, e as dimensões mantêm as referências entre si. [PNG](mer-cygnus.png) · [draw.io](mer-cygnus.drawio) · [DBML](mer-cygnus.dbml)

| View | Uma linha representa | Uso |
|---|---|---|
| `fato_amostra_estufa` | Uma estufa em uma amostra | Comparar temperatura e umidade do solo medidas nas duas estufas. |
| `fato_estado_atuador` | O primeiro estado registrado ou uma mudança posterior de um dispositivo | Plotar a trajetória ligada/desligada e contar acionamentos por dispositivo. |
| `dim_estufa` | Uma estufa | Identificar a série por nome e perfil simulado. Se liga a fazenda e cultivo. |
| `dim_atuador` | Um ventilador ou bomba | Identificar o dispositivo. Se liga à estufa e ao tipo de atuador. |
| `dim_sensor` | Um sensor de temperatura do ar ou de umidade do solo | Identificar o dispositivo, a grandeza e a unidade. Se liga à estufa. A coluna `coluna_fato` indica em qual coluna da `fato_amostra_estufa` está a leitura dele. |
| `dim_fazenda` | Uma propriedade | Agrupar as estufas da fazenda. |
| `dim_cultivo` | Uma cultura | Filtrar as estufas pelo cultivo. |
| `dim_tipo_atuador` | Uma categoria de atuador | Agrupar ventiladores e bombas pelo tipo. |

As relações são de um para muitos a partir da dimensão referenciada. Os diagramas usam a notação pé de galinha: a barra dupla marca o lado 1, e o círculo com o pé de galinha, o lado 0..N. As linhas ligam tabelas, não colunas. As chaves no diagrama orientam os joins entre views MySQL.

| Fato | Chaves para as dimensões |
|---|---|
| `fato_amostra_estufa` | `estufa_id`, `fazenda_id`, `cultivo_id` |
| `fato_estado_atuador` | `dispositivo_id`, `estufa_id`, `fazenda_id`, `cultivo_id`, `tipo_atuador_id` |

Junte o fato direto à dimensão de que precisar, sem passar pela estufa ou pelo atuador. As chaves replicadas são lidas de `dim_estufa` e `dim_atuador` quando a view é consultada, então sempre concordam com as dimensões. As referências entre dimensões (estufa → fazenda e cultivo; atuador → estufa e tipo; sensor → estufa) continuam disponíveis para consultas que partem de uma dimensão. Em ferramentas de BI que montam relacionamentos, ligue cada dimensão ao fato por um único caminho para evitar relação ambígua.

Depois que existirem leituras no Grafana, execute a partir da raiz para criar ou atualizar as views:

```sh
docker compose exec -T mysql-db sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql -u root estufa' < modelo/mer-cygnus.sql
```

**Série temporal no Grafana.** Use a fonte MySQL existente e selecione o formato **Time series**. A consulta abaixo cria uma série de temperatura por estufa. Troque `temperatura_c` por `umidade_solo_pct` para criar o gráfico de umidade.

```sql
SELECT amostra_ms / 1000 AS time, temperatura_c AS value, estufa_id AS metric
FROM fato_amostra_estufa
WHERE $__unixEpochFilter(amostra_ms / 1000)
ORDER BY amostra_ms;
```

**Resumo por estufa.** Use a consulta em uma tabela do Grafana. A condição usa a janela selecionada no painel.

```sql
SELECT fz.nome AS fazenda, c.nome AS cultivo, e.nome AS estufa,
       MAX(f.temperatura_c) AS pico_temperatura_c,
       ROUND(AVG(f.umidade_solo_pct), 2) AS umidade_media_pct,
       COUNT(f.temperatura_c) AS amostras_com_temperatura
FROM fato_amostra_estufa AS f
JOIN dim_estufa AS e ON e.estufa_id = f.estufa_id
JOIN dim_fazenda AS fz ON fz.fazenda_id = f.fazenda_id
JOIN dim_cultivo AS c ON c.cultivo_id = f.cultivo_id
WHERE $__unixEpochFilter(f.amostra_ms / 1000)
GROUP BY fz.nome, c.nome, e.nome
ORDER BY fz.nome, c.nome, e.nome;
```

**Leituras por sensor.** A `dim_sensor` traz nome, grandeza e unidade de cada dispositivo. Use `coluna_fato` para escolher a coluna da leitura.

```sql
SELECT e.nome AS estufa, s.nome AS sensor, s.unidade,
       ROUND(AVG(CASE s.coluna_fato WHEN 'temperatura_c' THEN f.temperatura_c
                                    ELSE f.umidade_solo_pct END), 2) AS media
FROM fato_amostra_estufa AS f
JOIN dim_estufa AS e ON e.estufa_id = f.estufa_id
JOIN dim_sensor AS s ON s.estufa_id = f.estufa_id
WHERE $__unixEpochFilter(f.amostra_ms / 1000)
GROUP BY e.nome, s.nome, s.unidade
ORDER BY e.nome, s.nome;
```

**Acionamentos por atuador.** Conte as transições observadas de desligado para ligado. Use `recebido_ms / 1000` com o filtro de tempo do Grafana para restringir o período.

```sql
SELECT e.nome AS estufa, t.nome AS tipo, a.nome AS atuador, COUNT(*) AS acionamentos
FROM fato_estado_atuador AS f
JOIN dim_atuador AS a ON a.dispositivo_id = f.dispositivo_id
JOIN dim_estufa AS e ON e.estufa_id = f.estufa_id
JOIN dim_tipo_atuador AS t ON t.tipo_atuador_id = f.tipo_atuador_id
WHERE f.ligado_anterior = 0 AND f.ligado = 1
GROUP BY e.nome, t.nome, a.nome
ORDER BY e.nome, t.nome, a.nome;
```

Para totalizar só por tipo e fazenda, filtre as chaves do próprio fato, sem juntar o atuador:

```sql
SELECT t.nome AS tipo, COUNT(*) AS acionamentos
FROM fato_estado_atuador AS f
JOIN dim_tipo_atuador AS t ON t.tipo_atuador_id = f.tipo_atuador_id
WHERE f.fazenda_id = 'mantiqueira' AND f.ligado_anterior = 0 AND f.ligado = 1
GROUP BY t.nome;
```

Uma medida ausente fica `NULL`. O primeiro estado de um atuador tem `ligado_anterior = NULL`. Estados contraditórios recebidos no mesmo milissegundo ficam fora da série de transições. As amostras têm o instante de coleta em UTC. As transições têm o instante de recebimento pelo Cygnus em UTC. Nos gráficos, use o campo em milissegundos dividido por mil para enviar segundos Unix ao Grafana.

## Como abrir os diagramas

- **draw.io ou diagrams.net.** Baixe o arquivo `.drawio` do modelo escolhido. Abra [app.diagrams.net](https://app.diagrams.net/) e use **Arquivo → Abrir de → Dispositivo**. O draw.io Desktop também abre esse formato. [Manual do draw.io](https://www.drawio.com/docs/manual/open-diagram-file/)
- **dbdiagram.io.** Abra o arquivo `.dbml` do modelo escolhido em um editor de texto e cole o conteúdo no painel esquerdo do [dbdiagram.io](https://dbdiagram.io/). O diagrama aparece no painel direito. [Manual do dbdiagram](https://docs.dbdiagram.io/basic-editing-experience/)
- **VS Code.** A extensão [dbdiagram](https://docs.dbdiagram.io/vs-code-extension/) oferece edição de DBML com prévia do MER no editor.

Use os arquivos DBML como fonte dos modelos. Para regenerar os PNGs e os arquivos draw.io, execute `python3 modelo/renderizar-mer.py` na raiz do projeto, com Graphviz instalado.

## MER Orion

O Orion guarda no MongoDB o contexto atual das entidades. O MER mostra os tipos e seus vínculos lógicos. [PNG](mer-orion.png) · [draw.io](mer-orion.drawio) · [DBML](mer-orion.dbml)

A estufa usa o tipo `Estufa` no Orion. Sensores e atuadores se vinculam a ela por `refEstufa`. A demonstração registra 12 entidades para as duas estufas.

## Identidade e exemplos

A aplicação usa a API NGSI-v2 do Orion, com os cabeçalhos `Fiware-Service: estufa` e `Fiware-ServicePath: /estufa`. A URN identifica a entidade. O par `type` e `value` descreve cada atributo na representação normalizada. Os exemplos registram, no mesmo instante, duas estufas simuladas com 27,3 °C e 29,1 °C, respectivamente. Na primeira, os três atuadores estão desligados. Na segunda, os dois ventiladores e a bomba estão ligados. [Especificação da API do Orion](https://fiware-orion.readthedocs.io/en/master/orion-api.html)

As URNs seguem `urn:ngsi-ld:<tipo>:EstufaNN<sufixo>`, com `NN` igual a `01` ou `02`. Por exemplo, `urn:ngsi-ld:Actuator:Estufa02-Fan2` identifica individualmente o segundo ventilador da estufa 02. Os dois ventiladores têm `kind=fan`. A URN distingue as unidades físicas simuladas.

| Tipo | Sufixo | Estufa 01 | Estufa 02 |
|---|---|---|---|
| Estufa | vazio | [Estufa 01](exemplos/estufa-01/01-estufa.json) | [Estufa 02](exemplos/estufa-02/01-estufa.json) |
| Sensor | `-Temperature` | [Temperatura](exemplos/estufa-01/02-sensor-temperatura.json) | [Temperatura](exemplos/estufa-02/02-sensor-temperatura.json) |
| Sensor | `-SoilMoisture` | [Umidade](exemplos/estufa-01/03-sensor-umidade.json) | [Umidade](exemplos/estufa-02/03-sensor-umidade.json) |
| Actuator | `-Fan` | [Ventilador 1](exemplos/estufa-01/04-atuador-ventilador-1.json) | [Ventilador 1](exemplos/estufa-02/04-atuador-ventilador-1.json) |
| Actuator | `-Fan2` | [Ventilador 2](exemplos/estufa-01/05-atuador-ventilador-2.json) | [Ventilador 2](exemplos/estufa-02/05-atuador-ventilador-2.json) |
| Actuator | `-Irrigation` | [Bomba de irrigação](exemplos/estufa-01/06-atuador-bomba.json) | [Bomba de irrigação](exemplos/estufa-02/06-atuador-bomba.json) |

Os três tipos constituem o vocabulário local do projeto. Para uma integração com um catálogo externo, `Sensor` e `Actuator` têm correspondência conceitual com `Device` dos Smart Data Models, que descreve dispositivos de medição e atuação. A adoção desse esquema exigiria mapear os atributos locais. [Modelo Device](https://github.com/smart-data-models/dataModel.Device/tree/master/Device)

## Dicionário de dados

O [dicionário de dados](dicionario-de-dados.md) descreve, campo a campo, o que se espera no Orion (cada atributo de `Estufa`, `Sensor` e `Actuator`) e no Cygnus (a tabela bruta e cada coluna das views): tipo, obrigatoriedade, valores esperados, unidade, origem e exemplo.

## Ciclo de vida

| Entidade | Quem cria | Quem atualiza | Quem remove ao desativar |
|---|---|---|---|
| Estufa | O provisionador cadastra a estufa por NGSI-v2. | O operador mantém o nome cadastrado via API do Orion. | O operador encerra os produtores e remove a estufa após as dependências. |
| Sensor | O provisionador cadastra o dispositivo no IoT Agent. O agente materializa o contexto no Orion. | O campo publica leituras via MQTT. O agente traduz índices e medições e anexa os atributos estáticos. | O operador interrompe o campo, exclui o cadastro do IoT Agent e remove a entidade do Orion, se ainda existir. |
| Actuator | O provisionador cadastra o dispositivo e seu comando no IoT Agent. | O agente registra o processamento e publica o retorno do dispositivo. O campo informa o estado aplicado. | O operador desativa as fontes de comandos, exclui o cadastro do IoT Agent e remove o contexto residual. |

O histórico segue o ciclo de vida do armazenamento MySQL. O provisionamento normal mantém o mesmo ID em cada reinicialização.

## Consultar as entidades e verificar os exemplos

Na raiz do projeto, com o Compose em execução, consulte os dois sensores vinculados à estufa. O filtro evita depender de uma convenção textual no sufixo da URN.

```sh
curl --fail --silent --show-error --get http://127.0.0.1:1026/v2/entities \
  -H 'Fiware-Service: estufa' -H 'Fiware-ServicePath: /estufa' \
  --data-urlencode 'type=Sensor' \
  --data-urlencode 'q=refEstufa==urn:ngsi-ld:Estufa:Estufa01' \
  --data-urlencode 'attrs=measures,value,unit,sample' \
  --data-urlencode 'options=keyValues'
```

Para verificar o contrato NGSI-v2, envie e releia os 12 JSONs no Orion. O verificador gera um caminho temporário exclusivo no tenant `estufa`, compara o tipo e o valor de cada atributo e remove as entidades que criou. O teste do fluxo de campo usa os dispositivos provisionados em `/estufa` e inclui MQTT, comandos e confirmação dos atuadores.

```sh
python3 modelo/verificar-exemplos.py
```

Na validação desta versão, a execução dos 12 exemplos no Orion retornou 12 criações HTTP 201 e 12 leituras HTTP 200. A comparação confirmou os tipos e os valores dos atributos em todos os casos.

A opção `--offline` confere localmente as 12 identidades e os vínculos com as estufas. A opção `--orion http://127.0.0.1:PORTA` permite testar outra porta publicada. Para inspecionar as subscrições responsáveis pelas notificações ao Cygnus e ao controlador, consulte a API no caminho usado pelo campo.

```sh
curl --fail --silent --show-error http://127.0.0.1:1026/v2/subscriptions \
  -H 'Fiware-Service: estufa' -H 'Fiware-ServicePath: /estufa'
```
