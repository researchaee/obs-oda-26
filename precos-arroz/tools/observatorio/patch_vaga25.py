"""Vaga 25 (14/12/2026): saem do observatório as fontes que não se podem atualizar automaticamente.

    python precos-arroz/tools/observatorio/patch_vaga25.py <raiz-do-repositório>

Aplicar depois de patch_vaga24.py, sobre o bundle publicado. Pode correr outra vez (por exemplo depois de
um git pull com uma recolha nova): o bundle já alterado fica como está e só os dados são limpos de novo.

Fontes retiradas (nenhuma tem acesso automático gratuito e estável e todas publicam pelo menos
uma vez por semana, por isso a atualização à mão não é viável):
  - CME Group, futuros de Chicago (Painel 5). O CME só vende acesso automático (CME DataMine).
  - Lonja de Salamanca (Painel 5). O portal de dados abertos e a página da lonja recusam programas (403).
  - Intermarché e El Corte Inglés (Painel 4). As lojas online recusam a recolha automática (403),
    no GitHub e no PC.

O que muda:
  1. Bundle: os quadros de Salamanca e do CME deixam de ter dados, as linhas destas fontes saem da
     página de estado e os textos que as referiam são corrigidos. O retalho deixa de falar no Intermarché.
     A área por variedade (IFAP, Ente Nazionale Risi, RAIF) fica, com atualização à mão uma vez por
     campanha; na página de estado aparece como «À mão».
  2. observatory-data.json: saem quotes.salamanca, quotes.cme, history.cme, as datas de recolha de
     Salamanca e do CME e as entradas destas fontes no inventário. O retalho é refeito só com Continente, Pingo Doce e Auchan.
  3. precos-arroz/data: latest.json e historico_precos_arroz.csv sem Intermarché e El Corte Inglés.
     Os CSV de cada recolha (precos_arroz_AAAA-MM-DD.csv) ficam como estão, como arquivo.
  4. precos-arroz/index.html refeito com o template novo.
"""
import csv
import hashlib
import io
import json
import subprocess
import sys
from pathlib import Path

RETIRADAS = {"Intermarché", "El Corte Inglés"}
FONTES_FORA = {
    "Lonja de Salamanca",
    "CME Group",
    "Intermarché — loja online",
    "El Corte Inglés — loja online",
}

LINHAS_MONITOR = [
    "S({ src: `Lonja de Salamanca`",
    "S({ src: `CME Group - futuros (CBOT)`",
]

REPLACEMENTS = [
    # Painel 1: área por variedade com atualização à mão
    ("how: `ficheiro`, url: cc.metadata?.ifap_source_url", "how: `campanha`, url: cc.metadata?.ifap_source_url"),
    ("  manual: `À mão (a fonte não aceita acesso automático)`",
     "  manual: `À mão (a fonte não aceita acesso automático)`,\n  campanha: `À mão, uma vez por campanha (a fonte só publica em PDF ou em consultas interativas)`"),
    # Painel 5
    ("`Mercados mundiais (CME, FRED/FMI)`", "`Mercados mundiais (FRED/FMI)`"),
    # Painel 4: sem Intermarché nem El Corte Inglés
    (",[`Intermarché`,[`intermarch`]],[`El Corte Inglés`,[`corte ingl`]]]", "]"),
    (" No Intermarché, o preço é a mediana entre as lojas com loja online.", ""),
    (",p.promo?`sim`:``,p.nl??null,p.mn??null,p.mx??null,p.url]", ",p.promo?`sim`:``,p.url]"),
    (",`Promoção`,`Lojas (Intermarché)`,`Preço mín. entre lojas (€)`,`Preço máx. entre lojas (€)`,`Ligação`]",
     ",`Promoção`,`Ligação`]"),
    (" Intermarché: mediana entre ${nl} lojas com loja online.`", "`"),
    (" No Intermarché, cada loja define os seus preços: mostra-se a mediana entre ${nl} lojas e, por baixo, o intervalo entre a loja mais barata e a mais cara.",
     ""),
    ("A coluna Todas junta os produtos das cinco cadeias.", "A coluna Todas junta os produtos das três cadeias."),
]

TEMPLATE = [
    ("Recolha das lojas online de Continente, Pingo Doce, Auchan, Intermarché e El Corte Inglés, na categoria de arroz de cada site.",
     "Recolha automática semanal das lojas online de Continente, Pingo Doce e Auchan, na categoria de arroz de cada site. "
     "Intermarché e El Corte Inglés não aceitam recolha automática e ficam de fora."),
    ("      <li>Intermarché: cada loja é independente e define os seus preços. O preço mostrado é a mediana entre as lojas com loja online; o intervalo por baixo vai da loja mais barata à mais cara.</li>\n",
     ""),
]


def troca(texto, velho, novo, onde):
    n = texto.count(velho)
    if n != 1:
        sys.exit(f"{onde}: esperava 1 ocorrência e há {n}: {velho[:90]}")
    return texto.replace(velho, novo)


def corta(texto, inicio, fim, onde, incluir_fim=True):
    i = texto.find(inicio)
    j = texto.find(fim, i)
    if i < 0 or j < 0 or texto.count(inicio) != 1:
        sys.exit(f"{onde}: não encontrei o bloco que começa em {inicio[:60]}")
    return texto[:i] + texto[j + (len(fim) if incluir_fim else 0):]


def nome_hash(conteudo, ext):
    return f"index-mz{hashlib.sha1(conteudo.encode('utf-8')).hexdigest()[:8]}.{ext}"


def bundle(raiz):
    assets = raiz / "observatorio-maizoryza" / "assets"
    html = raiz / "observatorio-maizoryza" / "index.html"
    pagina = html.read_bytes().decode("utf-8")
    js_antigo = pagina.split("./assets/")[2].split('"')[0]
    js = (assets / js_antigo).read_bytes().decode("utf-8")
    if "S({ src: `Lonja de Salamanca`" not in js:
        print(f"bundle: {js_antigo} já tem a vaga 25, fica como está")
        return

    linhas = js.split("\n")
    for marca in LINHAS_MONITOR:
        alvo = [k for k, l in enumerate(linhas) if l.lstrip().startswith(marca)]
        if len(alvo) != 1:
            sys.exit(f"monitor: esperava 1 linha para {marca}, há {len(alvo)}")
        del linhas[alvo[0]]
    js = "\n".join(linhas)
    for velho, novo in REPLACEMENTS:
        js = troca(js, velho, novo, "bundle")
    for resto in ("Intermarch", "Corte Ingl"):
        if resto in js:
            sys.exit(f"bundle: ainda há «{resto}»")

    js_novo = nome_hash(js, "js")
    (assets / js_novo).write_bytes(js.encode("utf-8"))
    for f in (html, raiz / "index.html"):
        t = f.read_bytes().decode("utf-8")
        if js_antigo in t:
            f.write_bytes(t.replace(js_antigo, js_novo).encode("utf-8"))
    print(f"bundle: {js_antigo} -> {js_novo} (apagar o antigo com git rm)")


def dados_retalho(raiz):
    pasta = raiz / "precos-arroz" / "data"
    sys.path.insert(0, str(raiz / "precos-arroz"))
    from scraper.stats import estatisticas

    latest = json.loads((pasta / "latest.json").read_text(encoding="utf-8"))
    latest["produtos"] = [p for p in latest["produtos"] if p["cadeia"] not in RETIRADAS]
    latest["cadeias"] = [c for c in latest["cadeias"] if c not in RETIRADAS]
    latest["erros"] = {k: v for k, v in (latest.get("erros") or {}).items()
                       if k not in ("intermarche", "elcorteingles")}
    latest["data"] = max(p["data"] for p in latest["produtos"])
    latest["estatisticas"] = estatisticas(latest["produtos"])
    (pasta / "latest.json").write_text(json.dumps(latest, ensure_ascii=False, indent=1), encoding="utf-8")

    hist = pasta / "historico_precos_arroz.csv"
    texto = hist.read_bytes().decode("utf-8")
    fim = "\r\n" if "\r\n" in texto else "\n"
    leitor = csv.DictReader(io.StringIO(texto, newline=""))
    linhas = [r for r in leitor if r["cadeia"] not in RETIRADAS]
    saida = io.StringIO(newline="")
    w = csv.DictWriter(saida, fieldnames=leitor.fieldnames, lineterminator=fim)
    w.writeheader()
    w.writerows(linhas)
    hist.write_bytes(saida.getvalue().encode("utf-8"))

    tpl = raiz / "precos-arroz" / "dashboard" / "template.html"
    t = tpl.read_bytes().decode("utf-8")
    for velho, novo in TEMPLATE:
        if "\r\n" in t:
            velho, novo = velho.replace("\n", "\r\n"), novo.replace("\n", "\r\n")
        if velho not in t and novo in t:
            continue  # já alterado
        t = troca(t, velho, novo, "template")
    tpl.write_bytes(t.encode("utf-8"))
    print(f"retalho: {len(latest['produtos'])} produtos em {', '.join(latest['cadeias'])}; "
          f"{len(linhas)} linhas no histórico")


def dados_observatorio(raiz):
    f = raiz / "observatorio-maizoryza" / "observatory-data.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    for chave in ("salamanca", "cme"):
        d["quotes"].pop(chave, None)
        d["metadata"].get("sources_updated", {}).pop(chave, None)
    d["history"].pop("cme", None)
    antes = len(d["sources"])
    d["sources"] = [s for s in d["sources"] if s.get("source") not in FONTES_FORA]
    f.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"observatory-data.json: {antes - len(d['sources'])} fontes retiradas do inventário")


def main():
    raiz = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    bundle(raiz)
    dados_retalho(raiz)
    dados_observatorio(raiz)
    # retalho no observatory-data.json e página da recolha, com os scripts de sempre
    subprocess.run([sys.executable, "-m", "tools.merge_into_observatory"], cwd=raiz / "precos-arroz", check=True)
    subprocess.run([sys.executable, "-m", "tools.build_dashboard"], cwd=raiz / "precos-arroz", check=True)


if __name__ == "__main__":
    main()
