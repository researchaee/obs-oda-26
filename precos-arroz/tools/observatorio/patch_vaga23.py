"""Vaga 23 (04/12/2026): ajustes da reunião com a Beatriz (ponto de situação de 04/12).

    python precos-arroz/tools/observatorio/patch_vaga23.py <raiz-do-repositório>

Aplicar depois de patch_vaga22.py, sobre o bundle publicado.

1. Índice dos painéis. Deixa de aparecer aberto no início de cada painel. Fica uma barra com o botão
   «Ver índice», que abre a lista dos gráficos por baixo. Ao escolher um gráfico a lista fecha.
   A mesma barra mostra «Relatório (n)» quando há gráficos no relatório.
2. Sai o botão flutuante «n gráficos no relatório» (substituído pelo botão da barra do índice).
3. Mudança de página pelo menu superior. A página abre no topo, com o título visível.
4. Painel de filtros. Fica por baixo do cabeçalho fixo (antes ficava cortado em cima ao fazer scroll).
   A altura do cabeçalho é medida no browser (variável --mz-head).
5. Relatório. Sai o botão «Ir para as Cotações». Sai a letra «R» do título da página.
6. PDF. Um gráfico por página. O primeiro gráfico fica na página do título. Cada gráfico é reduzido
   (zoom) quando não cabe na página. Os quadros mais largos do que a página (ex. variedades) encolhem
   para caber na largura. Antes o browser reduzia o PDF inteiro, e o primeiro gráfico podia saltar
   para a segunda página.
7. Word. Margens de 2 cm, um gráfico por página, imagens limitadas à altura da página (o primeiro
   gráfico cabe na página do título).
8. Página inicial. Sai o parágrafo «Produção, comércio, consumo e preços na Europa...». O texto de
   orientação fica com uma redação mais formal.
9. Página «Estado de atualização das fontes». Sai a letra «M» do título.
10. Cotações da Comissão Europeia. «Milled parboiled» passa a «Arroz vaporizado» (antes «Arroz estufado»),
    também na nota. Corrigido ao carregar os dados, por isso não depende do observatory-data.json.
"""
import hashlib
import re
import sys
from pathlib import Path

CSS = """
/* vaga 23 */
.dashboard-shell aside{top:calc(var(--mz-head,116px) + 14px);max-height:calc(100vh - var(--mz-head,116px) - 28px)}
.visual-card,#page-top{scroll-margin-top:calc(var(--mz-head,116px) + 16px)}
.mz-toc{padding:0}
.mz-toc-bar{display:flex;flex-wrap:wrap;align-items:center;gap:10px 16px;padding:10px 16px}
.mz-toc-toggle{display:inline-flex;align-items:center;gap:10px;border:1px solid var(--brand-green);background:#fff;color:var(--brand-deep);font-family:inherit;font-weight:700;font-size:14px;padding:8px 14px;cursor:pointer}
.mz-toc-toggle:hover,.mz-toc-toggle[aria-expanded=true]{background:var(--brand-green);color:#fff}
.mz-toc-toggle i{font-style:normal;transition:transform .15s}
.mz-toc-toggle[aria-expanded=true] i{transform:rotate(180deg)}
.mz-toc-count{color:var(--muted);font-size:13px}
.mz-toc-rep{margin-left:auto;border:1px solid var(--line);background:#fff;color:var(--brand-deep);font-weight:700;font-size:13px;padding:7px 12px;cursor:pointer}
.mz-toc-rep b{background:var(--brand-yellow);color:var(--ink);border-radius:20px;padding:1px 8px;margin-right:6px}
.mz-toc-list{border-top:1px solid var(--line);padding:12px 16px 16px}
.mz-toc-list .mz-toc-monitor{margin-top:12px}
.mz-rep-pill{display:none!important}
body.mz-printing .mz-noprint{display:none!important}
body.mz-printing .mz-report-doc{width:182mm;max-width:none;box-sizing:border-box;padding:0;border:0;margin:0 auto}
body.mz-printing .mz-rep-item{border-top:0;margin-top:0;padding-top:0}
body.mz-printing .mz-rep-body{overflow:hidden}
.mz-rep-body .mz-variety-table-wrap{overflow-x:auto!important;max-width:100%}
body.mz-printing .mz-rep-body .mz-variety-table-wrap{overflow:hidden!important}
body.mz-printing .mz-report-cover{margin-bottom:18px}
@media print{
  @page{size:A4;margin:14mm}
  body.mz-printing .mz-rep-item+.mz-rep-item{break-before:page;page-break-before:always}
}
"""

TOC_NEW = r'''function MzToc({ page, go }) {
  let [items, setItems] = (0, l.useState)([]);
  let [open, setOpen] = (0, l.useState)(!1);
  let rep = MzUseRep();
  (0, l.useEffect)(() => {
    let last = ``, timer = 0;
    let run = () => {
      let it = MzTocScan(), k = JSON.stringify(it);
      if (k !== last) { last = k; setItems(it); }
    };
    let main = document.querySelector(`.dashboard-main`);
    let obs = new MutationObserver(() => { clearTimeout(timer); timer = setTimeout(run, 120); });
    main && obs.observe(main, { childList: !0, subtree: !0, characterData: !0 });
    run();
    setOpen(!1);
    return () => { obs.disconnect(); clearTimeout(timer); };
  }, [page]);
  if (!items.length) return null;
  let showSrc = page === `prices`;
  let nav = go || MzGo.f;
  return (0, T.jsxs)(`nav`, {
    className: `mz-toc${open ? ` is-open` : ``}`,
    "aria-label": `Gráficos deste painel`,
    children: [
      (0, T.jsxs)(`div`, {
        className: `mz-toc-bar`,
        children: [
          (0, T.jsxs)(`button`, {
            type: `button`, className: `mz-toc-toggle`, "aria-expanded": open, onClick: () => setOpen(!open),
            children: [open ? `Fechar índice` : `Ver índice`, MzX(`i`, { "aria-hidden": `true` }, `▾`)]
          }),
          MzX(`span`, { className: `mz-toc-count` }, `${items.length} ${items.length === 1 ? `gráfico` : `gráficos`} neste painel${showSrc ? `, um quadro por fonte` : ``}`),
          rep.items.length
            ? (0, T.jsxs)(`button`, { type: `button`, className: `mz-toc-rep`, onClick: () => nav(`reports`), children: [MzX(`b`, {}, rep.items.length), `Ver relatório →`] })
            : null
        ]
      }),
      open
        ? (0, T.jsxs)(`div`, {
            className: `mz-toc-list`,
            children: [
              MzX(`ol`, {}, items.map((it) =>
                (0, T.jsx)(`li`, {
                  children: (0, T.jsxs)(`a`, {
                    href: `#${it.id}`,
                    onClick: (ev) => { ev.preventDefault(); setOpen(!1); setTimeout(() => document.getElementById(it.id)?.scrollIntoView({ behavior: `smooth`, block: `start` }), 30); },
                    children: [
                      MzX(`span`, { className: `mz-toc-num` }, it.num || `•`),
                      (0, T.jsxs)(`span`, {
                        className: `mz-toc-title`,
                        children: [it.title, showSrc && it.src.length ? MzX(`em`, {}, it.src.join(`, `)) : null]
                      })
                    ]
                  })
                }, it.id)
              )),
              MzX(`button`, { type: `button`, className: `mz-toc-monitor`, onClick: () => nav(`monitor`) }, `Periodicidade e estado de atualização das fontes →`)
            ]
          })
        : null
    ]
  });
}

'''

FIT_PRINT = r'''function MzFitPrint() {
  /* A4 com margens de 14 mm: 182 x 269 mm. Mede com o relatório já na largura da página. */
  let mm = 96 / 25.4, pageH = 269 * mm, out = [];
  let doc = document.querySelector(`.mz-report-doc`);
  if (!doc) return out;
  let cover = doc.querySelector(`.mz-report-cover`);
  let cw = doc.getBoundingClientRect().width;
  /* Quadros mais largos do que a página (ex. variedades com muitas colunas) encolhem para caber na largura. */
  doc.querySelectorAll(`.mz-rep-body table`).forEach((t) => {
    let w = t.scrollWidth;
    if (w > cw + 2) { t.style.zoom = String(Math.max(0.2, cw / w)); out.push(t); }
  });
  Array.from(doc.querySelectorAll(`.mz-rep-item`)).forEach((it, i) => {
    let avail = (i === 0 ? pageH - (cover ? cover.getBoundingClientRect().height + 18 : 0) : pageH) * 0.96;
    let h = it.getBoundingClientRect().height;
    if (h > avail && avail > 150) {
      let z = Math.max(0.3, avail / h);
      it.style.width = `${cw}px`;
      it.style.marginLeft = `auto`;
      it.style.marginRight = `auto`;
      it.style.zoom = String(z);
      out.push(it);
    }
  });
  return out;
}
function MzReports('''

REPLACEMENTS = [
    # 3. página abre no topo
    ("window.setTimeout(()=>document.getElementById(n??`page-top`)?.scrollIntoView({behavior:`smooth`,block:`start`}),40)",
     "window.setTimeout(()=>{let el=n&&document.getElementById(n);el?el.scrollIntoView({behavior:`smooth`,block:`start`}):window.scrollTo({top:0,behavior:`auto`})},40)"),
    # 2. sem botão flutuante
    ("(0,T.jsx)(MzRepPill,{page:i,go:Ve}),", ""),
    # 5. relatório
    (",\n              MzX(`button`, { type: `button`, className: `mz-btn-ghost`, onClick: () => go(`prices`) }, `Ir para as Cotações`)", ""),
    ("MzX(`div`, { className: `panel-index`, style: { color: `var(--brand-green)` } }, `R`),\n", ""),
    # 9. monitorização
    ("MzX(`div`, { className: `panel-index`, style: { color: `var(--brand-green)` } }, `M`),\n", ""),
    # 8. página inicial
    (",(0,T.jsx)(`p`,{children:`Produção, comércio, consumo e preços na Europa, a partir de fontes estatísticas oficiais. Cada valor traz a fonte, e o que é estimado pelo observatório aparece sempre assinalado como tal.`})", ""),
    ("`O observatório tem sete painéis. Os painéis 1 a 4 tratam só do arroz. Os painéis 5 a 7 juntam o arroz e outras culturas. Escolha um painel para o abrir. No início de cada painel está a lista dos gráficos, com ligação direta a cada um.`",
     "`O observatório está organizado em sete painéis. Os painéis 1 a 4 são dedicados ao arroz e os painéis 5 a 7 comparam o arroz com outras culturas. Em cada painel, o botão «Ver índice» apresenta a lista dos gráficos disponíveis.`"),
    # 10. arroz vaporizado
    (".then(e=>{t(e),s(e.metadata.trade_latest_year)})",
     ".then(e=>{MzFixLabels(e),t(e),s(e.metadata.trade_latest_year)})"),
    # 6. PDF
    ("    document.body.classList.add(`mz-printing`);\n    let done = () => { document.body.classList.remove(`mz-printing`); window.removeEventListener(`afterprint`, done); };",
     "    document.body.classList.add(`mz-printing`);\n    let fitted = MzFitPrint();\n    let done = () => { document.body.classList.remove(`mz-printing`); fitted.forEach((x) => { x.style.zoom = x.style.width = x.style.marginLeft = x.style.marginRight = ``; }); window.removeEventListener(`afterprint`, done); };"),
    ("function MzReports(", FIT_PRINT),
    # 7. Word
    ("function MzWordBody(item) {", "function MzWordBody(item, capH) {"),
    ("let w = Math.min(Number(c.getAttribute(`width`)) || 600, 640), h = Math.round(w * (Number(c.getAttribute(`data-h`)) || 400) / (Number(c.getAttribute(`width`)) || 600));",
     "let w = Math.min(Number(c.getAttribute(`width`)) || 600, 600), h = Math.round(w * (Number(c.getAttribute(`data-h`)) || 400) / (Number(c.getAttribute(`width`)) || 600));\n        capH && h > capH && (w = Math.round(w * capH / h), h = capH);"),
    ("<style>${MzWordCss}</style></head><body>`;",
     "<style>@page WordSection1{size:595.3pt 841.9pt;margin:56.7pt 56.7pt 56.7pt 56.7pt;mso-header-margin:28pt;mso-footer-margin:28pt}div.WordSection1{page:WordSection1}${MzWordCss}</style></head><body><div class=\"WordSection1\">`;"),
    ("items.forEach((it, i) => {\n    html += `<h2>",
     "items.forEach((it, i) => {\n    i > 0 && (html += `<br clear=\"all\" style=\"page-break-before:always\">`);\n    html += `<h2>"),
    ("html += MzWordBody(it);", "html += MzWordBody(it, i === 0 ? 420 : 720);"),
    ("html += `</body></html>`;", "html += `</div></body></html>`;"),
]

TAIL = r'''
function MzFixLabels(e) {
  let ec = e?.quotes?.ec_rice;
  if (!ec) return;
  ec.stages && ec.stages[`Milled parboiled`] && (ec.stages[`Milled parboiled`] = `Arroz vaporizado`);
  typeof ec.note === `string` && (ec.note = ec.note.replace(/branqueado e estufado/g, `branqueado e vaporizado`).replace(/[Ee]stufado/g, (m) => m[0] === `E` ? `Vaporizado` : `vaporizado`));
}
(() => {
  let seen = null, ro = null;
  let set = () => seen && document.documentElement.style.setProperty(`--mz-head`, `${Math.round(seen.getBoundingClientRect().height)}px`);
  let check = () => {
    let h = document.querySelector(`.site-header`);
    if (!h || h === seen) return;
    seen = h;
    ro && ro.disconnect();
    ro = new ResizeObserver(set);
    ro.observe(h);
    set();
  };
  new MutationObserver(check).observe(document.documentElement, { childList: !0, subtree: !0 });
  window.addEventListener(`resize`, set);
  check();
})();
'''


def sub(s, old, new):
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"esperava 1 ocorrência e encontrei {n}: {old[:90]}...")
    return s.replace(old, new)


def patch_js(s: str) -> str:
    i = s.find("function MzToc(")
    j = s.find("/* ---------- seleção múltipla (variedades) ---------- */", i)
    if i < 0 or j < 0:
        raise SystemExit("não encontrei o MzToc")
    s = s[:i] + TOC_NEW + s[j:]
    for old, new in REPLACEMENTS:
        s = sub(s, old, new)
    return s + TAIL


def nome_hash(conteudo, ext):
    return f"index-mz{hashlib.sha1(conteudo.encode('utf-8')).hexdigest()[:8]}.{ext}"


def main():
    raiz = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    site = raiz / "observatorio-maizoryza"
    idx = (site / "index.html").read_text(encoding="utf-8")
    js_antigo = re.search(r"assets/(index-[\w-]+\.js)", idx).group(1)
    css_antigo = re.search(r"assets/(index-[\w-]+\.css)", idx).group(1)
    js = (site / "assets" / js_antigo).read_text(encoding="utf-8")
    if "function MzToc(" not in js:
        raise SystemExit("Aplicar primeiro patch_vaga21.py.")
    if "function MzFitPrint(" in js:
        raise SystemExit("O bundle já tem a vaga 23 aplicada.")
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
