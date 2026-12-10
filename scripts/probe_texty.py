"""Průzkum (ladicí skript, jen výpis do logu): plné texty vybraných návrhů zákonů
a pozměňovacích návrhů (pro ladění promptu shrnutí) + metadata souborů.

Použití: probe_texty.py [max:N] pn:10:461 zakon:10:103 ...   (druh:období:číslo SD/tisku)
Text se vypisuje nejvýš do MAX_SLOV slov.
"""

import io
import re
import sys
import time
from urllib.parse import urljoin

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from probe_metadata import meta  # noqa: E402  (nainstaluje olefile, pypdf)

import requests  # noqa: E402
from lxml import html as LH  # noqa: E402

from pipeline import config  # noqa: E402
from pipeline.fetch import decode_html  # noqa: E402

MAX_SLOV = 15000
BASE = config.PSP_BASE
S = requests.Session()
S.headers["User-Agent"] = config.USER_AGENT
_last = 0.0


def get(url, tries=5):
    global _last
    for k in range(tries):
        wait = 2.0 - (time.monotonic() - _last)
        if wait > 0:
            time.sleep(wait)
        _last = time.monotonic()
        try:
            r = S.get(url, timeout=(30, 180))
            return r if r.status_code == 200 else None
        except requests.RequestException as e:
            print(f"  [ERR {type(e).__name__}] {url} (pokus {k + 1})", flush=True)
            time.sleep(8 * (k + 1))
    return None


def page(url):
    r = get(url)
    if r is None:
        return None, [], ""
    doc = LH.fromstring(decode_html(r.content))
    node = doc.get_element_by_id("main-content", None)
    txt = " | ".join(l for l in (" ".join(t.split()) for t in (node if node is not None else doc).itertext()) if l)
    files = [(urljoin(r.url, a.get("href")), " ".join(a.text_content().split())) for a in doc.iter("a")
             if a.get("href") and "orig2" in a.get("href")]
    return doc, files, txt


def text_of(raw):
    import zipfile
    if raw[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(raw))
        xml = z.read("word/document.xml").decode("utf-8", "replace")
        xml = re.sub(r"<w:tab/>", "\t", xml)
        xml = re.sub(r"</w:p>", "\n", xml)
        xml = re.sub(r"<[^>]+>", "", xml)
        import html
        return html.unescape(xml)
    if raw[:4] == b"%PDF":
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(raw)).pages)
    return "(neznámý formát)"


def dump(kind, obd, num):
    print(f"\n{'=' * 100}\n== {kind} {obd}. období č. {num}\n{'=' * 100}", flush=True)
    if kind == "pn":
        _, files, txt = page(f"{BASE}/sqw/sd.sqw?cd={num}&o={obd}")
    else:
        _, hist, htxt = page(f"{BASE}/sqw/historie.sqw?o={obd}&t={num}")
        print("HISTORIE:", htxt[:2500])
        _, files, txt = page(f"{BASE}/sqw/text/tiskt.sqw?O={obd}&CT={num}&CT1=0")
    print("STRÁNKA:", txt[:800])
    pick = [f for f in files if re.search(r"\.docx?$", f[1], re.I) and not re.search(r"\d[a-z]\d\.", f[1])] or \
           [f for f in files if f[1].lower().endswith(".pdf") and f[1] != "Celý sněmovní tisk"]
    if not pick:
        print("!! soubor nenalezen", files)
        return
    r = get(pick[0][0])
    if r is None:
        print("!! nestaženo")
        return
    try:
        print("METADATA:", meta(r.content, pick[0][1]))
    except Exception as e:
        print("METADATA !!", e)
    t = text_of(r.content)
    words = t.split()
    print(f"SOUBOR {pick[0][1]}, slov {len(words)}\n----- TEXT -----")
    out, n = [], 0
    for line in t.splitlines():
        line = " ".join(line.split())
        if not line:
            continue
        n += len(line.split())
        out.append(line)
        if n > MAX_SLOV:
            out.append(f"[… zkráceno, celkem {len(words)} slov]")
            break
    print("\n".join(out))
    print("----- KONEC TEXTU -----", flush=True)


if __name__ == "__main__":
    for a in sys.argv[1:]:
        if a.startswith("max:"):
            MAX_SLOV = int(a[4:])
            continue
        k, o, n = a.split(":")
        try:
            dump(k, o, n)
        except Exception as e:
            print(f"!! {a}: {type(e).__name__}: {e}")
    print("\n===== KONEC")
