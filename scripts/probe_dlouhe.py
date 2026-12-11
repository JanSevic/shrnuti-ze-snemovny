"""Zkouška (ladicí skript, jen výpis do logu): co tvoří dlouhé tisky (nad strop NAVRHY_MAX_SLOV)
a obsah příloh státního rozpočtu – nadpisy s počtem slov od začátku souboru.

Použití: probe_dlouhe.py období čt[:přípona] …   např. 10 64 144 324:l0 324:k0
"""

import logging
import re
import sys
import tempfile
from pathlib import Path

from pipeline import config, navrhy
from pipeline import navrhy_shrnuti as NS

logging.basicConfig(level=logging.WARNING)
config.CACHE_DIR = Path(tempfile.mkdtemp())
obd = int(sys.argv[1])
st = navrhy.Stahovani(50)
HEAD = re.compile(r"(?i)^(ČÁST|HLAVA|Díl |Příloha|Platné znění|Důvodová zpráva|Odůvodnění|Obecná část|Zvláštní část|"
                  r"Závěrečná zpráva|Zpráva o hodnocení|RIA\b|Srovnávací tabulka|Rozdílová tabulka|Tabulka|[IVX]+\.\s|[A-H]\.\s|\d+(\.\d+)?\s+\S)")
for arg in sys.argv[2:]:
    ct, _, suf = arg.partition(":")
    ct = int(ct)
    html = st.page(navrhy.tisk_url(obd, ct), config.CACHE_DIR / f"t{ct}.html")
    files = navrhy.parse_tisk_page(html or "", navrhy.tisk_url(obd, ct))
    pat = rf"t{ct:04d}{suf}\.(docx?|pdf)" if suf else navrhy.main_file_pattern(ct)
    f = navrhy.pick_file(files, pat)
    info = navrhy.file_info(st, obd, f)
    print(f"\n===== {ct}/{obd} {f and f[1]}; soubory: {[n for _, n in files]}")
    if not info or not info.get("text"):
        print("bez textu")
        continue
    ls = info["text"].split("\n")
    par, ob, zv = NS.split_navrh(ls)
    wc = lambda xs: sum(len(x.split()) for x in xs)  # noqa: E731
    print(f"slov celkem {wc(ls)}; paragrafové znění {wc(par)}, obecná část DZ {wc(ob)}, zvláštní část {wc(zv)}")
    p = NS.tisk_parts({"id": f"{obd}-t{ct}", "obd": obd, "ct": ct, "vladni": False, "nazev": "", "uplny_nazev": "",
                       "predlozeno": "", "navrhovatel": "", "predkladatele": [], "text": info["text"]})
    print(f"po vyčištění {p['slov']} slov, odrážek {p['n']}; nad strop {config.NAVRHY_MAX_SLOV}: {p['slov'] > config.NAVRHY_MAX_SLOV}")
    if p["slov"] > config.NAVRHY_MAX_SLOV:
        for i, (obsah, d) in enumerate(NS.dily(p), 1):
            print(f"  díl {i}: {obsah}, {wc(d)} slov, {d[0][:70]!r} … {d[-1][:50]!r}")
    cum, shown = 0, 0
    for i, x in enumerate(ls):
        x2 = re.sub(r"\s*PAGEREF.*$", "", x).strip()
        if len(x2) < 130 and HEAD.match(x2) and shown < 120:
            print(f"  {cum:7d} sl. | {x2}")
            shown += 1
        cum += len(x.split())
print("\n===== KONEC")
