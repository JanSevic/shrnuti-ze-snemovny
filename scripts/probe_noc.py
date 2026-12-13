"""Větší zkouška shrnutí návrhů jako v noci (ladicí skript, čerpá limit předplatného – spouštět jen
se souhlasem autora): stáhne návrhy zákonů a PN období (s časovým rozpočtem jako v noci), shrne je
od nejnovějších přes claude.run, dokud se pětihodinový limit nezvýší o zadaný podíl, a vypíše
všechny výsledky, cenu jednotlivých volání a statistiky. Nic nenasazuje ani neukládá do Release.

Použití: probe_noc.py období podíl_pětihodinového_limitu   např. probe_noc.py 10 0.30
Mezi značkami ===== JSON a ===== KONEC JSON je strojově čitelný výsledek (pro report).
"""

import json
import logging
import os
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

obd, podil = int(sys.argv[1]), float(sys.argv[2])
os.environ.setdefault("NAVRHY_FETCH_MINUTES", "100")
os.environ.setdefault("SUMMARY_MAX_MINUTES", "120")

from pipeline import claude, config, navrhy, opendata  # noqa: E402
from pipeline import navrhy_shrnuti as NS  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
dist, work = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
config.STATE_DIR = Path(tempfile.mkdtemp())
NS.STORE = config.STATE_DIR / "navrhy-summaries.jsonl.gz"
t0 = time.monotonic()
people = opendata.load_people(opendata.download_opendata("poslanci.zip"))
navrhy.build(people, dist, work, {obd})
print(f"\n== stahování {(time.monotonic() - t0) / 60:.1f} min", flush=True)
w = NS.load_work(work)
for p in w["pn"]:
    p["shrnout"] = True  # bez webu (seznamu osob) by se PN nevybraly; v noci jde o PN poslanců období
tisky_s_textem = sum(1 for t in w["tisky"] if t.get("text"))
print(f"tisky: {len(w['tisky'])} (s textem {tisky_s_textem}, k shrnutí {sum(1 for t in w['tisky'] if t.get('shrnout'))}); "
      f"PN: {len(w['pn'])} (s textem {sum(1 for p in w['pn'] if p.get('text'))})", flush=True)

q = NS.NavrhyFronta(w, {})
print("úlohy celkem:", len(q.jobs), dict(q.stats), flush=True)

lim = claude.Limit(config.STATE_DIR / "limit.json")
lim.cap = lambda: None  # týdenní rozložení po nocích tu neplatí, strop dává jen podíl níže
claude.LIMIT = lim
claude.call("Odpověz jen slovem OK.", "Odpovídej jedním slovem.", config.NAVRHY_MODEL)
start = lim.five or 0.0
# stav limitu se hlásí na začátku volání, takže běh skončí až po volání, které strop překročí:
# rezerva 2 procentní body na poslední volání
config.SUMMARY_FIVE_HOUR_MAX = min(1.0, start + podil - 0.02)
print(f"\n== limit před během: pět hodin {start}, týden {lim.seven}; strop {config.SUMMARY_FIVE_HOUR_MAX:.2f}", flush=True)

volani = []  # (úloha, druh, tokeny, stav limitu na začátku volání)
aktualni = {"uloha": None, "druh": None}
orig_call = claude.call


def call(prompt, system, model, effort=None):
    u0 = dict(claude.USAGE)
    t1 = time.monotonic()
    try:
        return orig_call(prompt, system, model, effort)
    finally:
        du = {k.replace("_input_tokens", ""): int(claude.USAGE[k] - u0.get(k, 0)) for k in claude.USAGE}
        stav = system == "Odpovídej jedním slovem."  # krátké volání po běhu jen kvůli stavu limitu
        volani.append({"uloha": None if stav else aktualni["uloha"], "druh": "stav" if stav else aktualni["druh"],
                       "tokeny": du,
                       "pet_hodin_na_zacatku": lim.five, "min": round((time.monotonic() - t1) / 60, 1)})
        print(f"   volání {aktualni['druh']} {aktualni['uloha']}: {volani[-1]['min']} min, "
              f"limit na začátku {lim.five}; tokeny {du}", flush=True)


claude.call = call
orig_krok = q.krok


def krok():
    j = q._next()
    aktualni["druh"] = j["kind"]
    aktualni["uloha"] = j.get("id") or ",".join(i["id"] for i in j["items"])
    orig_krok()


q.krok = krok
info = claude.run([q], lim)
print("\n== běh:", json.dumps(info, ensure_ascii=False), flush=True)

# cena volání = stav na začátku dalšího volání minus stav na začátku tohoto (poslední volání v seznamu
# je krátké volání po běhu, jen kvůli stavu limitu)
for a, b in zip(volani, volani[1:]):
    if a["pet_hodin_na_zacatku"] is not None and b["pet_hodin_na_zacatku"] is not None:
        a["cena"] = round(b["pet_hodin_na_zacatku"] - a["pet_hodin_na_zacatku"], 2)

hotove_z, hotove_pn = [], []
for t in w["tisky"]:
    h = q.keys.get(t["id"])
    if t.get("shrnout") and h and h in q.store:
        e = q._zakon_entry(t)
        dily = []
        for hh, popis in zip(*(q.velke[t["id"]][k] for k in ("hs", "popisy"))) if t["id"] in q.velke else ():
            dily.append({"popis": popis, "b": (q.store.get(hh) or {}).get("b") or []})
        hotove_z.append({"id": t["id"], "nazev": t["nazev"], "predlozeno": t.get("predlozeno"),
                         "navrhovatel": t.get("navrhovatel"), "slov": len((t.get("text") or "").split()),
                         "shrnuti": e, "dily": dily})
for p in w["pn"]:
    h = q.keys.get(p["id"])
    if h and h in q.store:
        t = q.tisky.get((p["obd"], p["ct"])) or {}
        hotove_pn.append({"id": p["id"], "ct": p["ct"], "tisk": t.get("nazev"), "autor": p["autor"],
                          "datum": p.get("datum"), "slov": len((p.get("text") or "").split()),
                          "shrnuti": q._pn_entry(p)})
po_ulohach = defaultdict(float)
for v in volani:
    if v.get("cena") is not None and v["uloha"]:
        po_ulohach[v["uloha"]] = round(po_ulohach[v["uloha"]] + v["cena"], 2)
print("\n===== JSON")
print(json.dumps({"start": start, "beh": info, "volani": volani, "zakony": hotove_z, "pn": hotove_pn,
                  "cena_po_ulohach": po_ulohach, "zbyva_uloh": len(q.jobs) + len(q.todo)}, ensure_ascii=False))
print("===== KONEC JSON")
