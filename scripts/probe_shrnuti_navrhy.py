"""Zkouška skutečného shrnutí návrhů (ladicí skript, čerpá limit předplatného – spouštět jen se
souhlasem autora): stáhne návrhy období (jako noční běh), vybere zadané úlohy, shrne je přes
Claude a vypíše výsledek, kontrolu odrážek a spotřebu limitu u každého volání. Nic nenasazuje
ani neukládá do GitHub Release.

Použití: probe_shrnuti_navrhy.py období čísla_tisků_k_shrnutí čísla_tisků_s_dávkou_PN
  např.: probe_shrnuti_navrhy.py 10 324,383,313 77
"""

import json
import logging
import os
import sys
import tempfile
from pathlib import Path

obd, zak, pn = sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else ""
os.environ.setdefault("NAVRHY_FETCH_MINUTES", "60")

from pipeline import claude, config, navrhy, opendata  # noqa: E402
from pipeline import navrhy_shrnuti as NS  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
dist = Path("dist")
work = Path(tempfile.mkdtemp())
config.STATE_DIR = Path(tempfile.mkdtemp())
NS.STORE = config.STATE_DIR / "navrhy-summaries.jsonl.gz"
people = opendata.load_people(opendata.download_opendata("poslanci.zip"))
navrhy.build(people, dist, work, {int(obd)})
q = NS.NavrhyFronta(NS.load_work(work), {})
chci_z = {f"{obd}-t{x}" for x in zak.split(",") if x}
chci_pn = {(int(obd), int(x)) for x in pn.split(",") if x}
vybrane = [j for j in q.jobs if j["kind"] in ("zakon", "dil") and j["id"] in chci_z]  # dil = obří návrh po dílech
for key in chci_pn:  # jen první (nejnovější) dávka PN k tisku
    d = [j for j in q.jobs if j["kind"] == "pn" and j["tisk"] == key]
    vybrane += d[-1:]
q.jobs = sorted(vybrane, key=lambda j: j["datum"])
print("\n== vybrané úlohy:", [(j["kind"], j.get("id") or [i["id"] for i in j["items"]],
                              j.get("n"), len((j.get("prompt") or j.get("ctx") or "").split())) for j in q.jobs])

lim = claude.Limit(config.STATE_DIR / "limit.json")
orig = q.krok


def krok():
    s0, f0 = lim.spotreba, lim.five
    orig()
    print(f"   volání: pětihodinový limit {f0} → {lim.five} (přírůstek {lim.spotreba - s0:+.2f}); stats {dict(q.stats)}")


q.krok = krok
info = claude.run([q], lim)
print("\n== běh:", json.dumps(info, ensure_ascii=False))
for t in q.tisky.values():
    if t["id"] in chci_z:
        print(f"\n===== {t['id']} {t['nazev']}")
        print(json.dumps(q._zakon_entry(t), ensure_ascii=False, indent=1))
for p in q.pns:
    if (p["obd"], p["ct"]) in chci_pn and q.keys.get(p["id"]) in q.store:
        print(f"\n===== {p['id']} ({p['autor']}) k tisku {p['ct']}")
        print(json.dumps(q._entry(p["id"], True), ensure_ascii=False, indent=1))
print("\n===== KONEC")
