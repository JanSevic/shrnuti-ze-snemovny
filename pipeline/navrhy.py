"""Návrhy zákonů a písemné pozměňovací návrhy (PN) osob – stažení a příprava dat.

Zdroje (psp.cz):
  tisky.zip   tisky (návrhy zákonů), predkladatel (předkladatelé), tisky_za (dílčí tisky:
              usnesení výborů, souhrnný tisk „Pozměňovací a jiné návrhy“)
  sd.zip      sd_dokument – sněmovní dokumenty; typ 13 = písemný pozměňovací návrh
  sqw/text/tiskt.sqw?O=&CT=&CT1=   soubory tisku (hlavní soubor t<ct:4><za:2>.docx/.pdf)
  sqw/ppn.sqw?id=<osoba>&o=<obd>   seznam PN osoby: číslo, tisk, soubor, popis, datum podání
  sqw/sd.sqw?cd=<číslo>&o=<obd>    stránka PN (záloha, když PN v seznamu osoby chybí)

Soubory návrhů se po podání nemění, proto se stahují jen jednou. Stahování má vlastní
časový rozpočet (NAVRHY_FETCH_MINUTES); co se nestihne, dotáhne se při dalších bězích,
od nejnovějších návrhů.

Výstup:
  state/work/navrhy.json.gz        texty a údaje pro shrnutí (pipeline summarize)
  dist/data/<obd>/n/<osoba>.json   přehled návrhů osoby pro web (bez shrnutí)
  dist/data/<obd>/o/<osoba>.json   doplní se pole "navrhy" s počty (záložka Návrhy)
"""

from __future__ import annotations

import gzip
import json
import logging
import re
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from lxml import html as LH

from . import config, dokumenty, fetch, opendata
from .build_data import write_json, write_jsonl_gz
from .unl import read_from_zip, to_date, to_int

log = logging.getLogger(__name__)

PSP = config.PSP_BASE
WORK_FILE = "navrhy.json.gz"
EXTRACT_VERSION = 1  # zvýšit při změně převodu souborů na text → soubory se stáhnou a převedou znovu
DOC_VERSION = 1  # převod starého Wordu (.doc); soubory .doc bez textu z dřívějška se stáhnou a převedou znovu

COLS = {
    "tisky": [
        "id_tisk", "id_druh", "id_stav", "ct", "cislo_za", "id_navrh", "id_org", "id_org_obd", "id_osoba",
        "navrhovatel", "nazev_tisku", "predlozeno", "rozeslano", "dal", "tisk_tisk", "uplny_nazev_tisku",
    ],
    "predkladatel": ["id_tisk", "id_osoba", "poradi", "typ"],
    "tisky_za": ["id_tisk", "cislo_za", "id_tisk_za", "id_druh", "nazev_tisku_za", "uplny_nazev_tisku_za", "zverejneno"],
    "sd_dokument": ["id_dokument", "id_obdobi", "cislo", "typ", "nazev", "predkladatel", "ct", "id_x", "end"],
}
# tisky.id_druh (číselník druh_tisku, ověřeno 10. 12. 2026): 1 = vládní návrh zákona, 2 = návrh zákona
# (poslanci, Senát, kraje), 3 = státní rozpočet (vládní návrh zákona o státním rozpočtu); rozpočty
# státních fondů, zprávy apod. jsou 5 „Zpráva a jiné“, mezinárodní smlouvy 4
DRUHY_VLADNI = {1, 3}
DRUH_ROZPOCET = 3
DRUHY_ZAKONU = {1, 2, 3}
SD_PN = 13  # sd_dokument.typ: písemný pozměňovací návrh


ZA_SOUHRNNY = 10  # tisky_za.id_druh: souhrnný tisk „Pozměňovací a jiné návrhy“
ZA_USNESENI = 8  # tisky_za.id_druh: usnesení výboru (často s komplexním pozměňovacím návrhem)


def org_obdobi(obd: int) -> int:
    """id_org_obd / id_obdobi v tabulkách tisků a SD (173 = 9., 174 = 10. období)."""
    return obd + 164


# ---------------------------------------------------------------------------
# Načtení tabulek


@dataclass
class Tisk:
    obd: int
    ct: int
    id_tisk: int
    vladni: bool
    nazev: str
    uplny_nazev: str
    predlozeno: str  # ISO datum
    navrhovatel: str
    predkladatele: list[int] = field(default_factory=list)
    souhrnne: list[int] = field(default_factory=list)  # cislo_za souhrnných tisků PN
    usneseni: list[tuple[int, str]] = field(default_factory=list)  # (cislo_za, název) usnesení výborů
    zakon: bool = True  # návrh zákona (ne jen tisk, ke kterému je PN)
    rozpocet: bool = False  # zákon o státním rozpočtu (druh 3)


@dataclass
class PN:
    obd: int
    cislo: int
    ct: int
    osoba: int


def load_tables(tisky_zip: Path, sd_zip: Path | None, periods: set[int]) -> tuple[dict, dict]:
    """(tisky podle (obd, ct), PN podle (obd, cislo)) pro vybraná období."""
    orgs = {org_obdobi(p): p for p in periods}
    rows = read_from_zip(tisky_zip, r"^tisky\.unl$", COLS["tisky"])
    by_id: dict[int, Tisk] = {}
    tisky: dict[tuple[int, int], Tisk] = {}
    for r in rows:
        obd = orgs.get(to_int(r["id_org_obd"]))
        ct, za, tid = to_int(r["ct"]), to_int(r["cislo_za"]) or 0, to_int(r["id_tisk"])
        if obd is None or ct is None or tid is None or za != 0:
            continue
        druh = to_int(r["id_druh"])
        d = to_date(r["predlozeno"]) or to_date(r["rozeslano"])
        t = Tisk(
            obd=obd, ct=ct, id_tisk=tid, vladni=druh in DRUHY_VLADNI, nazev=r["nazev_tisku"] or "",
            uplny_nazev=r["uplny_nazev_tisku"] or "", predlozeno=d.isoformat() if d else "",
            navrhovatel=r["navrhovatel"] or "", zakon=druh in DRUHY_ZAKONU, rozpocet=druh == DRUH_ROZPOCET,
        )
        if to_int(r["id_osoba"]):
            t.predkladatele = [to_int(r["id_osoba"])]
        tisky[(obd, ct)] = t
        by_id[tid] = t
    pk = defaultdict(list)
    for r in read_from_zip(tisky_zip, r"^predkladatel\.unl$", COLS["predkladatel"]):
        tid, oid = to_int(r["id_tisk"]), to_int(r["id_osoba"])
        if tid in by_id and oid:
            pk[tid].append((to_int(r["poradi"]) or 0, oid))
    for tid, lst in pk.items():  # tabulka predkladatel má přednost (u více předkladatelů)
        by_id[tid].predkladatele = list(dict.fromkeys(oid for _, oid in sorted(lst)))
    for r in read_from_zip(tisky_zip, r"^tisky_za\.unl$", COLS["tisky_za"]):
        t = by_id.get(to_int(r["id_tisk"]))
        za = to_int(r["cislo_za"])
        if not t or not za:
            continue
        if to_int(r["id_druh"]) == ZA_SOUHRNNY:
            t.souhrnne.append(za)
        elif to_int(r["id_druh"]) == ZA_USNESENI:
            t.usneseni.append((za, r["uplny_nazev_tisku_za"] or r["nazev_tisku_za"] or ""))
    pns: dict[tuple[int, int], PN] = {}
    if sd_zip:
        for r in read_from_zip(sd_zip, r"^sd_dokument\.unl$", COLS["sd_dokument"]):
            obd = orgs.get(to_int(r["id_obdobi"]))
            cislo, ct, osoba = to_int(r["cislo"]), to_int(r["ct"]), to_int(r["id_x"])
            if obd is None or to_int(r["typ"]) != SD_PN or not cislo or not ct or not osoba:
                continue
            pns[(obd, cislo)] = PN(obd=obd, cislo=cislo, ct=ct, osoba=osoba)
    return tisky, pns


# ---------------------------------------------------------------------------
# Stránky psp.cz


def tisk_url(obd: int, ct: int, za: int = 0) -> str:
    return f"{PSP}/sqw/text/tiskt.sqw?O={obd}&CT={ct}&CT1={za}"


def historie_url(obd: int, ct: int) -> str:
    return f"{PSP}/sqw/historie.sqw?o={obd}&t={ct}"


def sd_url(obd: int, cislo: int) -> str:
    return f"{PSP}/sqw/sd.sqw?cd={cislo}&o={obd}"


def ppn_url(obd: int, osoba: int) -> str:
    return f"{PSP}/sqw/ppn.sqw?id={osoba}&o={obd}"


def _doc(html: str):
    doc = LH.fromstring(html or "<html></html>")
    node = doc.get_element_by_id("main-content", None)
    return node if node is not None else doc


def _files(node, base: str) -> list[tuple[str, str]]:
    """Odkazy na soubory (orig2.sqw): [(url, jméno souboru)]."""
    out = []
    for a in node.iter("a"):
        h = a.get("href") or ""
        if "orig2.sqw" in h:
            url = re.sub(r"^https?://(www\.)?psp\.cz(?=/)", PSP, fetch.join(base, h))  # kvůli PSP_BASE (testy)
            out.append((url, " ".join(a.text_content().split())))
    return out


def parse_tisk_page(html: str, base: str) -> list[tuple[str, str]]:
    return _files(_doc(html), base)


def pick_file(files: list[tuple[str, str]], pattern: str | None = None) -> tuple[str, str] | None:
    """Soubor pro text a metadata: DOCX, jinak PDF, jinak DOC (ten jen pro metadata)."""
    cand = [f for f in files if not pattern or re.fullmatch(pattern, f[1], re.I)]
    for ext in (".docx", ".pdf", ".doc"):
        hit = [f for f in cand if f[1].lower().endswith(ext)]
        if hit:
            return hit[0]
    return None


def dz_index(ls: list[str]) -> int | None:
    """Řádek s nadpisem „Důvodová zpráva“ (oddělí paragrafové znění od důvodové zprávy)."""
    i = next((i for i, l in enumerate(ls) if re.fullmatch(r"(?i)d[ůu]vodov[áa]\s+zpr[áa]va\.?", l)), None)
    if i is None:
        i = next((i for i, l in enumerate(ls) if re.match(r"(?i)d[ůu]vodov[áa]\s+zpr[áa]va\b", l) and len(l) < 60), None)
    # jiné nadpisy (ověřeno 10. 12. 2026: 100/10 „Odůvodnění“, 193/10 rovnou „Obecná část“); poslední
    # výskyt, protože „Obecná část“ může být i nadpisem části zákona (kodexy)
    for pat in (r"(?i)od[ůu]vodn[ěe]n[íi]\.?", r"(?i)((I|A|1)\.\s*)?obecn[áa]\s+č[áa]st\.?"):
        if i is None:
            i = next((i for i in range(len(ls) - 1, -1, -1) if re.fullmatch(pat, ls[i].strip())), None)
    return i


def attachment_pattern(ct: int) -> str:
    """Samostatné přílohy tisku (t0324a0.docx, t0324i0.pdf …) – u státního rozpočtu je v nich důvodová zpráva."""
    return rf"(t{ct:04d}[a-z]\d)\.(docx?|pdf)"


def main_file_pattern(ct: int, za: int = 0) -> str:
    return rf"t{ct:04d}{za:02d}\.(docx?|pdf)"


def parse_ppn(html: str, base: str, obd: int) -> dict[int, dict]:
    """Seznam PN osoby: {číslo: {ct, datum, popis, soubor: (url, jméno)}} – jen řádky daného období."""
    out = {}
    for tr in _doc(html).iter("tr"):
        tds = tr.findall("td")
        if len(tds) < 6:
            continue
        cislo = to_int(" ".join(tds[0].text_content().split()))
        if not cislo:
            continue
        ct = o = None
        for a in tds[1].iter("a"):
            m = re.search(r"[?&]t=(\d+)", a.get("href") or "")
            mo = re.search(r"[?&]o=(\d+)", a.get("href") or "")
            ct = int(m.group(1)) if m else None
            o = int(mo.group(1)) if mo else None
        if o is not None and o != obd:
            continue
        files = _files(tds[3], base)
        d = to_date(" ".join(tds[5].text_content().split()))
        out[cislo] = {
            "ct": ct,
            "datum": d.isoformat() if d else "",
            "popis": " ".join(tds[4].text_content().split()),
            "soubor": files[0] if files else None,
        }
    return out


def parse_sd(html: str, base: str) -> dict:
    node = _doc(html)
    txt = " ".join(node.text_content().split())
    m = re.search(r"Předloženo\s*(\d{1,2}\.\s*\d{1,2}\.\s*\d{4})", txt)
    d = to_date(m.group(1)) if m else None
    return {"datum": d.isoformat() if d else "", "popis": "", "soubor": pick_file(_files(node, base))}


SD_RE = re.compile(r"\bSD\s*(\d+(?:\s*(?:,|a|;)\s*(?:SD\s*)?\d+)*)")


def sd_numbers(text: str) -> set[int]:
    """Čísla sněmovních dokumentů uvedená v souhrnném tisku („(SD 3118)“, „SD 3118, 3119“)."""
    out = set()
    for m in SD_RE.finditer(text):
        out.update(int(x) for x in re.findall(r"\d+", m.group(1)))
    return out


# ---------------------------------------------------------------------------
# Stahování s rozpočtem


class Stahovani:
    def __init__(self, minutes: float):
        self.deadline = time.monotonic() + minutes * 60
        self.stats = defaultdict(int)

    def over(self) -> bool:
        return time.monotonic() > self.deadline

    def get(self, url: str, dest: Path, refetch: bool = False) -> Path | None:
        """Soubor z cache; stáhne ho, pokud chybí (nebo refetch=True) a zbývá rozpočet."""
        if dest.exists() and not refetch:
            return dest
        # při výpadku psp.cz počkat na zkušební požadavek (jen v rámci vlastního rozpočtu)
        while (wait := fetch.outage_wait()) > 0 and not self.over():
            time.sleep(min(wait, 15, max(0.1, self.deadline - time.monotonic())))
        if self.over():
            self.stats["odlozeno"] += 1
            return dest if dest.exists() else None
        try:
            path, _ = fetch.fetch(url, dest, conditional=False)
        except RuntimeError as exc:
            log.warning("Návrhy: %s", exc)
            self.stats["chyba"] += 1
            return dest if dest.exists() else None
        self.stats["stazeno"] += 1
        if path is None:
            self.stats["404"] += 1
        return path

    def page(self, url: str, dest: Path, refetch: bool = False) -> str | None:
        p = self.get(url, dest, refetch)
        return fetch.decode_html(p.read_bytes()) if p and p.exists() else None


def stranka_se_souborem(st: Stahovani, url: str, dest: Path, najdi):
    """(html, výsledek najdi(html)) stránky z cache; když na ní soubor není (najdi vrátí None)
    a kopie je starší než MIN_REFETCH_DAYS, stáhne ji znovu – soubor mohl mezitím přibýt
    (hlavní stránka tisku, dílčí tisky, stránka PN; dílčí a PN doplněny po kontrole 13. 12. 2026)."""
    html = st.page(url, dest)
    nalez = najdi(html) if html else None
    if html and nalez is None and (fetch.fetched_days_ago(dest) or 0) >= config.MIN_REFETCH_DAYS:
        html = st.page(url, dest, refetch=True)
        nalez = najdi(html) if html else None
    return html, nalez


def cache_dir(obd: int) -> Path:
    return config.CACHE_DIR / "navrhy" / str(obd)


def file_info(st: Stahovani, obd: int, f: tuple[str, str] | None) -> dict | None:
    """Stáhne soubor (jednou) a vrátí {nazev, url, text, meta}; text a metadata se ukládají vedle."""
    if not f:
        return None
    url, name = f
    safe = re.sub(r"[^\w.-]", "_", name)[:80]
    idd = re.search(r"idd=(\d+)", url)
    dest = cache_dir(obd) / "soubory" / f"{idd.group(1) if idd else 'x'}-{safe}"
    side = dest.with_name(dest.name + ".json")
    stare = None
    if side.exists():
        info = json.loads(side.read_text("utf-8"))
        znovu_doc = info.get("druh") == "doc" and not info.get("text") and info.get("doc_v") != DOC_VERSION
        if info.get("v") == EXTRACT_VERSION and not znovu_doc:
            return info | {"nazev": name, "url": url}
        if info.get("v") == EXTRACT_VERSION:
            stare = info  # .doc bez textu: zkusit převést znovu, do té doby platí uložené údaje
    p = st.get(url, dest)
    if not p or not p.exists():
        if stare:
            return stare | {"nazev": name, "url": url}
        return {"nazev": name, "url": url, "text": None, "meta": [], "chybi": True}
    raw = p.read_bytes()
    text = dokumenty.text_of(raw)
    info = {"v": EXTRACT_VERSION, "text": "\n".join(dokumenty.lines(text)) if text else None,
            "meta": dokumenty.metadata(raw), "druh": dokumenty.kind(raw)}
    if info["druh"] == "doc":
        info["doc_v"] = DOC_VERSION
    side.write_text(json.dumps(info, ensure_ascii=False), "utf-8")
    p.unlink()  # originál už není potřeba – text a metadata jsou uložené vedle
    return info | {"nazev": name, "url": url}


def soubory_bez_textu(obd: int) -> tuple[int, Counter]:
    """Kolik souborů období je převedeno a u kolika se nepodařilo získat text – podle druhu
    (docx, pdf, doc = starý Word, ? = neznámý formát; „nezjištěno“ u souborů převedených před 13. 12. 2026)."""
    celkem, bez = 0, Counter()
    for side in (cache_dir(obd) / "soubory").glob("*.json"):
        if side.name.endswith(".meta.json"):  # hlavičky HTTP z fetch.py, ne výsledek převodu
            continue
        try:
            info = json.loads(side.read_text("utf-8"))
        except (OSError, ValueError):
            continue
        celkem += 1
        if not info.get("text"):
            bez[info.get("druh", "nezjištěno")] += 1
    return celkem, bez


# svazky dokumentace ke státnímu rozpočtu, které se posílají spolu s důvodovou zprávou (autor 10. 12. 2026):
# A „Makroekonomický rámec, fiskální politika a výdajový rámec“, B „Zpráva k návrhu zákona o státním rozpočtu“
PODKLADY_ROZPOCTU = (
    ("A", "Makroekonomický rámec, fiskální politika a výdajový rámec", r"makroekonomick[ýy]\s+r[áa]mec"),
    ("B", "Zpráva k návrhu zákona o státním rozpočtu", r"zpr[áa]va\s+k\s+n[áa]vrhu\s+z[áa]kona\s+o\s+st[áa]tn"),
)


def svazek_rozpoctu(head: list[str]) -> str | None:
    """Který svazek dokumentace k rozpočtu soubor je: písmeno svazku („A.“) na samostatném řádku
    nebo před názvem a hned u něj název. Titulní list dokumentace s obsahem vyjmenovává víc
    svazků (s písmeny i bez) – soubor, který odpovídá víc než jednomu svazku, se nepočítá."""
    nalez = []
    for svazek, _, nazev in PODKLADY_ROZPOCTU:
        for i, x in enumerate(head):
            if re.match(rf"(?i){svazek}\.\s*{nazev}", x) or (
                    re.fullmatch(rf"{svazek}\.", x) and any(re.match(rf"(?i){nazev}", y) for y in head[i + 1:i + 3])):
                nalez.append(svazek)
                break
    if len(nalez) != 1:
        return None
    prvni = next(i for i, x in enumerate(head) if x.startswith(nalez[0] + "."))
    if any(re.fullmatch(r"(?i)obsah:?", x) for x in head[:prvni]):  # svazek uvedený až v obsahu
        return None
    return nalez[0]


def with_attachments(st: Stahovani, obd: int, ct: int, html: str, info: dict, rozpocet: bool) -> dict:
    """Důvodová zpráva v samostatné příloze (hlavní soubor ji nemá – státní rozpočet): připojí se za
    text; u státního rozpočtu navíc svazky A a B dokumentace jako „podklady“ (autor 10. 12. 2026)."""
    stems: dict[str, list] = defaultdict(list)
    for f in parse_tisk_page(html, tisk_url(obd, ct)):
        m = re.fullmatch(attachment_pattern(ct), f[1], re.I)
        if m:
            stems[m.group(1).lower()].append(f)
    # nejdřív přílohy ve Wordu (důvodová zpráva a zprávy bývají DOCX, tabulky PDF/XLSX)
    order = sorted(stems, key=lambda k: (not any(n.lower().endswith((".docx", ".doc")) for _, n in stems[k]), k))
    need_dz = dz_index(info["text"].split("\n")) is None
    podklady: dict[str, dict] = {}
    for stem in order:
        if not need_dz and (not rozpocet or len(podklady) == len(PODKLADY_ROZPOCTU)):
            break
        fi = file_info(st, obd, pick_file(stems[stem]))
        if not fi or not fi.get("text"):
            continue
        head = [x.strip() for x in fi["text"].split("\n")[:10]]
        if need_dz and dz_index(head) is not None:
            info = info | {"text": info["text"] + "\n" + fi["text"], "dz_soubor": fi["nazev"], "dz_url": fi["url"]}
            need_dz = False
            continue
        svazek = svazek_rozpoctu(head) if rozpocet else None
        if svazek and svazek not in podklady:
            nazev = dict((k, n) for k, n, _ in PODKLADY_ROZPOCTU)[svazek]
            podklady[svazek] = {"svazek": svazek, "nazev": nazev, "soubor": fi["nazev"], "url": fi["url"],
                                "text": fi["text"]}
    if podklady:
        info = info | {"podklady": [podklady[k] for k in sorted(podklady)]}
    return info


def _safe(fn):
    """Chyba u jednoho návrhu (poškozená stránka, soubor) nezastaví zpracování ostatních."""

    def wrap(key):
        try:
            return fn(key)
        except Exception:  # noqa: BLE001
            log.exception("Návrhy: chyba při zpracování %s", key)
            return None

    return wrap


# ---------------------------------------------------------------------------
# Hlavní krok


def _people_on_site(dist: Path, obd: int) -> set[int]:
    p = dist / "data" / str(obd) / "people.json"
    if not p.exists():
        return set()
    return {x["id"] for x in json.loads(p.read_text("utf-8"))}


def build(people: opendata.People, dist: Path, work: Path, periods: set[int] | None = None,
          only: set[tuple[int, int]] | None = None, only_pn: set[tuple[int, int]] | None = None) -> dict[int, int]:
    """Stáhne a připraví návrhy; vrací počet návrhů zákonů podle období (pro periods.json).
    `only` (ladicí skripty): jen vybrané tisky (obd, čt) a PN k nim (`only_pn`: PN jen k těmto tiskům)."""
    periods = set(periods or config.NAVRHY_PERIODS) & set(config.NAVRHY_PERIODS)
    if not periods:
        return {}
    tisky_zip = opendata.download_opendata("tisky.zip", required=False)
    sd_zip = opendata.download_opendata("sd.zip", required=False)
    if not tisky_zip:
        log.warning("Návrhy: tisky.zip není k dispozici – přeskakuji")
        return {}
    tisky, pns = load_tables(tisky_zip, sd_zip, periods)
    if only is not None:
        tisky = {k: t for k, t in tisky.items() if k in only}
        pns = {k: p for k, p in pns.items() if (p.obd, p.ct) in (only if only_pn is None else only_pn)}
    st = Stahovani(config.NAVRHY_FETCH_MINUTES)
    workers = max(1, config.FETCH_WORKERS)
    on_site = {obd: _people_on_site(dist, obd) for obd in periods}

    # 1) tisky: návrhy zákonů + tisky, ke kterým jsou PN; od nejnovějších
    need = {k for k, t in tisky.items() if t.zakon} | {(p.obd, p.ct) for p in pns.values() if (p.obd, p.ct) in tisky}
    tisk_order = sorted(need, key=lambda k: (tisky[k].predlozeno, k[1]), reverse=True)

    s_pn = {(p.obd, p.ct) for p in pns.values()}

    def load_tisk(key):
        obd, ct = key
        t = tisky[key]

        def soubor_tisku(za):
            url = tisk_url(obd, ct, za)
            return stranka_se_souborem(st, url, cache_dir(obd) / f"tisk-{ct}-{za}.html",
                                       lambda h: pick_file(parse_tisk_page(h, url), main_file_pattern(ct, za)))

        def za_file(za):
            return soubor_tisku(za)[1]
        html, f = soubor_tisku(0)
        info = file_info(st, obd, f)
        if t.zakon and html and info and info.get("text") and (t.rozpocet or dz_index(info["text"].split("\n")) is None):
            info = with_attachments(st, obd, ct, html, info, t.rozpocet)
        prednesene: dict[int, str] = {}
        for za in t.souhrnne:
            i2 = file_info(st, obd, za_file(za))
            for n in sd_numbers((i2 or {}).get("text") or ""):
                prednesene.setdefault(n, f"{ct}/{za}")
        usneseni = []
        if key in s_pn:  # usnesení výborů jako kontext pro PN (autor 10. 12. 2026)
            for za, nazev in sorted(t.usneseni):
                i3 = file_info(st, obd, za_file(za))
                if i3 and i3.get("text"):
                    usneseni.append({"cislo": f"{ct}/{za}", "nazev": nazev, "text": i3["text"]})
        return key, info, prednesene, usneseni

    tisk_files: dict[tuple[int, int], dict | None] = {}
    tisk_usneseni: dict[tuple[int, int], list] = {}
    prednes: dict[tuple[int, int], str] = {}
    with ThreadPoolExecutor(workers) as ex:
        for res in ex.map(_safe(load_tisk), tisk_order):
            if res is None:
                continue
            (obd, ct), info, pred, usn = res
            tisk_files[(obd, ct)] = info
            tisk_usneseni[(obd, ct)] = usn
            for n, za in pred.items():
                prednes[(obd, n)] = za

    # 2) seznamy PN osob (datum, popis, soubor) – jedna stránka na osobu a období
    pn_info: dict[tuple[int, int], dict] = {}
    by_person = defaultdict(set)
    for (obd, cislo), p in pns.items():
        by_person[(obd, p.osoba)].add(cislo)

    def load_ppn(key):
        obd, osoba = key
        dest = cache_dir(obd) / f"ppn-{osoba}.html"
        html = st.page(ppn_url(obd, osoba), dest)
        rows = parse_ppn(html, ppn_url(obd, osoba), obd) if html else {}
        if by_person[key] - set(rows) and dest.exists() and (fetch.fetched_days_ago(dest) or 0) > 0.5:
            html = st.page(ppn_url(obd, osoba), dest, refetch=True)  # přibyly nové PN
            rows = parse_ppn(html, ppn_url(obd, osoba), obd) if html else rows
        return key, rows

    # nejdřív osoby s nejnovějšími PN (vyšší číslo SD = novější)
    order = sorted(by_person, key=lambda k: -max(by_person[k]))
    with ThreadPoolExecutor(workers) as ex:
        for res in ex.map(_safe(load_ppn), order):
            if res is None:
                continue
            (obd, osoba), rows = res
            for cislo in by_person[(obd, osoba)]:
                if cislo in rows:
                    pn_info[(obd, cislo)] = rows[cislo]

    # záloha: stránka PN, když v seznamu osoby chybí
    def load_sd(key):
        obd, cislo = key
        url = sd_url(obd, cislo)

        def se_souborem(h):
            info = parse_sd(h, url)
            return info if info["soubor"] else None

        html, info = stranka_se_souborem(st, url, cache_dir(obd) / f"sd-{cislo}.html", se_souborem)
        return key, info or (parse_sd(html, url) if html else None)

    missing = sorted((k for k in pns if k not in pn_info), key=lambda k: -k[1])
    with ThreadPoolExecutor(workers) as ex:
        for res in ex.map(_safe(load_sd), missing):
            key, info = res or (None, None)
            if info:
                pn_info[key] = info

    # 3) soubory PN – od nejnovějších
    def load_pn_file(key):
        info = pn_info.get(key)
        return key, file_info(st, key[0], (info or {}).get("soubor")) if info else None

    pn_files: dict[tuple[int, int], dict | None] = {}
    with ThreadPoolExecutor(workers) as ex:
        for res in ex.map(_safe(load_pn_file), sorted(pns, key=lambda k: -k[1])):
            if res is not None:
                pn_files[res[0]] = res[1]

    # 4) výstupy
    work_rows = {"tisky": [], "pn": []}
    per_person: dict[tuple[int, int], dict] = defaultdict(lambda: {"zakony": [], "pn": []})
    zakony: dict[int, list] = {obd: [] for obd in periods}  # přehled všech návrhů zákonů období
    n_pn = defaultdict(int)
    for p in pns.values():
        n_pn[(p.obd, p.ct)] += 1
    names = {oid: opendata.person_name(o) for oid, o in people.osoby.items()}
    # fulltext (autor 13. 12. 2026: hledat i v plných textech návrhů) – vlastní soubory vedle projevů
    search: dict[int, list] = {obd: [] for obd in periods}
    for key in tisk_order:
        t, f = tisky[key], tisk_files.get(key)
        shown = [o for o in t.predkladatele if o in on_site[t.obd]] if t.zakon else []
        rec = {
            "id": f"{t.obd}-t{t.ct}", "obd": t.obd, "ct": t.ct, "vladni": t.vladni, "zakon": t.zakon,
            "nazev": t.nazev, "uplny_nazev": t.uplny_nazev, "predlozeno": t.predlozeno,
            "navrhovatel": t.navrhovatel, "predkladatele": [names.get(o, str(o)) for o in t.predkladatele],
            "soubor": (f or {}).get("nazev"), "text": (f or {}).get("text"),
            "shrnout": t.zakon,  # shrnují se všechny návrhy zákonů (autor 10. 12. 2026), PN-tisky jen jako kontext
            "osoby": shown, "usneseni": tisk_usneseni.get(key) or [],
            "podklady": [{k: v for k, v in x.items() if k != "url"} for x in (f or {}).get("podklady") or []],
        }
        work_rows["tisky"].append(rec)
        if not t.zakon:
            continue
        meta = (f or {}).get("meta") or []
        web = {
            "id": f"t{t.ct}", "ct": t.ct, "nazev": t.nazev, "uplny_nazev": t.uplny_nazev, "vladni": t.vladni,
            "predlozeno": t.predlozeno, "navrhovatel": t.navrhovatel,
            "predkladatele": [{"id": o, "name": names.get(o, str(o))} if o in on_site[t.obd] else {"name": names.get(o, str(o))}
                              for o in t.predkladatele],
            "url": historie_url(t.obd, t.ct), "tisk_url": tisk_url(t.obd, t.ct),
            "soubor": (f or {}).get("nazev"), "soubor_url": (f or {}).get("url"),
            "meta": meta, "mimo": dokumenty.mimo_snemovnu(meta, t.vladni),
            "text": bool((f or {}).get("text")), "pn": n_pn.get(key, 0),
            **({"dz_url": f["dz_url"]} if (f or {}).get("dz_url") else {}),  # důvodová zpráva v samostatné příloze
            **({"podklady": [{"nazev": x["nazev"], "url": x["url"]} for x in f["podklady"]]} if (f or {}).get("podklady") else {}),
        }
        zakony[t.obd].append(web)
        for o in shown:
            per_person[(t.obd, o)]["zakony"].append(web)
        if (f or {}).get("text"):
            search[t.obd].append({
                "url": f"#/{t.obd}/zakony?t={t.ct}", "title": f"Sněmovní tisk {t.ct}: {t.nazev}",
                "content": f"{t.uplny_nazev or ''}\n{t.navrhovatel or ''}\n{f['text']}", "datum": t.predlozeno or "",
                "osoba": [f"{t.obd}-{o}" for o in shown], "obdobi": str(t.obd), "name": t.navrhovatel or "",
                "druh": "navrhy", "typ": "Návrh zákona",
            })
    for key in sorted(pns, key=lambda k: -k[1]):
        p, info, f = pns[key], pn_info.get(key) or {}, pn_files.get(key)
        t = tisky.get((p.obd, p.ct))
        shown = p.osoba in on_site[p.obd]
        work_rows["pn"].append({
            "id": f"{p.obd}-sd{p.cislo}", "obd": p.obd, "cislo": p.cislo, "ct": p.ct, "osoba": p.osoba,
            "autor": names.get(p.osoba, str(p.osoba)), "datum": info.get("datum") or "",
            "text": (f or {}).get("text"), "shrnout": shown,
        })
        if not shown:
            continue
        if (f or {}).get("text"):
            from .navrhy_shrnuti import pn_text  # bez přiloženého platného znění zákonů
            autor = names.get(p.osoba, str(p.osoba))
            search[p.obd].append({
                "url": f"#/{p.obd}/o/{p.osoba}/navrhy/sd{p.cislo}",
                "title": f"{autor}: pozměňovací návrh SD {p.cislo} k tisku {p.ct}" + (f" – {t.nazev}" if t else ""),
                "content": f"{info.get('popis') or ''}\n{pn_text(f['text'])[0]}", "datum": info.get("datum") or "",
                "osoba": [f"{p.obd}-{p.osoba}"], "obdobi": str(p.obd), "name": autor,
                "druh": "navrhy", "typ": "Pozměňovací návrh",
            })
        meta = (f or {}).get("meta") or []
        per_person[(p.obd, p.osoba)]["pn"].append({
            "id": f"sd{p.cislo}", "cislo": p.cislo, "ct": p.ct, "tisk": t.nazev if t else "",
            "datum": info.get("datum") or "", "popis": info.get("popis") or "",
            "url": sd_url(p.obd, p.cislo), "tisk_url": historie_url(p.obd, p.ct),
            "soubor": (f or {}).get("nazev"), "soubor_url": (f or {}).get("url"),
            "meta": meta, "mimo": dokumenty.mimo_snemovnu(meta), "prednesen": prednes.get(key),
            "text": bool((f or {}).get("text")),
        })

    for obd in periods:  # staré soubory (osoba už návrhy nemá) smazat
        d = dist / "data" / str(obd) / "n"
        if d.exists():
            for old in d.glob("*.json"):
                if (obd, int(old.stem)) not in per_person:
                    old.unlink()
    for obd, lst in zakony.items():
        write_json(dist / "data" / str(obd) / "zakony.json", lst)
    for (obd, osoba), data in per_person.items():
        data["zakony"].sort(key=lambda x: (x["predlozeno"], x["ct"]), reverse=True)
        data["pn"].sort(key=lambda x: (x["datum"], x["cislo"]), reverse=True)
        write_json(dist / "data" / str(obd) / "n" / f"{osoba}.json", data)
        od = dist / "data" / str(obd) / "o" / f"{osoba}.json"
        if od.exists():
            detail = json.loads(od.read_text("utf-8"))
            detail["navrhy"] = {"zakony": len(data["zakony"]), "pn": len(data["pn"])}
            write_json(od, detail)
    work.mkdir(parents=True, exist_ok=True)
    for obd, rows in search.items():
        write_jsonl_gz(work / f"search-navrhy-{obd}.jsonl.gz", rows)
    with gzip.open(work / WORK_FILE, "wt", encoding="utf-8", compresslevel=6) as fh:
        json.dump(work_rows, fh, ensure_ascii=False)
    s = dict(st.stats)
    n_text_t = sum(1 for r in work_rows["tisky"] if r["text"])
    n_text_p = sum(1 for r in work_rows["pn"] if r["text"])
    log.info(
        "Návrhy: %d tisků (text u %d), %d PN (text u %d), %d osob; stahování %s%s",
        len(work_rows["tisky"]), n_text_t, len(work_rows["pn"]), n_text_p, len(per_person), s,
        " – rozpočet vyčerpán, zbytek příště" if st.over() else "",
    )
    for obd in sorted(periods):
        celkem, bez = soubory_bez_textu(obd)
        log.info("Návrhy %d. období: převedeno souborů %d, bez textu %d%s", obd, celkem, sum(bez.values()),
                 f" ({', '.join(f'{k} {v}' for k, v in sorted(bez.items()))})" if bez else "")
    return {obd: len(lst) for obd, lst in zakony.items()}
