# Validação das duas estufas

Executada em Mac ARM64 com OrbStack. As pilhas `estufa-val-auto` e `estufa-val-obs` usaram volumes novos e portas distintas.

| Verificação | Resultado observado |
|---|---|
| Instalação | O Compose subiu os serviços de execução contínua em estado saudável nas duas pilhas. O provisionador encerrou com código 0. |
| Testes locais | A dinâmica e a histerese passaram no autocontrole Python. As 12 identidades e referências dos exemplos passaram na verificação offline. |
| Modelo NGSI-v2 | Os 12 exemplos retornaram POST 201 e GET 200 com tipos e valores conferidos no Orion. O verificador removeu seu caminho temporário. |
| Contexto ativo | A consulta ao Orion retornou 2 Estufa, 4 Sensor e 6 Actuator no tenant `estufa`, caminho `/estufa`. Sensores e atuadores apontam para a sua estufa por `refEstufa`. |
| Laço de controle | A subscrição `Controle estufa - Sensor` notificou o controlador sem erros. O controlador enviou comandos ON e OFF aos ventiladores e às bombas, e o Orion retornou `setState_status` igual a `OK` nos atuadores acionados. |
| Views do MER Cygnus | O `modelo/mer-cygnus.sql` foi aplicado ao MySQL. As chaves replicadas nas duas fatos não tiveram nulos nem divergência em relação às dimensões. A `dim_sensor` listou os 4 sensores, todos ligados a uma estufa, e as consultas do guia de modelos retornaram dados. |
| Histórico e painel | As três consultas do Grafana retornaram dados das duas estufas: uma série de temperatura e uma de umidade por estufa e os seis atuadores no painel de atuação. |

## Comparação observada

Foram comparadas as primeiras 30 amostras de cada estufa em cada rodada, com ambas começando em 27 °C e 34% de umidade do solo. No modo de observação, o controlador recebeu as leituras, mas não enviou comandos.

| Estufa | Modo | Pico térmico | Umidade ao fim | Máximo de ventiladores ativos |
|---|---|---:|---:|---:|
| 01 | Automático | 30,35 °C | 35,00% | 1 |
| 01 | Observação | 33,94 °C | 12,25% | 0 |
| 02 | Automático | 31,24 °C | 29,50% | 2 |
| 02 | Observação | 40,87 °C | 5,00% | 0 |

A comparação caracteriza as rodadas simuladas. A amostragem e o tempo de propagação de comandos podem alterar em que instante ocorrem os acionamentos em uma nova execução.

## Repetir

Após iniciar a pilha conforme o [README](../README.md), execute:

```sh
python3 servicos/dinamica.py
python3 modelo/verificar-exemplos.py --offline
python3 modelo/verificar-exemplos.py
docker compose logs campo controlador
curl -fsS 'http://127.0.0.1:1026/v2/entities?limit=100&options=keyValues' \
  -H 'Fiware-Service: estufa' -H 'Fiware-ServicePath: /estufa'
```

Para repetir a comparação com isolamento, use dois nomes de projeto e portas locais distintas. Configure `CONTROLE_AUTOMATICO=false` no segundo e compare os primeiros 30 registros por estufa no log de `campo`. Na interface Grafana, as consultas dos três painéis são reproduzíveis com o SQL de [estufa.json](../config/grafana/paineis/estufa.json).
