"""Vaga 22 (04/12/2026): séries que substituem as encerradas pelo Eurostat.

- Preço na produção: até 2024 Eurostat (apri_ap_crpouta, encerrado); desde 2025 média anual dos
  preços semanais da DG AGRI (update_other_sources.py produtor). Textos, fontes e notas dos
  painéis 1 e 7 e do gráfico 05 dos inputs.
- Preços absolutos dos inputs: até 2024 apri_ap_ina (encerrado); desde 2025 apri_aip
  (update_other_sources.py inputs_abs). Fonte e nota do gráfico 04 dos inputs.
- Página «Estado de atualização das fontes»: as duas linhas deixam de estar «encerradas».

Uso (correr depois do patch_vaga21.py, sobre o bundle publicado):
  python precos-arroz/tools/observatorio/patch_vaga22.py observatorio-maizoryza/assets/index-mzXXXX.js
Escreve um bundle novo com o nome index-mz<8 primeiros carateres do sha1>.js na mesma pasta e
atualiza os dois index.html.
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

OLD_CRP = ("O Eurostat encerrou esta série em 2024. O conjunto apri_ap_crpouta tem agora o período 2000-2024 no nome "
           "e não é atualizado desde 15/05/2025. Ainda não existe série nova de preços de venda na produção, por isso "
           "não há valores de 2025.")
NEW_CRP = ("Até 2024, Eurostat (apri_ap_crpouta, série encerrada em 2024). Desde 2025, média anual dos preços semanais "
           "que os Estados-Membros comunicam à Comissão Europeia (DG AGRI). Não é a mesma estatística, por isso a "
           "diferença entre 2024 e 2025 junta a variação do preço com a mudança de fonte. Ver a nota «O que mede».")

DG_LINK = "{label:`Comissão Europeia (DG AGRI) — preços agrícolas, desde 2025`,href:`https://agridata.ec.europa.eu/extensions/DataPortal/prices.html`}"

REPLACEMENTS: list[tuple[str, str, int]] = [
    # textos sob os gráficos do preço na produção (painéis 1 e 7)
    (OLD_CRP, NEW_CRP, 2),
    # painel 1, gráfico do preço do arroz
    ("source:`Eurostat — apri_ap_crpouta, produto 01600000 (Rice)`",
     "source:`Eurostat — apri_ap_crpouta, produto 01600000 (Rice), até 2024; Comissão Europeia (DG AGRI), arroz em casca, 2025`", 1),
    ("note:`Produto: Rice (01600000). Preço em €/100 kg convertido para €/t.`",
     "note:`Até 2024, produto Rice (01600000) do Eurostat, preço em €/100 kg convertido para €/t. Em 2025, média anual dos preços semanais do arroz em casca comunicados à DG AGRI (variedade média, japónica e índica).`", 1),
    ("{label:`Eurostat — preço ao produtor do arroz (apri_ap_crpouta, produto 01600000 Rice; escolher «Rice» em Vegetable product)`,href:e.crop_comparison.producer_prices.metadata.source_url}]",
     "{label:`Eurostat — preço ao produtor do arroz (apri_ap_crpouta, produto 01600000 Rice; escolher «Rice» em Vegetable product)`,href:e.crop_comparison.producer_prices.metadata.source_url}," + DG_LINK + "]", 1),
    # painel 1, cartão do preço ao produtor
    ("note:s?`Eurostat — ${s.year}${s.year===o?``:`, último ano publicado`}`",
     "note:s?`${s.year>=2025?`DG AGRI, média anual`:`Eurostat`} — ${s.year}${s.year===o?``:`, último ano publicado`}`", 1),
    # painel 7, gráfico do preço na produção por cultura
    ("source:`Eurostat`,sourceUrl:e.crop_comparison.producer_prices.metadata.source_url,filename:`culturas-preco-producao-",
     "source:`Eurostat (até 2024) e Comissão Europeia, DG AGRI (2025)`,sourceUrl:e.crop_comparison.producer_prices.metadata.source_url,filename:`culturas-preco-producao-", 1),
    ("children:`Eurostat — preços na produção (apri_ap_crpouta)`})]})}},`mz-crop-prices`)",
     "children:`Eurostat — preços na produção (apri_ap_crpouta), até 2024`}),(0,T.jsx)(B,{href:`https://agridata.ec.europa.eu/extensions/DataPortal/prices.html`,children:`Comissão Europeia (DG AGRI) — preços agrícolas, desde 2025`})]})}},`mz-crop-prices`)", 1),
    # inputs, gráfico 05 (grão necessário para pagar o azoto)
    ("text:`Preço da ureia por tonelada de azoto (Eurostat, apri_ap_ina) a dividir pelo preço na produção de cada cultura (Eurostat, apri_ap_crpouta), no mesmo país e ano. Quanto mais alto, mais grão o produtor tem de vender para pagar o mesmo azoto.`",
     "text:`Preço da ureia por tonelada de azoto a dividir pelo preço na produção de cada cultura, no mesmo país e ano. Quanto mais alto, mais grão o produtor tem de vender para pagar o mesmo azoto. Até 2024, Eurostat (apri_ap_ina e apri_ap_crpouta). Em 2025, ureia da nova recolha do Eurostat (apri_aip) e preço das culturas da média anual da DG AGRI. Como as duas fontes mudam ao mesmo tempo, o valor de 2025 não é diretamente comparável com os anos anteriores.`", 1),
    ("{label:`Eurostat — preços na produção (apri_ap_crpouta)`,href:t.crop_prices.source_url}],L=",
     "{label:`Eurostat — preços na produção (apri_ap_crpouta)`,href:t.crop_prices.source_url},{label:`Eurostat — preços dos adubos, desde 2025 (apri_aip_ft)`,href:t.survey_2025.source_url}," + DG_LINK + "],L=", 1),
    ("),n===`EL`&&P.length>0&&(0,T.jsx)(`p`,{className:`inline-war",
     "),de.some(e=>e>=2025)&&P.length>0&&(0,T.jsx)(`p`,{className:`visual-method`,children:`Em 2025 mudam as duas fontes ao mesmo tempo. A ureia passa a vir da nova recolha do Eurostat (apri_aip) e o preço das culturas da média anual da DG AGRI. Em alguns países, como Portugal, a ureia da recolha nova é bastante mais baixa do que a da série antiga, por isso a variação de 2025 pode refletir sobretudo a mudança de fonte e não uma mudança real do poder de compra.`}),n===`EL`&&P.length>0&&(0,T.jsx)(`p`,{className:`inline-war", 1),
    # inputs, gráfico 04 (preços absolutos)
    ("source:`Eurostat — apri_ap_ina`,sourceUrl:t.absolute.source_url",
     "source:`Eurostat — apri_ap_ina (até 2024) e apri_aip (desde 2025)`,sourceUrl:t.absolute.source_url", 1),
    ("`A Itália não reporta preços absolutos ao Eurostat — a evolução italiana está nos índices (gráficos 01 e 03). `,",
     "`A Itália não reporta preços absolutos ao Eurostat — a evolução italiana está nos índices (gráficos 01 e 03). `,j.some(e=>e>=2025)?`Desde 2025 os valores vêm da nova recolha do Eurostat (apri_aip), com produtos harmonizados; a mudança de recolha pode explicar parte da diferença face a 2024. `:``,", 1),
    ("(0,T.jsx)(B,{links:[{label:`Eurostat — preços dos meios de produção (apri_ap_ina)`,href:t.absolute.source_url}]})",
     "(0,T.jsx)(B,{links:[{label:`Eurostat — preços dos meios de produção (apri_ap_ina), até 2024`,href:t.absolute.source_url},{label:`Eurostat — preços dos adubos e da energia, desde 2025 (apri_aip)`,href:t.survey_2025.source_url}]})", 1),
    # estado de atualização das fontes
    ("src: `Eurostat - preços de venda na produção (apri_ap_crpouta)`, used: `Painéis 1 e 7. Preço ao produtor`, freq: `anual`, period: String(cc.producer_prices?.metadata?.latest_year ?? `—`), ref: null, got: `2025-05-15`, how: `ficheiro`, url: cc.producer_prices?.metadata?.source_url, closed: `Série encerrada pelo Eurostat em 2024 (2000-2024). Ainda não existe série nova de preços de venda na produção.` }",
     "src: `Preço na produção - Eurostat até 2024, DG AGRI desde 2025`, used: `Painéis 1 e 7. Preço ao produtor`, freq: `anual`, period: String(cc.producer_prices?.metadata?.latest_year ?? `—`), ref: year(cc.producer_prices?.metadata?.latest_year), got: e.metadata?.sources_updated?.producer_prices ?? `2025-05-15`, how: `script`, url: cc.producer_prices?.metadata?.dg_agri_url ?? cc.producer_prices?.metadata?.source_url }", 1),
    ("src: `Eurostat - preços dos meios de produção (apri_ap_ina)`, used: `Painel 6. Preços anuais da ureia e da energia`, freq: `anual`, period: String(MzMaxDate((inp.absolute?.rows ?? []).map((r) => r.year)) ?? `—`), ref: null, got: inp.absolute?.updated, how: `ficheiro`, url: inp.absolute?.source_url, closed: `Sem atualização desde 15/05/2025. O Eurostat passou a publicar estes preços na nova recolha apri_aip, usada no gráfico de 2025.` }",
     "src: `Preços dos inputs - Eurostat apri_ap_ina até 2024, apri_aip desde 2025`, used: `Painel 6. Preços anuais da ureia e da energia`, freq: `anual`, period: String(MzMaxDate((inp.absolute?.rows ?? []).map((r) => r.year)) ?? `—`), ref: year(MzMaxDate((inp.absolute?.rows ?? []).map((r) => r.year))), got: e.metadata?.sources_updated?.inputs_absolute ?? inp.absolute?.updated, how: `script`, url: inp.absolute?.source_url_2025 ?? inp.absolute?.source_url }", 1),
]


# Linhas da página de estado: forma de atualização e chave em metadata.sources_updated
ROW_HOW = {
    "Eurostat Comext - comércio externo (DS-045409)": ("script", "comext"),
    "INE - balanço de aprovisionamento do arroz": ("script", "ine"),
    "Comissão Europeia (DG AGRI) - preços do arroz": ("script", "ec_rice"),
    "MAPA - preços médios nacionais": ("script", "mapa"),
    "Lonja de Salamanca": ("manual", "salamanca"),
    "CME Group - futuros (CBOT)": ("manual", None),
    "FRED / FMI - preços globais": ("script", "fred"),
    "Banco de Portugal - câmbio EUR/USD": ("script", "bdp"),
    "Eurostat - índices de preços dos meios de produção (apri_pi_inq)": ("script", "inputs_index"),
    "Comissão Europeia (DG AGRI) - adubos": ("script", "fertiliser"),
    "Terre-net - mercados agrícolas": ("script", "terrenet"),
}
HOW_OLD = """var MzHow = {
  retalho: `Automática, às segundas-feiras`,
  script: `À mão, com update_market_quotes.py`,
  ficheiro: `À mão, ao regenerar o ficheiro de dados`
};"""
HOW_NEW = """var MzHow = {
  retalho: `Automática, às segundas-feiras`,
  script: `Automática, às terças-feiras (workflow «Fontes semanais»)`,
  ficheiro: `À mão, ao regenerar o ficheiro de dados`,
  manual: `À mão (a fonte não aceita acesso automático)`
};"""


def patch_rows(text: str) -> str:
    if text.count(HOW_OLD) != 1:
        raise SystemExit("não encontrei a tabela MzHow")
    text = text.replace(HOW_OLD, HOW_NEW)
    for src, (how, key) in ROW_HOW.items():
        start = text.find(f"S({{ src: `{src}`")
        if start < 0:
            raise SystemExit(f"linha da página de estado não encontrada: {src}")
        end = text.find("}),", start)
        row = text[start:end]
        if "how: `ficheiro`" not in row:
            raise SystemExit(f"linha sem how ficheiro: {src}")
        new = row.replace("how: `ficheiro`", f"how: `{how}`")
        if key:
            new = new.replace("got: e.metadata?.generated_at", f"got: e.metadata?.sources_updated?.{key} ?? e.metadata?.generated_at")
            new = new.replace("got: inp.index_updated", f"got: e.metadata?.sources_updated?.{key} ?? inp.index_updated")
        text = text[:start] + new + text[end:]
    return text


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    bundle = Path(sys.argv[1]).resolve()
    text = bundle.read_text(encoding="utf-8")
    for old, new, count in REPLACEMENTS:
        found = text.count(old)
        if found != count:
            raise SystemExit(f"esperava {count} ocorrência(s) e encontrei {found}: {old[:90]}...")
        text = text.replace(old, new)
    text = patch_rows(text)
    name = f"index-mz{hashlib.sha1(text.encode('utf-8')).hexdigest()[:8]}.js"
    target = bundle.with_name(name)
    target.write_text(text, encoding="utf-8")
    for html in (ROOT / "index.html", ROOT / "observatorio-maizoryza" / "index.html"):
        page = html.read_text(encoding="utf-8")
        if bundle.name not in page:
            raise SystemExit(f"{html} não refere {bundle.name}")
        html.write_text(page.replace(bundle.name, name), encoding="utf-8")
    print(f"Bundle novo: {target.name} (apagar {bundle.name})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
