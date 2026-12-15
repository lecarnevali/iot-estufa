# Apresentação do seminário final

- `mini-estufa-seminario.pptx`: deck de 15 slides no template da FEI, com três vídeos sem áudio embutidos (bancada, plataforma em uso e navegação no Grafana). Precisa da fonte Poppins instalada.
- `mini-estufa-seminario.pdf`: o mesmo deck em PDF (os vídeos aparecem como um quadro parado).
- `notas.md`: a fala de cada slide.
- `img/` e `video/`: figuras, capturas e vídeos usados no deck; `img/capturas.md` e `video/cortes.md` dizem o que cada um mostra.
- `src/`: o deck é gerado por código. `figuras.py` faz as três figuras de resultado a partir de `simulacao/resultados/serie_*.csv` e `montar_deck.py` monta o PPTX sobre `Template/FEI_TEMPLATE_2024.pptx`. Antes de rodar, copie o template para `src/` e as duas séries para `src/dados/`. `captura/` tem o roteiro que gravou a navegação no Grafana, com a pilha no ar. Os cinco clipes separados da bancada, usados por `montar_video_bancada.py`, não estão no repositório.

```bash
cd src && uv run figuras.py && uv run montar_deck.py
```
