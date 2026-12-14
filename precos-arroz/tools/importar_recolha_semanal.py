"""Integra a recolha semanal feita no browser (Intermarché, El Corte Inglés, Salamanca, CME) nos ficheiros do observatório.

Os ficheiros em bruto (intermarche.json, elcorteingles.json, salamanca.json, cme.json) ficam numa pasta;
os que faltarem são ignorados. Depois correr tools.merge_into_observatory e tools.build_dashboard.

Uso: python precos-arroz/tools/importar_recolha_semanal.py <raiz_repo> <pasta_raw> <AAAA-MM-DD>
"""
import json
import os
import sys
from datetime import date, datetime
from pathlib import Path

raiz, raw, hoje = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
sys.path.insert(0, str(raiz / "precos-arroz"))
sys.path.insert(0, str(raiz / "precos-arroz" / "tools" / "observatorio"))
os.chdir(raiz / "precos-arroz")

from scraper.common import Registo, classificar, peso_em_gramas, eur_kg_de_texto, euros  # noqa: E402
from scraper.run import gravar  # noqa: E402
import update_other_sources as uos  # noqa: E402

RAYON_PREPARADOS = {"10115", "11641", "11574"}
relatorio = []

# ------------------------------------------------------------------ retalho
regs, corridas = [], []
f = raw / "intermarche.json"
if f.exists():
    im = json.loads(f.read_text(encoding="utf-8"))
    for ean, nome, marca, peso, fam, n, med, mn, mx, item in im["rows"]:
        if str(fam) in {"10103", "10104", "10071"} or str(ean).startswith("2"):
            continue
        regs.append(Registo("Intermarché", str(item or ean), nome, marca or "", round(med, 2), peso or None,
                            ean=str(ean), n_lojas=n, preco_min_lojas=mn, preco_max_lojas=mx,
                            nota=f"Preço = mediana entre {n} lojas", preparado=str(fam) in RAYON_PREPARADOS))
    corridas.append("intermarche")
f = raw / "elcorteingles.json"
if f.exists():
    import re
    eci = json.loads(f.read_text(encoding="utf-8"))
    vistos = set()
    for r in eci["rows"]:
        href, txt = r["href"], r["text"]
        nome, marca = [x.strip() for x in txt.rsplit("  ", 1)] if "  " in txt.strip() else (txt.strip(), "")
        preco = euros(r["price"]) if r.get("price") else None
        m = re.search(r"B(\d+)", href)
        ident = m.group(1) if m else href
        if preco is None or ident in vistos:
            continue
        vistos.add(ident)
        regs.append(Registo("El Corte Inglés", ident, nome, marca, preco,
                            peso_em_gramas(r.get("sale") or "") or peso_em_gramas(href.replace("-", " ")),
                            eur_kg_de_texto(r.get("unit") or ""), euros(r["orig"]) if r.get("orig") else None,
                            bool(r.get("promo")),
                            url=href if href.startswith("http") else "https://www.elcorteingles.pt" + href))
    corridas.append("elcorteingles")
if corridas:
    ok = [x for x in (classificar(b) for b in regs) if x]
    feitas = {x.cadeia for x in ok}
    erros = {c: "nenhum produto recolhido no browser" for c, n in
             (("intermarche", "Intermarché"), ("elcorteingles", "El Corte Inglés")) if c in corridas and n not in feitas}
    gravar(ok, Path("data"), hoje, erros, corridas)
    from collections import Counter
    relatorio.append(f"Retalho: {dict(Counter(x.cadeia for x in ok))}, erros {erros}")

# ------------------------------------------------------------------ observatory-data.json
dados = raiz / "observatorio-maizoryza" / "observatory-data.json"
d = json.loads(dados.read_text(encoding="utf-8"))
dia = date.fromisoformat(hoje)

f = raw / "salamanca.json"
if f.exists():
    sal = json.loads(f.read_text(encoding="utf-8"))
    rows = [(str(a)[:10], str(b), str(c)) for a, b, c in sal["records"]]
    uos.salamanca_rows = lambda: (rows, "browser da app")
    relatorio.append("Salamanca: " + uos.update_salamanca(d, dia))

f = raw / "cme.json"
if f.exists():
    cme = d["quotes"]["cme"]
    meses = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
    chave = {(r["product"], r["trade_date"], r["contract"]) for r in cme["rows"]}
    antes = max(r["trade_date"] for r in cme["rows"])
    novos = 0

    def n(v):
        """'437'4' = 437 + 4/8 (cotação em oitavos do CBOT); '12,002' = 12002; 'UNCH' = 0."""
        t = str(v).replace(",", "").strip().rstrip("ABab")
        if t.upper() == "UNCH":
            return 0.0
        try:
            if "'" in t:
                inteiro, oitavos = t.split("'")
                neg = inteiro.startswith("-")
                val = abs(float(inteiro or 0)) + float(oitavos or 0) / 8
                return -val if neg else val
            return float(t)
        except ValueError:
            return None

    for day in json.loads(f.read_text(encoding="utf-8"))["days"]:
        prod = int(day["product"])
        fator = cme["products"][str(prod)]["factor"]
        for s in day["settlements"]:
            mes = str(s.get("month", "")).strip().upper()
            partes = mes.split()
            if len(partes) != 2 or partes[0] not in meses:
                continue
            ano = 2000 + int(partes[1])
            contrato = f"{partes[0]} {ano}"
            settle = n(s.get("settle"))
            if settle is None or (prod, day["trade_date"], contrato) in chave:
                continue
            cme["rows"].append({"product": prod, "trade_date": day["trade_date"], "contract": contrato,
                                "contract_key": f"{ano}-{meses[partes[0]]:02d}", "settle": settle,
                                "change": n(s.get("change")) or 0.0, "usd_t": round(settle * fator, 2),
                                "volume": int(n(s.get("volume")) or 0),
                                "open_interest": int(n(s.get("openInterest")) or 0)})
            chave.add((prod, day["trade_date"], contrato))
            novos += 1
    cme["rows"].sort(key=lambda r: (r["product"], r["trade_date"], r["contract_key"]))
    # histórico acumulado (como nas recolhas anteriores) e só as últimas cinco sessões no gráfico
    hist = d.setdefault("history", {}).setdefault("cme", [])
    visto = {(h["quote_date"], h["product"], h["contract"]) for h in hist}
    for r in cme["rows"]:
        nome = cme["products"][str(r["product"])]["name"]
        k = (r["trade_date"], nome, r["contract"])
        if k not in visto:
            hist.append({"captured": hoje, "quote_date": r["trade_date"], "product": nome,
                         "contract": r["contract"], "settle": r["settle"], "usd_t": r["usd_t"],
                         "open_interest": r["open_interest"]})
            visto.add(k)
    ultimas = sorted({r["trade_date"] for r in cme["rows"]})[-5:]
    cme["rows"] = [r for r in cme["rows"] if r["trade_date"] in ultimas]
    if novos:
        cme["retrieved"] = hoje
        uos.stamp(d, "cme", dia)
    relatorio.append(f"CME: {novos} linhas novas, última sessão {max(r['trade_date'] for r in cme['rows'])} (antes {antes})")

dados.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("\n".join(relatorio))
