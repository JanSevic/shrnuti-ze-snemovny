"""Průzkum (ladicí skript, jen výpis do logu): dá se zjistit, zda byl písemný
pozměňovací návrh (sněmovní dokument typu 13) platně podán, tj. zda se k němu
někdo přihlásil v podrobné rozpravě 2. čtení?

Zkoumá: (1) stránku SD sd.sqw?cd=&o=, (2) HTML řádku na ppn.sqw, (3) souhrnný
tisk „Pozměňovací a jiné návrhy“ (tisky_za) – zda obsahuje čísla SD,
(4) zmínky o SD v textech projevů (vyžaduje dist/ z diag workflow – parametr osoba).

Použití: probe_platnost.py [obdobi] [ct] [osoba]   výchozí 10 94 6524
"""

import gzip
import io
import json
import re
import sys
import time
import zipfile
from collections import Counter
from pathlib import Path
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
ORG = lambda obd: 165 - 1 + int(obd)  # id_obdobi = OBD + 164 (dokumentace k=1309)


def get(url, tries=4):
    global _last
    for k in range(tries):
        wait = 2.0 - (time.monotonic() - _last)
        if wait > 0:
            time.sleep(wait)
        _last = time.monotonic()
        t = time.monotonic()
        try:
            r = S.get(url, timeout=(30, 180))
            print(f"  [{r.status_code} {time.monotonic() - t:.1f}s {len(r.content)} B] {url}", flush=True)
            return r
        except requests.RequestException as e:
            print(f"  [ERR {type(e).__name__}] {url} (pokus {k + 1})", flush=True)
            time.sleep(10 * (k + 1))
    return None


def section(t):
    print(f"\n{'=' * 100}\n== {t}\n{'=' * 100}", flush=True)


def text_of(content):
    doc = LH.fromstring(decode_html(content))
    node = doc.get_element_by_id("main-content", None)
    node = node if node is not None else doc
    for bad in node.xpath(".//script|.//style"):
        bad.drop_tree()
    return doc, "\n".join(l for l in (" ".join(t.split()) for t in node.itertext()) if l)


def docx_text(raw):
    z = zipfile.ZipFile(io.BytesIO(raw))
    xml = z.read("word/document.xml").decode("utf-8", "replace")
    xml = re.sub(r"</w:p>", "\n", xml)
    return re.sub(r"<[^>]+>", "", xml)


def safe(fn, *a):
    try:
        return fn(*a)
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"!! {fn.__name__}: {type(e).__name__}: {e}", flush=True)


SD = []
TZ = []
TISKY = []


def load():
    section("0. Načtení sd.zip a tisky.zip")
    for name in ("sd.zip", "tisky.zip"):
        r = get(f"{config.OPENDATA_BASE}/{name}")
        z = zipfile.ZipFile(io.BytesIO(r.content))
        for n in z.namelist():
            if n == "sd_dokument.unl":
                SD.extend(iter_records(z.read(n)))
            elif n == "tisky_za.unl":
                TZ.extend(iter_records(z.read(n)))
            elif n == "tisky.unl":
                TISKY.extend(iter_records(z.read(n)))
    print(len(SD), len(TZ), len(TISKY))


def sd_pages(obd, ct, osoba):
    section("1. Stránky jednotlivých SD (sd.sqw?cd=…&o=…) a HTML řádků ppn.sqw")
    mine = [r for r in SD if r[1] == str(ORG(obd)) and r[3] == "13" and r[7] == osoba]
    print(f"  SD osoby {osoba} v {obd}. obd.: {[(r[2], r[6]) for r in mine]}")
    for r in mine[:3]:
        x = get(f"{BASE}/sqw/sd.sqw?cd={r[2]}&o={obd}")
        if x is not None and x.status_code == 200:
            _, t = text_of(x.content)
            i = t.find(r[2])
            print(f"\n--- SD {r[2]}: text ({len(t)} znaků), od výskytu čísla:\n{t[max(0, i - 200):i + 2500]}")
    x = get(f"{BASE}/sqw/ppn.sqw?id={osoba}")
    if x is not None:
        html = decode_html(x.content)
        i = html.find(">" + (mine[0][2] if mine else "461") + "<")
        print(f"\n--- HTML ppn.sqw kolem prvního řádku:\n{html[max(0, i - 800):i + 1500]}")
        # třídy a obrázky v tabulce – nějaký příznak stavu?
        print("  třídy:", Counter(re.findall(r'class="([^"]+)"', html)).most_common(30))
        print("  img/title:", Counter(re.findall(r'(?:alt|title)="([^"]+)"', html)).most_common(20))


def souhrnny(obd, ct, osoba):
    section(f"2. Souhrnné tisky „Pozměňovací a jiné návrhy“ (tisky_za) k tisku {ct}/{obd}. obd.")
    org = str(ORG(obd))
    ids = {r[0] for r in TISKY if r[7] == org and r[3] == str(ct)}
    print(f"  id_tisk: {ids}")
    zas = [r for r in TZ if r[0] in ids]
    for r in zas:
        print(f"    /{r[1]} druh={r[3]} {r[4]!r} | {(r[5] or '')[:140]!r}")
    pjn = [r for r in zas if re.search(r"pozměňovací", (r[5] or "") + (r[4] or ""), re.I)]
    sd_nums = {r[2] for r in SD if r[1] == org and r[3] == "13" and r[6] == str(ct)}
    mine = {r[2] for r in SD if r[1] == org and r[3] == "13" and r[6] == str(ct) and r[7] == osoba}
    print(f"  SD k tisku: {len(sd_nums)}, z toho osoby {osoba}: {sorted(mine, key=int)}")
    for r in pjn[:3]:
        page = get(f"{BASE}/sqw/text/tiskt.sqw?O={obd}&CT={ct}&CT1={r[1]}")
        if page is None or page.status_code != 200:
            continue
        doc, t = text_of(page.content)
        print(f"\n--- tisk {ct}/{r[1]}: {t[:600]}")
        files = [(urljoin(page.url, a.get("href")), " ".join(a.text_content().split())) for a in doc.iter("a")
                 if a.get("href") and "orig2" in a.get("href")]
        print("   soubory:", files)
        dx = [h for h, n in files if n.lower().endswith(".docx")]
        if not dx:
            continue
        f = get(dx[0])
        txt = docx_text(f.content)
        words = len(txt.split())
        found = sorted({m for m in re.findall(r"(?:SD|sněmovní(?:ho|m)? dokument(?:u|em)?|dokumentu? č\.?)\s*(?:č\.\s*)?(\d{1,5})", txt)}, key=int)
        print(f"   slov {words}; čísla za 'SD/sněmovní dokument': {found[:80]} (celkem {len(found)})")
        print(f"   z toho SD osoby {osoba}: {sorted(set(found) & mine, key=int)}; "
              f"všech SD k tisku nalezeno {len(set(found) & sd_nums)} z {len(sd_nums)}")
        for m in list(re.finditer(r"SD|sněmovní[^\n]{0,15}dokument", txt))[:6]:
            print("   …", " ".join(txt[max(0, m.start() - 250):m.start() + 250].split()))
        print("   začátek:", " ".join(txt.split())[:2500])


def projevy(obd):
    section(f"3. Zmínky o sněmovních dokumentech v textech projevů ({obd}. obd., dist/)")
    d = Path("dist/data") / str(obd) / "s"
    if not d.exists():
        print("  dist/ chybí (spusť workflow s parametrem osoba)")
        return
    pat = re.compile(r"(?:sněmovní(?:ho|m)? dokument\w*|SD|systému pod číslem|pod číslem)\s*(?:č\.\s*)?(\d{1,5})", re.I)
    hits, examples, files = Counter(), [], 0
    for f in d.glob("*.json.gz"):
        files += 1
        data = json.loads(gzip.decompress(f.read_bytes()))
        for m in pat.finditer(json.dumps(data, ensure_ascii=False)):
            hits[m.group(0)[:25].lower()] += 1
            if len(examples) < 12:
                s = json.dumps(data, ensure_ascii=False)
                examples.append(s[max(0, m.start() - 200):m.end() + 100])
    print(f"  souborů {files}, zmínek {sum(hits.values())}; tvary: {hits.most_common(15)}")
    for e in examples:
        print("   …", e)


if __name__ == "__main__":
    a = sys.argv[1:]
    obd, ct, osoba = (a + ["10", "94", "6524"][len(a):])[:3]
    safe(load)
    safe(sd_pages, obd, ct, osoba)
    safe(souhrnny, obd, ct, osoba)
    safe(souhrnny, "9", "488", "6479")
    safe(projevy, obd)
    print("\n===== KONEC")
