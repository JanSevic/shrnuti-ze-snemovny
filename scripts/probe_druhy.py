"""Zkouška (ladicí skript, jen výpis do logu): číselník druhů tisků (druh_tisku) a počty tisků
9. a 10. období podle druhu s ukázkou názvů – aby se mezi návrhy zákonů nic nevynechalo."""

from collections import defaultdict

from pipeline import opendata
from pipeline.unl import read_from_zip, to_int

z = opendata.download_opendata("tisky.zip")
druhy = {}
for r in read_from_zip(z, r"^druh_tisku\.unl$", ["id_druh", "druh_tisk", "popis"]):
    druhy[to_int(r["id_druh"])] = (r["druh_tisk"], r["popis"])
cols = ["id_tisk", "id_druh", "id_stav", "ct", "cislo_za", "id_navrh", "id_org", "id_org_obd", "id_osoba", "navrhovatel",
        "nazev_tisku", "predlozeno", "rozeslano", "dal", "tisk_tisk", "uplny_nazev_tisku"]
by = defaultdict(list)
for r in read_from_zip(z, r"^tisky\.unl$", cols):
    if to_int(r["id_org_obd"]) in (173, 174) and not to_int(r["cislo_za"]):
        by[to_int(r["id_druh"])].append(f'{r["ct"]}/{to_int(r["id_org_obd"]) - 164}: {r["nazev_tisku"]}')
for d in sorted(set(druhy) | set(by)):
    print(f"{d:3d} {druhy.get(d)}: {len(by.get(d, []))} tisků")
    for x in by.get(d, [])[:4]:
        print("      ", x[:140])
print("===== KONEC")
