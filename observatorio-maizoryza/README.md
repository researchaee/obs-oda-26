# Observatório de Preços do Arroz

O observatório acompanha produção, comércio, consumo e preços do arroz. O painel
comparativo de outras culturas mantém-se separado e limitado a arroz, milho e girassol.
Desenvolvido pela Consulai.

Este repositório contém o site já construído, pronto para o GitHub Pages. A navegação
apresenta Produção e preços, Consumo, Comércio internacional, Preços no retalho,
Cotações, Inputs agrícolas e Outras culturas. As cotações incluem girassol; o painel
comparativo também apresenta as cotações de cereais. O painel de retalho foi
acrescentado a 13/10/2026 (ver `../precos-arroz/README.md`).

Na página «Cotações», os preços de arroz e de outras culturas são apresentados por
país, produto e praça. As cotações ISMEA incluem todas as praças publicadas; a página
não estima preços para variedades sem cotação, como Ribe quando ausente da fonte.

## Alterações de 18/11/2026 (vaga 15)

- Gráficos de grãos (Painel 1, gráfico 02, e Painel 3, gráfico 02): cada grão vale uma quantidade
  redonda, indicada na legenda (por exemplo, 1 grão = 50 mil t); o último grão aparece cortado na
  fração certa.
- Painel 1, gráfico 04: acrescentada Espanha (província de Sevilha), em percentagem da área semeada
  por variedade, a partir dos boletins finais da RAIF (Junta de Andalucía) de 2022, 2024 e 2025.
- Painel 5 «Cotações»: cereais e girassol (semente, óleo bruto e bagaço) da DG AGRI para todos os
  Estados-Membros com cotação publicada; a lista de países passa a incluí-los.
- O bundle foi alterado por `precos-arroz/tools/observatorio/patch_vaga15.py`. Num build novo,
  correr `patch_bundle.py` e depois `patch_vaga15.py`.

## Alterações de 18/11/2026 (vaga 16)

- Painel 7 «Outras culturas»: o quadro de cotações saiu (continua na página Cotações) e a comparação
  entre culturas passa a incluir todas as culturas das cotações (arroz, milho, girassol, trigo mole,
  trigo duro, cevada, aveia, centeio e triticale), com as mesmas fontes dos gráficos: Eurostat
  apro_cpsh1 (produção, 2021 a 2025), Comext DS-045409 (comércio, 2015 a 2025) e apri_ap_crpouta
  (preço na produção, 2015 a 2024).
- Bundle alterado por `precos-arroz/tools/observatorio/patch_vaga16.py`, a correr depois de
  `patch_vaga15.py`.

## Alterações de 18/11/2026 (vaga 17)

- Painel 7: cada um dos três gráficos tem uma fila de botões «Culturas» para escolher as culturas
  mostradas. «Todas» repõe todas; com todas ativas, clicar numa cultura mostra só essa; depois,
  cada clique junta ou retira culturas. O Excel de cada gráfico segue a seleção.
- Bundle alterado por `precos-arroz/tools/observatorio/patch_vaga17.py`, a correr depois de
  `patch_vaga16.py`.

## Alterações de 18/11/2026 (vaga 18)

- Painel 7, gráfico 02: trigo mole, trigo duro, cevada, aveia, centeio e triticale passam a ter
  ilustrações próprias, ao estilo dos ícones de arroz, milho e girassol.
- Bundle alterado por `precos-arroz/tools/observatorio/patch_vaga18.py`, a correr depois de
  `patch_vaga17.py`.

## Alterações de 19/11/2026 (vaga 19)

- Painel 1, gráfico 04 (área por variedade): por baixo do título ficam, lado a lado, as listas «País» e
  «Variedade». A variedade escolhida filtra a tabela e o Excel; ao mudar de país volta a «Todas». Os
  botões de país do canto superior direito saíram. Pedido da Beatriz Cardoso nos comentários do artifact.
- Painel 1, cartão «Importações de arroz»: o «i» passa a explicar com rigor o indicador (Comext DS-045409,
  código NC 1006, euros correntes, total anual com peso líquido, linha mensal com variação homóloga,
  Estados-Membros com comércio total e UE só extra-UE). A correção por script no index.html da raiz saiu.
- Painel 3, cartão «Importações líquidas»: o «i» passa a ter uma definição curta e simples
  (importações menos exportações, em toneladas, todo o arroz NC 1006; fonte Eurostat Comext).
- Bundle alterado por `precos-arroz/tools/observatorio/patch_vaga19.py`, a correr depois de
  `patch_vaga18.py`.

## Alterações de 20/11/2026 (vaga 20)

Pedidos da revisão no artifact (comentários da Beatriz Cardoso, aprovados pelo Lourenço), passados para o
bundle. O que estava remendado por script ou CSS no `index.html` saiu de lá.

- Tabelas ordenáveis por clique no cabeçalho (▲/▼): produtos do retalho (Painel 4, gráfico 03) e variedades
  de Portugal, Itália e Espanha (Painel 1, gráfico 04). Números e preços ordenam como números, texto por
  ordem alfabética. Saiu o botão «Ordenar por».
- Cabeçalho de todos os gráficos: título numa linha, com o «i» e o «Dados em Excel» logo a seguir; filtros
  na linha de baixo.
- Painel 5 (Cotações): filtro «Cultura» junto ao «País», ambos no painel lateral «Filtros», como nos outros
  painéis. Esconde os quadros sem essa cultura e filtra as
  linhas dos quadros com várias culturas (MAPA, Lonja de Sevilla, FRED/FMI, DG AGRI). O quadro DG AGRI deixou
  de ter lista de cultura própria.
- «EUR» passa a «€» em todo o site, incluindo os textos do `observatory-data.json` (convertidos ao ler) e os
  ficheiros Excel.
- Painel 7: «Ano comum» passa a «Último ano disponível».
- Painel 4: nota do gráfico 02 por baixo da legenda («Cada ponto é um produto (€/kg). O traço laranja
  corresponde à mediana.»); filtros «Tipo de arroz» e «Segmento» no painel lateral «Filtros», como nos
  outros painéis, visíveis ao longo da página.
- Painel 3: cartões de importações e exportações com «… t: +x% homólogo».
- Painel 4: carregar num valor da tabela do gráfico 02 leva ao produto correspondente na tabela 03 (filtra o
  supermercado, desce até à linha e destaca-a). Média e mediana levam ao produto com o €/kg mais próximo; o
  «Nº de produtos» mostra todos os produtos desse supermercado.
- Também passaram para o bundle as correções que a revisão tinha feito por script no artifact: «Recolha de»
  passa a «Última atualização:» (Painel 4), «·» passa a «-» em todo o site e sai a nota «Valores em mil t»
  do gráfico de evolução do Painel 2.
- Bundle alterado por `precos-arroz/tools/observatorio/patch_vaga20.py`, a correr depois de
  `patch_vaga19.py`.

## Alterações de 02/12/2026 (vaga 21)

Alterações combinadas na reunião presencial de 23/11/2026.

- Página inicial em forma de índice. Os cartões ficam só com o número, o título e uma linha sobre o que há
  no painel (saem os valores). Há um texto curto de orientação e os painéis 1 a 4 («Arroz») ficam separados
  dos painéis 5 a 7 («Arroz e outras culturas»). Em baixo, ao lado do inventário das fontes, ficam os botões
  «Estado de atualização das fontes» e «Criar relatório em PDF ou Word».
- No início de cada painel, por baixo do título, fica a lista dos gráficos com ligação direta a cada um. Nas
  Cotações mostra também a fonte de cada quadro.
- Página nova «Estado de atualização das fontes». Para cada fonte mostra a periodicidade com que publica, o
  último dado no observatório, há quantos dias, quando foi recolhido, como se atualiza e o estado (em dia,
  atenção, desatualizada, recolha falhou, série encerrada). É calculada a partir do `observatory-data.json`.
- Painel 1, gráfico 04: escolha de uma ou várias variedades, campanhas da mais recente para a mais antiga e
  unidade (ha) no título.
- Painéis 1 e 7, preço ao produtor: nota a explicar que o Eurostat encerrou a série apri_ap_crpouta em 2024
  (o conjunto chama-se agora «2000-2024» e não é atualizado desde 15/05/2025), por isso não há 2025.
- Cotações, quadro da Comissão Europeia (DG AGRI): coluna e filtro «Tipo de cotação» (importação, nacional,
  média nacional), filtros «Condição» e «Praça», colunas ordenáveis, número do gráfico e cotações sem valor
  novo há mais de dois meses a cinzento.
- Página nova «Relatório». Cada gráfico tem um botão «+ Relatório», que junta o gráfico com os filtros
  atuais. Na página escreve-se título, introdução e comentários, ordenam-se os gráficos e descarrega-se em
  PDF (janela de impressão do browser) ou em Word (.doc, com os gráficos em imagem). O relatório fica guardado
  no browser de quem o faz.
- `update_market_quotes.py` passa a atualizar também a Lonja de Binéfar (histórico semanal publicado pela
  Cereales Arasanz). Se a lonja falhar, as outras fontes continuam a ser atualizadas.
- Bundle alterado por `precos-arroz/tools/observatorio/patch_vaga21.py` (com os componentes de
  `mz_vaga21.js`), a correr depois de `patch_vaga20.py`.

## Publicar
1. Settings › Pages › Build and deployment › Source: **Deploy from a branch**.
2. Branch: **main**, pasta **/ (root)** › Save.
3. O site fica em `https://<utilizador>.github.io/<repositório>/` ao fim de 1–2 minutos.

## Atualizar
Substituir os ficheiros por uma versão nova do site construído e enviar (commit + push).
Os dados estão em `observatory-data.json`.

Para atualizar as cotações oficiais, executar na raiz do repositório:

```bash
python precos-arroz/tools/observatorio/update_market_quotes.py
```

O importador lê a tabela pública completa do ISMEA, o consultor oficial da Lonja de
Sevilla e a exportação do dashboard oficial Cereals prices da Comissão Europeia (DG AGRI)
para todos os Estados-Membros, incluindo as cotações de girassol do painel Oilseeds prices. Só são usados preços publicados, sem estimativas.
As cotações de cereais são adicionadas ao painel «Cotações», não ao painel comparativo.

## 04/12/2026: fontes semanais

- Bundle `index-mz77f54ad0.js` (substitui `index-mz16a1bb3c.js`; o CSS não muda). Única alteração: na página
  «Estado de atualização das fontes», o MAPA passa a ser avaliado pela semana do último preço
  («AAAA · semana NN», fim da semana ISO), e não pela data de geração do ficheiro. A mesma alteração
  está em `precos-arroz/tools/observatorio/mz_vaga21.js` (função `MzMapaWeekEnd`).
- O `observatory-data.json` passa a ser atualizado às terças-feiras pelo workflow «Fontes semanais»
  (ver `precos-arroz/README.md`). O CME deixou de ser atualizado: os dados no site são de 06/10/2026.

## 04/12/2026 (vaga 22): séries que substituem as encerradas

- Bundle `index-mz8034da01.js` (substitui `index-mz77f54ad0.js`), gerado com
  `precos-arroz/tools/observatorio/patch_vaga22.py` a partir do bundle anterior.
- Preço na produção (painéis 1 e 7 e gráfico 05 dos inputs): até 2024 Eurostat (apri_ap_crpouta,
  encerrado); desde 2025 média anual dos preços semanais da Comissão Europeia (DG AGRI). Em cada país usa-se
  o estádio de venda mais próximo da exploração com pelo menos 26 semanas no ano. Notas novas sob os
  gráficos, no «O que mede» e nos ficheiros Excel; fontes com as duas origens.
- Preços absolutos dos inputs (gráfico 04 dos inputs): até 2024 apri_ap_ina (encerrado); desde 2025
  apri_aip (ureia, nitratos, cloreto de potássio, gasóleo e eletricidade). O 17-17-17 não existe na recolha
  nova. A eletricidade da Grécia em 2025 fica de fora por incoerência de unidade.
- Página «Estado de atualização das fontes»: as duas séries deixam de estar «encerradas»; as fontes do
  workflow aparecem como «Automática, às terças-feiras»; Salamanca e CME como «À mão».

## 04/12/2026 (vaga 23): ajustes da reunião com a Beatriz

Bundle `index-mz9ec4d411.js` / `index-mzd424acc7.css` (substitui `index-mz8034da01.js` / `index-mz5fece7ef.css`). Script `precos-arroz/tools/observatorio/patch_vaga23.py`, correr depois do patch_vaga22.py.

- Índice dos painéis fechado por defeito, com o botão «Ver índice». A mesma barra tem «Ver relatório» quando há gráficos no relatório. Sai o botão flutuante.
- A mudança de página pelo menu superior abre a página no topo, com o título visível.
- O painel de filtros fica por baixo do cabeçalho fixo e deixa de aparecer cortado.
- Relatório sem o botão «Ir para as Cotações» e sem a letra «R». Página de estado sem a letra «M».
- PDF com um gráfico por página e o primeiro na página do título. Gráficos e quadros reduzidos quando não cabem.
- Word com margens de 2 cm, um gráfico por página e imagens limitadas à altura da página.
- Página inicial sem o parágrafo de apresentação e com o texto de orientação reescrito.
- Cotações da Comissão Europeia, «Milled parboiled» passa a «Arroz vaporizado» (corrigido no carregamento dos dados).

## 14/12/2026 (vaga 25): saem as fontes semanais que não se atualizam automaticamente

Bundle `index-mzf78f8097.js` (substitui `index-mzd1577f88.js`; o CSS não muda). Script `precos-arroz/tools/observatorio/patch_vaga25.py`, correr depois do patch_vaga24.py.

- Painel 4: saem o Intermarché e o El Corte Inglés (recusam a recolha automática). Ficam Continente, Pingo Doce e Auchan, também no histórico.
- Painel 5: saem a Lonja de Salamanca (o portal recusa programas) e os futuros do CME (acesso automático só pago). «Mercados mundiais» fica só com o FRED/FMI.
- Painel 1: a área por variedade (IFAP, Ente Nazionale Risi, RAIF) fica, com atualização à mão uma vez por campanha. Na página de estado aparece como «À mão, uma vez por campanha».
- Página de estado e inventário das fontes sem as fontes retiradas. Os dados saíram do `observatory-data.json`.
