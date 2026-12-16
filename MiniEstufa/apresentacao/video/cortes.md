# Cortes da bancada: clipes, fotos e decupagem

Fontes (não alteradas): `IMG_0913.MOV` (28 s) e `IMG_0914.MOV` (60 s), 1920x1080 HEVC, vídeo HDR (HLG, BT.2020) com áudio. Os clipes saem em H.264 yuv420p, 1280x720, 30 fps, CRF 23, sem áudio (`-an`), `+faststart`, reencodados (corte exato). A imagem foi convertida de HDR para SDR BT.709 (tone mapping Hable) para as cores não ficarem lavadas em slide. Todos os clipes e fotos saem em paisagem, em pé.

## Clipes

| Arquivo | Fonte | Entrada | Saída | Duração | Tamanho | O que mostra (só o que é visível) |
|---|---|---|---|---|---|---|
| `bancada-01-vista-geral.mp4` | IMG_0913 | 12,8 s | 21,5 s | 8,70 s | 2,53 MiB | Vista geral da caixa de papelão aberta, câmera semiestável vista de cima e de lado: notebook à esquerda (tela clara, ilegível), placa ESP32 com bornes verdes e ventoinha preta presas na parede interna esquerda da caixa, módulo azul e régua de bornes no alto, duas garrafas PET transparentes com água (a da frente com um conector branco e fita verde no topo e a mangueira branca em arco; não dá para confirmar que ali está a bomba), copo com a planta no chão da caixa, fita de LED acesa em azul e branco com pontos vermelhos e verdes, bancada com ferramentas ao fundo. Uma mão aparece no canto superior esquerdo no início (12,8 a 13,3 s) e no canto superior direito de 16,0 a 17,2 s (pega um rolo de fita). |
| `bancada-02-luz-acendendo.mp4` | IMG_0914 | 12,5 s | 18,5 s | 6,00 s | 2,09 MiB | Fita de LED acendendo. Em 12,5 a 12,7 s ela ainda está fraca (poucos pontos verdes/azuis); em cerca de 12,7 s acende inteira em branco-azulado/lilás e o interior da caixa passa a refletir tom lilás. Uma mão (sem pulseira) fica sobre a ventoinha e a placa à esquerda até cerca de 13,4 s. A câmera se aproxima do copo; a ponta solta da fita aparece no chão da caixa a partir de 15,5 s. Câmera em movimento (zoom manual), não estável. |
| `bancada-03-planta-mangueira.mp4` | IMG_0914 | 18,5 s | 24,4 s | 5,87 s | 1,27 MiB | Close estável do copo plástico com a planta (haste verde com flor/botão) e da ponta da mangueira branca com bico curvo de metal cinza, pouco acima da borda do copo, com a garrafa de água atrás. Nenhum fluxo de água visível. A fita de LED, branco-azulada com pontos vermelhos e verdes, se apaga por volta de 22,3 s (nos últimos segundos aparece sem brilho). Ventoinha parada ou girando: não dá para afirmar, está desfocada no canto. |
| `bancada-04-interior-luz-ventoinha.mp4` | IMG_0914 | 50,4 s | 58,4 s | 7,97 s | 1,92 MiB | Interior da caixa visto de cima, câmera estável: fita de LED acesa em branco/lilás desenhando uma curva no chão e subindo pela parede, ESP32 com bornes verdes e cabo USB, ventoinha preta, fonte metálica, garrafa de água com a mangueira e o bico curvo, copo com a planta (haste e flores brancas) e terra/serragem. Um dedo desfocado entra no canto superior esquerdo de 56,0 a 56,5 s. As pás da ventoinha aparecem em ângulos diferentes entre quadros consecutivos, o que sugere que gira, mas sem áudio e sem referência fixa não dá para confirmar. |
| `bancada-05-tampa.mp4` | IMG_0913 | 21,5 s | 28,0 s | 6,47 s | 1,88 MiB | Mãos e antebraços (sem rosto, sem tatuagem; uma aliança numa das mãos) erguem uma aba de papelão da caixa (face externa com rótulo "FRÁGIL" e "BrSupply") e a levam sobre a abertura, com a luz lilás ainda aparecendo por dentro. No final a caixa ainda mostra abertura; não dá para afirmar que a tampa ficou totalmente fechada. Torso de camisa escura visível nos últimos segundos, sem rosto. |

Soma dos clipes: 35,01 s e 9,70 MiB (10.170.931 bytes).

Pôsteres (JPG 1920x1080, quadro da fonte com a mesma conversão de cor):

| Arquivo | Quadro de origem | Mostra |
|---|---|---|
| `img/bancada-01-vista-geral-poster.jpg` | IMG_0913 18,5 s | Caixa aberta, ESP32, ventoinha, garrafas, copo com planta e fita de LED azul/branca. |
| `img/bancada-02-luz-acendendo-poster.jpg` | IMG_0914 15,0 s | Fita de LED já acesa em branco/lilás, indo do alto da parede ao copo. |
| `img/bancada-03-planta-mangueira-poster.jpg` | IMG_0914 20,0 s | Copo com a planta e a ponta da mangueira acima da borda. Idêntico a `foto-planta-rega.jpg`. |
| `img/bancada-04-interior-luz-ventoinha-poster.jpg` | IMG_0914 57,0 s | Interior com fita de LED, ESP32, ventoinha, mangueira e planta. Idêntico a `foto-interior-luz.jpg`. |
| `img/bancada-05-tampa-poster.jpg` | IMG_0913 23,5 s | Mãos erguendo a aba de papelão sobre a caixa. |

## Fotos estáticas (1920x1080, JPG qualidade 95)

| Arquivo | Quadro de origem | Mostra |
|---|---|---|
| `img/foto-bancada-geral.jpg` | IMG_0913 1,0 s | Vista geral sem mãos: notebook com Firefox aberto na tela, ESP32 e bornes verdes, ventoinha, fonte metálica, fita de LED colorida (azul, vermelho, verde, branco), duas garrafas com água e mangueira, copo com planta, bancada com ferramentas. Pernas e torso de uma pessoa sentada no canto esquerdo, sem rosto. |
| `img/foto-interior-luz.jpg` | IMG_0914 57,0 s | Interior da caixa com a luz de cultivo acesa, ESP32, ventoinha, mangueira e planta no copo. |
| `img/foto-planta-rega.jpg` | IMG_0914 20,0 s | Close da planta no copo com a ponta da mangueira acima da borda; a imagem não mostra água saindo. |

## Decupagem completa

Tempos em segundos da fonte, lidos em quadros a 2 por segundo (com conferência em 6 e 24 quadros por segundo em dois trechos). Fita de LED: "acesa" quer dizer brilho visível, "fraca" quer dizer poucos pontos coloridos sem brilho.

### IMG_0913 (28 s)

| Trecho | O que se vê |
|---|---|
| 0,0 a 1,5 | Vista geral estável e sem mãos: notebook com Firefox na tela, caixa aberta, ESP32, ventoinha, garrafas, copo com planta. Fita de LED acesa em cores variadas (azul, vermelho, verde, branco). Pessoa sentada à esquerda, só pernas e torso. |
| 1,5 a 6,0 | Câmera se aproxima e gira. Um braço entra de 2,0 a 2,7 s perto do teclado do notebook e outra mão em cerca de 3,0 s; tesoura e pinça aparecem na borda esquerda de 3,0 a 5,7 s. Fita ainda colorida. |
| 6,0 a 12,0 | Câmera mais próxima e instável, em movimento. Fita branco-lilás intensa, reflexo lilás na caixa. Ventoinha preta visível. |
| 12,0 a 13,3 | Braço sobre os fios e a placa no topo esquerdo. |
| 13,3 a 21,5 | Câmera mais aberta e quase estável. Fita azul e branca com pontos vermelhos e verdes. Uma mão no topo em 16,0 a 17,2 s (pega um rolo de fita). Rolo de fita bege e rolo verde à direita. |
| 21,5 a 24,0 | Duas mãos entram pela esquerda (22,0 s), seguram um cabo branco e depois erguem a aba de papelão. |
| 24,0 a 28,0 | A aba, com rótulo "FRÁGIL" e "BrSupply", é posta sobre a abertura por mãos e antebraços; luz lilás ainda aparece por dentro. Braço atravessa o quadro em 26,0 a 27,5 s; torso de camisa escura em 27,5 s. Não dá para afirmar que a caixa termina totalmente fechada. |

### IMG_0914 (60 s)

| Trecho | O que se vê |
|---|---|
| 0,0 a 1,5 | Close da lateral esquerda da caixa: fita de LED fraca (pontos verdes, azuis, brancos), ventoinha, mangueira, copo com planta. Câmera subindo. |
| 1,5 a 6,0 | Vista média do lado esquerdo, câmera lenta. Planta com flores brancas no copo, mangueira branca em arco da garrafa ao copo. Fita fraca. Notebook quase fora do quadro. |
| 6,0 a 10,5 | Câmera se aproxima da ventoinha e da garrafa, instável. Fita fraca. |
| 10,5 a 12,4 | Antebraço com pulseira de contas escuras e outra mão entram pela esquerda e mexem em fios e na placa. |
| 12,4 a 13,4 | Em cerca de 12,7 s a fita acende toda em branco-azulado/lilás. Mão sem pulseira sobre a ventoinha e a placa. |
| 13,4 a 18,0 | Câmera avança até o copo. Fita branco-azulada/lilás, reflexo lilás no chão da caixa. Ponta solta da fita no chão, com conector branco, a partir de 15,5 s. |
| 18,0 a 24,4 | Close estável: copo, planta (haste verde com botão) e ponta da mangueira com bico metálico curvo acima da borda. Nenhuma água saindo é visível. Fita com pontos vermelhos, verdes e azuis; apaga por volta de 22,3 s. Possível gota na ponta do bico em 22,5 a 23,5 s: não dá para confirmar. |
| 24,4 a 26,0 | Câmera sobe e se afasta, com movimento. Mão (sem pulseira) pega a ponta solta da fita no chão. Fita apagada. |
| 26,0 a 29,5 | Vista média, fita apagada. Mão mexe nos fios no alto e na mangueira. |
| 29,5 a 32,3 | Close do antebraço com pulseira de contas mexendo na fita, perto do ESP32 e da ventoinha. Fita apagada. |
| 32,3 a 43,3 | Antebraço com tatuagem grande (parte interna e externa) entra e reposiciona o copo e a mangueira: mão segura o copo com a planta, bico da mangueira dentro do copo de 35,5 a 38,5 s, depois afasta. Câmera instável. Fita apagada. |
| 43,0 a 44,5 | Fita acende de novo (azul e branco) enquanto a mão se afasta pela esquerda. |
| 44,5 a 50,0 | Câmera se aproxima do interior da caixa: ESP32, ventoinha, fita azul-branca, copo com planta, bico da mangueira. Em movimento. |
| 50,0 a 58,4 | Interior estável visto de cima: fita branco/lilás em curva no chão da caixa, ESP32, ventoinha (pás em posições diferentes, provavelmente girando), fonte, garrafa, mangueira, copo com planta e terra. Dedo desfocado em 56,0 a 56,5 s. |
| 58,4 a 60,0 | Braço sem tatuagem visível, com aliança, alcança o alto da garrafa e a mangueira (tampa verde); a câmera se afasta para o notebook e a bancada. |

### Rostos e traços de identificação

- Nenhum rosto aparece em nenhuma das fontes. Há só pernas e torso de pessoas (IMG_0913 em 0 a 1,5 s e 27,5 a 28,0 s; IMG_0914 perto de 59 a 60 s).
- Tatuagem grande no antebraço em IMG_0914 de 32,3 a 43,3 s: fora de todos os clipes.
- Pulseira de contas escuras em IMG_0914 de 10,5 a 12,3 s e de 29,5 a 32,3 s: fora de todos os clipes.
- Aliança numa das mãos em IMG_0913 de 24 a 26 s (dentro do clipe 05) e em IMG_0914 perto de 58,5 s (fora dos clipes): detalhe comum.

## Não dá para confirmar

- Se a rega acontece: nas duas fontes não há água saindo da mangueira em nenhum quadro. O que há é o bico da mangueira sobre o copo (IMG_0914 de 18 a 24 s) e a mangueira dentro do copo durante o reposicionamento (35 a 38 s).
- Se a ventoinha gira: as pás aparecem em ângulos distintos entre quadros consecutivos em IMG_0914 de 55,5 a 58 s, o que sugere giro; sem áudio não há prova.
- Peltier e dissipador: não há peça identificável como pastilha Peltier. A ventoinha preta ao lado de uma peça metálica perfurada (provavelmente a fonte) é o que se vê.
- Módulo de relés: o módulo azul com bornes no alto da parede e a placa ESP32 com bornes verdes estão visíveis, mas não dá para ler o rótulo de nenhum deles.
- Conteúdo da tela do notebook: só se vê uma página inicial do Firefox em IMG_0913 (0 a 5 s); a plataforma não aparece legível em nenhum quadro.
- Se a tampa fica totalmente fechada: IMG_0913 termina com a aba sendo posicionada e a abertura ainda visível.

## Segunda filmagem (16/12/2026): sensores na caixa

Fontes novas (não alteradas, em Downloads): `IMG_0915.HEIC` e `IMG_0916.HEIC` (fotos, 5712x4284), `IMG_0917.MOV` (4,4 s) e `IMG_0918.MOV` (17,4 s), 1920x1080 HEVC, HDR (HLG, BT.2020), com áudio. Mesma conversão dos clipes anteriores: SDR BT.709 (Hable), H.264, 1280x720, 30 fps, sem áudio.

| Arquivo | Fonte | Entrada | Saída | O que mostra (só o que se vê) |
|---|---|---|---|---|
| `bancada-11-interior-sensores.mp4` | IMG_0918 | 0,0 s | 6,2 s | Interior da caixa, câmera em movimento: ESP32 sobre placa de bornes com LED vermelho aceso e cabo USB; sensor branco de grade (DHT22) numa protoboard; copo com terra, uma planta pequena e uma plaquinha espetada na terra com dois fios (sensor de solo); ventoinha preta na parede do fundo; fita de LED acesa. |
| `bancada-12-reservatorio.mp4` | IMG_0918 | 6,2 s | 9,8 s | A câmera sobe: módulo de relés azul no alto da parede, fonte metálica com bornes, duas garrafas grandes de água; uma delas com uma peça branca e mangueira na tampa. Dedos de uma mão aparecem na borda de baixo. |
| `bancada-13-rele-ventoinha.mp4` | IMG_0917 | 0,2 s | 4,3 s | Lado de fora da caixa: módulo de 4 relés HW-316 com um LED vermelho aceso (o de IN2, legível na foto IMG_0916) e, logo abaixo, uma ventoinha preta girando (pás borradas e translúcidas em todos os quadros). |

`bancada-demo.mp4` foi remontado (19,9 s, 5,8 MiB): os três clipes acima, nessa ordem, e por último `bancada-02-luz-acendendo.mp4`, de 14/12, com a data na legenda. Legendas, sem número para não confundir com as marcas da foto: "Na caixa: ESP32, DHT22 e vaso com sensor de solo", "O reservatório e a mangueira", "Relé ligado: a ventoinha de fora gira", "A luz de cultivo acende (14/12)". Pôster: quadro a 2,5 s.

Foto do slide 4: `img/foto-bancada-interior-1612.jpg`, recorte 16:9 de IMG_0915 (interior, sem pessoas).

### O que ficou de fora e por quê

- `IMG_0916.HEIC`: há uma pessoa ao fundo (tronco e parte do rosto). Não foi usada; o clipe 13 mostra o mesmo conjunto.
- `IMG_0918` depois de 10 s: a frente da caixa tem um nome escrito à mão. Fora de todos os clipes.
- A caixa de papelão tem a marca do fornecedor impressa; aparece no clipe 13 e não dá para evitar, porque a ventoinha está montada sobre ela.

### O que as imagens não mostram

- Leitura dos sensores: não há tela, serial ou painel com valor medido em nenhuma das quatro fontes.
- O segundo DHT22 (ar de fora), a pastilha Peltier e a ESP32 gateway: não aparecem.
- Quem acionou o relé: vê-se o LED aceso e a ventoinha girando, não a origem do comando.
- Rega com água: não há água saindo da mangueira.

### O que o grupo informou em 16/12 (não está nas imagens)

- As leituras dos sensores já chegam à plataforma (Orion ou Grafana com dado real). Não há captura disso no deck.
- O DHT22 de fora está instalado.
- O relé do clipe 13 foi ligado pelo firmware da ESP32, em teste local, sem a plataforma no caminho.
