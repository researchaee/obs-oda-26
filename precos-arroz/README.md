# Preços do arroz no retalho (Observatório do Arroz)

Recolha semanal dos preços de arroz nas lojas online de Continente, Pingo Doce,
Auchan, Intermarché e El Corte Inglés, com um dashboard por tipo de arroz
(mínimo, máximo, média e mediana do €/kg, por cadeia e por segmento de marca).

## Onde aparece

- **No observatório:** Painel 5 «Preços no retalho» (navegação, cartão na página inicial,
  respostas do Assistente IA e entradas no catálogo de fontes). Os dados vão para a chave
  `retail` de `observatorio-maizoryza/observatory-data.json`, e o histórico para `history.retail`.
- **Página à parte (opcional):** `precos-arroz/index.html`.

A recolha semanal (`.github/workflows/precos-arroz.yml`, na raiz do repositório) corre o
scraper, atualiza o `observatory-data.json` e faz commit sozinha às segundas-feiras.

## Se substituir o site por um build novo

O painel 5 foi injetado no site construído (o código-fonte da vaga 13 não estava disponível).
Se publicar um build novo do observatório, volte a aplicá-lo:

```bash
python precos-arroz/tools/observatorio/patch_bundle.py .
cd precos-arroz && python -m tools.merge_into_observatory
cd .. && python precos-arroz/tools/observatorio/patch_vaga15.py .
python precos-arroz/tools/observatorio/patch_vaga16.py .
python precos-arroz/tools/observatorio/patch_vaga17.py .
python precos-arroz/tools/observatorio/patch_vaga18.py .
```

O script verifica cada alteração e pára sem estragar nada se o bundle for diferente.
O painel de retalho e o componente de cotações (`tools/observatorio/mz_market_quotes.js`)
estão fora do código-fonte original; quando houver código-fonte, passar ambos para lá.

Para atualizar as cotações oficiais de mercado (ISMEA Mercati, Lonja de Sevilla e Comissão
Europeia), executar na raiz do repositório:

```bash
python precos-arroz/tools/observatorio/update_market_quotes.py
```

Este importador atualiza a página «Cotações», incluindo os cereais e o girassol de todos os
Estados-Membros publicados nos painéis oficiais Cereals prices e Oilseeds prices da Comissão
Europeia (DG AGRI). A recolha do girassol (motor Qlik do painel) foi escrita em 18/11/2026 a partir
da recolha feita no browser e ainda não correu no GitHub Actions: confirmar na primeira execução. Mantém o painel
comparativo limitado às culturas que já contém.

## Recolha dividida entre o GitHub e o PC (desde 20/11/2026)

O Intermarché e o El Corte Inglés recusam os pedidos vindos dos servidores do GitHub
(erro 403 em todas as recolhas automáticas de 19/10 a 16/11). Por isso:

- **GitHub Actions** (segundas, 06:17 UTC) recolhe Continente, Pingo Doce e Auchan.
- **PC do Lourenço** (tarefa agendada do Windows, segundas às 11:00) recolhe Intermarché e
  El Corte Inglés com `pc/recolha_semanal.bat`, atualiza o observatório e faz push.
  Instalação: depois de os ficheiros estarem no GitHub, duplo clique em `pc/instalar_tarefa.bat` (uma vez). Registo de cada execução em
  `%LOCALAPPDATA%\ObservatorioMaizoryza\recolha.log`.

Cada execução só substitui as cadeias que recolheu; as outras mantêm a última recolha.
Se uma cadeia ficar mais de 8 dias sem recolha nova, o painel mostra o aviso.

## Correr à mão (no teu computador)

```bash
cd precos-arroz
pip install -r requirements.txt
python -m scraper.run                      # todas as cadeias (Intermarché: ~150 lojas, 5–10 min)
python -m scraper.run --intermarche-lojas 10   # teste rápido
python -m tools.merge_into_observatory     # leva os dados para o observatório (painel 5)
python -m tools.build_dashboard            # atualiza a página à parte precos-arroz/index.html
```

Se os sites bloquearem os servidores do GitHub (aparece um aviso no dashboard e
o erro no log do Actions), corre os mesmos comandos no teu computador e faz push.
Para recolher só algumas cadeias: `python -m scraper.run --cadeias intermarche elcorteingles`.

## Ficheiros de dados (`data/`)

| Ficheiro | Conteúdo |
|---|---|
| `precos_arroz_AAAA-MM-DD.csv` | Todos os produtos de arroz do dia, já classificados |
| `historico_precos_arroz.csv` | Acumulado de todas as recolhas (base para o índice de preços) |
| `intermarche_lojas.csv` | Preço de cada produto em cada loja Intermarché (com localidade, código postal e coordenadas, para médias por distrito) |
| `latest.json` | Produtos e estatísticas da última recolha (lido pelo dashboard) |

Colunas principais: `cadeia, tipo, segmento, marca, nome, peso_g, preco, eur_kg, preco_ref, promo, n_lojas, preco_min_lojas, preco_max_lojas`.

## Como funciona cada cadeia

| Cadeia | Fonte | Notas |
|---|---|---|
| Continente | `Search-UpdateGrid` (SFCC), categoria arroz | Preço riscado = PVPR |
| Pingo Doce | `Search-UpdateGrid` (SFCC), categoria arroz | Ignora produtos patrocinados; «Un» lido como kg |
| Auchan | `Search-UpdateGrid` (SFCC), categoria arroz | Mostra o PVP recomendado quando há desconto |
| Intermarché | API JSON da loja online, loja a loja | Preço = mediana entre lojas; ~120 lojas sem loja online são ignoradas |
| El Corte Inglés | Páginas HTML da categoria arroz | 20 produtos por página |

A classificação (tipo de arroz e segmento) está em `scraper/common.py`
(listas `TIPOS`, `PREPARADOS`, `MARCAS_PROPRIAS`, `MARCAS_PREMIUM`): para
corrigir um produto mal classificado, acrescentar a palavra-chave ou a marca.

## Limitações

- Lidl, Aldi e Mercadona não vendem mercearia online em Portugal.
- Preços online podem diferir da loja física.
- Se um site mudar o HTML, a recolha dessa cadeia devolve 0 produtos: o run
  regista o erro e o dashboard mantém os preços da recolha anterior, com aviso.
- Recolha 1 vez por semana, com pausas entre pedidos e User-Agent identificado.

## Atualização semanal das outras fontes (desde 03/12/2026)

Duas peças, ambas independentes da recolha do retalho:

- `tools/observatorio/update_other_sources.py` atualiza as fontes que não tinham importador:
  Comext (comércio mensal), FRED/FMI, câmbio do Banco de Portugal, preços do arroz e dos adubos da
  DG AGRI, índices de inputs do Eurostat (apri_pi_inq), MAPA, Lonja de Salamanca, Terre-net e INE.
  Também continua as duas séries que o Eurostat encerrou em 2024: `inputs_abs` (preços absolutos dos
  adubos e da energia, recolha nova apri_aip) e `produtor` (preço na produção, média anual dos preços
  semanais da DG AGRI; só acrescenta anos completos, por isso o de 2026 entra em janeiro de 2027).
  Só usa a biblioteca padrão do Python. Cada fonte é independente: se uma falhar, as outras são
  gravadas e o script diz qual falhou. `--listar` mostra as fontes; também se pode correr só
  algumas (`update_other_sources.py fred mapa`).
- `.github/workflows/fontes-semanais.yml` corre às terças-feiras (07:43 UTC) o
  `update_market_quotes.py` (ISMEA, Sevilla, Binéfar, Comissão Europeia) e depois o
  `update_other_sources.py`, e faz commit do `observatory-data.json`. O resumo de cada execução
  aparece na página da execução no separador Actions. Botão «Run workflow» para correr à mão.

Fontes que recusam programas (verificado a 04/12/2026, também a partir do PC):

- FRED: usar a API oficial. Criar uma chave gratuita em fredaccount.stlouisfed.org e guardá-la no
  GitHub como segredo `FRED_API_KEY` (Settings > Secrets and variables > Actions). No PC:
  `FRED_API_KEY=... python tools/observatorio/update_other_sources.py fred`.
- Lonja de Salamanca: o portal de dados abertos devolve 403. Descarregar o `agr03.csv` no browser e
  correr `SALAMANCA_CSV=~/Downloads/agr03.csv python tools/observatorio/update_other_sources.py salamanca`.
- CME: bloqueia o acesso automático (só vende acesso por programa no CME DataMine). Saiu da
  atualização semanal; os dados que estão no site são de 06/10/2026.

Alternativa no PC: `pc/fontes_semanal.bat` (todas) ou `pc/fontes_semanal.bat mapa` (só algumas);
`pc/instalar_fontes.bat` cria a tarefa «Fontes semanais» (terças às 10:00). Registo em
`%LOCALAPPDATA%\ObservatorioMaizoryza\fontes.log`.

Continuam à mão: área por variedade (IFAP, Ente Nazionale Risi, RAIF), uma vez por campanha, e o
comércio anual e por parceiro do Comext, uma vez por ano (quando o Eurostat fecha o ano anterior,
por volta de março). Cada fonte que o script atualiza fica registada em
`metadata.sources_updated` do `observatory-data.json`.
