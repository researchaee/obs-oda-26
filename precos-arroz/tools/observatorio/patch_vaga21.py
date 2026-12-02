"""Vaga 21 (02/12/2026): alterações da reunião presencial de 23/11/2026, passadas para o bundle.

    python precos-arroz/tools/observatorio/patch_vaga21.py <raiz-do-repositório>

Aplicar depois de patch_vaga20.py. Os componentes novos estão em mz_vaga21.js (ao lado deste ficheiro).

1. Página inicial em forma de índice. Os cartões ficam só com o número, o título e uma linha a dizer o
   que há no painel (saem os valores). Texto curto de orientação. Os painéis 1 a 4 («Arroz») ficam
   separados dos painéis 5 a 7 («Arroz e outras culturas»). Em baixo, ao lado do inventário das fontes,
   ficam os botões «Estado de atualização das fontes» e «Criar relatório».
2. No início de cada painel, por baixo do título, a lista dos gráficos com ligação direta a cada um
   (componente MzToc, lê os gráficos visíveis, por isso segue a renumeração das Cotações). Nas Cotações
   mostra também a fonte de cada quadro.
3. Página nova «Estado de atualização das fontes» (MzMonitor). Para cada fonte mostra a periodicidade com
   que publica, o último dado no observatório, há quantos dias, quando foi recolhido, como se atualiza e o
   estado (em dia, atenção, desatualizada, recolha falhou, série encerrada).
4. Painel 1, gráfico 04 (variedades): escolha de uma ou várias variedades (MzMultiPick), campanhas da mais
   recente para a mais antiga e unidade (ha) no título.
5. Painéis 1 e 7, preço ao produtor: nota a explicar que o Eurostat encerrou a série apri_ap_crpouta em
   2024 e que ainda não há série nova, por isso não existe 2025.
6. Cotações, quadro da Comissão Europeia (DG AGRI): coluna e filtro «Tipo de cotação» (importação,
   nacional, média nacional), filtros «Condição» e «Praça», colunas ordenáveis, cotações antigas a
   cinzento, título com o país.
7. Página nova «Relatório» (MzReports). Cada gráfico tem um botão «+ Relatório» que junta o gráfico com
   os filtros atuais. Na página escreve-se título, introdução e comentários, ordenam-se os gráficos e
   descarrega-se em PDF (impressão do browser) ou em Word (.doc, com as imagens dos gráficos).
"""
import hashlib
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent

CSS = """
/* vaga 21 */
.visual-card{scroll-margin-top:140px}
.mz-toc{margin:0 0 26px;border:1px solid var(--line);border-left:4px solid var(--brand-green);background:var(--card);padding:16px 20px}
.mz-toc-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 14px;margin-bottom:8px}
.mz-toc-head b{font:600 17px var(--display);color:var(--ink)}
.mz-toc-head small{color:var(--muted);font-size:13px}
.mz-toc ol{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:2px 22px}
.mz-toc li a{display:flex;align-items:flex-start;gap:10px;padding:6px 4px;color:var(--ink);text-decoration:none;border-radius:4px;font-size:14px;line-height:1.35}
.mz-toc li a:hover{background:#eef6f0}
.mz-toc-num{flex:none;min-width:30px;color:var(--brand-green);font:700 14px var(--display);text-align:center;border:1px solid currentColor;padding:1px 4px}
.mz-toc-title em{display:block;color:var(--muted);font-style:normal;font-size:12px}
.mz-toc-monitor{margin-top:10px;background:none;border:0;padding:0;color:var(--brand-deep);font-weight:700;font-size:13px;cursor:pointer;text-decoration:underline;text-underline-offset:3px}
@media (width<=760px){.mz-toc ol{grid-template-columns:1fr}}
.mz-head-plain{display:flex;flex-wrap:wrap;align-items:flex-start;justify-content:space-between;gap:12px}
.mz-rep-btn{border:1px solid var(--line);background:#fff;color:var(--brand-deep);font-weight:700;font-size:13px;padding:9px 12px;cursor:pointer;white-space:nowrap}
.mz-rep-btn:hover{border-color:var(--brand-green)}
.mz-rep-btn.is-ok{background:var(--brand-green);border-color:var(--brand-green);color:#fff}
.mz-rep-pill{position:fixed;right:22px;bottom:22px;z-index:120;border:0;background:var(--brand-deep);color:#fff;padding:12px 18px;font-weight:700;font-size:14px;cursor:pointer;box-shadow:0 10px 30px #0003;border-radius:30px}
.mz-rep-pill b{background:var(--brand-yellow);color:var(--ink);border-radius:20px;padding:1px 8px;margin-right:4px}
.mz-rep-pill i{font-style:normal;margin-left:4px}
.mz-multi{position:relative;display:inline-flex;align-items:center;gap:8px}
.mz-multi-btn{display:inline-flex;align-items:center;justify-content:space-between;gap:10px;min-width:190px;border:1px solid var(--line);background:#fff;padding:8px 10px;font:inherit;cursor:pointer;text-align:left}
.mz-multi-btn i{font-style:normal;color:var(--muted)}
.mz-multi-pop{position:absolute;top:100%;left:0;z-index:50;margin-top:4px;width:300px;max-width:80vw;background:#fff;border:1px solid var(--line);box-shadow:var(--shadow);padding:10px}
.mz-multi-pop input[type=search]{width:100%;box-sizing:border-box;border:1px solid var(--line);padding:7px 9px;font:inherit;margin-bottom:8px}
.mz-multi-actions{display:flex;justify-content:space-between;align-items:center;margin-bottom:6px}
.mz-multi-actions button{border:1px solid var(--line);background:#f4f5ef;padding:4px 10px;cursor:pointer;font-weight:700}
.mz-multi-actions small{color:var(--muted)}
.mz-multi-list{max-height:260px;overflow:auto;display:flex;flex-direction:column}
.mz-multi-list label{display:flex;align-items:center;gap:8px;padding:4px 2px;cursor:pointer;text-transform:none;letter-spacing:0;font-weight:400;color:var(--ink)}
.mz-quote-col-filters{display:flex;flex-wrap:wrap;align-items:center;gap:10px 18px;margin:4px 0 12px}
.mz-quote-col-filters small{color:var(--muted)}
.mz-kind{display:inline-block;padding:2px 8px;font-size:12px;font-weight:700;border-radius:20px;white-space:nowrap}
.mz-kind.is-imp{background:#fff1cc;color:#7a5600}
.mz-kind.is-nat{background:#e3f3e8;color:var(--brand-deep)}
.mz-kind.is-oth{background:#eeeeea;color:var(--muted)}
.mz-eu-quotes tr.mz-old td{color:#9a9a96}
.mz-page-wide{max-width:1280px;margin:0 auto;padding:30px 4vw 90px}
.mz-mon-kpis{display:flex;flex-wrap:wrap;gap:10px;margin:22px 0}
.mz-mon-kpi{display:flex;align-items:baseline;gap:10px;border:1px solid var(--line);background:#fff;padding:12px 16px;cursor:pointer;font:inherit}
.mz-mon-kpi b{font:600 26px var(--display)}
.mz-mon-kpi.active{outline:2px solid var(--brand-green)}
.mz-mon-kpi.is-ok b{color:var(--brand-green)}
.mz-mon-kpi.is-alert b{color:#b8442a}
.mz-mon-kpi.is-closed b{color:var(--muted)}
.mz-mon-table td{vertical-align:top}
.mz-mon-table a{color:var(--brand-deep);font-weight:600}
.mz-mon-badge{display:inline-flex;align-items:center;gap:6px;font-weight:700;font-size:13px;white-space:nowrap}
.mz-mon-badge i{width:10px;height:10px;border-radius:50%;background:currentColor}
.mz-mon-badge.is-ok{color:var(--brand-green)}
.mz-mon-badge.is-warn{color:#a37200}
.mz-mon-badge.is-alert{color:#b8442a}
.mz-mon-badge.is-closed{color:var(--muted)}
.mz-mon-why{display:block;color:var(--muted);font-size:12px;font-weight:400;margin-top:4px;line-height:1.4}
.mz-mon-table td:first-child{min-width:170px;max-width:240px}
.mz-mon-table td:nth-child(2){min-width:230px}
.mz-home-launcher{max-width:1680px;margin:0 auto;padding:0 5vw 50px}
.mz-home-guide{max-width:880px;font-size:18px;line-height:1.6;color:var(--deep);margin:0 0 26px}
.mz-home-group{font:600 15px var(--display);letter-spacing:.14em;text-transform:uppercase;color:var(--muted);margin:26px 0 12px}
.mz-home-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}
.mz-home-grid.is-three{grid-template-columns:repeat(3,minmax(0,1fr))}
.panel-card.mz-home-card{min-height:200px;border:1px solid var(--line)}
.panel-card.mz-home-card p{margin-top:4px}
.panel-card.mz-home-card h2{margin-top:18px}
.panel-card.mz-home-card p{font-size:15px}
@media (width<=1100px){.mz-home-grid,.mz-home-grid.is-three{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (width<=640px){.mz-home-grid,.mz-home-grid.is-three{grid-template-columns:1fr}}
.mz-home-tools{display:flex;flex-wrap:wrap;justify-content:center;gap:14px;padding:34px 4vw}
.mz-home-tools .excel-download{width:auto;min-width:0;flex:0 1 auto;gap:12px}
.mz-home-tools .excel-download em{font-style:normal;font-size:12px;font-weight:700;padding:2px 8px;border-radius:20px;margin-left:4px}
.mz-home-tools em.is-bad{background:#fbe3dc;color:#b8442a}
.mz-home-tools em.is-ok{background:#e3f3e8;color:var(--brand-deep)}
.mz-reports .panel-heading{margin-bottom:10px}
.mz-rep-ui{background:#fff;border:1px solid var(--line);padding:22px;display:grid;gap:14px;margin-bottom:26px}
.mz-rep-ui p{margin:0;color:var(--deep);line-height:1.6}
.mz-rep-ui label{display:grid;gap:6px;font-weight:700;font-size:13px}
.mz-rep-ui input,.mz-rep-ui textarea,.mz-rep-note-in{font:inherit;font-weight:400;border:1px solid var(--line);padding:9px 11px;width:100%;box-sizing:border-box}
.mz-rep-ui small{color:var(--muted)}
.mz-rep-actions{display:flex;flex-wrap:wrap;gap:10px}
.mz-btn-main{background:var(--brand-deep);color:#fff;border:0;padding:11px 18px;font-weight:700;cursor:pointer}
.mz-btn-main:disabled{opacity:.45;cursor:default}
.mz-btn-ghost{background:#fff;color:var(--brand-deep);border:1px solid var(--line);padding:10px 16px;font-weight:700;cursor:pointer;margin-top:10px}
.mz-report-doc{background:#fff;border:1px solid var(--line);padding:40px clamp(18px,4vw,56px)}
.mz-report-cover img{width:190px;height:auto}
.mz-report-cover h1{font:500 34px/1.15 var(--display);margin:18px 0 6px}
.mz-report-date{color:var(--muted);margin:0 0 14px}
.mz-report-intro p{font-size:16px;line-height:1.6}
.mz-rep-item{border-top:1px solid var(--line);padding-top:22px;margin-top:26px;break-inside:avoid}
.mz-rep-bar{display:flex;gap:8px;align-items:center;justify-content:flex-end;color:var(--muted);font-size:13px}
.mz-rep-bar span{margin-right:auto}
.mz-rep-bar button{border:1px solid var(--line);background:#fff;padding:4px 10px;cursor:pointer}
.mz-rep-title{font:500 22px/1.25 var(--display);margin:8px 0 4px}
.mz-rep-meta{color:var(--muted);font-size:13px;margin:0 0 12px}
.mz-rep-body .visual-head,.mz-rep-body .mz-head-filters button:not(.active):not([aria-pressed=true]){display:none}
.mz-rep-body *{max-height:none!important;overflow:visible!important}
.mz-rep-body button{pointer-events:none}
.mz-rep-body img.mz-rep-img{max-width:100%;height:auto;display:block;margin:0 auto}
.mz-rep-sel{font-weight:700}
.mz-rep-body .mz-sort-ico{display:none}
.mz-rep-note-in{margin-top:12px}
.mz-rep-note{border-left:4px solid var(--brand-yellow);padding:4px 14px;margin-top:12px;background:#fffaf0}
.mz-rep-note p{margin:4px 0}
@media print{
  body.mz-printing .site-header,body.mz-printing .mz-noprint,body.mz-printing .mz-rep-pill,body.mz-printing .home-footer{display:none!important}
  body.mz-printing .mz-page-wide{padding:0;max-width:none}
  body.mz-printing .mz-report-doc{border:0;padding:0}
  body.mz-printing .mz-rep-item{break-inside:avoid;page-break-inside:avoid}
  body.mz-printing .mz-rep-item+.mz-rep-item{break-before:auto}
  body.mz-printing{background:#fff}
}
"""


def sub(s, antigo, novo, nome, n=1):
    c = s.count(antigo)
    if c != n:
        raise SystemExit(f"[{nome}] esperava {n} ocorrência(s), encontrei {c}.")
    return s.replace(antigo, novo)


def corta(s, inicio, fim, novo, nome):
    """Substitui o texto entre `inicio` (incluído) e `fim` (excluído)."""
    if s.count(inicio) != 1:
        raise SystemExit(f"[{nome}] início não encontrado ou repetido.")
    i = s.index(inicio)
    j = s.index(fim, i)
    return s[:i] + novo + s[j:]


def patch_js(s: str) -> str:
    novo = (AQUI / "mz_vaga21.js").read_text(encoding="utf-8")
    # o quadro DG AGRI antigo fica com outro nome; o novo vem em mz_vaga21.js
    s = sub(s, "function MzMarketQuotes({ records, country, crop: extCrop }) {",
            "function MzMarketQuotesV20({ records, country, crop: extCrop }) {", "quadro DG AGRI")
    s = sub(s, "function MzCropPick(", novo + "\nvar MzGo={f:null};\nfunction MzCropPick(", "componentes")

    # 7: botão «+ Relatório» em todos os cabeçalhos de gráfico
    s = sub(s, 'if(!a.length)return(0,T.jsx)(`div`,{className:"visual-head",children:c});',
            'if(!a.length)return(0,T.jsxs)(`div`,{className:"visual-head mz-head-plain",children:[c,(0,T.jsx)(MzRepBtn,{},`mz-rep`)]});',
            "cabeçalho sem ações")
    s = sub(s, "tw=tl.length?(0,T.jsx)(`div`,{className:`mz-head-tools`,children:tl}):null",
            "tw=(0,T.jsx)(`div`,{className:`mz-head-tools`,children:[...tl,(0,T.jsx)(MzRepBtn,{},`mz-rep`)]})",
            "cabeçalho com ações")

    # 2: índice de gráficos por baixo do título de cada painel
    s = sub(s, "function pe({page:e,children:t}){let n=oe[e];",
            "function pe(p){return(0,T.jsxs)(T.Fragment,{children:[(0,T.jsx)(MzPeV20,p),(0,T.jsx)(MzToc,{page:p.page,go:MzGo.f},`toc-${p.page}`)]})}"
            "function MzPeV20({page:e,children:t}){let n=oe[e];", "título do painel")

    # 1: página inicial
    s = corta(s, "(0,T.jsx)(`section`,{className:`panel-launcher`", ",(0,T.jsx)(`section`,{className:`home-assistant`",
              "(0,T.jsx)(MzHomeLauncher,{go:Ve})", "cartões da página inicial")
    s = corta(s, "(0,T.jsx)(`section`,{className:`home-lower`,children:(0,T.jsx)(`div`,{className:`source-overview`",
              "]})},Lt=()=>{", "(0,T.jsx)(MzHomeLower,{data:e,go:Ve,download:Je})", "fundo da página inicial")

    # 3 e 7: páginas novas e botão flutuante do relatório
    s = sub(s, ",Kt=[`home`,`production`", ",MzGoSet=(MzGo.f=Ve),Kt=[`home`,`production`", "navegação")
    s = sub(s, "i===`home`?It():(0,T.jsxs)(`div`,{className:`dashboard-shell`,id:`page-top`",
            "i===`home`?It():i===`monitor`||i===`reports`?(0,T.jsx)(`div`,{className:`mz-page-wide`,id:`page-top`,"
            "children:i===`monitor`?(0,T.jsx)(MzMonitor,{data:e,go:Ve}):(0,T.jsx)(MzReports,{go:Ve})}):"
            "(0,T.jsxs)(`div`,{className:`dashboard-shell`,id:`page-top`", "páginas novas")
    s = sub(s, "i===`home`&&(0,T.jsxs)(`footer`,{className:`home-footer`",
            "(0,T.jsx)(MzRepPill,{page:i,go:Ve}),i===`home`&&(0,T.jsxs)(`footer`,{className:`home-footer`", "botão do relatório")

    s = sub(s, "(0,T.jsx)(MzMarketQuotes,{records:t,country:Ee,crop:MzQC})",
            "(0,T.jsx)(MzMarketQuotes,{records:t,country:Ee,crop:MzQC,num:ye(`dgagri`)})", "número do quadro DG AGRI")

    # 4: variedades
    s = sub(s, "let MzQ=q!=null&&k.some(t=>t.name===q)?q:null,MzKs=MzQ==null?k:k.filter(t=>t.name===MzQ),"
               "MzAs=Array.from(new Set(MzKs.flatMap(t=>t.points.map(t=>t.x)))).sort((t,n)=>t-n);",
            "let MzQ=Array.isArray(q)?q.filter(n=>k.some(t=>t.name===n)):[],MzKs=MzQ.length?k.filter(t=>MzQ.includes(t.name)):k,"
            "MzAs=Array.from(new Set(MzKs.flatMap(t=>t.points.map(t=>t.x)))).sort((t,n)=>n-t);", "variedades escolhidas")
    s = sub(s, "(0,T.jsxs)(`label`,{className:`inline-select`,children:[`Variedade`,(0,T.jsx)(`select`,{value:MzQ??``,"
               "onChange:ev=>MzSetV(ev.target.value||null),children:[(0,T.jsx)(`option`,{value:``,children:`Todas`},`__todas`),"
               "...k.map(t=>(0,T.jsx)(`option`,{value:t.name,children:t.name},t.name))]})]})",
            "(0,T.jsx)(MzMultiPick,{label:`Variedade`,options:k.map(t=>t.name),value:MzQ,onChange:v=>MzSetV(v.length?v:null)})",
            "lista de variedades")
    s = sub(s, ":`Área de arroz por variedade em ${e.crop_comparison.rice_varieties.countries[x]}`",
            ":`Área de arroz por variedade (ha) em ${e.crop_comparison.rice_varieties.countries[x]}`", "título das variedades")

    # 5: série do preço ao produtor encerrada em 2024
    nota = ("(0,T.jsx)(`p`,{className:`visual-method`,children:`O Eurostat encerrou esta série em 2024. O conjunto "
            "apri_ap_crpouta tem agora o período 2000-2024 no nome e não é atualizado desde 15/05/2025. Ainda não existe "
            "série nova de preços de venda na produção, por isso não há valores de 2025.`}),")
    s = sub(s, "(0,T.jsx)(B,{links:[{label:`Eurostat — preço ao produtor do arroz",
            nota + "(0,T.jsx)(B,{links:[{label:`Eurostat — preço ao produtor do arroz", "nota do preço ao produtor (painel 1)")
    s = sub(s, "(0,T.jsx)(B,{href:e.crop_comparison.producer_prices.metadata.source_url,children:`Eurostat — preços na produção (apri_ap_crpouta)`})",
            nota + "(0,T.jsx)(B,{href:e.crop_comparison.producer_prices.metadata.source_url,children:`Eurostat — preços na produção (apri_ap_crpouta)`})",
            "nota do preço ao produtor (painel 7)")
    return s


def nome_hash(conteudo, ext):
    return f"index-mz{hashlib.sha256(conteudo.encode()).hexdigest()[:8]}.{ext}"


def main():
    raiz = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    site = raiz / "observatorio-maizoryza"
    idx = (site / "index.html").read_text(encoding="utf-8")
    js_antigo = re.search(r"assets/(index-[\w-]+\.js)", idx).group(1)
    css_antigo = re.search(r"assets/(index-[\w-]+\.css)", idx).group(1)
    js = (site / "assets" / js_antigo).read_text(encoding="utf-8")
    if "function MzHead(" not in js:
        raise SystemExit("Aplicar primeiro patch_vaga20.py.")
    if "function MzToc(" in js:
        raise SystemExit("O bundle já tem a vaga 21 aplicada.")
    js = patch_js(js)
    css = (site / "assets" / css_antigo).read_text(encoding="utf-8") + CSS
    js_novo, css_novo = nome_hash(js, "js"), nome_hash(css, "css")
    (site / "assets" / js_novo).write_text(js, encoding="utf-8", newline="\n")
    (site / "assets" / css_novo).write_text(css, encoding="utf-8", newline="\n")
    for f in (site / "index.html", raiz / "index.html"):
        html = f.read_text(encoding="utf-8")
        if js_antigo not in html or css_antigo not in html:
            raise SystemExit(f"{f} não aponta para o bundle esperado.")
        f.write_text(html.replace(js_antigo, js_novo).replace(css_antigo, css_novo), encoding="utf-8")
    print(f"JS {js_antigo} -> {js_novo}\nCSS {css_antigo} -> {css_novo}")


if __name__ == "__main__":
    main()
