-- Ajustes para gerar o Word a partir do Markdown.

-- Links relativos do repositório não abrem no Word: o caminho fica em fonte de código.
function Link(el)
  if not el.target:match("^https?://") then
    return pandoc.Code(pandoc.utils.stringify(el.content))
  end
end

-- Numera as figuras na ordem em que aparecem: "Figura N — legenda".
local figuras = 0
function Figure(fig)
  figuras = figuras + 1
  local legenda = fig.caption.long
  if #legenda > 0 and legenda[1].content then
    legenda[1].content = pandoc.Inlines({pandoc.Str("Figura " .. figuras .. " —"), pandoc.Space()}) .. legenda[1].content
  end
  return fig
end

-- Larguras relativas das colunas, pelo texto da primeira célula do cabeçalho e pelo número de colunas.
local larguras = {
  ["Componente"] = {[3] = {0.56, 0.22, 0.22}},
  ["Serviço"] = {[3] = {0.18, 0.50, 0.32}},
  ["Atuador"] = {[3] = {0.30, 0.35, 0.35}},
  ["Estufa"] = {[5] = {0.16, 0.21, 0.21, 0.21, 0.21}},
  ["Coluna"] = {[3] = {0.24, 0.44, 0.32}, [5] = {0.19, 0.16, 0.07, 0.33, 0.25}},
  ["Atributo"] = {[7] = {0.12, 0.11, 0.09, 0.24, 0.07, 0.12, 0.25}},
}

function Table(tbl)
  local cabecalho = tbl.head.rows[1]
  if not cabecalho then
    return tbl
  end
  local primeira = pandoc.utils.stringify(cabecalho.cells[1].contents)
  local w = larguras[primeira] and larguras[primeira][#tbl.colspecs]
  if w then
    for i, spec in ipairs(tbl.colspecs) do
      tbl.colspecs[i] = {spec[1], w[i]}
    end
  end
  return tbl
end
