"""Zkouška (ladicí skript, jen výpis do logu): stáhne texty vybraných tisků a vypíše řádky,
podle kterých se hledá důvodová zpráva (pipeline/navrhy_shrnuti.split_navrh).

Použití: probe_dz.py období čt [čt …]
"""

import logging
import sys
import tempfile
from pathlib import Path

from pipeline import config, navrhy
from pipeline import navrhy_shrnuti as NS

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
config.CACHE_DIR = Path(tempfile.mkdtemp())
obd = int(sys.argv[1])
st = navrhy.Stahovani(30)
for ct in map(int, sys.argv[2:]):
    print(f"\n===== tisk {ct}/{obd}")
    html = st.page(navrhy.tisk_url(obd, ct), config.CACHE_DIR / f"t{ct}.html")
    files = navrhy.parse_tisk_page(html or "", navrhy.tisk_url(obd, ct))
    print("soubory:", files)
    f = navrhy.pick_file(files, navrhy.main_file_pattern(ct, 0)) or navrhy.pick_file(files)
    info = navrhy.file_info(st, obd, f)
    if not info or not info.get("text"):
        print("bez textu", info and {k: v for k, v in info.items() if k != "meta"})
        continue
    ls = info["text"].split("\n")
    print(f"řádků {len(ls)}, slov {sum(len(x.split()) for x in ls)}")
    for i, x in enumerate(ls):
        if len(x) < 120 and any(s in x.lower() for s in ("zpráv", "zprav", "obecná", "zvláštní", "odůvodnění")):
            print(f"  {i:5d}: {x}")
    nav, ob, zv = NS.split_navrh(ls)
    print("split:", len(nav), len(ob), len(zv))
    print("prvních 15 řádků:", ls[:15])
print("\n===== KONEC")
