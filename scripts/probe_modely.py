"""Srovnání modelů pro shrnutí (ladicí skript, čerpá limit předplatného – spouštět jen se souhlasem
autora). Stejné vstupy pošle přes skutečný kód nočního běhu několika modelům a vypíše výsledky,
kontroly (doslovnost citací, odrážka „Tón“, počet odrážek), tokeny, čas a spotřebu limitu.
Nic neukládá ani nenasazuje.

Použití: probe_modely.py RUN_ID MODELY_PROJEVY MODELY_NAVRHY [DAVEK_PROJEVU=2] [ZAKONU=2] [DAVEK_PN=1]
  RUN_ID          noční běh, jehož artefakt „data“ (state/work) se použije – nic se nestahuje z psp.cz
  MODELY_*        čárkou oddělené, např. claude-sonnet-5-5,claude-sonnet-5-6; „-“ = přeskočit
Na začátku krátkým voláním zjistí, na jaký model ukazují zkratky opus a sonnet.
"""

import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

run_id, m_proj, m_nav = sys.argv[1], sys.argv[2], sys.argv[3]
n_proj = int(sys.argv[4]) if len(sys.argv) > 4 else 2
n_zak = int(sys.argv[5]) if len(sys.argv) > 5 else 2
n_pn = int(sys.argv[6]) if len(sys.argv) > 6 else 1
modely_proj = [m for m in m_proj.split(",") if m and m != "-"]
modely_nav = [m for m in m_nav.split(",") if m and m != "-"]

dl = Path(tempfile.mkdtemp())
subprocess.run(["gh", "run", "download", run_id, "-n", "data", "-D", str(dl)], check=True)
os.environ["PSP_STATE_DIR"] = str(dl / "state")

from pipeline import claude, config  # noqa: E402
from pipeline import navrhy_shrnuti as NS  # noqa: E402
from pipeline import summarize as S  # noqa: E402

config.STATE_DIR = dl / "state"
VYSLEDKY: dict = {"aliasy": {}, "projevy": {}, "navrhy": {}, "limit": {}}

# --- 1. na co ukazují zkratky (modelUsage v události result)
for spec in ["opus", "sonnet"] + modely_proj + modely_nav:
    if spec in VYSLEDKY["aliasy"]:
        continue
    with tempfile.TemporaryDirectory() as cwd:
        p = subprocess.run([shutil.which("claude"), "-p", "--output-format", "json", "--model", spec,
                            "--max-turns", "1", "--tools", ""], input="Odpověz jen slovem OK.",
                           capture_output=True, text=True, timeout=300, cwd=cwd)
    try:
        r = json.loads(p.stdout)
        VYSLEDKY["aliasy"][spec] = sorted((r.get("modelUsage") or {}).keys()) or r.get("result")
    except ValueError:
        VYSLEDKY["aliasy"][spec] = f"chyba: {(p.stderr or p.stdout)[-300:]}"
    print(f"== zkratka {spec} → {VYSLEDKY['aliasy'][spec]}", flush=True)

lim = claude.Limit(config.STATE_DIR / "limit-probe.json")
claude.LIMIT = lim


def stav(model: str) -> float | None:
    """Krátké volání jen kvůli stavu pětihodinového limitu (rate_limit_event hlásí stav na začátku volání)."""
    try:
        claude.call("Odpověz jen slovem OK.", "Odpovídej jedním slovem.", model)
    except Exception as e:  # noqa: BLE001
        print("   stavové volání selhalo:", e)
    return lim.five


def mereni(fn):
    u0, t0 = dict(claude.USAGE), time.monotonic()
    fn()
    return {"min": round((time.monotonic() - t0) / 60, 2),
            **{k.replace("_input_tokens", ""): int(claude.USAGE[k] - u0.get(k, 0)) for k in claude.USAGE}}


# --- 2. projevy
store_prod = {}
os.makedirs("state", exist_ok=True)
if subprocess.run(["bash", "scripts/stav-release.sh", "stahni", "summaries.jsonl.gz", "navrhy-summaries.jsonl.gz"]).returncode == 0:
    for f in ("summaries.jsonl.gz", "navrhy-summaries.jsonl.gz"):
        if Path("state", f).exists():
            with gzip.open(Path("state", f), "rt", encoding="utf-8") as fh:
                for line in fh:
                    r = json.loads(line)
                    store_prod[r["h"]] = r

if modely_proj:
    groups = S.load_groups()
    vzorek, videno = [], set()
    for g in sorted(groups, key=lambda g: g.get("datum") or "", reverse=True):
        if (int(g.get("period") or 0) == 10 and g.get("uzavreno", True) and g.get("text") and 300 <= g["words"] <= 2500
                and g["hash"] not in videno):
            videno.add(g["hash"])
            vzorek.append(g | {"_effort": config.SUMMARY_EFFORT})
        if len(vzorek) >= 40:
            break
    davky = S.make_batches(vzorek)[:n_proj]
    print("\n== projevy: dávky", [[(g["name"], g["words"]) for g in b] for b in davky], flush=True)
    for model in modely_proj:
        config.SUMMARY_MODEL = model
        f0 = stav(model)
        q = S.ProjevyFronta({}, [g for b in davky for g in b])
        q.batches = [list(b) for b in reversed(davky)]
        volani = []
        while q.todo or q.batches:
            volani.append(mereni(q.krok))
            print(f"   {model} projevy volání {len(volani)}: {volani[-1]} stats {dict(q.stats)}", flush=True)
        f1 = stav(model)
        print(f"===== SUROVÉ projevy {model}:", json.dumps(q.store, ensure_ascii=False), flush=True)
        vys = []
        for b in davky:
            for g in b:
                r = q.store.get(g["hash"]) or {}
                bul = r.get("b") or []
                vys.append({"key": g["key"], "jmeno": g["name"], "bod": g.get("bod"), "slov": g["words"],
                            "b": bul, "spatne_citace": S.bad_quotes(bul, S.group_source(g)),
                            "ton": bool(bul and bul[-1].startswith("Tón:")),
                            "produkce": (store_prod.get(g["hash"]) or {}).get("b")})
        VYSLEDKY["projevy"][model] = {"volani": volani, "stats": dict(q.stats), "limit_5h": [f0, f1], "skupiny": vys}

# --- 3. návrhy zákonů a PN
if modely_nav:
    w = NS.load_work(config.STATE_DIR / "work")
    q0 = NS.NavrhyFronta(w, {})
    zak = [j for j in q0.jobs if j["kind"] == "zakon" and j["id"].startswith("10-")
           and 3000 <= len(j["prompt"].split()) <= 40000]
    pn = [j for j in q0.jobs if j["kind"] == "pn" and j["tisk"][0] == 10 and len(j["items"]) >= 2]
    vybrane = zak[-n_zak:] + pn[-n_pn:]  # jobs seřazené podle data → konec = nejnovější
    print("\n== návrhy: úlohy", [(j["kind"], j.get("id") or j["tisk"], len(j["prompt"].split()) if "prompt" in j
                                  else len(j["ctx"].split()) + sum(i["words"] for i in j["items"])) for j in vybrane], flush=True)
    for model in modely_nav:
        config.NAVRHY_MODEL = model
        f0 = stav(model)
        q = NS.NavrhyFronta(w, {})
        volani = []
        for job in vybrane:
            q.jobs, q.todo = [dict(job)], []
            while q.jobs or q.todo:
                volani.append({"uloha": job.get("id") or str(job["tisk"])} | mereni(q.krok))
                print(f"   {model} návrhy volání {len(volani)}: {volani[-1]} stats {dict(q.stats)}", flush=True)
        f1 = stav(model)
        print(f"===== SUROVÉ návrhy {model}:", json.dumps(q.store, ensure_ascii=False), flush=True)
        vys = []
        for job in vybrane:
            if job["kind"] == "zakon":
                t = next(t for t in q.tisky.values() if t["id"] == job["id"])
                e = q._zakon_entry(t)
                vys.append({"id": job["id"], "nazev": t.get("nazev"), "vystup": e,
                            "produkce": (store_prod.get(job.get("h")) or {}).get("b")})
            else:
                for it in job["items"]:
                    p = next(p for p in q.pns if p["id"] == it["id"])
                    h = q.keys.get(p["id"])
                    vys.append({"id": p["id"], "tisk": job["tisk"], "autor": p.get("autor"),
                                "vystup": q._pn_entry(p) if h in q.store else None,
                                "produkce": (store_prod.get(h) or {}).get("b") if h else None})
        VYSLEDKY["navrhy"][model] = {"volani": volani, "stats": dict(q.stats), "limit_5h": [f0, f1], "polozky": vys}

VYSLEDKY["limit"] = {"pet_hodin": lim.five, "tyden": lim.seven}
print("\n===== VÝSLEDKY")
print(json.dumps(VYSLEDKY, ensure_ascii=False))
print("===== KONEC")
