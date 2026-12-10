"""Zkouška (ladicí skript, jen výpis do logu): přílohy tisků bez důvodové zprávy v hlavním
souboru (hlavně státní rozpočet) – které soubory tisk má a jak začínají.

Použití: probe_prilohy.py [období …]   (bez čísel: návrhy zákonů o státním rozpočtu v 9. a 10. obd.)
"""

import logging
import re
import sys
import tempfile
from pathlib import Path

from pipeline import config, navrhy, opendata

logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s")
config.CACHE_DIR = Path(tempfile.mkdtemp())
periods = {int(x) for x in sys.argv[1:]} or {9, 10}
tisky, _ = navrhy.load_tables(opendata.download_opendata("tisky.zip"), None, periods)
rozpocty = sorted((k for k, t in tisky.items() if t.zakon and re.search(r"(?i)o\s+státním\s+rozpočtu", t.uplny_nazev or t.nazev)),
                  reverse=True)
print("tisky o státním rozpočtu:", [(k, tisky[k].nazev) for k in rozpocty])
rozpocty = [k for k in rozpocty if not re.search(r"(?i)novel|mění", tisky[k].nazev + tisky[k].uplny_nazev)] or rozpocty
st = navrhy.Stahovani(40)
for obd, ct in rozpocty[:4]:
    print(f"\n===== tisk {ct}/{obd}: {tisky[(obd, ct)].nazev}")
    html = st.page(navrhy.tisk_url(obd, ct), config.CACHE_DIR / f"t{obd}-{ct}.html")
    files = navrhy.parse_tisk_page(html or "", navrhy.tisk_url(obd, ct))
    for url, name in files:
        print("  soubor:", name, url)
    by_stem = {}
    for f in files:
        m = re.fullmatch(r"(t\d{4}[a-z]\d)\.(docx?|pdf)", f[1], re.I)
        if m:
            by_stem.setdefault(m.group(1).lower(), []).append(f)
    for stem, fs in sorted(by_stem.items()):
        f = navrhy.pick_file(fs)
        info = navrhy.file_info(st, obd, f)
        text = (info or {}).get("text") or ""
        ls = text.split("\n")
        print(f"\n  --- {f[1]}: {len(ls)} řádků, {len(text.split())} slov")
        print("  začátek:", [x[:100] for x in ls[:12]])
        hits = [(i, x[:110]) for i, x in enumerate(ls) if len(x) < 140 and re.search(r"(?i)důvodov|odůvodn|obecná část|zvláštní část", x)]
        print("  nadpisy:", hits[:15])
print("\n===== KONEC")
