"""Sloučení výsledků souběžných úloh workflow „Jen shrnutí“ do state/.

Použití: python scripts/sloucit_stav.py ADRESÁŘ…
Každý ADRESÁŘ obsahuje výstup jedné úlohy (summaries.jsonl.gz, navrhy-summaries.jsonl.gz, limit.json).
Úložiště shrnutí se sjednotí podle hashe záznamu („h“) se stavem v state/ (stažený z Release);
záznam, který už v state/ je, zůstane beze změny. limit.json: týdenní okno z kterékoli úlohy, podíl
shrnutí nejvyšší (každá úloha vidí i spotřebu ostatních, takže ho započítává celý).
"""

from __future__ import annotations

import gzip
import json
import sys
from pathlib import Path

STATE = Path("state")
STORES = ("summaries.jsonl.gz", "navrhy-summaries.jsonl.gz")


def nacti(p: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if p.exists():
        with gzip.open(p, "rt", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    r = json.loads(line)
                    out[r["h"]] = r
    return out


def zapis(p: Path, store: dict[str, dict]) -> None:
    tmp = p.with_name(p.name + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=6) as fh:
        for h in sorted(store):
            fh.write(json.dumps(store[h], ensure_ascii=False) + "\n")
    tmp.replace(p)


def main(dirs: list[Path]) -> None:
    STATE.mkdir(exist_ok=True)
    for name in STORES:
        store = nacti(STATE / name)
        pred = len(store)
        for d in dirs:
            for h, r in nacti(d / name).items():
                store.setdefault(h, r)
        if len(store) > pred or (STATE / name).exists():
            zapis(STATE / name, store)
        print(f"{name}: {pred} → {len(store)} záznamů")
    limity = []
    for d in [STATE, *dirs]:
        try:
            limity.append(json.loads((d / "limit.json").read_text("utf-8")))
        except (OSError, ValueError):
            pass
    if limity:
        okno = max((x.get("okno") or 0) for x in limity)
        automat = max((x.get("automat") or 0) for x in limity if abs((x.get("okno") or 0) - okno) <= 6 * 3600)
        (STATE / "limit.json").write_text(json.dumps({"okno": okno, "automat": automat}), "utf-8")
        print(f"limit.json: okno {okno}, podíl shrnutí {automat}")


if __name__ == "__main__":
    main([Path(a) for a in sys.argv[1:]])
