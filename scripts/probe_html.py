"""Průzkum (ladicí skript, jen výpis do logu): surové HTML stránek psp.cz potřebných pro přehled
návrhů – kvůli napsání parserů (seznam PN osoby s daty, stránka SD, soubory tisku, historie,
souhrnný tisk) – a dostupnost usnesení výborů / komplexních pozměňovacích návrhů (tisky_za).

Použití: probe_html.py [osoba …]   (výchozí 6524)
"""

import io
import re
import sys
import zipfile

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from probe_texty import get  # noqa: E402

from lxml import html as LH  # noqa: E402

from pipeline import config  # noqa: E402
from pipeline.fetch import decode_html  # noqa: E402
from pipeline.unl import iter_records  # noqa: E402

B = config.PSP_BASE


def dump(url, n=7000):
    print(f"\n{'=' * 100}\n== {url}\n{'=' * 100}", flush=True)
    r = get(url)
    if r is None:
        print("!! nestaženo")
        return
    html = decode_html(r.content)
    doc = LH.fromstring(html)
    node = doc.get_element_by_id("main-content", None)
    raw = LH.tostring(node if node is not None else doc, encoding="unicode")
    raw = re.sub(r"\s+", " ", raw)
    print(f"(délka {len(raw)} znaků; výpis prvních {n})")
    print(raw[:n], flush=True)


def tisky_za(obd, ct):
    r = get(f"{config.OPENDATA_BASE}/tisky.zip")
    z = zipfile.ZipFile(io.BytesIO(r.content))
    print("\nsoubory v tisky.zip:", z.namelist())
    org = str(obd + 164)
    rows = [t for t in iter_records(z.read("tisky.unl")) if t[7] == org and t[3] == str(ct)]
    print(f"\ntisky {ct}/{obd} (všechny cislo_za):")
    for t in rows:
        print("  ", t[:16])
    if "tisky_za.unl" in z.namelist():
        print("tisky_za (prvních 30):", list(iter_records(z.read("tisky_za.unl")))[:30])
    return rows


if __name__ == "__main__":
    osoby = sys.argv[1:] or ["6524"]
    for o in osoby:
        dump(f"{B}/sqw/ppn.sqw?id={o}", 12000)
    dump(f"{B}/sqw/sd.sqw?cd=461&o=10")
    dump(f"{B}/sqw/text/tiskt.sqw?O=10&CT=103&CT1=0")
    dump(f"{B}/sqw/historie.sqw?o=10&t=103", 12000)
    dump(f"{B}/sqw/text/tiskt.sqw?O=9&CT=488&CT1=7")
    for t in tisky_za(10, 67):
        if t[4] and t[4] != "0":
            dump(f"{B}/sqw/text/tiskt.sqw?O=10&CT=67&CT1={t[4]}", 4000)
    print("\n===== KONEC")
