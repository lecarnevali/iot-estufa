# Retomada da estufa IoT

A implementação e as verificações locais do escopo abaixo estão concluídas. Para retomar no Claude, abra esta pasta e peça que leia este arquivo, o README e o registro de validação antes de editar.

## Escopo confirmado

A aplicação simula duas estufas independentes em Docker Compose. Cada uma tem dois ventiladores em estágios, uma bomba de irrigação, um sensor de temperatura do ar e um sensor de umidade do solo. Um controlador por histerese, acionado por subscrição do Orion, comanda os atuadores. O repositório se apresenta como projeto pessoal: sem autor, disciplina, instituição ou datas nos entregáveis. As duas começam em 27 °C e 34% de umidade. A segunda tem maior carga térmica e secagem. As faixas e os perfis são parâmetros de simulação.

## Pontos salvos

1. **Arquitetura.** A telemetria dos simuladores chega ao Orion via MQTT e IoT Agent. O Cygnus persiste o histórico em MySQL, usado nas consultas do Grafana.
2. **Modelos.** O MER Orion descreve os três tipos de entidade do contexto atual. O MER Cygnus descreve as views MySQL para analisar o histórico. Ambos estão disponíveis em PNG, draw.io e DBML. Os 12 exemplos usaram o tenant `estufa` e passaram em POST e GET no Orion.
3. **Aplicação.** `docker-compose.yml`, `servicos/` e `config/`. Foram confirmadas as 12 entidades em execução, a confirmação dos comandos, o reforço da Estufa 02 e os dados das duas unidades nos três painéis. A versão atual foi executada com volumes novos nos modos automático e observação.
4. **Entrega.** `README.md` reproduz a instalação e ensina a ajustar parâmetros e comparar as rodadas. `docs/solucao.docx` foi verificado visualmente: texto principal em retrato e, em apêndice, o dicionário de dados com os MERs em páginas paisagem. O conteúdo de origem está em `docs/solucao.md`. Os procedimentos e os resultados de 30 amostras por unidade estão em [docs/validacao.md](docs/validacao.md).

## Retomada técnica

- A Fazenda Morangos da Mantiqueira é o cenário fictício de cultivo protegido. O esquema em estrela está em `modelo/mer-cygnus.drawio` e `modelo/mer-cygnus.sql`. O [guia de consultas](modelo/README.md#mer-cygnus) mostra como instalar as views e ligar os fatos às dimensões no Grafana.
- Para reproduzir a demonstração, use os comandos do [README](README.md). A build direta com `docker build -t estufa-iot-app:local ./servicos` funciona em caminhos com acentos no ambiente testado. Use `docker compose up -d --no-build --wait` em seguida. Volumes guardam o contexto e o histórico.
- Para mudar perfis e cadência, edite `servicos/contrato.py`. Para mudar dinâmica ou controle, edite `servicos/dinamica.py`. Se alterar o contrato, atualize o provisionamento, o DBML, os JSONs, o documento e os painéis.
- Após alteração relevante, rode o autocontrole de dinâmica e o verificador do modelo. Suba a pilha em um nome de projeto próprio, verifique MQTT, Orion e Grafana e confirme comandos e respostas em cada estufa.
- Para atualizar o Word, rode `sh docs/gerar-docx.sh`. Ele junta `docs/solucao.md` e o [dicionário de dados](modelo/dicionario-de-dados.md), que entra como apêndice, usa o DOCX atual como referência de estilos e aplica `docs/docx.lua` (links locais viram texto e as tabelas do dicionário recebem larguras próprias). Renderize e inspecione as páginas antes da entrega.
- Para validar o comportamento em uma estufa física, compare as leituras e os acionamentos com dados de uma bancada calibrada.
