"""Zkouška skutečného shrnutí návrhů (ladicí skript, čerpá limit předplatného – spouštět jen se
souhlasem autora): stáhne jen vybrané tisky a PN k nim, shrne je přes Claude a vypíše výsledek,
kontrolu odrážek a spotřebu limitu u každého volání. Nic nenasazuje ani neukládá do GitHub Release.

Použití: probe_shrnuti_navrhy.py období čísla_tisků_k_shrnutí tisky_s_PN
  tisky_s_PN: číslo = nejnovější dávka PN k tisku, číslo s * = všechny PN k tisku, číslo:N = N nejnovějších
  dávek; „-“ místo tisků = žádné
  např.: probe_shrnuti_navrhy.py 10 64,324,383,313 77,64*
"""

import json
import logging
import os
import sys
import tempfile
import time
from pathlib import Path

obd, zak, pn = sys.argv[1], sys.argv[2].strip("-"), sys.argv[3] if len(sys.argv) > 3 else ""
os.environ.setdefault("NAVRHY_FETCH_MINUTES", "60")

from pipeline import claude, config, navrhy, opendata  # noqa: E402
from pipeline import navrhy_shrnuti as NS  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
o = int(obd)
chci_z = {f"{obd}-t{x}" for x in zak.split(",") if x}
pn_args = [x for x in pn.split(",") if x]
chci_pn = {(o, int(x.rstrip("*").split(":")[0])) for x in pn_args}
pn_pocet = {(o, int(x.rstrip("*").split(":")[0])): (None if x.endswith("*") else int(x.split(":")[1]) if ":" in x else 1)
            for x in pn_args}
only = {(o, int(x)) for x in zak.split(",") if x} | chci_pn

dist, work = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
config.STATE_DIR = Path(tempfile.mkdtemp())
NS.STORE = config.STATE_DIR / "navrhy-summaries.jsonl.gz"
t0 = time.monotonic()
people = opendata.load_people(opendata.download_opendata("poslanci.zip"))
navrhy.build(people, dist, work, {o}, only=only, only_pn=chci_pn)
print(f"\n== stahování {(time.monotonic() - t0) / 60:.1f} min")
w = NS.load_work(work)
for t in w["tisky"]:
    t["shrnout"] = t["id"] in chci_z
for p in w["pn"]:
    p["shrnout"] = (p["obd"], p["ct"]) in chci_pn  # bez webu (osob) by se PN nevybraly
print("tisky:", [(t["id"], bool(t["text"]), len((t["text"] or "").split()), [x["svazek"] for x in t.get("podklady") or []])
                 for t in w["tisky"]])
print("PN:", [(p["id"], p["ct"], bool(p["text"]), len((p["text"] or "").split())) for p in w["pn"]])

q = NS.NavrhyFronta(w, {})
vybrane = [j for j in q.jobs if j["kind"] in ("zakon", "dil") and j["id"] in chci_z]  # dil = obří návrh po dílech
for key in chci_pn:
    d = [j for j in q.jobs if j["kind"] == "pn" and j["tisk"] == key]
    d.sort(key=lambda j: j["datum"])
    vybrane += d if pn_pocet[key] is None else d[-pn_pocet[key]:]  # nejnovější dávky
q.jobs = sorted(vybrane, key=lambda j: j["datum"])
print("\n== vybrané úlohy (druh, položky, odrážek, slov vstupu):",
      [(j["kind"], j.get("id") or [i["id"] for i in j["items"]], j.get("n"),
        len(j["prompt"].split()) if "prompt" in j else len(j["ctx"].split()) + sum(i["words"] for i in j["items"]))
       for j in q.jobs])
for j in q.jobs:
    if j["kind"] == "pn" and "[… zde vynecháno" in j["ctx"]:
        print(f"   dávka PN k tisku {j['tisk']}: zvláštní část vybraná cíleně")

lim = claude.Limit(config.STATE_DIR / "limit.json")
# krátké úvodní volání jen kvůli stavu limitu před během (jinak je cena 1. volání neznámá)
claude.LIMIT = lim
try:
    claude.call("Odpověz jen slovem OK.", "Odpovídej jedním slovem.", config.NAVRHY_MODEL)
except Exception as e:  # noqa: BLE001 – jen informace
    print("   úvodní volání selhalo:", e)
print(f"\n== pětihodinový limit před během: {lim.five}, týdenní {lim.seven}", flush=True)
orig = q.krok


def krok():
    nxt = q.todo[-1] if q.todo else q.jobs[-1]
    s0, f0, t1 = lim.spotreba, lim.five, time.monotonic()
    u0 = dict(claude.USAGE)
    orig()
    du = {k.replace("_input_tokens", ""): int(claude.USAGE[k] - u0.get(k, 0)) for k in claude.USAGE}
    print(f"   volání {nxt['kind']} {nxt.get('id') or nxt.get('tisk')} {nxt.get('poradi', '')}: "
          f"{(time.monotonic() - t1) / 60:.1f} min, pětihodinový limit {f0} → {lim.five} "
          f"(přírůstek {lim.spotreba - s0:+.2f} = cena PŘEDCHOZÍHO volání); tokeny {du}; "
          f"stats {dict(q.stats)}", flush=True)


q.krok = krok
info = claude.run([q], lim)
print("\n== běh:", json.dumps(info, ensure_ascii=False))
for t in q.tisky.values():
    if t["id"] in chci_z:
        print(f"\n===== {t['id']} {t['nazev']}")
        print(json.dumps(q._zakon_entry(t), ensure_ascii=False, indent=1))
        for h, popis in zip(*(q.velke[t["id"]][k] for k in ("hs", "popisy"))) if t["id"] in q.velke else ():
            print(f"  -- dílčí shrnutí: {popis}")
            for b in (q.store.get(h) or {}).get("b") or []:
                print("     -", b)
for p in q.pns:
    if (p["obd"], p["ct"]) in chci_pn and q.keys.get(p["id"]) in q.store:
        print(f"\n===== {p['id']} ({p['autor']}) k tisku {p['ct']}")
        print(json.dumps(q._pn_entry(p), ensure_ascii=False, indent=1))
print("\n===== KONEC")
