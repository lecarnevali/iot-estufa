#!/bin/sh
# Renderiza o deck em PDF e em um PNG por slide (pasta ../render), para a leitura do layout.
# O LibreOffice em modo headless não enxerga ~/Library/Fonts; por isso as fontes vão para um perfil próprio.
set -e
cd "$(dirname "$0")/.."
PERFIL="${TMPDIR:-/tmp}/lo-perfil-mini-estufa"
mkdir -p "$PERFIL/user/fonts"
cp "$HOME"/Library/Fonts/Poppins-*.ttf "$PERFIL/user/fonts/"
cp "/System/Library/Fonts/Supplemental/Courier New"*.ttf "$PERFIL/user/fonts/" 2>/dev/null || true
rm -rf render && mkdir -p render
soffice "-env:UserInstallation=file://$PERFIL" --headless --convert-to pdf --outdir render mini-estufa-seminario.pptx >/dev/null 2>&1
pdftoppm -r 110 -png render/mini-estufa-seminario.pdf render/slide
pdffonts render/mini-estufa-seminario.pdf | awk 'NR>2{print $1}' | sed 's/^[A-Z]*+//' | sort | uniq -c
