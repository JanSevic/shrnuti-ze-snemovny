"""Průzkum (ladicí skript, jen výpis do logu): otevřená data sněmovních tisků
a sněmovních dokumentů, stránky psp.cz s návrhy zákonů a pozměňovacími návrhy
a dostupnost adres webu. Nic neukládá a nic nenasazuje.

Použití (workflow „Diagnostika dat osoby“, parametr skript):
    probe_tisky.py [id_osoba] [obdobi:cislo_tisku ...]
Výchozí: osoba 6524 (Vít Rakušan), tisk 9:488.
"""

import io
import re
import sys
import time
import zipfile
from collections import Counter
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


def get(url, *, allow_redirects=True, stream=False, method="GET"):
    """Jeden požadavek s pauzou ≥ 2 s (slušnost vůči psp.cz)."""
    global _last
    wait = 2.0 - (time.monotonic() - _last)
    if wait > 0:
        time.sleep(wait)
    _last = time.monotonic()
    t = time.monotonic()
    r = S.request(method, url, timeout=(20, 180), allow_redirects=allow_redirects, stream=stream)
    print(f"  [{r.status_code} {time.monotonic() - t:.1f}s {len(r.content) if not stream else '?'} B] {url}", flush=True)
    return r


def section(t):
    print(f"\n{'=' * 100}\n== {t}\n{'=' * 100}", flush=True)


def page(url):
    r = get(url)
    if r.status_code != 200:
        return None, None
    text = decode_html(r.content)
    doc = LH.fromstring(text)
    return doc, text


def links(doc, base):
    out = []
    for a in doc.iter("a"):
        href = a.get("href")
        if not href:
            continue
        out.append((urljoin(base, href), " ".join(a.text_content().split())))
    return out


def main_text(doc):
    node = doc.get_element_by_id("main-content", None) if hasattr(doc, "get_element_by_id") else None
    node = node if node is not None else doc
    for bad in node.xpath(".//script|.//style"):
        bad.drop_tree()
    lines = [" ".join(t.split()) for t in node.itertext()]
    return "\n".join(l for l in lines if l)


def safe(fn, *a):
    try:
        return fn(*a)
    except Exception as e:  # ladicí skript: pokračovat dalším oddílem
        print(f"!! {fn.__name__}: {type(e).__name__}: {e}", flush=True)


# --------------------------------------------------------------------------- 1. web

def web_addresses():
    section("1. Adresy webu (bez následování přesměrování)")
    for u in [
        "https://jansevic.cz/shrnuti-ze-snemovny/",
        "https://jansevic.cz/shrnuti-ze-snemovny/data/periods.json",
        "https://jansevic.cz/psp-app/",
        "https://jansevic.cz/psp-app/data/periods.json",
        "https://jansevic.github.io/shrnuti-ze-snemovny/",
        "https://jansevic.github.io/psp-app/",
        "https://jansevic.github.io/PSP-app/",
    ]:
        try:
            r = S.get(u, timeout=30, allow_redirects=False)
            title = re.search(r"<title>(.*?)</title>", r.text, re.S)
            extra = f" title={title.group(1).strip()!r}" if title else f" body[:120]={r.text[:120]!r}"
            print(f"{r.status_code} {u} Location={r.headers.get('Location')}{extra}")
        except Exception as e:
            print(f"ERR {u}: {e}")


# --------------------------------------------------------------------------- 2. dokumentace

ZIPS: set[str] = set()


def opendata_docs():
    section("2. Stránky otevřených dat (hp.sqw?k=1300 a podstránky)")
    url = f"{BASE}/sqw/hp.sqw?k=1300"
    doc, _ = page(url)
    if doc is None:
        return
    subs = []
    for href, txt in links(doc, url):
        if href.lower().endswith(".zip"):
            ZIPS.add(href)
        if re.search(r"hp\.sqw\?k=13\d\d", href) and href not in subs and not href.endswith("k=1300"):
            subs.append(href)
        if re.search(r"hp\.sqw\?k=13\d\d|\.zip|opendata", href):
            print(f"  link: {txt!r} -> {href}")
    for su in subs[:14]:
        d, _ = page(su)
        if d is None:
            continue
        txt = main_text(d)
        zl = [h for h, _ in links(d, su) if h.lower().endswith(".zip")]
        ZIPS.update(zl)
        head = txt[:300].replace("\n", " | ")
        print(f"\n--- {su}\n  zipy: {zl}\n  začátek: {head}")
        if re.search(r"tisk|dokument|pozm", txt, re.I):
            print(f"  --- plný text ({len(txt)} znaků, nejvýš 15000):\n{txt[:15000]}")


# --------------------------------------------------------------------------- 3. ZIPy

TABLES: dict[str, list[list]] = {}


def dump_zip(url):
    section(f"3. Obsah {url}")
    r = get(url)
    if r.status_code != 200:
        return
    zf = zipfile.ZipFile(io.BytesIO(r.content))
    for info in zf.infolist():
        print(f"  {info.filename:30} {info.file_size:>12} B  {info.date_time}")
    for info in zf.infolist():
        if not info.filename.lower().endswith(".unl"):
            continue
        rows = list(iter_records(zf.read(info)))
        name = info.filename.rsplit("/", 1)[-1][:-4].lower()
        TABLES[name] = rows
        ncols = Counter(len(x) for x in rows)
        print(f"\n--- {info.filename}: {len(rows)} řádků, počty sloupců {dict(ncols.most_common(4))}")
        for x in rows[:4] + (["…"] if len(rows) > 7 else []) + rows[-3:]:
            print(f"    {x if x == '…' else [ (v[:90] if v else v) for v in x ]}")


def zips():
    want = {u for u in ZIPS if re.search(r"tisk|dokum|sd|pozm|hist", u.rsplit("/", 1)[-1], re.I)}
    want.add(f"{config.OPENDATA_BASE}/tisky.zip")
    print(f"\nVšechny ZIPy na stránkách otevřených dat: {sorted(ZIPS)}\nStahuji: {sorted(want)}")
    for u in sorted(want):
        safe(dump_zip, u)


# --------------------------------------------------------------------------- 4. rozbor tabulek

def analyze():
    section("4. Rozbor tabulek tisků (sloupce odhadnuté podle hodnot, ověřit s dokumentací výše)")
    for name, rows in TABLES.items():
        if not rows:
            continue
        n = max(len(x) for x in rows)
        print(f"\n--- {name}: pro každý sloupec počet neprázdných, počet různých, 5 nejčastějších hodnot")
        for k in range(n):
            vals = [x[k] for x in rows if k < len(x) and x[k] is not None]
            c = Counter(v[:40] for v in vals)
            print(f"    [{k:2}] neprázdné {len(vals):>7}  různé {len(c):>7}  {c.most_common(5)}")


# --------------------------------------------------------------------------- 5. osoba

def person(osoba):
    section(f"5. Stránka osoby {osoba} na psp.cz a odkazy na návrhy")
    url = f"{BASE}/sqw/detail.sqw?id={osoba}"
    doc, _ = page(url)
    if doc is None:
        return
    lk = [(h, t) for h, t in links(doc, url) if "psp.cz" in h]
    for h, t in lk:
        print(f"  link: {t!r} -> {h}")
    follow = [(h, t) for h, t in lk if re.search(r"návrh|tisk|pozm|dokument|předlo", t, re.I)]
    for h, t in follow[:5]:
        d, _ = page(h)
        if d is None:
            continue
        txt = main_text(d)
        print(f"\n--- {t!r} {h}\n  text ({len(txt)} znaků, nejvýš 4000):\n{txt[:4000]}")
        sub = links(d, h)
        print(f"  odkazů {len(sub)}, ukázka:")
        for sh, st in sub[:200]:
            if re.search(r"tisk|historie|orig|idd|sd|doc|pdf", sh, re.I):
                print(f"    {st!r} -> {sh}")


# --------------------------------------------------------------------------- 6. tisk a pozměňovací návrhy

def tisk(spec):
    o, t = spec.split(":")
    section(f"6. Historie tisku {t} v {o}. období a pozměňovací návrhy")
    url = f"{BASE}/sqw/historie.sqw?o={o}&t={t}"
    doc, _ = page(url)
    if doc is None:
        return
    txt = main_text(doc)
    print(f"  text ({len(txt)} znaků, nejvýš 12000):\n{txt[:12000]}")
    lk = links(doc, url)
    print("\n  odkazy:")
    for h, tx in lk:
        if "psp.cz" in h and not re.search(r"hp\.sqw\?k=(?!13)", h):
            print(f"    {tx!r} -> {h}")
    docs = [(h, tx) for h, tx in lk if re.search(r"orig2|idd=|sd\.sqw|dokument", h, re.I)]
    for h, tx in docs[:3]:
        d, raw = page(h)
        if d is None:
            continue
        print(f"\n--- dokument {tx!r} {h}\n{main_text(d)[:3000]}")
        att = [(ah, at) for ah, at in links(d, h) if re.search(r"\.(docx?|pdf|rtf|odt)\b|orig2|priloha|download", ah, re.I)]
        for ah, at in att[:6]:
            print(f"    příloha: {at!r} -> {ah}")
        for ah, _ in att[:2]:
            try:
                r = get(ah, method="HEAD")
                print(f"      HEAD {r.status_code} {r.headers.get('Content-Type')} {r.headers.get('Content-Length')} "
                      f"{r.headers.get('Content-Disposition')}")
            except Exception as e:
                print(f"      HEAD ERR {e}")


if __name__ == "__main__":
    args = sys.argv[1:]
    osoba = next((a for a in args if a.isdigit()), "6524")
    specs = [a for a in args if ":" in a] or ["9:488"]
    safe(web_addresses)
    safe(opendata_docs)
    safe(zips)
    safe(analyze)
    safe(person, osoba)
    for s in specs:
        safe(tisk, s)
    print("\n===== KONEC")
