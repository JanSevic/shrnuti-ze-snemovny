"""Průzkum (ladicí skript, jen výpis do logu): kde je u návrhů zákonů zpráva z hodnocení
dopadů regulace (RIA) – v hlavním souboru, nebo v samostatné příloze tisku.

Použití: probe_ria.py obd:ct [obd:ct …]   např. probe_ria.py 10:368 10:69 9:649
Vypíše popisky souborů na stránce tisku, u hlavního DOCX nadpisy obsahující „dopad“/„RIA“
s pozicí a u ostatních DOCX (mimo platné znění) začátek a počet slov.
"""

import re
import sys

from lxml import html as LH

from pipeline.fetch import decode_html
from probe_delky import BASE, get, lines_of, wc
from urllib.parse import urljoin

HEAD_RE = re.compile(r"(?i)dopad|\bRIA\b|hodnocení")


def main(items):
    for it in items:
        obd, ct = it.split(":")
        print(f"\n===== tisk {ct}/{obd}", flush=True)
        p = get(f"{BASE}/sqw/text/tiskt.sqw?O={obd}&CT={ct}&CT1=0")
        if p is None:
            print("  stránka nedostupná")
            continue
        doc = LH.fromstring(decode_html(p.content))
        files = []
        for a in doc.iter("a"):
            h = a.get("href") or ""
            if "orig2" not in h:
                continue
            name = " ".join(a.text_content().split())
            row = a.getparent()
            for _ in range(3):
                if row is not None and len(" ".join(row.text_content().split())) <= len(name) + 3:
                    row = row.getparent()
            label = " ".join(row.text_content().split())[:200] if row is not None else ""
            files.append((urljoin(p.url, h), name))
            print(f"  soubor {name:16} | {label}")
        for url, name in files:
            if not name.lower().endswith(".docx"):
                continue
            f = get(url)
            if f is None or f.content[:2] != b"PK":
                continue
            lines = lines_of(f.content)
            total = wc(lines)
            if re.fullmatch(r"t\d{4}00\.docx", name, re.I):
                print(f"  -- hlavní {name}: {total} slov; nadpisy s dopad/RIA/hodnocení:")
                pos = 0
                for l in lines:
                    if len(l) < 120 and HEAD_RE.search(l):
                        print(f"     @{pos:>6}  {l}")
                    pos += len(l.split())
            elif re.fullmatch(r"t\d{4}a0\.docx", name, re.I):
                print(f"  -- {name}: platné znění, {total} slov")
            else:
                print(f"  -- {name}: {total} slov; začátek: {' / '.join(lines[:8])[:400]}")
                for l in lines:
                    if len(l) < 120 and HEAD_RE.search(l):
                        print(f"       nadpis: {l}")
    print("\n===== KONEC")


if __name__ == "__main__":
    main(sys.argv[1:])
