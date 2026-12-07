"""Vaga 24 (07/12/2026): ajustes pedidos pelo Lourenço depois da vaga 23.

    python precos-arroz/tools/observatorio/patch_vaga24.py <raiz-do-repositório>

Aplicar depois de patch_vaga23.py, sobre o bundle publicado.

1. Painéis. Sai do índice de cada painel a ligação «Periodicidade e estado de atualização das fontes».
   A página de estado das fontes continua acessível pela página inicial.
2. Arroz estufado passa a arroz vaporizado em todo o observatório:
   - categoria do retalho «Vaporizado / Estufado» passa a «Vaporizado» (bundle, observatory-data.json,
     dados da recolha em precos-arroz/data, página precos-arroz/index.html);
   - cotações DG AGRI «Milled parboiled» = «Arroz vaporizado» também no observatory-data.json.
   Os nomes dos produtos nas lojas (ex. «Arroz Vaporizado Estufado Caçarola») não mudam, porque são
   o nome com que o produto é vendido. A palavra «estufado» continua a classificar produtos.
   Ao carregar os dados, MzFixLabels faz a mesma troca, para o caso de um ficheiro antigo.
3. Página inicial. Texto de orientação em dois parágrafos.
4. Painel 1. A nota sobre o arroz em casca (paddy) passa a botão de informação ao lado da linha
   «Arroz em casca (paddy)» do cabeçalho. Sai a barra que aparecia por baixo do índice.
5. Painel 1, gráfico 05. A nota «O que mede o preço ao produtor» abre para baixo, por cima do gráfico.
6. Painel 4. Na linha das fontes de cada gráfico, uma ligação discreta «Preços por produto ↗» para a
   página da recolha (precos-arroz/), onde cada produto tem ligação à página da loja.
"""
import hashlib
import re
import sys
from pathlib import Path

CSS = """
/* vaga 24 */
.mz-home-guide:has(+ .mz-home-guide){margin-bottom:12px}
.panel-heading .eyebrow .info-wrap{margin-left:8px;vertical-align:-4px}
.panel-heading .eyebrow .info-tooltip{top:calc(100% + 10px);bottom:auto;left:-8px;right:auto;width:340px;font-weight:400;letter-spacing:0;text-transform:none;color:#fff;font-size:14px;white-space:normal;overflow-wrap:normal}
#production-producer-prices .mz-head .info-tooltip{top:calc(100% + 10px);bottom:auto;width:min(520px,80vw);max-height:none}
.chart-source .mz-src-retail{margin-left:auto;font-weight:400;font-size:12px;color:var(--muted);text-decoration:none;border-bottom:1px dotted var(--line);white-space:nowrap}
.chart-source .mz-src-retail:hover{color:var(--brand-green);border-bottom-color:var(--brand-green)}
@media print{.chart-source .mz-src-retail{display:none}}
body.mz-printing .chart-source .mz-src-retail{display:none}
"""

PADDY = ("Os valores deste painel referem-se a arroz em casca (paddy), o grão tal como sai do campo, "
         "antes de descascar. É a designação da série Eurostat apro_cpsh1, cultura C2000. "
         "Não é comparável com arroz descascado ou branqueado sem aplicar um fator de conversão.")

REPLACEMENTS = [
    # 1. sem ligação ao estado das fontes no índice dos painéis
    (",\n              MzX(`button`, { type: `button`, className: `mz-toc-monitor`, onClick: () => nav(`monitor`) }, `Periodicidade e estado de atualização das fontes →`)", ""),
    # 2. categoria do retalho
    ("[`Vaporizado / Estufado`,[`vaporizad`,`estufad`]]", "[`Vaporizado`,[`vaporizad`,`estufad`]]"),
    # 3. página inicial
    ("MzX(`p`, { className: `mz-home-guide` }, `O observatório está organizado em sete painéis. Os painéis 1 a 4 são dedicados ao arroz e os painéis 5 a 7 comparam o arroz com outras culturas. Em cada painel, o botão «Ver índice» apresenta a lista dos gráficos disponíveis.`),",
     "MzX(`p`, { className: `mz-home-guide` }, `O observatório está organizado em sete painéis. Os painéis 1 a 4 apenas contêm dados sobre arroz. Os painéis 5 a 7 comparam o arroz com outras culturas.`),\n      MzX(`p`, { className: `mz-home-guide` }, `Em cada painel, o botão «Ver índice» apresenta a lista dos gráficos disponíveis.`),"),
    # 4. nota paddy no cabeçalho do painel 1
    ("(0,T.jsxs)(`p`,{className:`inline-warning`,children:[`Os valores deste painel referem-se a `,(0,T.jsx)(`b`,{children:`arroz em casca (paddy)`}),` — o grão tal como sai do campo. `,(0,T.jsx)(I,{label:`O que é arroz em casca (paddy)`,text:oe})]}),", ""),
    ("(0,T.jsx)(`span`,{className:`eyebrow`,children:n.kicker})",
     "(0,T.jsxs)(`span`,{className:`eyebrow`,children:[n.kicker,e===`production`?(0,T.jsx)(I,{label:`O que é arroz em casca (paddy)`,text:`" + PADDY + "`}):null]})"),
    # 6. linha das fontes com ligação extra
    ("function B({children:e,href:t,links:n}){", "function B({children:e,href:t,links:n,extra:MzEx}){"),
    ("i.map((e,t)=>(0,T.jsxs)(l.Fragment,{children:[t>0&&(0,T.jsx)(`i`,{className:`source-sep`,children:`-`}),e.items[0].href?(0,T.jsx)(`a`,{href:e.items[0].href,target:`_blank`,rel:`noreferrer`,title:e.items[0].label,children:e.name}):(0,T.jsx)(`b`,{children:e.name}),e.items.slice(1).map((t,n)=>t.href&&(0,T.jsx)(`a`,{className:`source-extra`,href:t.href,target:`_blank`,rel:`noreferrer`,title:t.label,\"aria-label\":`${e.name}: ${t.label}`,children:n+2},t.href))]},e.name))]})}",
     "i.map((e,t)=>(0,T.jsxs)(l.Fragment,{children:[t>0&&(0,T.jsx)(`i`,{className:`source-sep`,children:`-`}),e.items[0].href?(0,T.jsx)(`a`,{href:e.items[0].href,target:`_blank`,rel:`noreferrer`,title:e.items[0].label,children:e.name}):(0,T.jsx)(`b`,{children:e.name}),e.items.slice(1).map((t,n)=>t.href&&(0,T.jsx)(`a`,{className:`source-extra`,href:t.href,target:`_blank`,rel:`noreferrer`,title:t.label,\"aria-label\":`${e.name}: ${t.label}`,children:n+2},t.href))]},e.name)),MzEx??null]})}"),
]

# 6. as três linhas de fonte do painel do retalho
RETAIL_B = ("j(B,{links})", "j(B,{links,extra:MzRetailSrcLink()})", 3)

TAIL = r'''
function MzRetailSrcLink() {
  return (0, T.jsx)(`a`, {
    className: `mz-src-retail`,
    href: `../precos-arroz/`,
    target: `_blank`,
    rel: `noreferrer`,
    title: `Todos os produtos da última recolha, cada um com ligação à página da loja online`,
    children: `Preços por produto ↗`
  });
}
var MzFixLabelsV23 = MzFixLabels;
MzFixLabels = function (e) {
  MzFixLabelsV23(e);
  let ren = (t) => (t === `Vaporizado / Estufado` ? `Vaporizado` : t);
  Array.isArray(e?.retail?.types) && (e.retail.types = e.retail.types.map(ren));
  Array.isArray(e?.history?.retail) && e.history.retail.forEach((r) => { r && (r.type = ren(r.type)); });
};
'''


def sub(s, old, new, n_esperado=1):
    n = s.count(old)
    if n != n_esperado:
        raise SystemExit(f"esperava {n_esperado} ocorrência(s) e encontrei {n}: {old[:90]}...")
    return s.replace(old, new)


def patch_js(s: str) -> str:
    for old, new in REPLACEMENTS:
        s = sub(s, old, new)
    s = sub(s, *RETAIL_B)
    return s + TAIL


def renomear_dados(raiz: Path):
    """Troca a categoria e o rótulo DG AGRI nos ficheiros de dados (substituição de texto, sem reformatar)."""
    trocas = [
        ("Vaporizado / Estufado", "Vaporizado"),
        ('"Milled parboiled":"Arroz estufado"', '"Milled parboiled":"Arroz vaporizado"'),
        ('"Milled parboiled": "Arroz estufado"', '"Milled parboiled": "Arroz vaporizado"'),
        ("branqueado e estufado", "branqueado e vaporizado"),
    ]
    ficheiros = [raiz / "observatorio-maizoryza" / "observatory-data.json", raiz / "precos-arroz" / "index.html"]
    ficheiros += sorted((raiz / "precos-arroz" / "data").glob("*.csv"))
    ficheiros += [raiz / "precos-arroz" / "data" / "latest.json"]
    for f in ficheiros:
        if not f.exists():
            continue
        b = f.read_bytes()
        t = b.decode("utf-8")
        novo = t
        for a, c in trocas:
            novo = novo.replace(a, c)
        if novo != t:
            f.write_bytes(novo.encode("utf-8"))
            print(f"dados: {f.relative_to(raiz)}")


def nome_hash(conteudo, ext):
    return f"index-mz{hashlib.sha1(conteudo.encode('utf-8')).hexdigest()[:8]}.{ext}"


def main():
    raiz = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    site = raiz / "observatorio-maizoryza"
    idx = (site / "index.html").read_text(encoding="utf-8")
    js_antigo = re.search(r"assets/(index-[\w-]+\.js)", idx).group(1)
    css_antigo = re.search(r"assets/(index-[\w-]+\.css)", idx).group(1)
    js = (site / "assets" / js_antigo).read_text(encoding="utf-8")
    if "function MzFitPrint(" not in js:
        raise SystemExit("Aplicar primeiro patch_vaga23.py.")
    if "function MzRetailSrcLink(" in js:
        raise SystemExit("O bundle já tem a vaga 24 aplicada.")
    js = patch_js(js)
    css = (site / "assets" / css_antigo).read_text(encoding="utf-8") + CSS
    js_novo, css_novo = nome_hash(js, "js"), nome_hash(css, "css")
    (site / "assets" / js_novo).write_text(js, encoding="utf-8", newline="\n")
    (site / "assets" / css_novo).write_text(css, encoding="utf-8", newline="\n")
    for f in (site / "index.html", raiz / "index.html"):
        html = f.read_bytes().decode("utf-8")  # bytes: mantém os fins de linha (CRLF) do ficheiro
        if js_antigo not in html or css_antigo not in html:
            raise SystemExit(f"{f} não aponta para o bundle esperado.")
        f.write_bytes(html.replace(js_antigo, js_novo).replace(css_antigo, css_novo).encode("utf-8"))
    renomear_dados(raiz)
    print(f"JS {js_antigo} -> {js_novo}\nCSS {css_antigo} -> {css_novo}")


if __name__ == "__main__":
    main()
