# Gêmeo digital

- **Modelo:** dT/dt = (Text − T)/τ + K·u, u ∈ {0, 100} % (relé). τ = 600 s, K = 1,7e-4 °C/(s·%) até o ensaio de degrau.
- **Entradas:** temperatura de fora do Open-Meteo (São Bernardo do Campo; a caixa só tem o DHT22 de dentro) e o esforço que a ESP informa ter aplicado.
- **Sincronização:** com a medida a cada 30 min ou pelo botão da página (`/sincronizar`).
- **Validação:** resíduo = medida − previsão. RMSE de 0,43 °C na simulação de 3 dias.
- **Alerta:** |resíduo| > 1,2 °C (≈ 3 × RMSE) por 6 ciclos seguidos (1 min). Na simulação: tampa aberta em 4 min, ventoinha parada em 8 min, nenhum falso.
- **Classificação (Kritzinger et al., 2018, DOI 10.1016/j.ifacol.2018.08.474):** troca automática nos dois sentidos (medidas entram, comandos saem) → gêmeo digital.
- **Onde está:** `plataforma/gemeo/app.py` (entidade `urn:ngsi-ld:DigitalTwin:001` no Orion).
