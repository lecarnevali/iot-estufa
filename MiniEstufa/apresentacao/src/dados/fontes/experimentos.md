# Experimentos

## Simulação (feito, 15/12/2026)
- **Pergunta:** a rotina com gêmeo mantém a faixa e o solo melhor que uma rotina fixa por horário, e acusa falhas?
- **Configuração:** clima real de São Bernardo do Campo, 12 a 14/12/2026 (Open-Meteo); planta simulada com parâmetros diferentes dos do gêmeo; passo de 5 s; decisões a cada 10 s.
- **Linha de base:** sem controle térmico, luz 6–18 h, rega às 7 e 17 h (250 mL).
- **Repetições:** cada dia é uma repetição (n = 3).
- **Como gerar:** `cd simulacao && python simular.py` → `resultados/metricas.md`, CSVs e figuras.

| Métrica (média ± dp, n = 3) | Linha de base | Gêmeo + rotina |
|---|---|---|
| Tempo na faixa (%) | 40,6 ± 7,0 | 77,3 ± 20,9 |
| Tempo com solo < 35 % (%) | 22,9 ± 27,9 | 0,0 ± 0,0 |
| Água em 3 dias (mL) | 1500 | 2750 |
| Energia em 3 dias (Wh) | 144 | 690 |
| Alerta: tampa / ventoinha (min) | — | 4 / 8 |

Ameaças à validade: modelo do solo e do ar sem calibração; um só clima; 3 dias; ruído com uma semente.
No dia 14/12 (31 °C fora) a caixa passou da faixa porque o Peltier no relé só aquece.

## Com a estufa montada (a fazer)
1. Degrau em malha aberta → τ e K.
2. Linha de base × gêmeo, ≥ 24 h cada.
3. Falha provocada (tampa, ventoinha) → tempo até o alerta.
4. Latência medida → Orion → comando → ESP (local e pela nuvem).
5. Exportar o histórico: `python simulacao/exportar_mysql.py`.
