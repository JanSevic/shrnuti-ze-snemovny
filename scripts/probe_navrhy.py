"""Zkouška (ladicí skript, jen výpis do logu): stažení a příprava návrhů na skutečných datech
psp.cz – pipeline/navrhy.py nad posledním hotovým webem v dist/ (diag workflow ho stáhne,
když je vyplněná osoba). Claude nevolá, nic nenasazuje.

Použití: probe_navrhy.py [období, např. 10] [minut stahování] [osoba …]
"""

import json
import os
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

obd = sys.argv[1] if len(sys.argv) > 1 else "10"
os.environ["NAVRHY_FETCH_MINUTES"] = sys.argv[2] if len(sys.argv) > 2 else "30"
osoby = [int(x) for x in sys.argv[3:]]

from pipeline import config, navrhy, opendata  # noqa: E402
from pipeline import navrhy_shrnuti as NS  # noqa: E402
import logging  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
dist = Path("dist")
if not (dist / "data" / obd / "people.json").exists():
    sys.exit("chybí dist/data/<obd>/people.json – spusť diag workflow s vyplněnou osobou")
work = Path(tempfile.mkdtemp())
t0 = time.monotonic()
people = opendata.load_people(opendata.download_opendata("poslanci.zip"))
navrhy.build(people, dist, work, {int(obd)})
print(f"\n== doba {(time.monotonic() - t0) / 60:.1f} min")

w = NS.load_work(work)
T, P = w["tisky"], w["pn"]
print(f"tisky: {len(T)}, z toho návrhy zákonů {sum(t['zakon'] for t in T)}, ke shrnutí {sum(t['shrnout'] for t in T)}, "
      f"s textem {sum(bool(t['text']) for t in T)}")
print(f"PN: {len(P)}, ke shrnutí {sum(p['shrnout'] for p in P)}, s textem {sum(bool(p['text']) for p in P)}, "
      f"s datem {sum(bool(p['datum']) for p in P)}")
print("soubory tisků:", Counter((t["soubor"] or "-").rsplit(".", 1)[-1] for t in T))
U = [(t["id"], len(t.get("usneseni") or []), sum(len(u["text"].split()) for u in t.get("usneseni") or [])) for t in T]
print(f"usnesení výborů: u {sum(1 for x in U if x[1])} tisků, celkem {sum(x[1] for x in U)}; slov (nejvíc):",
      sorted(U, key=lambda x: -x[2])[:8])
zak = json.loads((dist / "data" / obd / "zakony.json").read_text()) if (dist / "data" / obd / "zakony.json").exists() else []
print(f"zakony.json: {len(zak)} návrhů zákonů; s důvodovou zprávou z přílohy:", [z["id"] for z in zak if z.get("dz_url")])
print("druhy (vládní/ostatní):", Counter(z["vladni"] for z in zak))
q = NS.NavrhyFronta(w, {})
kinds = Counter(j["kind"] for j in q.jobs)
print(f"úloh: {dict(kinds)}; PN v dávkách: {sum(len(j['items']) for j in q.jobs if j['kind'] == 'pn')}")
print("počty odrážek:", Counter(j["n"] for j in q.jobs if j["kind"] == "zakon"))
bez_dz = [t["id"] for k, t in q.tisky.items() if t["text"] and t.get("zakon") and q.parts[k] and not q.parts[k]["ob"]]
print(f"návrhy zákonů bez rozpoznané důvodové zprávy: {len(bez_dz)} {bez_dz[:15]}")
nej = sorted(((p["slov"], k, p["n"], p["w"]) for k, p in q.parts.items() if p), reverse=True)[:8]
print("nejdelší tisky (slov, tisk, odrážek, slov po částech):", nej)
for tid, v in q.velke.items():
    print(f"po dílech: {tid}: {len(v['hs'])} dílů:", v["popisy"])
for k, p in q.parts.items():
    if p and p["pod"]:
        print("podklady rozpočtu:", k, p["w"]["pod"], "slov")
pole = [k for k, t in q.tisky.items() if t["text"] and ("PAGEREF" in t["text"] or "TOC \\" in t["text"])]
print("tisky s kódy polí Wordu v surovém textu (čistí se při skládání promptu):", len(pole))
for j in q.jobs[-3:]:
    print("nejnovější úloha:", j["kind"], j["datum"], j.get("id") or [i["id"] for i in j["items"]])

nd = dist / "data" / obd / "n"
files = list(nd.glob("*.json"))
mimo = Counter()
pred = 0
for f in files:
    d = json.loads(f.read_text())
    for x in d["zakony"] + d["pn"]:
        for m in x["mimo"]:
            mimo[(m[2], m[1])] += 1
    pred += sum(1 for p in d["pn"] if p["prednesen"])
print(f"\nosob s návrhy: {len(files)}; PN přednesených podle souhrnného tisku (u osob): {pred}")
print("zvýrazněné organizace (nejčastější):")
for (druh, v), n in mimo.most_common(40):
    print(f"  {n:4d}× {druh}: {v}")
for o in osoby:
    f = nd / f"{o}.json"
    print(f"\n===== n/{o}.json")
    print(f.read_text()[:6000] if f.exists() else "(chybí)")
print("\n===== KONEC")
