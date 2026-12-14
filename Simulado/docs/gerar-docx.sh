#!/bin/sh
# Gera docs/solucao.docx a partir de docs/solucao.md, com o dicionário de dados como apêndice.
# Usa o DOCX atual como referência de estilos e só o substitui se a geração terminar bem.
set -e
cd "$(dirname "$0")/.."
saida=$(mktemp -d)
pandoc modelo/dicionario-de-dados.md --shift-heading-level-by=1 -t markdown \
  | sed 's/^## Dicionário de dados/## Apêndice: dicionário de dados/' > "$saida/dicionario.md"
pandoc docs/solucao.md "$saida/dicionario.md" --lua-filter=docs/docx.lua --resource-path=docs:modelo \
  --reference-doc=docs/solucao.docx -o "$saida/solucao.docx"
# Identidade visual do projeto: fontes, cores, tabelas, figuras, apêndice em paisagem e rodapé.
if command -v uv >/dev/null 2>&1; then
  uv run -q --with python-docx python docs/estilo_docx.py "$saida/solucao.docx"
else
  python3 docs/estilo_docx.py "$saida/solucao.docx"  # requer: pip install python-docx
fi
mv "$saida/solucao.docx" docs/solucao.docx
rm -rf "$saida"
echo "docs/solucao.docx atualizado"
