"""Výpis začátku textu PN tak, jak ho dostane Claude (ladicí skript, bez volání Claude).

Použití: probe_pn_text.py období číslo_SD [počet_řádků]
"""

import sys
import tempfile
from pathlib import Path

from pipeline import dokumenty, fetch, navrhy
from pipeline import navrhy_shrnuti as NS

obd, cislo = int(sys.argv[1]), int(sys.argv[2])
n = int(sys.argv[3]) if len(sys.argv) > 3 else 40
tmp = Path(tempfile.mkdtemp())
html = fetch.fetch_text(navrhy.sd_url(obd, cislo), tmp / "sd.html", conditional=False)
files = navrhy.parse_tisk_page(html, navrhy.sd_url(obd, cislo))
print("soubory:", files)
f = navrhy.pick_file(files)
raw_path, _ = fetch.fetch(f[0], tmp / "pn.bin", conditional=False)
raw = raw_path.read_bytes()
text = dokumenty.text_of(raw) or ""
print("metadata:", dokumenty.metadata(raw))
txt, zakony = NS.pn_text(text)
print(f"== text ({len(txt.split())} slov, přiložené znění: {zakony}) – prvních {n} řádků:")
print("\n".join(txt.splitlines()[:n]))
print("== řádky se jmény / podpisy (posledních 15 řádků):")
print("\n".join(txt.splitlines()[-15:]))
