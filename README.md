# Estufas de morango com IoT

Projeto de mestrado que simula o monitoramento e o controle automatizado de duas estufas de morango. A solução reúne sensores de temperatura do ar e umidade do solo, ventiladores e bombas de irrigação em um ambiente simulado.

O controlador recebe as leituras pelo FIWARE Orion e aciona os equipamentos conforme regras de histerese. As medições e os estados dos atuadores podem ser acompanhados em painéis no Grafana.

## Estrutura

- [Simulado](Simulado/): código, configuração, modelos de dados, testes e documentação da solução.
- [MiniEstufa](MiniEstufa/): protótipo físico (caixa com Peltier, DHT22 dentro e fora, solo, fita LED, bomba e ventoinhas) com gêmeo digital, controle fuzzy, ESP32 por ESP-NOW e acesso remoto pelo HiveMQ Cloud. Ver o [README](MiniEstufa/README.md) e o [modelo](MiniEstufa/modelo/modelo-mini-estufa.pdf).
- [Template](Template/): modelos de apresentação e artigo.

## Como executar

É necessário ter Docker com Compose 2 ou posterior. Em computadores ARM, habilite a emulação amd64.

```sh
cd Simulado
cp ../.env.example .env
docker build -t estufa-iot-app:local ./servicos
docker compose up -d --no-build --wait
```

Acesse o [painel Estufa IoT no Grafana](http://127.0.0.1:3000/d/estufa-iot/estufa-iot). Para detalhes sobre a arquitetura, a configuração e a validação, consulte o [README do simulador](Simulado/README.md).
