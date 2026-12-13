"""Průzkum, 2. kolo (ladicí skript, jen výpis do logu): dokumentace tabulek tisků
a sněmovních dokumentů, počty návrhů po obdobích, ukázka délky textů
pozměňovacích návrhů a návrhů zákonů, adresy webu po přesměrování.

Použití: probe_tisky2.py [počet_vzorků_PN]
"""

import io
import re
import sys
import time
import zipfile
from collections import Counter, defaultdict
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
OBD = {170: 6, 171: 7, 172: 8, 173: 9, 174: 10}


def get(url, method="GET", tries=3):
    global _last
    for k in range(tries):
        wait = 2.0 - (time.monotonic() - _last)
        if wait > 0:
            time.sleep(wait)
        _last = time.monotonic()
        t = time.monotonic()
        try:
            r = S.request(method, url, timeout=(30, 180))
            print(f"  [{r.status_code} {time.monotonic() - t:.1f}s {len(r.content)} B] {url}", flush=True)
            return r
        except requests.RequestException as e:
            print(f"  [ERR {type(e).__name__}] {url} (pokus {k + 1})", flush=True)
            time.sleep(10 * (k + 1))
    return None


def section(t):
    print(f"\n{'=' * 100}\n== {t}\n{'=' * 100}", flush=True)


def doc_of(r):
    return LH.fromstring(decode_html(r.content))


def main_text(doc):
    node = doc.get_element_by_id("main-content", None)
    node = node if node is not None else doc
    for bad in node.xpath(".//script|.//style"):
        bad.drop_tree()
    return "\n".join(l for l in (" ".join(t.split()) for t in node.itertext()) if l)


def safe(fn, *a):
    try:
        return fn(*a)
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"!! {fn.__name__}: {type(e).__name__}: {e}", flush=True)


def words_docx(raw):
    try:
        z = zipfile.ZipFile(io.BytesIO(raw))
        xml = z.read("word/document.xml").decode("utf-8", "replace")
    except Exception:
        return None, None
    xml = re.sub(r"</w:p>", "\n", xml)
    text = re.sub(r"<[^>]+>", "", xml)
    return len(text.split()), text


# --------------------------------------------------------------------------- 1

def web():
    section("1. Adresy webu (s následováním přesměrování)")
    for u in [
        "https://jansevic.cz/shrnuti-ze-snemovny/",
        "https://www.jansevic.cz/shrnuti-ze-snemovny/data/periods.json",
        "https://jansevic.cz/psp-app/",
        "https://www.jansevic.cz/psp-app/data/periods.json",
        "https://jansevic.github.io/psp-app/",
        "https://jansevic.github.io/PSP-app/",
    ]:
        try:
            r = S.get(u, timeout=30)
            hist = " → ".join(f"{h.status_code} {h.headers.get('Location')}" for h in r.history)
            title = re.search(r"<title>(.*?)</title>", r.text, re.S)
            print(f"{u}\n    {hist or '(bez přesměrování)'} → {r.status_code} {r.url}"
                  f"  {('title=' + repr(title.group(1).strip())) if title else repr(r.text[:150])}")
        except Exception as e:
            print(f"ERR {u}: {e}")


# --------------------------------------------------------------------------- 2

def docs():
    section("2. Dokumentace tabulek: Sněmovní tisky (k=1303) a Sněmovní dokumenty (k=1309)")
    for k in (1303, 1309):
        r = get(f"{BASE}/sqw/hp.sqw?k={k}")
        if r is not None and r.status_code == 200:
            print(f"\n--- k={k}\n{main_text(doc_of(r))[:20000]}")


# --------------------------------------------------------------------------- 3

T = {}


def load():
    section("3. Načtení tisky.zip a sd.zip")
    for name in ("tisky.zip", "sd.zip"):
        r = get(f"{config.OPENDATA_BASE}/{name}")
        z = zipfile.ZipFile(io.BytesIO(r.content))
        for n in z.namelist():
            if n.endswith(".unl"):
                T[n[:-4]] = list(iter_records(z.read(n)))
    print({k: len(v) for k, v in T.items()})


def stats():
    section("4. Počty po obdobích (indexy sloupců odhadnuté; ověřit s dokumentací v oddílu 2)")
    druh = {r[0]: r[2] for r in T["druh_tisku"]}
    navrh = {r[0]: r[1] for r in T["typ_zakon"]}
    tisky = {r[0]: r for r in T["tisky"]}
    pred = defaultdict(list)
    for r in T["predkladatel"]:
        pred[r[0]].append(r)
    for org in (172, 173, 174):
        rows = [r for r in T["tisky"] if r[7] == str(org)]
        print(f"\n--- {OBD[org]}. období (id_org_obd {org}): {len(rows)} tisků")
        print("  druhy:", Counter(druh.get(r[1], r[1]) for r in rows).most_common(15))
        laws = [r for r in rows if r[5] is not None]
        print(f"  s typem navrhovatele (id_navrh): {len(laws)}:",
              Counter(navrh.get(r[5], r[5]) for r in laws).most_common())
        with_pred = [r for r in rows if r[0] in pred]
        print(f"  tisků se záznamem v predkladatel: {len(with_pred)}; druhy:",
              Counter(druh.get(r[1], r[1]) for r in with_pred).most_common(8),
              "; navrh:", Counter(navrh.get(r[5], r[5]) for r in with_pred).most_common(8))
        persons = Counter(p[1] for r in with_pred for p in pred[r[0]])
        print(f"  osob v predkladatel: {len(persons)}, nejčastější: {persons.most_common(8)}")
        print("  poradi:", Counter(p[2] for r in with_pred for p in pred[r[0]]).most_common(6),
              " sl.3:", Counter(p[3] for r in with_pred for p in pred[r[0]]).most_common())
        for r in with_pred[:3] + with_pred[-3:]:
            print(f"    tisk {r[3]} druh={druh.get(r[1])} navrh={navrh.get(r[5])} stav={r[2]} navrhovatel={r[9]!r} "
                  f"id_osoba={r[8]} {r[10][:60]!r} předkl.={[(p[1], p[2], p[3]) for p in pred[r[0]]][:6]}")
        flagged = [(r[3], p) for r in with_pred for p in pred[r[0]] if p[3] == "1"]
        print(f"  sl.3 = 1 ({len(flagged)}):", flagged[:8])
    # kontrola na osobě 6524 (psp.cz uvádí 8 tisků v 10. období)
    mine = [tisky[t][3] for t, ps in pred.items() if any(p[1] == "6524" for p in ps) and t in tisky
            and tisky[t][7] == "174"]
    print(f"\nOsoba 6524 v predkladatel (10. obd.): {sorted(mine, key=int)} (psp.cz: 24,120,138,146,205,206,214,313)")

    section("5. Sněmovní dokumenty (sd_dokument)")
    sd = T["sd_dokument"]
    for org in (170, 171, 172, 173, 174):
        rows = [r for r in sd if r[1] == str(org)]
        pn = [r for r in rows if r[3] == "13"]
        print(f"  {OBD[org]}. obd.: {len(rows)} dokumentů, typ 13: {len(pn)}, bez osoby: {sum(1 for r in pn if not r[7])}, "
              f"bez tisku: {sum(1 for r in pn if not r[6])}, různých autorů: {len({r[7] for r in pn})}, "
              f"různých tisků: {len({r[6] for r in pn})}, od {min(r[8] for r in rows)[:10]} do {max(r[8] for r in rows)[:10]}")
        per = Counter(r[7] for r in pn)
        vals = sorted(per.values())
        if vals:
            print(f"      PN na autora: medián {vals[len(vals)//2]}, max {vals[-1]}, nejčastější {per.most_common(5)}")
    print("  ukázka typ 12:", [r for r in sd if r[3] == "12"][:3])
    r6524 = [r for r in sd if r[7] == "6524" and r[1] == "174"]
    print(f"  6524 v 10. obd.: {len(r6524)} (psp.cz ppn.sqw: 16) – čísla {[r[2] for r in r6524]}")


# --------------------------------------------------------------------------- 6

def sd_list():
    section("6. Seznam sněmovních dokumentů sd.sqw?o=10 (popis, přípony, velikosti)")
    r = get(f"{BASE}/sqw/sd.sqw?o=10")
    if r is None or r.status_code != 200:
        return
    d = doc_of(r)
    txt = main_text(d)
    print(f"  text {len(txt)} znaků, začátek:\n{txt[:3000]}")
    lk = [(urljoin(r.url, a.get("href")), " ".join(a.text_content().split())) for a in d.iter("a") if a.get("href")]
    files = [(h, t) for h, t in lk if "orig2" in h]
    print(f"  odkazů na soubory: {len(files)}; přípony: {Counter(t.rsplit('.', 1)[-1].lower() for _, t in files)}")
    other = [(h, t) for h, t in lk if re.search(r"sd\.sqw|pg=|str=|page", h)]
    print("  stránkování/odkazy sd.sqw:", other[:15])


def sample_pn(n):
    section(f"7. Vzorek {n} pozměňovacích návrhů z 10. a 9. období: přípona, velikost, počet slov")
    sd = [r for r in T["sd_dokument"] if r[3] == "13" and r[1] in ("173", "174")]
    step = max(1, len(sd) // n)
    picks = sd[::step][:n]
    # soubor zjistíme ze stránky osoby ppn.sqw (id dokumentu → odkaz orig2)
    by_person = defaultdict(list)
    for r in picks:
        by_person[r[7]].append(r[0])
    wc = []
    for osoba, ids in list(by_person.items())[:n]:
        r = get(f"{BASE}/sqw/ppn.sqw?id={osoba}")
        if r is None or r.status_code != 200:
            continue
        d = doc_of(r)
        for a in d.iter("a"):
            t = " ".join(a.text_content().split())
            m = re.match(r"(\d+)-\d+\.(\w+)$", t)
            if not m or m.group(1) not in ids:
                continue
            ext = m.group(2).lower()
            f = get(urljoin(r.url, a.get("href")))
            if f is None or f.status_code != 200:
                continue
            w, text = words_docx(f.content) if ext == "docx" else (None, None)
            wc.append((ext, len(f.content), w))
            print(f"    {t}: {ext} {len(f.content)} B, slov {w}")
            if text and len(wc) <= 3:
                print("      ukázka textu:", " ".join(text.split())[:700])
    ws = sorted(x[2] for x in wc if x[2])
    if ws:
        print(f"  slov (docx): n={len(ws)} medián {ws[len(ws)//2]} průměr {sum(ws)//len(ws)} max {ws[-1]}")
    print("  přípony:", Counter(x[0] for x in wc))


def law_text():
    section("8. Text návrhu zákona (tiskt.sqw) – co je ke stažení")
    for o, ct in (("10", "24"), ("10", "206")):
        r = get(f"{BASE}/sqw/text/tiskt.sqw?O={o}&CT={ct}&CT1=0")
        if r is None or r.status_code != 200:
            continue
        d = doc_of(r)
        lk = [(urljoin(r.url, a.get("href")), " ".join(a.text_content().split())) for a in d.iter("a") if a.get("href")]
        print(f"\n--- {o}/{ct}: text stránky {main_text(d)[:1500]}")
        files = [(h, t) for h, t in lk if re.search(r"orig2|\.pdf|\.docx?|tisky/", h, re.I)]
        for h, t in files[:10]:
            print(f"    {t!r} -> {h}")
        for h, t in files[:2]:
            f = get(h)
            if f is None:
                continue
            ct_ = f.headers.get("Content-Type")
            w = words_docx(f.content)[0] if f.content[:2] == b"PK" else None
            print(f"      {ct_} {len(f.content)} B, slov (docx) {w}, začátek {f.content[:8]!r}")


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 15
    safe(web)
    safe(docs)
    safe(load)
    safe(stats)
    safe(sd_list)
    safe(sample_pn, n)
    safe(law_text)
    print("\n===== KONEC")
