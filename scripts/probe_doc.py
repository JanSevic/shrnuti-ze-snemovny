"""Ověření převodu starého Wordu (.doc) na skutečných souborech psp.cz.

Použití (v CI přes diag.yml): python scripts/probe_doc.py [OBDOBÍ=9]
Projde návrhy období (soubory .doc převedené dřív bez textu se stáhnou a převedou znovu) a vypíše,
kolik souborů .doc má text, ukázky začátků textů a soubory, které zůstaly bez textu.
"""

from __future__ import annotations

import json
import logging
import os
import sys
import tempfile
from pathlib import Path

obd = int(sys.argv[1]) if len(sys.argv) > 1 else 9
os.environ.setdefault("NAVRHY_FETCH_MINUTES", "120")

from pipeline import navrhy, opendata  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
people = opendata.load_people(opendata.download_opendata("poslanci.zip"))
navrhy.build(people, Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp()), {obd})

docs = []
for side in sorted((navrhy.cache_dir(obd) / "soubory").glob("*.json")):
    if side.name.endswith(".meta.json"):
        continue
    info = json.loads(side.read_text("utf-8"))
    if info.get("druh") == "doc":
        docs.append((side.name[:-5], info))
s_textem = [(n, i) for n, i in docs if i.get("text")]
print(f"\n===== .doc v {obd}. období: {len(docs)}, s textem {len(s_textem)}, "
      f"převedeno novou verzí {sum(1 for _, i in docs if i.get('doc_v'))}")
for n, i in s_textem[:: max(1, len(s_textem) // 8)][:8]:
    t = i["text"]
    print(f"\n--- {n} ({len(t.split())} slov)\n{t[:500]}\n[…]\n{t[-200:]}")
print("\n===== bez textu:", [n for n, i in docs if not i.get("text")][:50])
print("===== KONEC")
