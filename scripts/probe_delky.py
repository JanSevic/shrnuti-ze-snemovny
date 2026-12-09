"""Průzkum (ladicí skript, jen výpis do logu): délky částí návrhů zákonů
(paragrafové znění, obecná a zvláštní část důvodové zprávy, RIA) na vzorku tisků.

Použití: probe_delky.py [počet_na_kategorii] [období,…]   výchozí 15 10,9
Kategorie: vládní (id_druh 1) a ostatní návrhy zákonů (id_druh 2), od nejnovějších rovnoměrně.
"""

import io
import re
import sys
import time
import zipfile
from collections import defaultdict
from html import unescape
from urllib.parse import urljoin

import requests
from lxml import html as LH

from pipeline import config
from pipeline.fetch import decode_html
from pipeline.unl import iter_records

BASE = config.PSP_BASE
S = requests.Session()
S.headers["User-Agent"] = config.USER_AGENT
_last = 0.0
T0 = time.monotonic()
BUDGET = 25 * 60  # s – job má limit 30 min


def get(url, tries=4):
    global _last
    for k in range(tries):
        wait = 1.5 - (time.monotonic() - _last)
        if wait > 0:
            time.sleep(wait)
        _last = time.monotonic()
        try:
            r = S.get(url, timeout=(30, 180))
            return r if r.status_code == 200 else None
        except requests.RequestException as e:
            print(f"  [ERR {type(e).__name__}] {url} (pokus {k + 1})", flush=True)
            time.sleep(6 * (k + 1))
    return None


def lines_of(raw):
    z = zipfile.ZipFile(io.BytesIO(raw))
    xml = z.read("word/document.xml").decode("utf-8", "replace")
    xml = re.sub(r"</w:p>", "\n", xml)
    text = unescape(re.sub(r"<[^>]+>", "", xml))
    return [" ".join(l.split()) for l in text.splitlines() if l.strip()]


def wc(lines):
    return sum(len(l.split()) for l in lines)


def split(lines):
    """Vrátí (paragrafové znění, obecná část, zvláštní část, ria_slov, poznámka)."""
    dz = next((i for i, l in enumerate(lines) if re.fullmatch(r"(?i)d[ůu]vodov[áa]\s+zpr[áa]va\.?", l)), None)
    if dz is None:
        dz = next((i for i, l in enumerate(lines) if re.match(r"(?i)d[ůu]vodov[áa]\s+zpr[áa]va\b", l) and len(l) < 60), None)
    if dz is None:
        return lines, [], [], 0, "bez nadpisu DZ"
    body = lines[dz + 1:]
    ob = next((i for i, l in enumerate(body) if re.search(r"(?i)obecn[áa]\s+č[áa]st", l) and len(l) < 60), 0)
    zv = next((i for i, l in enumerate(body) if i > ob and re.search(r"(?i)zvl[áa]štn[íi]\s+č[áa]st", l) and len(l) < 60), None)
    note = ""
    if zv is None:
        zv = next((i for i, l in enumerate(body) if i > ob and re.match(r"(?i)k\s+(čl\.|článku|části|bodu|§)", l)), None)
        note = "zvláštní část podle „K čl.“" if zv is not None else "bez zvláštní části"
    obecna = body[ob:zv] if zv is not None else body[ob:]
    zvl = body[zv:] if zv is not None else []
    ria_i = next((i for i, l in enumerate(obecna) if re.search(r"(?i)(závěrečná\s+)?zpráva\s+z\s+hodnocení\s+dopadů\s+regulace", l)), None)
    ria = wc(obecna[ria_i:]) if ria_i is not None else 0
    return lines[:dz], obecna, zvl, ria, note


def pct(v, p):
    v = sorted(v)
    return v[min(len(v) - 1, int(round(p / 100 * (len(v) - 1))))] if v else 0


def main(n, periods):
    r = get(f"{config.OPENDATA_BASE}/tisky.zip")
    tisky = list(iter_records(zipfile.ZipFile(io.BytesIO(r.content)).read("tisky.unl")))
    res = defaultdict(list)
    for obd in periods:
        org = str(obd + 164)
        for druh, kat in (("1", "vládní"), ("2", "poslanecké a jiné")):
            laws = sorted((t for t in tisky if t[7] == org and t[1] == druh and (t[4] or "0") == "0"),
                          key=lambda t: -int(t[3]))
            print(f"\n== {obd}. období, {kat}: {len(laws)} návrhů, vzorek {n}", flush=True)
            for t in laws[:: max(1, len(laws) // n)][:n]:
                if time.monotonic() - T0 > BUDGET:
                    print("!! vyčerpán časový rozpočet")
                    return res
                p = get(f"{BASE}/sqw/text/tiskt.sqw?O={obd}&CT={t[3]}&CT1=0")
                if p is None:
                    continue
                doc = LH.fromstring(decode_html(p.content))
                files = [(urljoin(p.url, a.get("href")), " ".join(a.text_content().split())) for a in doc.iter("a")
                         if a.get("href") and "orig2" in a.get("href")]
                names = [f[1] for f in files]
                dx = [f for f in files if re.fullmatch(r"t\d{4}00\.docx", f[1], re.I)]
                if not dx:
                    print(f"  {t[3]}: bez hlavního DOCX, soubory {names}")
                    continue
                f = get(dx[0][0])
                if f is None or f.content[:2] != b"PK":
                    continue
                lines = lines_of(f.content)
                par, ob, zv, ria, note = split(lines)
                row = dict(tisk=t[3], total=wc(lines), par=wc(par), obecna=wc(ob), zvl=wc(zv), ria=ria,
                           chars_ob=sum(len(l) + 1 for l in ob))
                res[(obd, kat)].append(row)
                print(f"  {t[3]:>4} celkem {row['total']:>6}  parag {row['par']:>6}  obecná {row['obecna']:>6}"
                      f" (RIA {ria:>5}, znaků {row['chars_ob']:>7})  zvláštní {row['zvl']:>6}  {note}"
                      f" | {t[10][:50]!r} | další soubory: {[x for x in names if x not in (dx[0][1],)][:6]}", flush=True)
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    n = int(a[0]) if a else 15
    periods = [int(x) for x in (a[1] if len(a) > 1 else "10,9").split(",")]
    res = main(n, periods)
    print("\n== SOUHRN (slova; medián / 75. / 90. percentil / max)")
    allob = []
    for (obd, kat), rows in res.items():
        print(f"  {obd}. obd. {kat} (n={len(rows)}):")
        for k in ("total", "par", "obecna", "ria", "zvl"):
            v = [r[k] for r in rows]
            print(f"     {k:7} {pct(v, 50):>7} {pct(v, 75):>7} {pct(v, 90):>7} {max(v) if v else 0:>7}")
        allob += [r["obecna"] for r in rows]
    for lim in (8000, 15000, 30000, 60000):
        print(f"  obecná část nad {lim} slov: {sum(1 for x in allob if x > lim)} z {len(allob)}")
    print("\n===== KONEC")
