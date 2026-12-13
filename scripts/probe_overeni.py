"""Ověření nálezů kontroly 13. 12. 2026 na skutečných datech (ladicí skript, Claude nevolá):
  4  soubory návrhů, ze kterých se nepodařilo získat text – jaký je to formát a proč
  9  stránky dílčích tisků (usnesení výborů, souhrnné tisky) a stránky PN bez souboru
 10  předkladatelé tisků jedné osoby: tisky.id_osoba × tabulka predkladatel × stránka historie

Použití: probe_overeni.py OBDOBÍ… [--osoba PŘÍJMENÍ]   např. probe_overeni.py 9 10 --osoba Rakušan
"""

import io
import json
import logging
import os
import re
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

args = sys.argv[1:]
prijmeni = None
if "--osoba" in args:
    i = args.index("--osoba")
    prijmeni = args[i + 1]
    args = args[:i] + args[i + 2:]
periods = {int(x) for x in args}
os.environ.setdefault("NAVRHY_FETCH_MINUTES", "170")
os.environ.setdefault("NAVRHY_PERIODS", ",".join(str(p) for p in sorted(periods)))

from pipeline import config, dokumenty, fetch, navrhy, opendata  # noqa: E402
from pipeline import navrhy_shrnuti as NS  # noqa: E402
from pipeline.unl import read_from_zip, to_int  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
dist, work = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
t0 = time.monotonic()
people = opendata.load_people(opendata.download_opendata("poslanci.zip"))
navrhy.build(people, dist, work, periods)
print(f"\n== stahování {(time.monotonic() - t0) / 60:.1f} min", flush=True)
w = NS.load_work(work)
tisky_zip = opendata.download_opendata("tisky.zip", required=False)
sd_zip = opendata.download_opendata("sd.zip", required=False)
tisky, pns = navrhy.load_tables(tisky_zip, sd_zip, periods)
names = {oid: opendata.person_name(o) for oid, o in people.osoby.items()}


def odkazy(obd: int) -> dict[str, str]:
    """idd souboru → URL ze všech uložených stránek (sidecar URL neobsahuje)."""
    out = {}
    for p in navrhy.cache_dir(obd).glob("*.html"):
        for url, _ in navrhy._files(navrhy._doc(fetch.decode_html(p.read_bytes())), navrhy.PSP):
            m = re.search(r"idd=(\d+)", url)
            if m:
                out.setdefault(m.group(1), url)
    return out


def rozbor(raw: bytes) -> str:
    k = dokumenty.kind(raw)
    info = f"druh={k}, {len(raw)} B"
    if k == "pdf":
        try:
            from pypdf import PdfReader

            r = PdfReader(io.BytesIO(raw))
            fonty = sum(1 for pg in r.pages if "/Font" in (pg.get("/Resources") or {}))
            obr = sum(1 for pg in r.pages if "/XObject" in (pg.get("/Resources") or {}))
            text = "".join(pg.extract_text() or "" for pg in r.pages)
            info += f", stran {len(r.pages)}, s písmem {fonty}, s obrázky {obr}, znaků textu {len(text.strip())}"
        except Exception as exc:  # noqa: BLE001
            info += f", PDF nejde otevřít: {exc}"
    elif k == "doc":
        try:
            import olefile

            ole = olefile.OleFileIO(io.BytesIO(raw))
            info += f", proudy {[ '/'.join(s) for s in ole.listdir()][:8]}"
        except Exception as exc:  # noqa: BLE001
            info += f", OLE nejde otevřít: {exc}"
    elif k == "?":
        info += f", začátek {raw[:120]!r}"
    return info


# ---------------------------------------------------------------------------
print("\n===== 4: SOUBORY BEZ TEXTU", flush=True)
for obd in sorted(periods):
    bez = []
    # *.meta.json jsou hlavičky HTTP od fetch.py, ne výsledek rozboru souboru
    sidecary = [s for s in sorted((navrhy.cache_dir(obd) / "soubory").glob("*.json"))
                if not s.name.endswith(".meta.json")]
    for side in sidecary:
        info = json.loads(side.read_text("utf-8"))
        if not info.get("text"):
            bez.append(side)
    print(f"\n-- {obd}. období: souborů s uloženým výsledkem {len(sidecary)}, bez textu {len(bez)}", flush=True)
    url_podle_idd = odkazy(obd)
    st = navrhy.Stahovani(30)
    druhy = Counter()
    for side in bez:
        jmeno = side.name[:-5]
        idd = jmeno.split("-", 1)[0]
        url = url_podle_idd.get(idd)
        popis = "URL nenalezena"
        if url:
            dest = Path(tempfile.mkdtemp()) / jmeno
            p = st.get(url, dest)
            if p and p.exists():
                raw = p.read_bytes()
                popis = rozbor(raw)
                druhy[dokumenty.kind(raw)] += 1
            else:
                popis = "stažení se nepovedlo"
                druhy["nestaženo"] += 1
        print(f"  {jmeno}: {popis}", flush=True)
    print(f"  souhrn podle druhu: {dict(druhy)}")
    # dopad: tisky bez textu a PN k nim
    pn_k = Counter((p["ct"]) for p in w["pn"] if p["obd"] == obd)
    for t in w["tisky"]:
        if t["obd"] == obd and t.get("soubor") and not t.get("text"):
            print(f"  TISK {t['ct']}/{obd} ({'návrh zákona' if t['zakon'] else 'jiný tisk'}): soubor {t['soubor']}, "
                  f"PN k němu {pn_k.get(t['ct'], 0)} – „{t['nazev'][:80]}“")
    bez_souboru = [t["ct"] for t in w["tisky"] if t["obd"] == obd and t["zakon"] and not t.get("soubor")]
    print(f"  návrhy zákonů bez souboru na psp.cz ({len(bez_souboru)}): {bez_souboru[:60]}")
    pn_bez = [p["cislo"] for p in w["pn"] if p["obd"] == obd and not p.get("text")]
    print(f"  PN bez textu ({len(pn_bez)} z {sum(1 for p in w['pn'] if p['obd'] == obd)}): {sorted(pn_bez)[:80]}")

# ---------------------------------------------------------------------------
print("\n===== 9: STRÁNKY DÍLČÍCH TISKŮ A PN BEZ SOUBORU", flush=True)
zverejneno = {}
for r in read_from_zip(tisky_zip, r"^tisky_za\.unl$", navrhy.COLS["tisky_za"]):
    zverejneno[(to_int(r["id_tisk"]), to_int(r["cislo_za"]))] = r["zverejneno"]
for obd in sorted(periods):
    celkem = bez = chybi = 0
    for (o, ct), t in sorted(tisky.items()):
        if o != obd:
            continue
        for za, druh in [(z, "souhrnný") for z in t.souhrnne] + [(z, "usnesení") for z, _ in t.usneseni]:
            d = navrhy.cache_dir(obd) / f"tisk-{ct}-{za}.html"
            if not d.exists():
                chybi += 1
                continue
            celkem += 1
            soubory = navrhy.parse_tisk_page(fetch.decode_html(d.read_bytes()), navrhy.tisk_url(obd, ct, za))
            if navrhy.pick_file(soubory, navrhy.main_file_pattern(ct, za)) is None:
                bez += 1
                print(f"  {ct}/{za} ({druh}, zveřejněno {zverejneno.get((t.id_tisk, za))}): soubory na stránce "
                      f"{[n for _, n in soubory] or '–'}", flush=True)
    print(f"-- {obd}. období: stránek dílčích tisků v cache {celkem}, z toho bez souboru {bez}; nestažených {chybi}")
    sd_bez = []
    for p in sorted(navrhy.cache_dir(obd).glob("sd-*.html")):
        if navrhy.parse_sd(fetch.decode_html(p.read_bytes()), navrhy.PSP)["soubor"] is None:
            sd_bez.append(p.stem)
    print(f"-- {obd}. období: stránek PN (záloha) {len(list(navrhy.cache_dir(obd).glob('sd-*.html')))}, "
          f"bez souboru {len(sd_bez)}: {sd_bez[:40]}")

# ---------------------------------------------------------------------------
if prijmeni:
    print(f"\n===== 10: PŘEDKLADATELÉ – {prijmeni}", flush=True)
    osoby = [oid for oid, o in people.osoby.items() if prijmeni.casefold() in names[oid].casefold()]
    print("osoby:", [(o, names[o]) for o in osoby])
    raw_t = {to_int(r["id_tisk"]): r for r in read_from_zip(tisky_zip, r"^tisky\.unl$", navrhy.COLS["tisky"])}
    pk = defaultdict(list)
    for r in read_from_zip(tisky_zip, r"^predkladatel\.unl$", navrhy.COLS["predkladatel"]):
        pk[to_int(r["id_tisk"])].append((to_int(r["poradi"]), to_int(r["id_osoba"]), r["typ"]))
    st = navrhy.Stahovani(20)
    for obd in sorted(periods):
        for (o, ct), t in sorted(tisky.items()):
            if o != obd or not t.zakon:
                continue
            r = raw_t[t.id_tisk]
            ido = to_int(r["id_osoba"])
            rows = pk.get(t.id_tisk, [])
            if not (ido in osoby or any(x[1] in osoby for x in rows)):
                continue
            html = st.page(navrhy.historie_url(obd, ct), Path(tempfile.mkdtemp()) / "h.html")
            text = " ".join(navrhy._doc(html or "").text_content().split())
            m = re.search(r"(Navrhovatel[^:]*:|Předkladatel[^:]*:)(.{0,400})", text)
            print(f"\n  {ct}/{obd}: tisky.id_osoba={ido} ({names.get(ido)}); navrhovatel „{r['navrhovatel']}“")
            print("    predkladatel:", [(p, oid, names.get(oid), typ) for p, oid, typ in sorted(rows)])
            print("    web předkladatelé:", t.predkladatele)
            print("    historie:", (m.group(0) if m else text[:400]), flush=True)
print("\n===== KONEC")
