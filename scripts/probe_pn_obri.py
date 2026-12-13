"""Zkouška (ladicí skript, jen výpis do logu, Claude nevolá): kontext PN k obřímu tisku – které
části tisku PN zmiňují a jaký výběr zvláštní části důvodové zprávy z toho vznikne.

Použití: probe_pn_obri.py období tisk [max_PN]   např. 10 64 20
"""

import logging
import sys
import tempfile
from pathlib import Path

from pipeline import config, navrhy, opendata
from pipeline import navrhy_shrnuti as NS

logging.basicConfig(level=logging.WARNING)
config.CACHE_DIR = Path(tempfile.mkdtemp())
obd, ct = int(sys.argv[1]), int(sys.argv[2])
max_pn = int(sys.argv[3]) if len(sys.argv) > 3 else 20
st = navrhy.Stahovani(50)
tisky, pns = navrhy.load_tables(opendata.download_opendata("tisky.zip"), opendata.download_opendata("sd.zip"), {obd})
t = tisky[(obd, ct)]
html = st.page(navrhy.tisk_url(obd, ct), config.CACHE_DIR / f"t{ct}.html")
info = navrhy.file_info(st, obd, navrhy.pick_file(navrhy.parse_tisk_page(html or "", navrhy.tisk_url(obd, ct)),
                                                  navrhy.main_file_pattern(ct)))
if not info or not info.get("text"):
    sys.exit("tisk bez textu")
td = {"id": f"{obd}-t{ct}", "obd": obd, "ct": ct, "vladni": t.vladni, "nazev": t.nazev, "uplny_nazev": t.uplny_nazev,
      "predlozeno": t.predlozeno, "navrhovatel": t.navrhovatel, "predkladatele": [], "text": info["text"]}
p = NS.tisk_parts(td)
sekce, clanky = NS.mapa_casti(p)
vsechny = {c for c, _ in sekce if c}
print(f"\n===== tisk {ct}/{obd}: {p['slov']} slov; zvláštní část {p['w']['zv']} slov v {len(sekce)} oddílech "
      f"(úvod {'ano' if sekce and sekce[0][0] is None else 'ne'}); článků s částí: {len(clanky)}")
print("oddíly (prvních 8):", [(c, NS._wl(ls)) for c, ls in sekce[:8]])
print("největší oddíly:", sorted(((NS._wl(ls), c) for c, ls in sekce), reverse=True)[:5])
print("články (ukázka):", list(clanky.items())[:6], "…", list(clanky.items())[-3:])
limit = config.NAVRHY_MAX_SLOV - config.NAVRHY_PN_DAVKA_SLOV
print(f"limit kontextu bez usnesení: {limit}; zkracuje se: {p['slov'] > limit}")

moje = sorted((k for k, v in pns.items() if v.ct == ct), reverse=True)[:max_pn]
print(f"\nPN k tisku: {sum(1 for v in pns.values() if v.ct == ct)}; zkouším {len(moje)}")
for key in moje:
    sd = navrhy.parse_sd(st.page(navrhy.sd_url(obd, key[1]), config.CACHE_DIR / f"sd{key[1]}.html") or "",
                         navrhy.sd_url(obd, key[1]))
    fi = navrhy.file_info(st, obd, sd["soubor"]) if sd["soubor"] else None
    if not fi or not fi.get("text"):
        print(f"  SD {key[1]}: bez textu")
        continue
    text, _ = NS.pn_text(fi["text"])
    casti = NS.casti_v_textu(text, vsechny, clanky)
    ctx = NS.render(p, limit, casti)
    vzate = [c for c, ls in sekce if c and ls[0] in ctx]
    chybi = sorted(casti - set(vzate))
    print(f"  SD {key[1]} ({len(text.split())} slov): odkazuje na {sorted(casti) or '–'}; "
          f"kontext {len(ctx.split())} slov; zdůvodnění zmíněných částí chybí: {chybi or 'žádné'}; "
          f"začátek PN: {' '.join(text.split())[:160]!r}")
print("\n===== KONEC")
