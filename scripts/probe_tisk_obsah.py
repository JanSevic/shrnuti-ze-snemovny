"""Obsah jednoho tisku pro ruční kontrolu (ladicí skript, bez Claude): které zákony tisk mění,
začátek obecné části důvodové zprávy a usnesení výborů. Nic nenasazuje.

Použití: probe_tisk_obsah.py období číslo_tisku
"""

import re
import sys
import tempfile
from pathlib import Path

from pipeline import config, navrhy, opendata
from pipeline import navrhy_shrnuti as NS

obd, ct = int(sys.argv[1]), int(sys.argv[2])
dist, work = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
config.STATE_DIR = Path(tempfile.mkdtemp())
people = opendata.load_people(opendata.download_opendata("poslanci.zip"))
navrhy.build(people, dist, work, {obd}, only={(obd, ct)}, only_pn=set())
w = NS.load_work(work)
t = next(t for t in w["tisky"] if t["ct"] == ct)
print(f"===== {t['id']} {t['nazev']}\n{t.get('uplny_nazev')}\nnavrhovatel: {t.get('navrhovatel')} {t.get('predkladatele')}")
p = NS.tisk_parts(t)
print("slov:", p["slov"] if p else None, {k: v for k, v in (p or {}).get("w", {}).items()})
for line in (p or {}).get("par") or []:
    if re.match(r"\s*(ČÁST|Část|Změna|Čl\.|Článek|HLAVA)", line) or re.search(r"zákon[a]? č\. \d+/\d+ Sb\., .{0,80}se mění", line):
        print("  |", line[:200])
print("\n--- obecná část (začátek)")
for line in ((p or {}).get("ob") or [])[:80]:
    print("  ", line[:300])
print("\n--- usnesení výborů:", [(u["cislo"], u["nazev"], len(u["text"].split())) for u in t.get("usneseni") or []])
for u in t.get("usneseni") or []:
    print(f"\n--- {u['cislo']} {u['nazev']}")
    print("\n".join(l[:300] for l in u["text"].split("\n")[:60]))
print("===== KONEC")
