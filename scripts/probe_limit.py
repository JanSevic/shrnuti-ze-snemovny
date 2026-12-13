"""Ladicí skript: zjistí, jaké údaje o čerpání limitu předplatného vrací Claude CLI.
Pošle jeden minimální dotaz (model haiku) a vypíše události stream-json, které se týkají
limitů (rate_limit_event apod.), a závěrečný výsledek bez textu odpovědi.

Použití: probe_limit.py   (workflow Diagnostika, claude=ano)
"""

import json
import subprocess
import tempfile

with tempfile.TemporaryDirectory() as cwd:
    p = subprocess.run(["claude", "-p", "--output-format", "stream-json", "--verbose", "--model", "haiku",
                        "--max-turns", "1", "--tools", ""],
                       input="Odpověz jen slovem OK.", capture_output=True, text=True, timeout=300, cwd=cwd)
print("návratový kód", p.returncode)
for line in p.stdout.splitlines():
    try:
        ev = json.loads(line)
    except json.JSONDecodeError:
        continue
    typ = ev.get("type")
    if typ == "assistant":
        continue
    if typ == "system" and ev.get("subtype") == "init":
        print("init: model", ev.get("model"), "| apiKeySource", ev.get("apiKeySource"))
        continue
    if typ == "result":
        ev.pop("result", None)
    print(json.dumps(ev, ensure_ascii=False)[:2000])
print("stderr:", p.stderr[-1000:])
print("\n===== KONEC")
