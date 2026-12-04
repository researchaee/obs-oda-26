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
  terrenet    Terre-net, cotações do dia de adubos, GNR e grão em França
  ine         INE Portugal, balanço de aprovisionamento do arroz (consumo e autoaprovisionamento)
  inputs_abs  Eurostat apri_aip, preços absolutos dos adubos e da energia (continua a série apri_ap_ina)
  produtor    Comissão Europeia (DG AGRI), média anual do preço na produção de cada ano completo
              (continua a série apri_ap_crpouta, encerrada em 2024)

Ficam à mão, porque só existem em PDF ou em consultas interativas, ou porque o site não aceita
acesso automático:
  área por variedade (IFAP, Ente Nazionale Risi, RAIF), o boletim da Comissão em PDF do Ente Risi
  e os futuros do CME (o CME só vende acesso automático, no CME DataMine).

Variáveis de ambiente opcionais:
  FRED_API_KEY   chave gratuita da API do FRED (fredaccount.stlouisfed.org). Sem ela usa-se o CSV
                 dos gráficos, que o FRED pode recusar a programas.
  SALAMANCA_CSV  caminho de um agr03.csv descarregado à mão no browser. Sem ele, o script usa a
                 API oficial do portal (CKAN) e, se falhar, o CSV completo.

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


FRED_API = ("https://api.stlouisfed.org/fred/series/observations?series_id={}&api_key={}"
            "&file_type=json")


def fred_series(series_id: str) -> list[tuple[str, str]]:
    """Pares (data, valor). Com FRED_API_KEY usa a API oficial; sem ela, o CSV do gráfico."""
    key = os.environ.get("FRED_API_KEY")
    if key:
        payload = fetch_json(FRED_API.format(series_id, key))
        return [(o["date"], o["value"]) for o in payload["observations"]]
    reader = csv.reader(io.StringIO(fetch_text(FRED_CSV.format(series_id))))
    header = next(reader)
    if len(header) < 2 or header[1] != series_id:
        raise RuntimeError(f"cabeçalho inesperado no FRED: {header}")
    return [(row[0], row[1]) for row in reader if len(row) >= 2]


def update_fred(data: dict, today: date) -> str:
    trading = data["crop_comparison"]["trading"]
    previous = max(row["date"] for row in trading["observations"])
    observations = []
    for crop, info in trading["series"].items():
        count = 0
        for day, value in fred_series(info["series_id"]):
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


SALAMANCA_API = ("https://datosabiertossalamanca.es/api/3/action/datastore_search?"
                 "resource_id=042beb52-4d80-4380-b073-e170364f65e7&limit=1000&sort=FECHA%20desc&filters="
                 + "%7B%22MESA%22%3A%22CEREALES%22%7D")


def salamanca_rows() -> tuple[list[tuple[str, str, str]], str]:
    """(data, categoria, valor) da mesa de cereais e a via usada.

    1. SALAMANCA_CSV: um agr03.csv descarregado à mão no browser.
    2. A API oficial do portal (CKAN datastore), que devolve as últimas sessões.
    3. O CSV completo do portal.
    """
    local = os.environ.get("SALAMANCA_CSV")
    if not local:
        try:
            records = fetch_json(SALAMANCA_API)["result"]["records"]
            rows = [(str(r["FECHA"])[:10], str(r["CATEGORIA"]), str(r["VALOR1"])) for r in records]
            if rows:
                return rows, "API do portal"
        except Exception as error:  # noqa: BLE001 - tenta a via seguinte
            print(f"  Salamanca: API do portal falhou ({error}); a tentar o CSV")
    raw = Path(local).read_bytes() if local else fetch_bytes(SALAMANCA_CSV)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    reader = csv.reader(io.StringIO(text), delimiter=";")
    next(reader)
    rows = [(r[1], r[4], r[5]) for r in reader if len(r) >= 6 and r[2].strip().upper() == "CEREALES"]
    return rows, "CSV descarregado à mão" if local else "CSV do portal"


def update_salamanca(data: dict, today: date) -> str:
    sal = data["quotes"]["salamanca"]
    rows, via = salamanca_rows()
    fresh: dict[str, dict[str, float]] = {k: {} for k in SALAMANCA_PRODUCTS.values()}
    for day, category, raw_value in rows:
        key = SALAMANCA_PRODUCTS.get(category.strip().lower())
        value = num(raw_value)
        if key and value and day >= "2018-01-01":  # 0 = sem cotação, não entra
            fresh[key][day] = value
    if not fresh["maize"]:
        raise RuntimeError(f"sem cotações de milho ({via})")
    previous = max(s[-1][0] for s in sal["series"].values() if s)
    for key, values in fresh.items():
        merged = {d: v for d, v in sal["series"].get(key, [])}
        merged.update(values)
        sal["series"][key] = [[d, merged[d]] for d in sorted(merged)]
    sal["retrieved"] = today.isoformat()
    stamp(data, "salamanca", today)
    newest = max(s[-1][0] for s in sal["series"].values() if s)
    return f"última sessão com cotação {newest} (antes {previous}); via {via}"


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


# --------------------------------------------------------------------------- séries que substituem as encerradas

AIP_URL = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{}?lang=en&"
# produto antigo (apri_ap_ina) -> (conjunto novo, item apri_aip, unidade, fator para a unidade antiga)
AIP_MAP = {
    "20311400": ("apri_aip_ft", "AM203116", "EUR_T", 1),        # ureia 46 % (granulada), € por t de N
    "20311301": ("apri_aip_ft", "AM203114", "EUR_T", 1),        # nitrato de amónio (granulado)
    "20311201": ("apri_aip_ft", "AM203113", "EUR_T", 1),        # nitrato amoniacal de cálcio (CAN)
    "20313100": ("apri_aip_ft", "AM203131", "EUR_T", 1),        # cloreto de potássio (granulado)
    "20232000": ("apri_aip_en", "AM202320", "EUR_HL", 1),       # gasóleo, € por 100 l
    "20210000": ("apri_aip_en", "AM202100", "EUR_THS_KWH", 0.1),  # eletricidade, € por 100 kWh
}


def update_inputs_absolute(data: dict, today: date) -> str:
    """Continua o gráfico dos preços absolutos (apri_ap_ina, até 2024) com a recolha nova apri_aip."""
    ab = data["inputs"]["absolute"]
    geos = sorted({r["geo"] for r in ab["rows"]})
    values: dict[tuple[str, str, str, int], float] = {}
    for dataset in sorted({v[0] for v in AIP_MAP.values()}):
        params = [("geo", g) for g in geos]
        payload = fetch_json(AIP_URL.format(dataset) + urlencode(params))
        for coords, value in jsonstat_rows(payload):
            values[(dataset, coords["am_item"], coords["unit"], coords["geo"], int(coords["time"]))] = value
    rows, skipped = [], []
    for product, (dataset, item, unit, factor) in AIP_MAP.items():
        for (ds, it, un, geo, year), value in values.items():
            if (ds, it, un) != (dataset, item, unit) or year < 2025:
                continue
            converted = round(value * factor, 2)
            if product == "20210000" and converted < 3:
                skipped.append(f"eletricidade {geo} {year}")  # unidade incoerente na publicação
                continue
            rows.append({"product": product, "geo": geo, "year": year, "value": converted, "source": "apri_aip"})
    if not rows:
        raise RuntimeError("o Eurostat não devolveu valores da recolha apri_aip")
    old = [r for r in ab["rows"] if r["year"] < 2025]
    ab["rows"] = sorted(old + rows, key=lambda r: (r["product"], r["geo"], r["year"]))
    stamp(data, "inputs_absolute", today)
    years = sorted({r["year"] for r in rows})
    extra = f"; fora por unidade incoerente: {', '.join(skipped)}" if skipped else ""
    return f"{len(rows)} valores apri_aip ({', '.join(map(str, years))}){extra}"


DG_AGRI = "https://api.tech.ec.europa.eu/agrifood/api/{}/prices?beginDate=01/01/{}&endDate=31/12/{}"
DG_STAGES = [
    "Price at farm gate",
    "Departure from farm or from production area - on truck or other transport means",
    "National Average - Not Specified",
    "Deliver to first customer - silo or processing plant - on truck or other transport means",
    "Departure from silo - after some storage - on truck or other transport means",
    "Delivered to processor after one intermediary",
]
DG_PRODUCTS = {
    "maize": ["Feed maize"],
    "soft_wheat": ["Milling wheat", "Breadmaking common wheat", "Breadmaking common wheat - TVT", "Feed wheat"],
    "barley": ["Feed barley", "Malting barley"],
    "durum_wheat": ["Durum wheat"],
    "oats": ["Feed oats", "Milling oats"],
    "rye": ["Feed rye", "Milling rye", "Rye of breadmaking quality"],
    "triticale": ["Triticale"],
}
EURO_2025 = {"AT", "BE", "CY", "DE", "EE", "ES", "FI", "FR", "EL", "HR", "IE", "IT", "LT", "LU", "LV", "MT",
             "NL", "PT", "SI", "SK"}
DG_MIN_WEEKS = 26


def dg_agri_year(year: int) -> list[dict]:
    """Média anual, por país e cultura, dos preços semanais da DG AGRI (cereais, girassol e arroz em casca).

    Em cada país escolhe o estádio de venda mais próximo da exploração com pelo menos 26 semanas
    de preços no ano (ordem de DG_STAGES) e, dentro dele, o produto mais próximo do da série antiga.
    Em cada semana faz a média dos mercados; o valor do ano é a média das semanas.
    O girassol só entra para países do euro, porque a API o publica em moeda nacional.
    """
    def is_year(begin: str) -> bool:
        return begin[-4:] == str(year)

    points = []  # (cultura, país, escolha, estádio, produto, semana, tipo, preço)
    for item in fetch_json(DG_AGRI.format("cereal", year, year)):
        geo = item.get("memberStateCode")
        if geo == "EU" or not is_year(item.get("beginDate", "")):
            continue
        stage = item.get("stageName")
        if stage not in DG_STAGES:
            continue
        for crop, products in DG_PRODUCTS.items():
            if item.get("productName") in products:
                rank = DG_STAGES.index(stage) * 10 + products.index(item["productName"])
                points.append((crop, geo, rank, stage, item["productName"], item["beginDate"], "", num(item.get("price"))))
    for item in fetch_json(DG_AGRI.format("oilseeds", year, year)):
        geo = item.get("memberStateCode")
        if (item.get("product") != "Sunflower seed" or item.get("productType") != "Standard" or geo not in EURO_2025
                or not is_year(item.get("beginDate", ""))):
            continue
        points.append(("sunflower", geo, 0, f"Departure from silo ({item.get('marketStage')})", "Sunflower seed",
                       item["beginDate"], "", num(item.get("price"))))
    for item in fetch_json(DG_AGRI.format("rice", year, year)):
        if (item.get("stage") != "Paddy" or item.get("variety") not in ("Avg", "Average")
                or not is_year(item.get("beginDate", ""))):
            continue
        points.append(("rice", item["memberStateCode"], 0, "Paddy", "Paddy", item["beginDate"], item.get("type", ""),
                       num(item.get("price"))))

    weeks: dict[tuple, set] = {}
    for crop, geo, rank, *_rest in points:
        weeks.setdefault((crop, geo, rank), set()).add(_rest[2])
    choice: dict[tuple, int] = {}
    for (crop, geo, rank), wk in weeks.items():
        if len(wk) >= DG_MIN_WEEKS and ((crop, geo) not in choice or rank < choice[(crop, geo)]):
            choice[(crop, geo)] = rank
    weekly: dict[tuple, dict] = {}
    for crop, geo, rank, stage, product, week, kind, price in points:
        if choice.get((crop, geo)) != rank or price is None:
            continue
        slot = weekly.setdefault((crop, geo, week), {"stage": stage, "product": product, "types": set(), "v": []})
        slot["v"].append(price)
        if kind:
            slot["types"].add(kind)
    yearly: dict[tuple, dict] = {}
    for (crop, geo, _week), slot in weekly.items():
        agg = yearly.setdefault((crop, geo), {"stage": slot["stage"], "product": slot["product"], "types": set(), "w": []})
        agg["w"].append(sum(slot["v"]) / len(slot["v"]))
        agg["types"] |= slot["types"]
    rows = []
    for (crop, geo), agg in sorted(yearly.items()):
        product = agg["product"] + (f" ({', '.join(sorted(agg['types']))})" if agg["types"] else "")
        rows.append({"crop": crop, "geo": geo, "year": year, "price_eur_t": round(sum(agg["w"]) / len(agg["w"]), 1),
                     "source": "DG AGRI", "stage": agg["stage"], "product": product, "weeks": len(agg["w"])})
    return rows


def update_producer_prices(data: dict, today: date) -> str:
    """Acrescenta ao preço na produção (Eurostat até 2024) a média anual da DG AGRI dos anos completos."""
    pp = data["crop_comparison"]["producer_prices"]
    have = {r["year"] for r in pp["records"]}
    missing = [y for y in range(2025, today.year) if y not in have]
    if not missing:
        return f"nada a fazer: último ano completo ({today.year - 1}) já está no ficheiro"
    added = 0
    cp = data["inputs"]["crop_prices"]
    cp_geos = {r["geo"] for r in cp["rows"]}
    cp_crops = {r["crop"] for r in cp["rows"]}
    for year in missing:
        rows = dg_agri_year(year)
        if not rows:
            raise RuntimeError(f"a DG AGRI não devolveu preços de {year}")
        pp["records"].extend(rows)
        cp["rows"].extend({"crop": r["crop"], "geo": r["geo"], "year": r["year"], "price_eur_t": r["price_eur_t"],
                           "source": "DG AGRI"} for r in rows if r["geo"] in cp_geos and r["crop"] in cp_crops)
        added += len(rows)
    years = sorted({r["year"] for r in pp["records"]})
    pp["metadata"]["years"] = years
    pp["metadata"]["latest_year"] = years[-1]
    stamp(data, "producer_prices", today)
    return f"{added} médias anuais da DG AGRI ({', '.join(map(str, missing))})"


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
    "terrenet": ("Terre-net", update_terrenet),
    "ine": ("INE, balanço do arroz", update_ine),
    "inputs_abs": ("Eurostat apri_aip, preços absolutos dos inputs", update_inputs_absolute),
    "produtor": ("Comissão Europeia, média anual do preço na produção", update_producer_prices),
}

LEMBRETES = (
    "Fica à mão: área por variedade (IFAP, Ente Nazionale Risi, RAIF) uma vez por campanha, o boletim "
    "da Comissão em PDF republicado pelo Ente Risi e os futuros do CME."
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
