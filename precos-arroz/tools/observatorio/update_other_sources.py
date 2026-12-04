"""Atualiza no observatory-data.json as fontes que não têm importador próprio.

Fontes tratadas (cada uma é independente: se uma falhar, as outras continuam):

  comext      Eurostat Comext DS-045409, comércio mensal (arroz, milho e girassol)
  fred        FRED / FMI, preços globais mensais (milho, arroz da Tailândia, óleo de girassol)
  bdp         Banco de Portugal, câmbio EUR/USD diário
  ec_rice     Comissão Europeia (DG AGRI), preços semanais do arroz por Estado-Membro
  fertiliser  Comissão Europeia (DG AGRI), preço europeu mensal dos adubos (N, P, K)
  inputs      Eurostat apri_pi_inq, índices trimestrais de preços dos meios de produção
  mapa        MAPA (Espanha), preços médios nacionais semanais
  salamanca   Lonja de Salamanca, cotações semanais (milho e girassol)
  cme         CME Group (CBOT), liquidações dos futuros de arroz, milho, trigo e óleo de soja
  terrenet    Terre-net, cotações do dia de adubos, GNR e grão em França
  ine         INE Portugal, balanço de aprovisionamento do arroz (consumo e autoaprovisionamento)

Ficam à mão, porque só existem em PDF ou em consultas interativas:
  área por variedade (IFAP, Ente Nazionale Risi, RAIF) e o boletim da Comissão em PDF do Ente Risi.

Uso, na raiz do repositório:
  python precos-arroz/tools/observatorio/update_other_sources.py              # todas
  python precos-arroz/tools/observatorio/update_other_sources.py fred bdp     # só algumas
  python precos-arroz/tools/observatorio/update_other_sources.py --listar     # mostra as fontes

Só são gravados valores publicados pelas fontes. Nada é estimado.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys
import traceback
import xml.etree.ElementTree as ET
import zipfile
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[3]
DATA_PATH = ROOT / "observatorio-maizoryza" / "observatory-data.json"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0 Safari/537.36 ObservatorioMaizoryza/1.0 (Consulai)"
)

# Com OBS_CACHE_DIR definido, as respostas são lidas de ficheiros nessa pasta (testes sem rede).
CACHE_DIR = os.environ.get("OBS_CACHE_DIR")
URLS_PEDIDOS: list[str] = []


# --------------------------------------------------------------------------- acesso à rede

def cache_name(url: str) -> str:
    return hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]


def fetch_bytes(url: str, headers: dict[str, str] | None = None) -> bytes:
    URLS_PEDIDOS.append(url)
    if CACHE_DIR:
        path = Path(CACHE_DIR) / cache_name(url)
        if not path.exists():
            raise RuntimeError(f"sem resposta guardada para {url}")
        return path.read_bytes()
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*", **(headers or {})})
    with urlopen(request, timeout=60) as response:
        return response.read()


def fetch_text(url: str, encoding: str = "utf-8", headers: dict[str, str] | None = None) -> str:
    return fetch_bytes(url, headers).decode(encoding)


def fetch_json(url: str, headers: dict[str, str] | None = None):
    return json.loads(fetch_text(url, headers=headers))


# --------------------------------------------------------------------------- utilitários

def num(value) -> float | None:
    """Converte texto numérico (vírgula ou ponto, com símbolos) em float."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(" ", "").replace(" ", "")
    text = re.sub(r"[^0-9,.\-+]", "", text)
    if not text or text in "-+.,":
        return None
    if "," in text and "." in text:
        text = text.replace(",", "") if text.rfind(".") > text.rfind(",") else text.replace(".", "").replace(",", ".")
    else:
        text = text.replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def jsonstat_rows(payload: dict) -> list[tuple[dict[str, str], float]]:
    """Desdobra um JSON-stat 2.0 (Eurostat) em pares (categorias, valor)."""
    ids = payload["id"]
    sizes = payload["size"]
    cats = []
    for dim in ids:
        index = payload["dimension"][dim]["category"]["index"]
        if isinstance(index, list):
            order = index
        else:
            order = [k for k, _ in sorted(index.items(), key=lambda item: item[1])]
        cats.append(order)
    values = payload.get("value", {})
    items = values.items() if isinstance(values, dict) else enumerate(values)
    rows = []
    for flat, value in items:
        if value is None:
            continue
        position = int(flat)
        coords = {}
        for dim, size, order in zip(reversed(ids), reversed(sizes), reversed(cats)):
            coords[dim] = order[position % size]
            position //= size
        rows.append((coords, float(value)))
    return rows


def month_end(year: int, month: int) -> date:
    nxt = date(year + (month == 12), month % 12 + 1, 1)
    return nxt - timedelta(days=1)


def add_history(data: dict, key: str, rows: list[dict], identity: tuple[str, ...]) -> int:
    history = data.setdefault("history", {}).setdefault(key, [])
    seen = {tuple(row.get(k) for k in identity) for row in history}
    added = 0
    for row in rows:
        ident = tuple(row.get(k) for k in identity)
        if ident in seen:
            continue
        history.append(row)
        seen.add(ident)
        added += 1
    return added


def stamp(data: dict, source: str, today: date) -> None:
    """Regista quando cada fonte foi atualizada por este script (não altera nada no site)."""
    data.setdefault("metadata", {}).setdefault("sources_updated", {})[source] = today.isoformat()


# --------------------------------------------------------------------------- Eurostat Comext

COMEXT_URL = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"
COMEXT_REPORTERS = {"AT": "AT", "BG": "BG", "EL": "GR", "ES": "ES", "FR": "FR", "HU": "HU", "IT": "IT",
                    "PT": "PT", "RO": "RO"}
RICE_CODES = ["1006", "100610", "100620", "100630", "100640"]
CROP_CODES = {"rice": "1006", "maize": "1005", "sunflower": "1206"}


def comext_query(reporters: list[str], partner: str, products: list[str], since: str) -> str:
    params = [("freq", "M")] + [("reporter", r) for r in reporters] + [("partner", partner)]
    params += [("product", p) for p in products] + [("flow", "1"), ("flow", "2")]
    params += [("indicators", "VALUE_IN_EUROS"), ("indicators", "QUANTITY_IN_100KG")]
    params += [("sinceTimePeriod", since)]
    return COMEXT_URL + "?" + urlencode(params)


def update_comext(data: dict, today: date) -> str:
    trade = data["trade"]
    cc = data["crop_comparison"]
    names = {row["geo"]: row["country"] for row in trade["monthly"]}
    latest = trade.get("monthly_latest") or "2023-07"
    y, m = int(latest[:4]), int(latest[5:7])
    # Volta 6 meses atrás: o Eurostat revê os meses recentes.
    m -= 6
    while m < 1:
        y, m = y - 1, m + 12
    since = f"{y:04d}-{m:02d}"
    products = sorted(set(RICE_CODES) | set(CROP_CODES.values()))
    to_geo = {v: k for k, v in COMEXT_REPORTERS.items()}
    to_geo["EU27_2020"] = "EU27_2020"

    cells: dict[tuple, dict[str, float]] = {}
    for reporters, partner in ((list(COMEXT_REPORTERS.values()), "WORLD"), (["EU27_2020"], "EXT_EU27_2020")):
        payload = fetch_json(comext_query(reporters, partner, products, since))
        for coords, value in jsonstat_rows(payload):
            key = (to_geo[coords["reporter"]], coords["time"], "M" if coords["flow"] == "1" else "X", coords["product"])
            cells.setdefault(key, {})[coords["indicators"]] = value
    if not cells:
        raise RuntimeError("o Comext não devolveu valores")

    def rec(geo, period, flow, value_eur, kg):
        return {"geo": geo, "country": names.get(geo, geo), "year": int(period[:4]), "month": int(period[5:7]),
                "flow": flow, "value_eur": int(round(value_eur, -3)), "net_weight_kg": int(round(kg, -3))}

    new_rice, new_crops = {}, {}
    for (geo, period, flow, product), ind in cells.items():
        if "VALUE_IN_EUROS" not in ind:
            continue
        value = ind["VALUE_IN_EUROS"]
        kg = ind.get("QUANTITY_IN_100KG", 0.0) * 100
        if product in RICE_CODES:
            row = rec(geo, period, flow, value, kg)
            row["cmd_code"] = product
            row = {k: row[k] for k in ("geo", "country", "year", "month", "flow", "cmd_code", "value_eur", "net_weight_kg")}
            new_rice[(geo, row["year"], row["month"], flow, product)] = row
        for crop, code in CROP_CODES.items():
            if product == code:
                row = rec(geo, period, flow, value, kg)
                row["crop"] = crop
                row = {k: row[k] for k in ("geo", "country", "year", "month", "crop", "flow", "value_eur", "net_weight_kg")}
                new_crops[(geo, row["year"], row["month"], crop, flow)] = row

    first = (int(since[:4]), int(since[5:7]))
    keep = [r for r in trade["monthly"] if (r["year"], r["month"]) < first]
    trade["monthly"] = sorted(keep + list(new_rice.values()),
                              key=lambda r: (r["geo"], r["year"], r["month"], r["flow"], r["cmd_code"]))
    keep = [r for r in cc["trade_monthly"] if (r["year"], r["month"]) < first]
    cc["trade_monthly"] = sorted(keep + list(new_crops.values()),
                                 key=lambda r: (r["geo"], r["year"], r["month"], r["crop"], r["flow"]))

    eu_months = sorted({(r["year"], r["month"]) for r in trade["monthly"]
                        if r["geo"] == "EU27_2020" and r["cmd_code"] == "1006"})
    newest = f"{eu_months[-1][0]:04d}-{eu_months[-1][1]:02d}"
    previous = trade.get("monthly_latest")
    trade["monthly_latest"] = newest
    data["metadata"]["trade_latest_month"] = newest
    stamp(data, "comext", today)
    return f"meses {since} a {newest} (antes {previous}); {len(new_rice)} linhas de arroz, {len(new_crops)} por cultura"


# --------------------------------------------------------------------------- FRED

FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"


def update_fred(data: dict, today: date) -> str:
    trading = data["crop_comparison"]["trading"]
    previous = max(row["date"] for row in trading["observations"])
    observations = []
    for crop, info in trading["series"].items():
        text = fetch_text(FRED_CSV.format(info["series_id"]))
        reader = csv.reader(io.StringIO(text))
        header = next(reader)
        if len(header) < 2 or header[1] != info["series_id"]:
            raise RuntimeError(f"cabeçalho inesperado no FRED: {header}")
        count = 0
        for day, value in reader:
            if value in ("", "."):
                continue
            observations.append({"crop": crop, "series_id": info["series_id"], "date": day,
                                 "value_usd_t": round(float(value), 6)})
            count += 1
        if count < 12:
            raise RuntimeError(f"série {info['series_id']} com poucos valores ({count})")
    observations.sort(key=lambda r: (r["date"], r["crop"]))
    trading["observations"] = observations
    stamp(data, "fred", today)
    newest = max(row["date"] for row in observations)
    return f"{len(observations)} observações, último mês {newest[:7]} (antes {previous[:7]})"


# --------------------------------------------------------------------------- Banco de Portugal

def update_bdp(data: dict, today: date) -> str:
    rate = data["metadata"]["exchange_rate"]
    since = (today - timedelta(days=21)).isoformat()
    url = (f"https://bpstat.bportugal.pt/data/v1/domains/29/datasets/23e0cdd56bddb4ad3016a9c3ad63a539/"
           f"?lang=PT&series_ids={rate['series_id']}&obs_since={since}")
    payload = fetch_json(url)
    dates = payload["dimension"]["reference_date"]["category"]["index"]
    values = payload["value"]
    pairs = [(d, v) for d, v in zip(dates, values) if v is not None]
    if not pairs:
        raise RuntimeError("o BPstat não devolveu cotações")
    day, value = pairs[-1]
    previous = rate.get("date")
    rate.update({"date": day, "eur_usd": float(value), "usd_eur": 1 / float(value),
                 "updated_at": payload.get("extension", {}).get("obs_updated_at", rate.get("updated_at"))})
    stamp(data, "bdp", today)
    return f"1 EUR = {value} USD em {day} (antes {previous})"


# --------------------------------------------------------------------------- DG AGRI arroz

def update_ec_rice(data: dict, today: date) -> str:
    ec = data["quotes"]["ec_rice"]
    rows = ec["rows"]
    geos = sorted({r[0] for r in rows})
    last = max(r[1] for r in rows)
    start = date.fromisoformat(last) - timedelta(weeks=12)  # os países comunicam com atraso
    payload = fetch_json(f"https://api.tech.ec.europa.eu/agrifood/api/rice/prices?beginDate={start:%d/%m/%Y}")
    fresh = {}
    for item in payload:
        if item.get("memberStateCode") not in geos or item.get("variety") not in ("Avg", "Average"):
            continue
        day = datetime.strptime(item["beginDate"], "%d/%m/%Y").date().isoformat()
        price = num(item.get("price"))
        if price is None:
            continue
        fresh[(item["memberStateCode"], day, item["stage"], item["type"])] = round(price, 2)
    if not fresh:
        raise RuntimeError("a API do arroz não devolveu preços")
    by_key = {(r[0], r[1], r[2], r[3]): r[4] for r in rows}
    before = len(by_key)
    by_key.update(fresh)
    ec["rows"] = [list(k) + [v] for k, v in sorted(by_key.items(), key=lambda kv: (kv[0][1], kv[0][0], kv[0][2], kv[0][3]))]
    ec["retrieved"] = today.isoformat()
    stamp(data, "ec_rice", today)
    newest = max(k[1] for k in by_key)
    return f"{len(by_key) - before} preços novos, última semana {newest} (antes {last})"


# --------------------------------------------------------------------------- DG AGRI adubos

MONTHS_EN = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}


def update_fertiliser(data: dict, today: date) -> str:
    fert = data["inputs"]["fertiliser_eu"]
    payload = fetch_json("https://api.tech.ec.europa.eu/agrifood/api/fertiliser/prices?memberStateCodes=PT")
    by_month: dict[str, dict] = {r["date"]: dict(r) for r in fert["rows"]}
    previous = fert["rows"][-1]["date"]
    for item in payload:
        month = MONTHS_EN.get(str(item.get("month", ""))[:3])
        nutrient = str(item.get("product", ""))[:1].lower()
        if not month or nutrient not in ("n", "p", "k") or item.get("price") is None:
            continue
        key = f"{int(item['year']):04d}-{month:02d}"
        by_month.setdefault(key, {"date": key})[nutrient] = round(float(item["price"]), 2)
    rows = [by_month[k] for k in sorted(by_month) if all(n in by_month[k] for n in ("k", "n", "p"))]
    fert["rows"] = [{"date": r["date"], "k": r["k"], "n": r["n"], "p": r["p"]} for r in rows]
    stamp(data, "fertiliser", today)
    return f"último mês {fert['rows'][-1]['date']} (antes {previous})"


# --------------------------------------------------------------------------- Eurostat índices de inputs

def update_inputs_index(data: dict, today: date) -> str:
    inp = data["inputs"]
    items = list(inp["input_items"])
    geos = list(inp["geos"])
    params = [("lang", "en"), ("p_adj", "NI"), ("unit", "I20"), ("sinceTimePeriod", "2020-Q1")]
    params += [("am_item", i) for i in items] + [("geo", g) for g in geos]
    url = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/apri_pi_inq?" + urlencode(params)
    payload = fetch_json(url)
    rows = [{"item": c["am_item"], "geo": c["geo"], "period": c["time"], "value": round(v, 2)}
            for c, v in jsonstat_rows(payload)]
    if len(rows) < len(inp["index_quarterly"]) * 0.8:
        raise RuntimeError(f"resposta incompleta ({len(rows)} valores, antes {len(inp['index_quarterly'])})")
    previous = max(r["period"] for r in inp["index_quarterly"])
    rows.sort(key=lambda r: (r["item"], r["geo"], r["period"]))
    inp["index_quarterly"] = rows
    inp["index_updated"] = str(payload.get("updated", today.isoformat()))[:10]
    stamp(data, "inputs_index", today)
    return f"último trimestre {max(r['period'] for r in rows)} (antes {previous}); Eurostat de {inp['index_updated']}"


# --------------------------------------------------------------------------- MAPA

MAPA_PAGE = "https://www.mapa.gob.es/es/estadistica/temas/estadisticas-agrarias/economia/precios-medios-nacionales"
MAPA_SOURCE_URL = MAPA_PAGE
# Linha do Excel do MAPA -> (cultura, produto no observatório, unidade mostrada, fator para €/t)
MAPA_ROWS = [
    ("maíz grano", "maize", "Milho grão", "EUR/t", 1),
    ("arroz cáscara japónica", "rice", "Arroz em casca japónica", "EUR/t", 1),
    ("arroz cáscara índica", "rice", "Arroz em casca índica", "EUR/t", 1),
    ("arroz blanco japónica", "rice", "Arroz branco japónica", "EUR/t", 1),
    ("arroz partido", "rice", "Arroz partido", "EUR/t", 1),
    ("aceite de girasol refinado convencional", "sunflower", "Óleo de girassol refinado", "EUR/100 kg", 10),
    ("aceite de girasol refinado alto oleico", "sunflower", "Óleo de girassol alto oleico", "EUR/100 kg", 10),
    ("pipa de girasol alto oleico", "sunflower", "Semente de girassol alto oleico", "EUR/t", 1),
    ("pipa de girasol convencional", "sunflower", "Semente de girassol convencional", "EUR/t", 1),
]


class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.links.append(href)


def xlsx_first_sheet(content: bytes) -> list[list[object]]:
    """Lê a primeira folha de um .xlsx só com a biblioteca padrão."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        shared = []
        if "xl/sharedStrings.xml" in archive.namelist():
            root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", ns):
                shared.append("".join(t.text or "" for t in si.iter("{%s}t" % ns["m"])))
        sheets = sorted(n for n in archive.namelist() if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))
        root = ET.fromstring(archive.read(sheets[0]))
    table = []
    for row in root.iter("{%s}row" % ns["m"]):
        cells: dict[int, object] = {}
        for c in row.findall("m:c", ns):
            ref = c.get("r", "")
            col = 0
            for ch in re.match(r"[A-Z]+", ref).group(0):
                col = col * 26 + ord(ch) - 64
            v = c.find("m:v", ns)
            if c.get("t") == "inlineStr":
                value = "".join(t.text or "" for t in c.iter("{%s}t" % ns["m"]))
            elif v is None:
                continue
            elif c.get("t") == "s":
                value = shared[int(v.text)]
            elif c.get("t") in ("str", "e", "b"):
                value = v.text
            else:
                value = float(v.text)
            cells[col - 1] = value
        width = max(cells) + 1 if cells else 0
        table.append([cells.get(i) for i in range(width)])
    return table


def update_mapa(data: dict, today: date) -> str:
    parser = LinkParser()
    parser.feed(fetch_text(MAPA_PAGE))
    links = [urljoin(MAPA_PAGE, h) for h in parser.links if re.search(r"precios_medios_nacionales_?\d{4}.*\.xlsx", h)]
    if not links:
        raise RuntimeError("ligação para o Excel do ano não encontrada na página do MAPA")
    link = max(links, key=lambda h: re.search(r"(\d{4})", h.rsplit("/", 1)[-1]).group(1))
    year = int(re.search(r"(\d{4})", link.rsplit("/", 1)[-1]).group(1))
    table = xlsx_first_sheet(fetch_bytes(link))

    header = next((r for r in table if any(isinstance(c, str) and re.match(r"Semana \d+", c) for c in r)), None)
    if header is None:
        raise RuntimeError("cabeçalho das semanas não encontrado no Excel do MAPA")
    week_cols = {i: int(re.search(r"\d+", c).group(0)) for i, c in enumerate(header)
                 if isinstance(c, str) and re.match(r"Semana \d+", c)}

    records = []
    for key, crop, product, stage, factor in MAPA_ROWS:
        row = next((r for r in table if any(isinstance(c, str) and c.strip().lower().startswith(key) for c in r)), None)
        if row is None:
            print(f"  MAPA: linha «{key}» não encontrada")
            continue
        filled = [(week, num(row[i])) for i, week in week_cols.items() if i < len(row) and num(row[i]) is not None]
        if not filled:
            continue
        week, value = max(filled)
        records.append({"crop": crop, "country_code": "ES", "country": "Espanha", "product": product,
                        "market": "Média nacional", "stage": stage, "price_eur_t": round(value * factor, 2),
                        "date": f"{year} · semana {week:02d}", "source": "MAPA", "source_url": MAPA_SOURCE_URL})
    if len(records) < 5:
        raise RuntimeError(f"só {len(records)} produtos encontrados no Excel do MAPA")

    previous = next((r["date"] for r in data["crop_comparison"]["market_prices"]["records"] if r["source"] == "MAPA"), None)
    for holder in (data["crop_comparison"]["market_prices"], data["quotes"].get("market_prices", {})):
        if "records" in holder:
            holder["records"] = [r for r in holder["records"] if r.get("source") != "MAPA"] + records
    add_history(data, "mapa", [
        {"captured": today.isoformat(), "quote_date": r["date"], "country": "Espanha", "product": r["product"],
         "market": r["market"], "stage": r["stage"], "price_eur_t": r["price_eur_t"]} for r in records
    ], ("quote_date", "product"))
    stamp(data, "mapa", today)
    return f"{len(records)} produtos, {records[0]['date']} (antes {previous}); ficheiro {link.rsplit('/', 1)[-1]}"


# --------------------------------------------------------------------------- Lonja de Salamanca

SALAMANCA_CSV = ("https://datosabiertossalamanca.es/dataset/c914b1a6-4673-4288-8613-d077f6d5b619/resource/"
                 "042beb52-4d80-4380-b073-e170364f65e7/download/agr03.csv")
SALAMANCA_PRODUCTS = {"maíz": "maize", "girasol": "sunflower", "girasol a.o.": "sunflower_ho"}


def update_salamanca(data: dict, today: date) -> str:
    sal = data["quotes"]["salamanca"]
    raw = fetch_bytes(SALAMANCA_CSV)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    reader = csv.reader(io.StringIO(text), delimiter=";")
    next(reader)
    fresh: dict[str, dict[str, float]] = {k: {} for k in SALAMANCA_PRODUCTS.values()}
    for row in reader:
        if len(row) < 6 or row[2].strip().upper() != "CEREALES":
            continue
        key = SALAMANCA_PRODUCTS.get(row[4].strip().lower())
        value = num(row[5])
        if key and value and row[1] >= "2018-01-01":  # 0 = sem cotação, não entra
            fresh[key][row[1]] = value
    if not fresh["maize"]:
        raise RuntimeError("o CSV da Lonja de Salamanca não tem cotações de milho")
    previous = max(s[-1][0] for s in sal["series"].values() if s)
    for key, values in fresh.items():
        merged = {d: v for d, v in sal["series"].get(key, [])}
        merged.update(values)
        sal["series"][key] = [[d, merged[d]] for d in sorted(merged)]
    sal["retrieved"] = today.isoformat()
    stamp(data, "salamanca", today)
    newest = max(s[-1][0] for s in sal["series"].values() if s)
    return f"última sessão com cotação {newest} (antes {previous})"


# --------------------------------------------------------------------------- CME Group

CME_BASE = "https://www.cmegroup.com/CmeWS/mvc/Settlements/Futures"
CME_HEADERS = {"Accept": "application/json, text/plain, */*", "Referer": "https://www.cmegroup.com/markets/agriculture.html"}
CME_SESSIONS = 5
MONTHS_CME = {m: i for i, m in enumerate(["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"], 1)}


def cme_price(text: str | None) -> float | None:
    """CBOT cota milho e trigo em cêntimos com oitavos: 449'2 = 449,25."""
    if text is None:
        return None
    t = str(text).strip().rstrip("ABab")
    if t in ("", "-", "UNCH"):
        return 0.0 if t == "UNCH" else None
    sign = -1 if t.startswith("-") else 1
    t = t.lstrip("+-")
    if "'" in t:
        whole, eighth = t.split("'", 1)
        return sign * (float(whole or 0) + float(eighth or 0) / 8)
    return sign * float(t)


def cme_int(text) -> int:
    """Volume e posições abertas vêm com vírgula de milhares: 2,051 = 2051."""
    digits = re.sub(r"[^0-9]", "", str(text or ""))
    return int(digits) if digits else 0


def update_cme(data: dict, today: date) -> str:
    cme = data["quotes"]["cme"]
    rows, history = [], []
    dates_seen = set()
    for code, product in cme["products"].items():
        sessions = fetch_json(f"{CME_BASE}/TradeDate/{code}?isProtected", CME_HEADERS)
        final = [d for d, status in sessions if str(status).lower().startswith("final")][:CME_SESSIONS]
        for trade_date in final:
            payload = fetch_json(f"{CME_BASE}/Settlements/{code}/FUT?strategy=DEFAULT&tradeDate={trade_date}"
                                 f"&pageSize=500&isProtected", CME_HEADERS)
            iso = datetime.strptime(trade_date, "%m/%d/%Y").date().isoformat()
            dates_seen.add(iso)
            for item in payload.get("settlements", []):
                match = re.fullmatch(r"([A-Z]{3}) (\d{2})", item.get("month", ""))
                settle = cme_price(item.get("settle"))
                if not match or settle is None:
                    continue
                year = 2000 + int(match[2])
                row = {"product": int(code), "trade_date": iso, "contract": f"{match[1]} {year}",
                       "contract_key": f"{year}-{MONTHS_CME[match[1]]:02d}", "settle": settle,
                       "change": cme_price(item.get("change")), "usd_t": round(settle * product["factor"], 2),
                       "volume": cme_int(item.get("volume")),
                       "open_interest": cme_int(item.get("openInterest"))}
                rows.append(row)
                history.append({"captured": today.isoformat(), "quote_date": iso, "product": product["name"],
                                "contract": row["contract"], "settle": settle, "usd_t": row["usd_t"],
                                "open_interest": row["open_interest"]})
    if not rows:
        raise RuntimeError("o CME não devolveu liquidações")
    previous = max(r["trade_date"] for r in cme["rows"])
    rows.sort(key=lambda r: (r["trade_date"], r["product"], r["contract_key"]))
    cme["rows"] = rows
    cme["retrieved"] = today.isoformat()
    add_history(data, "cme", history, ("quote_date", "product", "contract"))
    stamp(data, "cme", today)
    return f"{len(rows)} liquidações, sessões até {max(dates_seen)} (antes {previous})"


# --------------------------------------------------------------------------- Terre-net

class TableParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tables: list[list[list[str]]] = []
        self.depth = 0
        self.cell: list[str] | None = None
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.tables.append([])
        elif tag == "tr" and self.tables:
            self.tables[-1].append([])
        elif tag in ("td", "th") and self.tables and self.tables[-1]:
            self.cell = []
        elif tag in ("button", "div") and self.cell is not None:
            self.skip += 1  # o texto dos botões e janelas («Contenu réservé») não conta

    def handle_endtag(self, tag):
        if tag in ("button", "div") and self.skip:
            self.skip -= 1
        elif tag in ("td", "th") and self.cell is not None:
            self.tables[-1][-1].append(" ".join("".join(self.cell).split()))
            self.cell = None

    def handle_data(self, text):
        if self.cell is not None and not self.skip:
            self.cell.append(text)


TERRENET_FR_PT = {"janv.": "jan.", "fév.": "fev.", "févr.": "fev.", "mars": "mar.", "avr.": "abr.", "mai": "mai.",
                  "juin": "jun.", "juil.": "jul.", "août": "ago.", "sept.": "set.", "oct.": "out.",
                  "nov.": "nov.", "déc.": "dez."}
# chave -> (prefixo da praça na página, texto da base em português)
TERRENET_PLACES = {"uree": ("Port", None), "solution": ("Rouen", None), "dap": ("Port", None),
                   "triple17": ("Silo", None), "gnr": ("France", None),
                   "maize": ("Bordeaux", "Bordéus, entregue"), "sunflower": ("Bordeaux", "Bordéus, entregue"),
                   "soft_wheat": ("Rouen", "Rouen, entregue"), "rapeseed": ("Rouen", "Rouen, entregue")}


def terrenet_period(text: str) -> str:
    parts = [TERRENET_FR_PT.get(p.strip(), p.strip()) for p in text.split("-")]
    return "–".join(parts)


def update_terrenet(data: dict, today: date) -> str:
    tn = data["inputs"]["terre_net"]
    changed, captured = 0, []
    for group, kind in (("inputs", "Input"), ("crops", "Grão")):
        for item in tn[group]:
            prefix, basis = TERRENET_PLACES[item["key"]]
            parser = TableParser()
            parser.feed(fetch_text(item["url"]))
            table = next((t for t in parser.tables if t and t[0] and t[0][0].lower().startswith("place")), None)
            if table is None:
                raise RuntimeError(f"tabela de cotações não encontrada em {item['url']}")
            head = [h.lower() for h in table[0]]
            row = next((r for r in table[1:] if r and r[0].startswith(prefix)), None)
            if row is None:
                print(f"  Terre-net: praça «{prefix}» sem cotação em {item['url']}")
                continue
            price = num(row[head.index("cotation")])
            if price is None:
                continue
            item["price"] = price
            if "cotation précédente" in head:
                item["previous"] = num(row[head.index("cotation précédente")])
            if basis and "échéance" in head:
                item["basis"] = f"{basis} ({terrenet_period(row[head.index('échéance')])})"
            changed += 1
            captured.append({"captured": today.isoformat(), "quote_date": today.isoformat(), "type": kind,
                             "product": item["product"], "basis": item["basis"], "price": price, "unit": item["unit"]})
    if not changed:
        raise RuntimeError("nenhuma cotação lida")
    previous = tn.get("consulted")
    tn["consulted"] = today.isoformat()
    add_history(data, "terre_net", captured, ("quote_date", "product"))
    stamp(data, "terrenet", today)
    return f"{changed} cotações do dia (antes {previous})"


# --------------------------------------------------------------------------- INE

INE_API = "https://www.ine.pt/ine/json_indicador/pindica.jsp?op=2&varcd={}&lang=PT"


def ine_latest(code: str) -> tuple[str, float, bool]:
    """Último valor do total. O consumo (0000185) vem em milhares de toneladas, como no observatório."""
    payload = fetch_json(INE_API.format(code))[0]
    period = payload["UltimoPref"]
    items = payload["Dados"][period]
    item = next((i for i in items if i.get("dim_3") == "T"), items[-1])
    return period, float(item["valor"]), "provis" in str(item.get("sinal_conv_desc", "")).lower()


def update_ine(data: dict, today: date) -> str:
    nc = data["national_consumption"]
    record = nc["records"][0]
    period, consumption, provisional = ine_latest(nc["metadata"]["consumption_indicator"])
    per_period, per_capita, _ = ine_latest(nc["metadata"]["per_capita_indicator"])
    self_period, self_suff, _ = ine_latest(nc["metadata"]["self_sufficiency_indicator"])
    if not (period == per_period == self_period):
        raise RuntimeError(f"campanhas diferentes nos três indicadores: {period}, {per_period}, {self_period}")
    previous = record["campaign"]
    record.update({"year": int(period[:4]), "campaign": period, "consumption_1000t": consumption,
                   "consumption_per_capita_kg": per_capita, "self_sufficiency_pct": self_suff,
                   "provisional": provisional})
    stamp(data, "ine", today)
    return f"campanha {period} (antes {previous})"


# --------------------------------------------------------------------------- execução

UPDATERS = {
    "comext": ("Eurostat Comext, comércio mensal", update_comext),
    "fred": ("FRED / FMI, preços globais", update_fred),
    "bdp": ("Banco de Portugal, câmbio EUR/USD", update_bdp),
    "ec_rice": ("Comissão Europeia, preços do arroz", update_ec_rice),
    "fertiliser": ("Comissão Europeia, adubos", update_fertiliser),
    "inputs": ("Eurostat apri_pi_inq, índices de inputs", update_inputs_index),
    "mapa": ("MAPA, preços médios nacionais", update_mapa),
    "salamanca": ("Lonja de Salamanca", update_salamanca),
    "cme": ("CME Group, futuros", update_cme),
    "terrenet": ("Terre-net", update_terrenet),
    "ine": ("INE, balanço do arroz", update_ine),
}

LEMBRETES = (
    "Fica à mão: área por variedade (IFAP, Ente Nazionale Risi, RAIF) uma vez por campanha, e o boletim "
    "da Comissão em PDF republicado pelo Ente Risi."
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("fontes", nargs="*", help="fontes a atualizar (por omissão, todas)")
    parser.add_argument("--listar", action="store_true", help="mostra as fontes e sai")
    parser.add_argument("--dados", type=Path, default=DATA_PATH, help="caminho do observatory-data.json")
    parser.add_argument("--hoje", help="data a usar como hoje (AAAA-MM-DD), para testes")
    args = parser.parse_args(argv)

    if args.listar:
        for key, (label, _) in UPDATERS.items():
            print(f"{key:<11} {label}")
        print(LEMBRETES)
        return 0
    unknown = [f for f in args.fontes if f not in UPDATERS]
    if unknown:
        parser.error(f"fontes desconhecidas: {', '.join(unknown)}")

    today = date.fromisoformat(args.hoje) if args.hoje else datetime.now(timezone.utc).date()
    data = json.loads(args.dados.read_text(encoding="utf-8"))
    ok, failed = [], []
    for key in args.fontes or list(UPDATERS):
        label, func = UPDATERS[key]
        snapshot = json.dumps(data, ensure_ascii=False)  # uma fonte que falha a meio não deixa dados pela metade
        try:
            message = func(data, today)
            ok.append(key)
            print(f"OK     {label}: {message}")
        except Exception as error:  # noqa: BLE001 - cada fonte é independente
            data = json.loads(snapshot)
            failed.append(key)
            print(f"FALHOU {label}: {error}")
            if os.environ.get("OBS_DEBUG"):
                traceback.print_exc()

    if ok:
        temporary = args.dados.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        temporary.replace(args.dados)
    print(f"\n{len(ok)} fonte(s) atualizada(s), {len(failed)} com falha{': ' + ', '.join(failed) if failed else ''}.")
    print(LEMBRETES)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
