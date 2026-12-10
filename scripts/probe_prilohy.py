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
args = sys.argv[1:]  # „10:324 9:802“ nebo nic
periods = {int(a.split(":")[0]) for a in args} or {9, 10}
tisky, _ = navrhy.load_tables(opendata.download_opendata("tisky.zip"), None, periods)
for k, t in sorted(tisky.items()):
    if re.search(r"(?i)rozpo", t.nazev + " " + t.uplny_nazev):
        print("rozpočet:", k, t.zakon, t.vladni, repr(t.nazev), repr(t.uplny_nazev[:120]))
rozpocty = [tuple(map(int, a.split(":"))) for a in args if ":" in a]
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
    t = tisky[(obd, ct)]
    hlavni = navrhy.file_info(st, obd, navrhy.pick_file(files, navrhy.main_file_pattern(ct)))
    if hlavni and hlavni.get("text"):
        res = navrhy.with_attachments(st, obd, ct, html, hlavni, t.rozpocet)
        print("\n  with_attachments: dz_soubor", res.get("dz_soubor"), "; podklady:",
              [(x["svazek"], x["soubor"], len(x["text"].split()), x["text"].split("\n")[:3]) for x in res.get("podklady") or []])
print("\n===== KONEC")
