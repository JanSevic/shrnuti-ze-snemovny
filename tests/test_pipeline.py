import gzip
import json
import os
import socket
import stat
import subprocess
import sys
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

from pipeline.unl import iter_records, to_date
from pipeline import steno

ROOT = Path(__file__).resolve().parent.parent


def test_unl_escapes_and_nulls():
    data = "1|a\\|b||x\\\ny|\n2|c|d|e|\n".encode("cp1250")
    rows = list(iter_records(data))
    assert rows[0] == ["1", "a|b", None, "x\ny"]
    assert rows[1] == ["2", "c", "d", "e"]


def test_dates():
    assert str(to_date("10.11.2021")) == "2021-11-10"
    assert str(to_date("2021-11-10 09")) == "2021-11-10"
    assert to_date("1900-01-01") is None


def test_parse_page_speakers_and_continuation():
    html = (
        '<html><body><div id="main-content"><p><a href="index.htm">Obsah</a></p>'
        "<p>pokračování předchozího</p>"
        "<p><b>2. Bod pořadu</b></p>"
        '<p><a id="r4"></a><b><a href="/sqw/detail.sqw?id=55">Poslanec X Y</a>:</b> Text jedna.</p>'
        "<p>Druhý odstavec.</p>"
        '<p><b><a href="https://www.psp.cz/sqw/detail.sqw?o=9&amp;id=56">Ministryně A B</a>:</b> Odpověď.</p>'
        "</div></body></html>"
    )
    p = steno.parse_page(html)
    assert p.continuation == ["pokračování předchozího"]
    assert p.headings == ["2. Bod pořadu"]
    assert [(s.aname, s.link_osoba, s.label) for s in p.speeches] == [(4, 55, "Poslanec X Y"), (None, 56, "Ministryně A B")]
    assert p.speeches[0].paragraphs == ["Text jedna.", "Druhý odstavec."]
    assert p.speeches[0].heading == "2. Bod pořadu"


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    from tests import fake_psp

    tmp = tmp_path_factory.mktemp("e2e")
    site = tmp / "psp"
    fake_psp.build(site)
    port = _free_port()
    srv = ThreadingHTTPServer(("127.0.0.1", port), partial(fake_psp.Handler, directory=str(site)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    # falešný `claude` – vrací shrnutí pro všechny skupiny v promptu
    bindir = tmp / "bin"
    bindir.mkdir()
    fake = bindir / "claude"
    fake.write_text(
        "#!/usr/bin/env python3\n"
        "import sys, json, re, os\n"
        "prompt = sys.stdin.read()\n"
        "a = sys.argv\n"
        "system = open(a[a.index('--system-prompt-file') + 1], encoding='utf-8').read()\n"
        "open(os.environ['FAKE_CLAUDE_LOG'], 'a').write(system + '\\n' + prompt + '\\n=====\\n')\n"
        "ids = re.findall(r'<skupina id=\"(g\\d+)\"', prompt)\n"
        "res = {i: ['Shrnutí bodu ' + i + '.', 'Druhá odrážka.'] for i in ids}\n"
        "for i, n in re.findall(r'<navrh id=\"(t\\d+)\"[^>]*pocet_odrazek=\"(\\d+)\"', system + prompt):\n"
        "    res[i] = ['Odrážka %d návrhu.' % k for k in range(int(n))]\n"
        "for i in re.findall(r'<pn id=\"(\\d+)\"', prompt):\n"
        "    res[i] = {'shrnuti': ['Mění návrh ' + i + '.'], 'souvislost': 'nesouvisí' if i == '502' else 'souvisí',\n"
        "              'duvod': 'Návrh zavádí bonus, tisk upravuje mýto.' if i == '502' else '', 'autori': []}\n"
        "print(json.dumps({'type':'rate_limit_event','rate_limit_info':{'unifiedWindows':{\n"
        "    'five_hour':{'utilization':0.1,'resetsAt':4102444800,'status':'allowed'},\n"
        "    'seven_day':{'utilization':0.05,'resetsAt':4102444800,'status':'allowed'}}}}))\n"
        "print(json.dumps({'type':'result','is_error':False,'result':'```json\\n'+json.dumps(res, ensure_ascii=False)+'\\n```'}))\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)

    env = dict(os.environ)
    env.update(
        PSP_BASE=f"http://127.0.0.1:{port}",
        PSP_CACHE_DIR=str(tmp / "cache"),
        PSP_STATE_DIR=str(tmp / "state"),
        PSP_DIST_DIR=str(tmp / "dist"),
        PSP_REQUEST_DELAY="0",
        CLAUDE_CODE_OAUTH_TOKEN="test",
        SUMMARY_MIN_WORDS="10",
        FAKE_CLAUDE_LOG=str(tmp / "prompts.txt"),
        PATH=f"{bindir}:{env['PATH']}",
        NO_PROXY="127.0.0.1,localhost",
        no_proxy="127.0.0.1,localhost",
    )
    for cmd in (["build"], ["summarize"], ["site"]):
        subprocess.run([sys.executable, "-m", "pipeline", *cmd], cwd=ROOT, env=env, check=True)
    yield tmp / "dist", tmp / "state"
    srv.shutdown()


def load(p: Path):
    data = p.read_bytes()
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    return json.loads(data)


def test_periods(built):
    dist, _ = built
    meta = load(dist / "data" / "periods.json")
    nums = [p["num"] for p in meta["periods"]]
    assert nums == [10, 9, 7]
    p9 = next(p for p in meta["periods"] if p["num"] == 9)
    assert p9["has_speeches"] and p9["n_votes"] == 3
    p7 = next(p for p in meta["periods"] if p["num"] == 7)
    assert not p7["has_speeches"] and p7["n_votes"] == 1


def test_votes_and_person(built):
    dist, _ = built
    votes = load(dist / "data" / "9" / "votes.json")
    assert votes["rows"][1][votes["cols"].index("nazev")] == "Pozměňovací návrh A|B"
    assert votes["rows"][2][votes["cols"].index("zmatecne")] == 1
    novak = load(dist / "data" / "9" / "o" / "101.json")
    assert novak["hlasovani"]["kody"] == "AAC"
    assert [k["zkratka"] for k in novak["kluby"]] == ["KlA", "KlB"]
    assert novak["statistiky"]["hlasovani"]["ucast"] == 100.0
    pred = load(dist / "data" / "9" / "o" / "100.json")
    assert pred["hlasovani"]["kody"] == "ANM"
    svob = load(dist / "data" / "9" / "o" / "102.json")
    assert svob["hlasovani"]["kody"] == "MN"  # @ v době omluvy → omluven
    h = svob["statistiky"]["hlasovani"]
    assert h["ucast"] == 50.0 and h["omluven"] == 1 and h["neprihlasen"] == 0 and h["hlasoval"] == 1
    # zmatečné hlasování 80003 se do statistiky nepočítá
    hn = novak["statistiky"]["hlasovani"]
    assert hn["celkem"] == 2 and hn["ano"] == 2 and hn["zdrzel"] == 0
    people = load(dist / "data" / "9" / "people.json")
    minister = next(p for p in people if p["id"] == 200)
    assert not minister["poslanec"] and minister["funkce"] == "Ministr dopravy ČR"


def test_speeches(built):
    dist, _ = built
    groups = load(dist / "data" / "9" / "s" / "101.json.gz")
    keys = [g["key"] for g in groups]
    assert keys == ["2-b4003", "1-b4001"]  # nejnovější první
    g1 = groups[1]
    assert g1["bod"].startswith("Vládní návrh zákona o něčem")
    sp = g1["speeches"][0]
    # první vystoupení Nováka je na s001001 s kotvou r2
    assert sp["label"] == "Poslanec Jan Novák"
    assert sp["url"].endswith("/eknih/2021ps/stenprot/001schuz/s001001.htm#r2")
    pred = load(dist / "data" / "9" / "s" / "100.json.gz")
    roles = [s["role"] for g in pred for s in g["speeches"]]
    assert roles == ["chair", "chair"]
    assert "(Pokračování.)" in pred[0]["speeches"][-1]["text"][-1]
    minister = load(dist / "data" / "9" / "s" / "200.json.gz")
    assert minister[0]["key"] == "1-b4002"


def test_summaries(built):
    dist, state = built
    s = load(dist / "data" / "9" / "sum" / "101.json")
    assert s["1-b4001"]["s"] == "ok" and s["1-b4001"]["b"][1] == "Druhá odrážka."
    pred = load(dist / "data" / "9" / "sum" / "100.json")
    assert all(v["s"] == "chair" for v in pred.values())
    assert (state / "summaries.jsonl.gz").exists()
    status = load(dist / "data" / "summary-status.json")
    assert status["stav"].get("pending", 0) == 0


def test_search_records_and_site(built):
    dist, state = built
    with gzip.open(state / "work" / "search-9.jsonl.gz", "rt") as fh:
        recs = [json.loads(line) for line in fh]
    assert any(r["osoba"] == "9-101" and "D35" in r["content"] for r in recs)
    assert (dist / "index.html").exists() and (dist / "app.js").exists()
    # návrhy: plné texty pro hledání, návrh zákona s předkladateli na webu, PN s odkazem na kartu
    with gzip.open(state / "work" / "search-navrhy-9.jsonl.gz", "rt") as fh:
        nav = {r["url"]: r for r in (json.loads(line) for line in fh)}
    z = nav["#/9/zakony?t=10"]
    assert z["druh"] == "navrhy" and z["typ"] == "Návrh zákona" and set(z["osoba"]) == {"9-101", "9-102"}
    assert z["title"] == "Sněmovní tisk 10: Novela z. o dálnicích"
    pn = nav["#/9/o/101/navrhy/sd501"]
    assert pn["typ"] == "Pozměňovací návrh" and pn["osoba"] == ["9-101"] and pn["datum"] == "2023-09-05"


def test_parse_page_bold_speaker_without_link():
    html = "<html><body><p><b>Poslanec Jan Novák:</b> Text bez odkazu.</p><p><b>Celý tučný nadpis</b></p></body></html>"
    p = steno.parse_page(html)
    assert [(s.link_osoba, s.label, s.paragraphs) for s in p.speeches] == [(None, "Poslanec Jan Novák", ["Text bez odkazu."])]
    assert p.headings == ["Celý tučný nadpis"]


def test_votes_outside_mandate_are_ignored():
    from datetime import date
    from pipeline.build_data import mask_to_mandate, vote_stats

    dates = [date(2021, 11, 10), date(2022, 6, 1), date(2023, 3, 1), None]
    codes = mask_to_mandate("A@@N", dates, [(date(2021, 10, 21), date(2022, 12, 31))])
    assert codes == "A@.N"  # hlasování 1. 3. 2023 je po konci mandátu
    assert vote_stats(codes)["ucast"] == round(100 * 2 / 3, 1)
    assert mask_to_mandate("A@", dates[:2], None) == "A@"  # bez údajů o mandátu beze změny
    # dva mandáty v jednom období (odchod a návrat)
    two = [(date(2021, 10, 21), date(2021, 12, 31)), (date(2023, 1, 1), None)]
    assert mask_to_mandate("AAA.", dates, two) == "A.A."


def test_photos(built):
    dist, _ = built
    assert load(dist / "data" / "9" / "fotky.json") == [101]  # 102 má foto=1, ale soubor chybí
    assert (dist / "data" / "9" / "foto" / "101.jpg").read_bytes().startswith(b"\xff\xd8")
    assert load(dist / "data" / "7" / "fotky.json") == []


def test_navrhy_data(built):
    dist, state = built
    novak = load(dist / "data" / "9" / "n" / "101.json")
    assert [z["id"] for z in novak["zakony"]] == ["t10"]
    z = novak["zakony"][0]
    assert z["predlozeno"] == "2023-05-10" and [p["id"] for p in z["predkladatele"]] == [101, 102]
    assert ["Organizace", "Poslanecká sněmovna"] in z["meta"] and z["mimo"] == []  # Sněmovna se nezvýrazňuje
    pn = novak["pn"][0]
    assert pn["id"] == "sd501" and pn["datum"] == "2023-09-05" and pn["popis"] == "Snížení rychlosti v tunelech"
    assert pn["prednesen"] == "10/3"  # číslo SD je v souhrnném tisku 10/3
    svob = load(dist / "data" / "9" / "n" / "102.json")
    assert [z["id"] for z in svob["zakony"]] == ["t10"]
    p2 = svob["pn"][0]
    assert p2["datum"] == "2023-10-02" and p2["prednesen"] is None  # datum ze stránky SD (záloha)
    assert {m[0] for m in p2["mimo"]} == {"Organizace", "Autor"}
    ministr = load(dist / "data" / "9" / "n" / "200.json")
    assert ministr["zakony"][0]["vladni"] and ministr["zakony"][0]["mimo"] == []  # ministerstvo se u vládních nehlásí
    # přehled všech návrhů zákonů období (i Senát bez osoby na webu)
    zakony = load(dist / "data" / "9" / "zakony.json")
    assert [z["id"] for z in zakony] == ["t13", "t11", "t10", "t12"]
    rozpocet = zakony[0]
    assert rozpocet["vladni"] and rozpocet["dz_url"].endswith("idd=7013")  # důvodová zpráva ze samostatné přílohy
    assert rozpocet["mimo"] == []  # ministerstvo se u vládních návrhů nehlásí
    assert [x["url"][-4:] for x in rozpocet["podklady"]] == ["7014", "7015"]
    assert zakony[2]["pn"] == 1 and zakony[2]["predkladatele"][0] == {"id": 101, "name": "Jan Novák"}
    assert load(dist / "data" / "periods.json")["periods"][1]["n_zakony"] == 4
    assert load(dist / "data" / "9" / "o" / "101.json")["navrhy"] == {"zakony": 1, "pn": 1}
    assert not (dist / "data" / "9" / "n" / "103.json").exists()
    assert (state / "work" / "navrhy.json.gz").exists()


def test_navrhy_summaries(built):
    dist, state = built
    s = load(dist / "data" / "9" / "nsum" / "101.json")
    assert s["t10"]["s"] == "ok" and len(s["t10"]["b"]) == 3  # krátká důvodová zpráva → 3 odrážky
    assert s["sd501"] == {"s": "ok", "b": ["Mění návrh 501."], "souvislost": "souvisí", "autori": ["Jan Novák"]}
    s2 = load(dist / "data" / "9" / "nsum" / "102.json")
    assert s2["sd502"]["souvislost"] == "nesouvisí" and s2["sd502"]["duvod"].startswith("Návrh zavádí")
    assert load(dist / "data" / "9" / "nsum" / "200.json")["t11"]["s"] == "ok"
    zsum = load(dist / "data" / "9" / "zsum.json")
    assert zsum["t10"]["s"] == "ok" and zsum["t12"] == {"s": "notext"}  # Senát: tisk bez souboru
    status = load(dist / "data" / "summary-status.json")
    assert status["navrhy"] == {"zakony_ok": 3, "zakony_notext": 1, "pn_ok": 2}
    prompts = (dist.parent / "prompts.txt").read_text("utf-8")
    rozpocet_prompt = next(p for p in prompts.split("=====") if '<navrh id="t13"' in p)
    assert "schodek činí 250 mld. Kč" in rozpocet_prompt.split("<duvodova_zprava_obecna_cast>")[1]
    assert "HDP poroste o 2,5 %" in rozpocet_prompt and "obranu dosáhnou 2 % HDP" in rozpocet_prompt
    pn_prompt = next(p for p in prompts.split("=====") if '<pn id="501"' in p)
    assert "<usneseni_vyboru" in pn_prompt and "140 km/h" in pn_prompt  # usnesení výboru jako kontext PN
    beh = status["posledni_beh"]
    assert beh["limit"]["pet_hodin"] == 0.1 and beh["fronty"]["navrhy"]["nova"] == 5
    assert (state / "navrhy-summaries.jsonl.gz").exists() and (state / "limit.json").exists()
