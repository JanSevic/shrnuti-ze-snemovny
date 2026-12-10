"""Ladicí skript: názvy tisků (z tisky.zip). Použití: probe_nazvy.py období čt …"""

import sys

from pipeline import navrhy, opendata

obd = int(sys.argv[1])
tisky, _ = navrhy.load_tables(opendata.download_opendata("tisky.zip"), None, {obd})
for ct in map(int, sys.argv[2:]):
    t = tisky.get((obd, ct))
    print(f"{ct}/{obd}:", t and (t.nazev, t.uplny_nazev, t.predlozeno, t.vladni))
print("===== KONEC")
