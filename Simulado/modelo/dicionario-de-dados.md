# Dicionário de dados

Este dicionário descreve o que se espera em cada campo das duas estruturas do projeto: o contexto atual no **Orion** (NGSI-v2, guardado no MongoDB) e o histórico no **Cygnus** (MySQL), com a tabela bruta e as views de análise. Os diagramas de cada estrutura aparecem no início da sua seção.

**Convenções**

- **UTC** é o referencial dos horários. **ms Unix** conta milissegundos desde 1970-01-01T00:00:00Z.
- `NN` é o número da estufa, `01` ou `02`.
- "Estático" quer dizer definido no provisionamento, sem mudar durante a execução.
- O traço (—) na coluna de unidade indica texto, código ou estado.
- Nos diagramas, as relações usam a notação pé de galinha: a barra dupla marca o lado 1, e o círculo com o pé de galinha marca o lado 0..N. As linhas ligam tabelas, não colunas: a chave de cada relação está nas tabelas abaixo.

## Orion

Tenant `estufa`, caminho `/estufa`. Cada entidade tem o envelope `id` e `type`. Cada atributo tem `type` e `value` na representação normalizada. São 12 entidades: 2 do tipo `Estufa`, 4 `Sensor` e 6 `Actuator`. Os exemplos completos estão em [`modelo/exemplos/`](exemplos/), e os valores das tabelas do Orion vêm deles.

![MER Orion: tipos de entidade do contexto atual e seus vínculos.](mer-orion.png)

### Estufa

| Atributo | Tipo NGSI-v2 | Obrigatório | Valores esperados | Unidade | Origem | Exemplo |
|---|---|---|---|---|---|---|
| `id` | — | Sim | `urn:ngsi-ld:Estufa:EstufaNN` | — | Provisionador | `urn:ngsi-ld:Estufa:Estufa01` |
| `type` | — | Sim | `Estufa` | — | Provisionador | `Estufa` |
| `name` | Text | Sim | Nome de exibição | — | Estático | `Estufa 01` |

### Sensor

Dois por estufa: temperatura do ar e umidade do solo.

| Atributo | Tipo NGSI-v2 | Obrigatório | Valores esperados | Unidade | Origem | Exemplo |
|---|---|---|---|---|---|---|
| `id` | — | Sim | `urn:ngsi-ld:Sensor:EstufaNN-Temperature` ou `-SoilMoisture` | — | Provisionador (IoT Agent) | `urn:ngsi-ld:Sensor:Estufa01-Temperature` |
| `type` | — | Sim | `Sensor` | — | Provisionador | `Sensor` |
| `refEstufa` | Relationship | Sim | URN de uma entidade `Estufa` existente | — | Estático | `urn:ngsi-ld:Estufa:Estufa01` |
| `measures` | Text | Sim | `temperature` (ar interno) ou `soilMoisture` (substrato) | — | Estático | `temperature` |
| `unit` | Text | Sim | `CEL` (graus Celsius) ou `P1` (porcentagem), códigos UN/CEFACT | — | Estático | `CEL` |
| `value` | Number | Sim | Última leitura. A umidade fica entre 0 e 100. | °C ou % | Campo, via MQTT | `27.3` |
| `sample` | Number | Sim | Identificador do ciclo de leitura. Os dois sensores da estufa recebem o mesmo número a cada ciclo. | ms Unix | Campo, via MQTT | `1795356000000` |
| `TimeInstant` | DateTime | Sim | Instante da atualização | UTC | IoT Agent | `2026-11-22T14:00:00.000Z` |

O `sample` cruza leituras que chegaram ao Orion em instantes diferentes: a temperatura e a umidade do mesmo ciclo têm o mesmo número.

### Actuator

Três por estufa: ventilador 1, ventilador 2 (reforço) e bomba de irrigação.

| Atributo | Tipo NGSI-v2 | Obrigatório | Valores esperados | Unidade | Origem | Exemplo |
|---|---|---|---|---|---|---|
| `id` | — | Sim | `urn:ngsi-ld:Actuator:EstufaNN-Fan`, `-Fan2` ou `-Irrigation` | — | Provisionador (IoT Agent) | `urn:ngsi-ld:Actuator:Estufa02-Fan2` |
| `type` | — | Sim | `Actuator` | — | Provisionador | `Actuator` |
| `refEstufa` | Relationship | Sim | URN de uma entidade `Estufa` existente | — | Estático | `urn:ngsi-ld:Estufa:Estufa02` |
| `kind` | Text | Sim | `fan` (ventilador) ou `irrigation` (bomba) | — | Estático | `fan` |
| `state` | Text | Sim | `ON` ou `OFF`, o estado aplicado pelo dispositivo | — | Campo, via MQTT | `ON` |
| `setState` | command | Sim | Comando. Vazio em repouso; o controlador envia `ON` ou `OFF`. | — | Controlador, via Orion | `""` |
| `setState_status` | commandStatus | Após o 1º comando | `PENDING` enquanto o comando está em trânsito e `OK` depois da confirmação | — | IoT Agent | `OK` |
| `setState_info` | commandResult | Após o 1º comando | Resposta do dispositivo no tópico de confirmação, `OK ON` ou `OK OFF` | — | IoT Agent | `OK ON` |
| `TimeInstant` | DateTime | Sim | Instante da atualização | UTC | IoT Agent | `2026-11-22T14:00:00.000Z` |

Para acompanhar um comando, leia `setState_status` (situação), `setState_info` (resposta) e `state` (efeito observado) juntos.

## Cygnus

O Cygnus grava no banco `estufa` do MySQL as notificações das subscrições de histórico: das entidades `Sensor`, com `value`, `sample` e `TimeInstant`, e das entidades `Actuator`, com `state`, `setState_status` e `setState_info`. As views em [`modelo/mer-cygnus.sql`](mer-cygnus.sql) organizam esse histórico em um esquema em estrela. O Compose não cria as views: depois que o Cygnus criar a tabela `estufa`, aplique o script com o comando do guia em [`modelo/README.md`](README.md). Os painéis do Grafana leem a tabela bruta.

![MER Cygnus: views de análise do histórico em esquema em estrela. O diagrama mostra tipos lógicos; os tipos físicos estão nas tabelas abaixo.](mer-cygnus.png)

### Tabela bruta `estufa`

Uma linha por atributo notificado. Todas as colunas são `text`, então as views convertem os valores com `CAST`.

| Coluna | Valores esperados | Exemplo |
|---|---|---|
| `recvTimeTs` | Instante de recebimento pelo Cygnus, em ms Unix | `1795371065819` |
| `recvTime` | O mesmo instante, em texto `AAAA-MM-DD hh:mm:ss.fff` (UTC) | `2026-11-22 18:11:05.819` |
| `fiwareServicePath` | Caminho do tenant, sempre `/estufa` | `/estufa` |
| `entityId` | URN da entidade notificada | `urn:ngsi-ld:Sensor:Estufa02-Temperature` |
| `entityType` | `Sensor` ou `Actuator` | `Sensor` |
| `attrName` | Nome do atributo, conforme o dicionário do Orion | `value` |
| `attrType` | Tipo NGSI-v2 do atributo | `Number` |
| `attrValue` | Valor do atributo em texto | `30.95` |
| `attrMd` | Metadados em JSON. Nos sensores, traz o `TimeInstant` da medição. | `[{"name":"TimeInstant","type":"DateTime","value":"2026-11-22T18:11:05.801Z"}]` |

A tabela `estufa_error_log` registra falhas de gravação do Cygnus (`timestamp`, `error`, `query`).

### Dimensões

Os valores das dimensões são fixos e definidos em [`modelo/mer-cygnus.sql`](mer-cygnus.sql). Todas as colunas são texto e não aceitam nulo.

**`dim_fazenda`**: uma linha por propriedade.

| Coluna | Valores esperados | Exemplo |
|---|---|---|
| `fazenda_id` | Chave da fazenda | `mantiqueira` |
| `nome` | Nome de exibição | `Fazenda Morangos da Mantiqueira` |

**`dim_cultivo`**: uma linha por cultura.

| Coluna | Valores esperados | Exemplo |
|---|---|---|
| `cultivo_id` | Chave da cultura | `morango` |
| `nome` | Nome de exibição | `Morango` |

**`dim_tipo_atuador`**: uma linha por categoria de atuador.

| Coluna | Valores esperados | Exemplo |
|---|---|---|
| `tipo_atuador_id` | `ventilador` ou `bomba` | `ventilador` |
| `nome` | `Ventilador` ou `Bomba de irrigação` | `Bomba de irrigação` |

**`dim_estufa`**: uma linha por estufa.

| Coluna | Valores esperados | Exemplo |
|---|---|---|
| `estufa_id` | `EstufaNN`, o final da URN da estufa no Orion | `Estufa01` |
| `nome` | Nome de exibição | `Estufa 01` |
| `fazenda_id` | Chave em `dim_fazenda` | `mantiqueira` |
| `cultivo_id` | Chave em `dim_cultivo` | `morango` |
| `perfil_simulado` | Descrição do perfil térmico e de secagem | `Carga térmica moderada` |

**`dim_sensor`**: uma linha por sensor.

| Coluna | Valores esperados | Exemplo |
|---|---|---|
| `sensor_id` | URN do sensor no Orion | `urn:ngsi-ld:Sensor:Estufa01-SoilMoisture` |
| `estufa_id` | Chave em `dim_estufa` | `Estufa01` |
| `nome` | `Temperatura do ar` ou `Umidade do solo` | `Umidade do solo` |
| `grandeza` | Igual ao `measures` do Orion: `temperature` ou `soilMoisture` | `soilMoisture` |
| `unidade` | Igual ao `unit` do Orion: `CEL` ou `P1` | `P1` |
| `coluna_fato` | Coluna da `fato_amostra_estufa` com a leitura: `temperatura_c` ou `umidade_solo_pct` | `umidade_solo_pct` |

**`dim_atuador`**: uma linha por dispositivo.

| Coluna | Valores esperados | Exemplo |
|---|---|---|
| `dispositivo_id` | URN do atuador no Orion | `urn:ngsi-ld:Actuator:Estufa02-Fan2` |
| `estufa_id` | Chave em `dim_estufa` | `Estufa02` |
| `nome` | `Ventilador 1`, `Ventilador 2` ou `Bomba` | `Ventilador 2` |
| `tipo_atuador_id` | Chave em `dim_tipo_atuador` | `ventilador` |

### Fatos

**`fato_amostra_estufa`**: uma linha por estufa e amostra. Chave: (`estufa_id`, `amostra_ms`).

| Coluna | Tipo MySQL | Nulo | Valores esperados | Exemplo |
|---|---|---|---|---|
| `estufa_id` | texto | Não | Chave em `dim_estufa` | `Estufa02` |
| `fazenda_id` | texto | Não | Chave em `dim_fazenda`, replicada da estufa | `mantiqueira` |
| `cultivo_id` | texto | Não | Chave em `dim_cultivo`, replicada da estufa | `morango` |
| `amostra_ms` | bigint unsigned | Não | O `sample` do Orion: identificador do ciclo de leitura, em ms Unix | `1795371067797` |
| `instante_utc` | datetime(3) | Não | `amostra_ms` convertido para data e hora UTC | `2026-11-22 18:11:07.797` |
| `temperatura_c` | decimal(8,2) | Sim | Temperatura do ar medida, em °C. Nulo se a leitura não chegou. | `31.11` |
| `umidade_solo_pct` | decimal(8,2) | Sim | Umidade do solo medida, de 0 a 100%. Nulo se a leitura não chegou. | `43.50` |

Quando o Cygnus recebe a mesma amostra mais de uma vez, a view fica com a notificação mais recente.

**`fato_estado_atuador`**: uma linha para o primeiro estado de cada dispositivo e para cada mudança posterior. Chave: (`dispositivo_id`, `recebido_ms`).

| Coluna | Tipo MySQL | Nulo | Valores esperados | Exemplo |
|---|---|---|---|---|
| `dispositivo_id` | texto | Não | Chave em `dim_atuador` | `urn:ngsi-ld:Actuator:Estufa02-Fan2` |
| `estufa_id` | texto | Não | Chave em `dim_estufa`, replicada do atuador | `Estufa02` |
| `fazenda_id` | texto | Não | Chave em `dim_fazenda`, replicada da estufa | `mantiqueira` |
| `cultivo_id` | texto | Não | Chave em `dim_cultivo`, replicada da estufa | `morango` |
| `tipo_atuador_id` | texto | Não | Chave em `dim_tipo_atuador`, replicada do atuador | `ventilador` |
| `recebido_ms` | bigint unsigned | Não | Instante de recebimento pelo Cygnus (`recvTimeTs`), em ms Unix | `1795371068107` |
| `instante_utc` | datetime(3) | Não | `recebido_ms` convertido para data e hora UTC | `2026-11-22 18:11:08.107` |
| `ligado` | inteiro | Não | `1` para `ON` e `0` para `OFF` | `1` |
| `ligado_anterior` | inteiro | Sim | Estado anterior do mesmo dispositivo. Nulo no primeiro registro. | `0` |

As notificações repetidas com o mesmo estado ficam fora, e só entram o primeiro estado e as mudanças. Estados contraditórios recebidos no mesmo milissegundo também ficam fora.
