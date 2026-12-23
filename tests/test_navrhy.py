"""Návrhy: limit předplatného, společná fronta, metadata, kontrola shrnutí."""

import json
import re
from pathlib import Path

from pipeline import claude, config, dokumenty, navrhy
from pipeline import navrhy_shrnuti as NS

DAY = 86400


def limit_at(tmp_path, now, reset, seven, five=0.2, state=None):
    p = tmp_path / "limit.json"
    if state is not None:
        import json

        p.write_text(json.dumps(state))
    lim = claude.Limit(p, now=lambda: now)
    lim.observe({"unifiedWindows": {"five_hour": {"utilization": five, "status": "allowed"},
                                    "seven_day": {"utilization": seven, "resetsAt": reset, "status": "allowed"}}})
    return lim


def test_limit_weekly_share_grows_with_elapsed_days(tmp_path):
    reset = 1_000_000_000
    # první noc okna: strop 50 % × 1/7
    lim = limit_at(tmp_path, reset - 6.9 * DAY, reset, 0.30)
    assert abs(lim.cap() - 0.5 / 7) < 0.01
    lim.observe({"unifiedWindows": {"seven_day": {"utilization": 0.33, "resetsAt": reset}}})
    assert lim.automat == 0.03 and lim.stop_reason() is None
    lim.observe({"unifiedWindows": {"seven_day": {"utilization": 0.38, "resetsAt": reset}}})
    assert "týdenní podíl" in lim.stop_reason()
    lim.save()
    # další noc: přenese se spotřebovaný podíl, strop je vyšší
    lim2 = limit_at(tmp_path, reset - 5.9 * DAY, reset, 0.50, state=None)
    assert lim2.automat == 0.08 and lim2.stop_reason() is None


def test_limit_last_two_nights_until_full(tmp_path):
    reset = 1_000_000_000
    lim = limit_at(tmp_path, reset - 1.5 * DAY, reset, 0.90, state={"okno": reset, "automat": 0.9})
    assert lim.cap() is None and lim.stop_reason() is None
    lim.observe({"unifiedWindows": {"seven_day": {"utilization": 1.0, "resetsAt": reset}}})
    assert "týdenní limit" in lim.stop_reason()


def test_limit_new_window_resets_share_and_five_hour_stops(tmp_path):
    reset = 1_000_000_000
    lim = limit_at(tmp_path, reset - 6 * DAY, reset, 0.05, five=1.0, state={"okno": reset - 7 * DAY, "automat": 0.5})
    assert lim.automat == 0.0
    assert "pětihodinový" in lim.stop_reason()
    lim.observe({"unifiedWindows": {"five_hour": {"utilization": 0.5, "status": "rejected"}}})
    assert "odmítl" in lim.stop_reason()


class FakeQueue:
    lim = None  # spotřebu „hlásí“ do limitu jako skutečné volání

    def __init__(self, nazev, dates, cost=0.01):
        self.nazev, self.dates, self.cost, self.stats, self.done = nazev, sorted(dates), cost, {}, []

    def hlava(self):
        return self.dates[-1] if self.dates else None

    def krok(self):
        self.done.append(self.dates.pop())
        if self.lim is not None:
            u = (self.lim.five or 0) + self.cost
            self.lim.observe({"unifiedWindows": {"five_hour": {"utilization": u, "resetsAt": 1000}}})

    def uloz(self):
        pass


def test_run_newest_first_and_ties_split_by_spending(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SUMMARY_MAX_CALLS", 100)
    order = []
    lim = claude.Limit(tmp_path / "l.json")
    lim.observe({"unifiedWindows": {"five_hour": {"utilization": 0.1, "resetsAt": 1000}}})
    a = FakeQueue("projevy", ["2026-01-01", "2026-03-01", "2026-03-01", "2026-03-01"], cost=0.01)
    b = FakeQueue("navrhy", ["2026-02-01", "2026-03-01", "2026-03-01"], cost=0.02)
    for q in (a, b):
        q.lim = lim
        orig = q.krok
        q.krok = lambda orig=orig, q=q: (order.append(q.nazev), orig())[1]
    info = claude.run([a, b], lim)
    assert info["volani"] == 7 and info["duvod_konce"] is None
    assert info["fronty"]["navrhy"]["limit_5h"] == 0.06
    # 1. 3.: projevy (0) → návrhy (0 < 1) → projevy (1 < 2) → projevy (2 = 2, první v pořadí) → návrhy; pak 1. 2., 1. 1.
    assert order == ["projevy", "navrhy", "projevy", "projevy", "navrhy", "navrhy", "projevy"]


def test_run_stops_on_limit(tmp_path):
    lim = claude.Limit(tmp_path / "l.json")
    lim.five = 1.0
    a = FakeQueue("projevy", ["2026-01-01"])
    info = claude.run([a], lim)
    assert info["volani"] == 0 and "pětihodinový" in info["duvod_konce"]


def test_mimo_snemovnu():
    meta = [["Autor", "Jan Novák"], ["Organizace", "Ministerstvo financí"], ["Naposledy upravil(a)", "Petr | ARROWS"],
            ["Organizace", "Poslanecký klub ODS"], ["Správce", "MF"], ["Organizace", "Microsoft"]]
    out = dokumenty.mimo_snemovnu(meta)
    assert out == [["Organizace", "Ministerstvo financí", "úřad"], ["Naposledy upravil(a)", "Petr | ARROWS", "firma či organizace"],
                   ["Správce", "MF", "úřad"]]

    # vládní návrh: ministerstvo se nehlásí, jiné organizace ano
    assert dokumenty.mimo_snemovnu(meta, vladni=True) == [["Naposledy upravil(a)", "Petr | ARROWS", "firma či organizace"]]
    assert dokumenty.mimo_snemovnu([["Organizace", "Úřad vlády ČR"]], vladni=True) == []
    assert dokumenty.mimo_snemovnu([["Organizace", "Úřad vlády ČR"]]) == [["Organizace", "Úřad vlády ČR", "úřad"]]


def test_sd_numbers_and_ppn():
    assert navrhy.sd_numbers("C.1. (SD 3118) a C.2. (SD 3119, 3120) a SD3121") == {3118, 3119, 3120, 3121}
    html = ('<div id="main-content"><table><tr><td><b>Číslo</b></td></tr><tr><td><b>461</b></td>'
            '<td><a href="historie.sqw?t=94&amp;o=10">94</a></td><td>Rozpočet</td>'
            '<td><a href="https://www.psp.cz/sqw/text/orig2.sqw?idd=1">a.docx</a></td><td>Popis</td>'
            '<td>3. 3. 2026 11:00:34</td></tr><tr><td><b>9</b></td><td><a href="historie.sqw?t=5&amp;o=9">5</a></td>'
            '<td>x</td><td></td><td></td><td>1. 1. 2022</td></tr></table></div>')
    rows = navrhy.parse_ppn(html, "https://www.psp.cz/sqw/ppn.sqw?id=1", 10)
    assert list(rows) == [461] and rows[461]["datum"] == "2026-03-03" and rows[461]["ct"] == 94
    assert rows[461]["soubor"][1] == "a.docx"


def test_split_and_bullet_count():
    ls = ["Čl. I", "Text.", "Důvodová zpráva", "Obecná část", "Důvod " * 3000, "Zvláštní část", "K čl. I", "x"]
    par, ob, zv = NS.split_navrh(ls)
    assert par == ["Čl. I", "Text."] and ob[0] == "Obecná část" and zv[0] == "Zvláštní část"
    assert [NS.pocet_odrazek(n) for n in (100, 2500, 7999, 19999, 50000)] == [3, 6, 6, 8, 10]
    text, zakony = NS.pn_text("Změna.\nOdůvodnění.\nPlatné znění dotčených ustanovení zákona č. 1/2000 Sb.\n§ 1")
    assert text == "Změna.\nOdůvodnění." and len(zakony) == 1


def test_fill_dates():
    pns = [{"obd": 10, "cislo": 1, "datum": "2026-01-01"}, {"obd": 10, "cislo": 2, "datum": ""},
           {"obd": 10, "cislo": 3, "datum": "2026-02-01"}, {"obd": 9, "cislo": 1, "datum": ""},
           {"obd": 9, "cislo": 2, "datum": "2022-01-01"}]
    NS.fill_dates(pns)
    assert [p["datum"] for p in pns] == ["2026-01-01", "2026-01-01", "2026-02-01", "2022-01-01", "2022-01-01"]


def test_bill_retry_on_wrong_count_and_long_bullets(tmp_path, monkeypatch):
    monkeypatch.setattr(NS, "STORE", tmp_path / "s.jsonl.gz")
    work = {"tisky": [{"id": "10-t5", "obd": 10, "ct": 5, "vladni": False, "zakon": True, "nazev": "N", "uplny_nazev": "",
                       "predlozeno": "2026-01-01", "navrhovatel": "", "predkladatele": ["A B"], "shrnout": True,
                       "osoby": [1], "text": "Čl. I\nZměna.\nDůvodová zpráva\nObecná část\nDůvod."}], "pn": []}
    answers = iter(['{"t5": ["' + "slovo " * 40 + '"]}', '{"t5": ["Jedna.", "Dvě.", "Tři."]}'])
    prompts = []

    def fake_call(prompt, system, model, effort=None):
        prompts.append(prompt)
        return next(answers)

    monkeypatch.setattr(claude, "call", fake_call)
    q = NS.NavrhyFronta(work, {})
    assert q.hlava() == "2026-01-01"
    q.krok()
    assert q.stats["opakovani"] == 1 and q.hlava() == "2026-01-01"
    q.krok()
    assert "<oprava>" in prompts[1] and "bylo 1 odrážek místo požadovaných 3" in prompts[1]
    assert q.entries()[(10, 1)]["t5"] == {"s": "ok", "b": ["Jedna.", "Dvě.", "Tři."]}
    assert q.hlava() is None


def test_stahovani_waits_for_outage_probe(tmp_path, monkeypatch):
    import time as T

    from pipeline import fetch

    calls = []
    monkeypatch.setattr(fetch, "_outage_until", T.monotonic() + 0.3)
    monkeypatch.setattr(fetch, "fetch", lambda url, dest, **kw: (calls.append(url), (None, False))[1])
    st = navrhy.Stahovani(minutes=1)
    t0 = T.monotonic()
    assert st.get("http://x/a", tmp_path / "a") is None
    assert calls == ["http://x/a"] and T.monotonic() - t0 >= 0.25  # počkal a pak zkusil
    monkeypatch.setattr(fetch, "_outage_until", T.monotonic() + 600)
    st2 = navrhy.Stahovani(minutes=0.005)
    assert st2.get("http://x/b", tmp_path / "b") is None and st2.stats["odlozeno"] == 1  # rozpočet došel při čekání
    assert calls == ["http://x/a"]



def test_spotreba_pripsana_predchozimu_volani(tmp_path, monkeypatch):
    """rate_limit_event hlásí stav na začátku volání: přírůstek patří frontě předchozího volání
    a cenu posledního volání zjistí krátké volání po běhu."""
    monkeypatch.setattr(config, "SUMMARY_MAX_CALLS", 100)
    stav = {"u": 0.10}
    ceny = {"projevy": 0.01, "navrhy": 0.05}
    volani = []

    def fake_call(prompt, system, model, effort=None):
        claude.LIMIT.zacatek_volani()
        claude.LIMIT.observe({"unifiedWindows": {"five_hour": {"utilization": round(stav["u"], 4), "resetsAt": 1000},
                                                 "seven_day": {"utilization": round(stav["u"], 4), "resetsAt": 9e9}}})
        stav["u"] += ceny.get(system, 0.0)
        volani.append(system)
        return "OK"

    class Q(FakeQueue):
        def krok(self):
            self.done.append(self.dates.pop())
            claude.call("x", self.nazev, "m")

    monkeypatch.setattr(claude, "call", fake_call)
    a = Q("projevy", ["2026-01-01", "2026-03-01"])
    b = Q("navrhy", ["2026-02-01", "2026-03-02"])
    lim = claude.Limit(tmp_path / "l.json")
    info = claude.run([a, b], lim)
    assert volani == ["navrhy", "projevy", "navrhy", "projevy", "Odpovídej jedním slovem."]
    assert info["fronty"]["navrhy"]["limit_5h"] == 0.1 and info["fronty"]["projevy"]["limit_5h"] == 0.02
    assert lim.spotreba == 0.12 and lim.automat == 0.12


def test_limit_spotreba_z_prirustku():
    lim = claude.Limit(Path("/nonexistent/l.json"))
    ev = lambda u, r: {"unifiedWindows": {"five_hour": {"utilization": u, "resetsAt": r}}}  # noqa: E731
    lim.observe(ev(0.40, 1000))  # výchozí stav
    lim.observe(ev(0.40, 1000))
    lim.observe(ev(0.42, 1000))
    lim.observe(ev(0.03, 1000 + 5 * 3600))  # nové pětihodinové okno
    assert lim.spotreba == 0.05


def test_pn_ceka_na_text_tisku():
    tisk = {"id": "10-t5", "obd": 10, "ct": 5, "vladni": False, "zakon": True, "nazev": "N", "uplny_nazev": "",
            "predlozeno": "2026-01-01", "navrhovatel": "", "predkladatele": ["A B"], "shrnout": True, "osoby": [],
            "soubor": "t000500.docx", "text": None}
    pn = {"id": "10-sd7", "obd": 10, "cislo": 7, "ct": 5, "osoba": 1, "autor": "A B", "datum": "2026-02-01",
          "text": "Pozměňovací návrh.", "shrnout": True}
    q = NS.NavrhyFronta({"tisky": [tisk], "pn": [pn]}, {})
    assert q.jobs == [] and q.stats["pn_ceka_na_tisk"] == 1
    # tisk bez souboru (nikdy nebude text): PN se shrne i bez něj
    q = NS.NavrhyFronta({"tisky": [tisk | {"soubor": None}], "pn": [pn]}, {})
    assert [j["kind"] for j in q.jobs] == ["pn"]


def test_dz_index_jine_nadpisy():
    assert navrhy.dz_index(["Čl. I", "Změna.", "Důvodová zpráva", "Obecná část"]) == 2
    assert navrhy.dz_index(["Čl. I", "Změna.", "Odůvodnění", "Obecná část", "Text."]) == 2
    assert navrhy.dz_index(["ČÁST PRVNÍ", "Obecná část", "§ 1", "Obecná část", "Důvod."]) == 3
    assert navrhy.dz_index(["Čl. I", "Změna."]) is None
    par, ob, zv = NS.split_navrh(["Čl. I", "Změna.", "Obecná část", "Proč.", "Zvláštní část", "K čl. I"])
    assert par == ["Čl. I", "Změna."] and ob == ["Proč."] and zv == ["Zvláštní část", "K čl. I"]


def test_pn_znovu_po_usneseni_vyboru():
    tisk = {"id": "10-t5", "obd": 10, "ct": 5, "vladni": False, "zakon": True, "nazev": "N", "uplny_nazev": "",
            "predlozeno": "2026-01-01", "navrhovatel": "", "predkladatele": ["A B"], "shrnout": False, "osoby": [],
            "soubor": "t000500.docx", "text": "Čl. I\nZměna.\nDůvodová zpráva\nObecná část\nDůvod."}
    pn = {"id": "10-sd7", "obd": 10, "cislo": 7, "ct": 5, "osoba": 1, "autor": "A B", "datum": "2026-02-01",
          "text": "Pozměňovací návrh.", "shrnout": True}
    q1 = NS.NavrhyFronta({"tisky": [tisk], "pn": [pn]}, {})
    usn = [{"cislo": "5/2", "nazev": "Usnesení výboru", "text": "Komplexní pozměňovací návrh"}]
    q2 = NS.NavrhyFronta({"tisky": [tisk | {"usneseni": usn}], "pn": [pn]}, {})
    assert q1.keys["10-sd7"] != q2.keys["10-sd7"]  # nové usnesení → PN se shrne znovu
    assert "<usneseni_vyboru" in q2.jobs[0]["ctx"]


def _velky_tisk():
    par = ["ČÁST PRVNÍ", "Změna zákona o A", "V § 1 se slovo jedna nahrazuje slovem dvě."] + ["slovo " * 10] * 3
    par += ["ČÁST DRUHÁ", "Změna zákona o B", "V § 2 se slovo tři nahrazuje slovem čtyři."] + ["slovo " * 10] * 3
    dz = ["Důvodová zpráva", "Obecná část", "Návrh mění zákony A a B kvůli novému zákonu."]
    zv = ["Zvláštní část", "K části první", "Mění se A."] + ["vysvětlení " * 10] * 3 + ["K části druhé", "Mění se B."]
    return {"id": "10-t64", "obd": 10, "ct": 64, "vladni": True, "zakon": True, "nazev": "Velký", "uplny_nazev": "",
            "predlozeno": "2026-01-01", "navrhovatel": "", "predkladatele": ["Ministr"], "shrnout": True, "osoby": [],
            "soubor": "t006400.docx", "text": "\n".join(par + dz + zv)}


def test_obri_navrh_po_dilech(monkeypatch, tmp_path):
    monkeypatch.setattr(NS, "STORE", tmp_path / "s.jsonl.gz")
    monkeypatch.setattr(config, "NAVRHY_MAX_SLOV", 60)
    monkeypatch.setattr(config, "NAVRHY_DIL_SLOV", 50)
    calls = []

    def fake_call(prompt, system, model, effort=None):
        calls.append((system, prompt))
        if system == NS.PROMPT_DIL:
            return '{"odrazky": ["Dílčí bod %d."]}' % len(calls)
        return '{"t64": ["Jedna.", "Dvě.", "Tři."]}'

    monkeypatch.setattr(claude, "call", fake_call)
    q = NS.NavrhyFronta({"tisky": [_velky_tisk()], "pn": []}, {})
    dily = [j for j in q.jobs if j["kind"] == "dil"]
    assert len(dily) >= 3 and not [j for j in q.jobs if j["kind"] == "zakon"]
    assert any("ČÁST DRUHÁ" in j["prompt"] for j in dily) and all("<duvodova_zprava_obecna_cast>" in j["prompt"] for j in dily)
    while q.hlava() is not None:
        q.krok()
    final = calls[-1]
    assert final[0].startswith(NS.PROMPT_ZAKON + NS.ZAKON_DATA_UVOD) and final[0][len(NS.PROMPT_ZAKON):].count("<dilci_shrnuti") == len(dily)
    assert final[1] == NS.ZAKON_ZPRAVA  # text návrhu je v systémovém promptu (cache promptu)
    assert "Dílčí bod 1." in final[0] and "V § 1 se slovo jedna" not in final[0]
    assert q.entries() == {} and q._zakon_entry(_velky_tisk()) == {"s": "ok", "b": ["Jedna.", "Dvě.", "Tři."]}
    # znovu načtená fronta už nic neplánuje (vše je v úložišti)
    assert NS.NavrhyFronta({"tisky": [_velky_tisk()], "pn": []}, q.store).jobs == []


def test_obri_navrh_15_odrazek_a_kontext_pn(monkeypatch):
    monkeypatch.setattr(NS, "OBRI_SLOV", 50)
    p = NS.tisk_parts(_velky_tisk())
    assert p["n"] == 15 and p["w"]["par"] > 0 and p["w"]["zv"] > 0
    body = NS.render(p, limit=p["w"]["par"] + p["w"]["ob"] + 5)  # kontext PN: krátí se zvláštní část, ne znění
    assert "V § 2 se slovo tři nahrazuje slovem čtyři." in body and "K části druhé" not in body


def test_cisti_kody_poli():
    assert NS._cisti(['TOC \\o "1-2" \\h \\z \\u 1 Úvod PAGEREF _Toc238744903 \\h 1', "Tabulka SEQ Tabulka \\* ARABIC 1 Bilance"]) == [
        "1 Úvod", "Tabulka 1 Bilance"]


def test_svazek_rozpoctu():
    from pipeline.navrhy import svazek_rozpoctu
    assert svazek_rozpoctu(["Ministerstvo financí", "Č.j.: MF-1", "A.", "Makroekonomický rámec, fiskální politika"]) == "A"
    assert svazek_rozpoctu(["Ministerstvo financí", "B.", "Zpráva k návrhu zákona o státním rozpočtu České republiky"]) == "B"
    assert svazek_rozpoctu(["B. Zpráva k návrhu zákona o státním rozpočtu na rok 2020"]) == "B"
    # titulní list dokumentace (obsah) a jiné svazky se nepočítají
    assert svazek_rozpoctu(["Dokumentace", "k Návrhu zákona o státním rozpočtu", "Obsah:",
                            "Makroekonomický rámec, fiskální politika a výdajový rámec na rok 2027",
                            "Zpráva k návrhu zákona o státním rozpočtu ČR na rok 2027"]) is None
    assert svazek_rozpoctu(["Ministerstvo financí", "C.", "Tabulková část"]) is None


def test_svazek_rozpoctu_obsah_v_pdf():
    from pipeline.navrhy import svazek_rozpoctu
    # titulní list dokumentace z PDF (tisk 17/10): písmena i názvy svazků, ale je to obsah
    assert svazek_rozpoctu(["Č.j.: MF- 27620/2025/2104-7", "DOKUMENTACE", "K NÁVRHU ZÁKONA O STÁTNÍM ROZPOČTU",
                            "Obsah:", "A. Makroekonomický rámec, fiskální", "politika a výdajový rámec na rok",
                            "2026", "B. Zpráva k návrhu zákona o státním", "rozpočtu ČR na rok 2026"]) is None
    assert svazek_rozpoctu(["Obsah:", "A. Makroekonomický rámec, fiskální politika"]) is None
    assert svazek_rozpoctu(["Ministerstvo financí", "Čj.: MF - 2303/2026/1101-1", "A.",
                            "Makroekonomický rámec, fiskální politika a", "výdajový rámec na rok 2026", "Obsah"]) == "A"


def _obri_s_castmi(n=6):
    rad = ["první", "druhá", "třetí", "čtvrtá", "pátá", "šestá", "sedmá", "osmá", "devátá", "desátá"]
    rad_gen = ["první", "druhé", "třetí", "čtvrté", "páté", "šesté", "sedmé", "osmé", "deváté", "desáté"]
    rim = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
    par, zv = ["Vládní návrh"], ["Zvláštní část"]
    for i in range(n):
        par += [f"ČÁST {rad[i].upper()}", f"Změna zákona č. {i}", f"Čl. {rim[i]}", f"V zákoně {i} se mění § {i}."]
        zv += [f"K části {rad_gen[i]} – změna zákona č. {i}", f"Zdůvodnění {i}. " + "slovo " * 30]
    return {"id": "10-t64", "obd": 10, "ct": 64, "vladni": True, "zakon": True, "nazev": "Velký", "uplny_nazev": "",
            "predlozeno": "2026-01-01", "navrhovatel": "", "predkladatele": ["Ministr"], "shrnout": True, "osoby": [],
            "soubor": "t006400.docx", "text": "\n".join(par + ["Důvodová zpráva", "Obecná část", "Obecně."] + zv)}


def test_casti_v_textu_a_mapa():
    p = NS.tisk_parts(_obri_s_castmi())
    sekce, clanky = NS.mapa_casti(p)
    assert [c for c, _ in sekce] == [None, "první", "druhé", "třetí", "čtvrté", "páté", "šesté"]
    assert clanky["II"] == "druhé" and clanky["VI"] == "šesté"
    vsechny = {c for c, _ in sekce if c}
    assert NS.casti_v_textu("V části páté se v čl. II bod 3 zrušuje.", vsechny, clanky) == {"páté", "druhé"}
    assert NS.casti_v_textu("ČÁST TŘETÍ se zrušuje.", vsechny, clanky) == {"třetí"}
    # „části dvacáté první“ není část první
    assert NS.casti_v_textu("V části dvacáté první …", {"první", "dvacáté první"}, {}) == {"dvacáté první"}


def test_zv_vyber_prednost_a_poradi():
    sekce = [(None, ["Zvláštní část"]), ("první", ["K části první", "a " * 50]), ("druhé", ["K části druhé", "b " * 50]),
             ("třetí", ["K části třetí", "c " * 50])]
    out = NS.zv_vyber(sekce, {"třetí"}, 60)
    assert out[0] == "Zvláštní část" and "K části třetí" in out and "K části první" not in out
    assert out.index("K části třetí") > out.index(next(x for x in out if x.startswith("[… zde vynecháno")))
    # zbylé místo se nedorovnává jinými oddíly, pořadí zůstává
    out = NS.zv_vyber(sekce, {"první", "třetí"}, 1000)
    assert [x for x in out if x.startswith("K části")] == ["K části první", "K části třetí"]
    assert NS.zv_vyber(sekce, {"třetí"}, 1000).count("K části první") == 0


def test_pn_k_obrimu_tisku_dostane_zduvodneni_sve_casti(monkeypatch):
    t = _obri_s_castmi(6)
    p = NS.tisk_parts(t)
    # strop tak, aby se vešlo znění, obecná část a jen asi dvě zdůvodnění
    monkeypatch.setattr(config, "NAVRHY_PN_DAVKA_SLOV", 0)
    monkeypatch.setattr(config, "NAVRHY_MAX_SLOV", p["w"]["par"] + p["w"]["ob"] + 75)
    pn = {"id": "10-pn1", "obd": 10, "ct": 64, "cislo": 1, "autor": "Jan", "datum": "2026-02-01", "shrnout": True,
          "text": "Pozměňovací návrh\nV části šesté čl. VI se slovo x nahrazuje slovem y."}
    q = NS.NavrhyFronta({"tisky": [t | {"shrnout": False}], "pn": [pn]}, {})
    job = next(j for j in q.jobs if j["kind"] == "pn")
    assert "K části šesté" in job["ctx"] and "V zákoně 5 se mění § 5." in job["ctx"]  # zdůvodnění i celé znění
    assert "K části páté" not in job["ctx"] and "[… zde vynecháno" in job["ctx"]
    # hash PN nezávisí na výběru (stejný PN v jiné dávce = stejné shrnutí)
    pn2 = pn | {"id": "10-pn2", "cislo": 2, "text": "Pozměňovací návrh\nV části první se mění …"}
    q2 = NS.NavrhyFronta({"tisky": [t | {"shrnout": False}], "pn": [pn, pn2]}, {})
    assert q2.keys["10-pn1"] == q.keys["10-pn1"]


def test_dlouhy_pn_zmensi_misto_pro_tisk(monkeypatch):
    t = _obri_s_castmi(6)
    p = NS.tisk_parts(t)
    monkeypatch.setattr(config, "NAVRHY_PN_DAVKA_SLOV", 5)
    monkeypatch.setattr(config, "NAVRHY_MAX_SLOV", p["slov"] + 10)  # tisk se vejde jen s krátkou dávkou
    pn = {"id": "10-pn1", "obd": 10, "ct": 64, "cislo": 1, "autor": "Jan", "datum": "2026-02-01", "shrnout": True,
          "text": "V části první se mění. " + "slovo " * 100}
    q = NS.NavrhyFronta({"tisky": [t | {"shrnout": False}], "pn": [pn]}, {})
    job = next(j for j in q.jobs if j["kind"] == "pn")
    assert "K části první" in job["ctx"] and "[… zde vynecháno" in job["ctx"]
    assert len(job["ctx"].split()) + 100 <= config.NAVRHY_MAX_SLOV + 30  # (tagy a atributy navíc)


def test_davky_pn_k_obrimu_tisku_po_sobe_se_stejnym_zacatkem(tmp_path, monkeypatch):
    """Cíleně vybraná zvláštní část je na konci kontextu a dávky k témuž obřímu tisku jdou hned po
    sobě (i přes jinou frontu), aby se začátek kontextu (znění, obecná část) vzal z cache promptu."""
    monkeypatch.setattr(NS, "STORE", tmp_path / "s.jsonl.gz")
    monkeypatch.setattr(config, "SUMMARY_MAX_CALLS", 100)
    t = _obri_s_castmi(6)
    p = NS.tisk_parts(t)
    monkeypatch.setattr(config, "NAVRHY_PN_DAVKA_SLOV", 0)
    monkeypatch.setattr(config, "NAVRHY_PN_DAVKA_POCET", 1)
    monkeypatch.setattr(config, "NAVRHY_MAX_SLOV", p["w"]["par"] + p["w"]["ob"] + 75)
    pn = {"obd": 10, "ct": 64, "autor": "Jan", "shrnout": True}
    pns = [pn | {"id": "10-pn1", "cislo": 1, "datum": "2026-02-01", "text": "V části šesté se mění."},
           pn | {"id": "10-pn2", "cislo": 2, "datum": "2026-04-01", "text": "V části první se mění."},
           {"id": "10-pn3", "obd": 10, "ct": 5, "cislo": 3, "autor": "Eva", "datum": "2026-03-01", "shrnout": True,
            "text": "Mění se § 1."}]
    maly = {"id": "10-t5", "obd": 10, "ct": 5, "vladni": False, "zakon": True, "nazev": "Malý", "uplny_nazev": "",
            "predlozeno": "2026-01-01", "navrhovatel": "", "predkladatele": [], "shrnout": False, "osoby": [],
            "soubor": "t000500.docx", "text": "Čl. I\nZměna.\nDůvodová zpráva\nObecná část\nDůvod."}
    prompts = []

    def fake_call(prompt, system, model, effort=None):
        prompts.append(prompt)
        cislo = re.findall(r'<pn id="(\d+)"', prompt)[0]
        return json.dumps({cislo: {"shrnuti": ["Mění."], "souvislost": "souvisí", "duvod": "", "autori": []}})

    monkeypatch.setattr(claude, "call", fake_call)
    q = NS.NavrhyFronta({"tisky": [t | {"shrnout": False}, maly], "pn": pns}, {})
    giant = [j for j in q.jobs if j["kind"] == "pn" and j["tisk"] == (10, 64)]
    assert len(giant) == 2 and all(j["vyber"] for j in giant)
    a, b = (j["ctx"] for j in giant)
    zv = a.index("<duvodova_zprava_zvlastni_cast")
    assert a[:zv] == b[:zv] and "<duvodova_zprava_obecna_cast" in a[:zv]  # stejný začátek, výběr až na konci
    # jiná fronta se stejně novými úlohami by se jinak střídala
    druha = FakeQueue("projevy", ["2026-01-01", "2026-04-01", "2026-04-01"])
    poradi = []
    for f in (q, druha):
        orig = f.krok
        f.krok = lambda orig=orig, f=f: (poradi.append(f.nazev), orig())[1]
    claude.run([q, druha], claude.Limit(tmp_path / "l.json"))
    cisla = [re.findall(r'<pn id="(\d+)"', x)[0] for x in prompts]
    assert cisla == ["2", "1", "3"]  # PN 1 (únor) hned po PN 2, i když PN 3 (březen) je novější
    assert poradi[poradi.index("navrhy") + 1] == "navrhy"
    # autor podle sd.zip je mezi autory, i když ho Claude v textu nenašel (vrátil prázdný seznam)
    assert q._pn_entry(pns[0])["autori"] == ["Jan"]


def test_davky_pn_k_obrimu_tisku_stejna_stala_cast(monkeypatch):
    """Stálá část kontextu (systémový prompt) je u všech dávek k témuž tisku stejná, i když se
    malá dávka vejde s celým tiskem a velká ne; volné místo malé dávky dostane výběr zvláštní části."""
    t = _obri_s_castmi(6)
    p = NS.tisk_parts(t)
    monkeypatch.setattr(config, "NAVRHY_PN_DAVKA_SLOV", 0)
    monkeypatch.setattr(config, "NAVRHY_PN_DAVKA_POCET", 1)
    monkeypatch.setattr(config, "NAVRHY_MAX_SLOV", p["slov"] + 20)
    pn = {"obd": 10, "ct": 64, "autor": "Jan", "shrnout": True}
    pns = [pn | {"id": "10-pn1", "cislo": 1, "datum": "2026-02-01", "text": "V části šesté se mění."},
           pn | {"id": "10-pn2", "cislo": 2, "datum": "2026-04-01", "text": "V části první se mění. " + "slovo " * 150}]
    q = NS.NavrhyFronta({"tisky": [t | {"shrnout": False}], "pn": pns}, {})
    velka, mala = sorted((j for j in q.jobs if j["kind"] == "pn"), key=lambda j: -len(j["items"][0]["text"]))
    assert velka["vyber"] and mala["vyber"]  # o zkrácení se rozhoduje za celý tisk
    assert velka["sys"] == mala["sys"] and "<duvodova_zprava_zvlastni_cast" not in velka["sys"]
    assert NS.wc(mala["msg"]) > NS.wc(velka["msg"])
    assert "Zdůvodnění 5." in mala["msg"] and "Zdůvodnění 0." in velka["msg"]


def test_tolerance_odrazek_a_text_navrhu_v_systemovem_promptu(tmp_path, monkeypatch):
    """Odrážka do 40 slov a počet odrážek o jednu jiný projdou bez opravy (autor 13. 12. 2026);
    oprava posílá ve zprávě jen pokyn, text návrhu je v systémovém promptu (cache promptu)."""
    monkeypatch.setattr(NS, "STORE", tmp_path / "s.jsonl.gz")
    t = {"id": "10-t5", "obd": 10, "ct": 5, "vladni": False, "zakon": True, "nazev": "Malý", "uplny_nazev": "",
         "predlozeno": "2026-01-01", "navrhovatel": "", "predkladatele": [], "shrnout": True, "osoby": [],
         "soubor": "t000500.docx", "text": "Čl. I\nZměna.\nDůvodová zpráva\nObecná část\nDůvod."}
    odpovedi = []
    calls = []

    def fake_call(prompt, system, model, effort=None):
        calls.append((system, prompt))
        return json.dumps({"t5": odpovedi.pop(0)})

    monkeypatch.setattr(claude, "call", fake_call)
    dlouha, moc_dlouha = "slovo " * 40, "slovo " * 41
    # 3 požadované odrážky: 4 odrážky a 40 slov projdou napoprvé
    odpovedi[:] = [["Mění."] * 3 + [dlouha]]
    q = NS.NavrhyFronta({"tisky": [t], "pn": []}, {})
    assert q.jobs[0]["n"] == 3
    q.krok()
    assert len(calls) == 1 and q.stats["opakovani"] == 0 and q.stats["nova"] == 1
    assert "Důvod." in calls[0][0] and "Důvod." not in calls[0][1]
    # 5 odrážek (o dvě víc) a 41 slov → oprava; zpráva bez textu návrhu
    calls.clear()
    odpovedi[:] = [["Mění."] * 4 + [moc_dlouha], ["Mění."] * 2]
    q = NS.NavrhyFronta({"tisky": [t], "pn": []}, {})
    q.krok()
    q.krok()
    assert len(calls) == 2 and q.stats["opakovani"] == 1 and q.stats["nova"] == 1
    assert calls[1][0] == calls[0][0] and "Důvod." not in calls[1][1]
    assert "bylo 5 odrážek" in calls[1][1] and "odrážky č. 5" in calls[1][1]


def test_pn_autori_bez_duplicit():
    q = NS.NavrhyFronta({"tisky": [], "pn": []}, {})
    q.keys["10-pn1"] = "h"
    q.store["h"] = {"b": ["Mění."], "autori": ["Eva Nová", "jan  novák"]}
    e = q._pn_entry({"id": "10-pn1", "autor": "Jan Novák", "text": "x"})
    assert e["autori"] == ["Jan Novák", "Eva Nová"]


def test_volitelna_otevrena_data_pri_vypadku(tmp_path, monkeypatch):
    """Nepovinný soubor otevřených dat, který není v cache, při výpadku psp.cz neshodí běh."""
    from pipeline import fetch, opendata

    monkeypatch.setattr(config, "CACHE_DIR", tmp_path)

    def vypadek(url, dest, **kw):
        raise RuntimeError(f"Nepodařilo se stáhnout {url}")

    monkeypatch.setattr(fetch, "fetch", vypadek)
    assert opendata.download_opendata("tisky.zip", required=False) is None
    try:
        opendata.download_opendata("poslanci.zip")
        assert False, "povinný soubor má chybu ohlásit"
    except RuntimeError:
        pass


def _maly_zakon(ct=5):
    return {"id": f"10-t{ct}", "obd": 10, "ct": ct, "vladni": False, "zakon": True, "nazev": "Malý", "uplny_nazev": "",
            "predlozeno": "2026-01-01", "navrhovatel": "", "predkladatele": [], "shrnout": True, "osoby": [],
            "soubor": "t000500.docx", "text": "Čl. I\nZměna.\nDůvodová zpráva\nObecná část\nDůvod."}


def test_nahradni_fronta_neprepise_uloziste(tmp_path, monkeypatch):
    """Náhradní prázdná fronta (příprava návrhů selhala) ani fronta bez nových shrnutí úložiště
    nepřepíše – dřív se prázdné úložiště zapsalo a nahrálo do Release (nález kontroly 13. 12. 2026)."""
    store = tmp_path / "s.jsonl.gz"
    monkeypatch.setattr(NS, "STORE", store)
    NS.save_store({"a": {"h": "a", "b": ["x"]}, "b": {"h": "b", "b": ["y"]}})
    nahradni = NS.NavrhyFronta({"tisky": [], "pn": []}, {}, jen_cteni=True)
    nahradni.stats["nova"] = 1  # ani kdyby něco hlásila
    nahradni.uloz()
    assert len(NS.load_store()) == 2
    NS.NavrhyFronta({"tisky": [], "pn": []}, {}).uloz()  # bez nových shrnutí
    assert len(NS.load_store()) == 2
    # dílčí shrnutí obřího návrhu se ukládají i bez celkových (dřív se při prvním běhu zahodila)
    store.unlink()
    q = NS.NavrhyFronta({"tisky": [], "pn": []}, {"d": {"h": "d", "k": "dil", "b": ["z"]}})
    q.stats["dilci"] = 1
    q.uloz()
    assert list(NS.load_store()) == ["d"]


def test_summarize_pri_chybe_navrhu_neprepise_uloziste(tmp_path, monkeypatch):
    """Celá cesta: chyba při přípravě návrhů → shrnují se jen projevy a úložiště návrhů zůstane."""
    from pipeline import summarize

    monkeypatch.setattr(config, "STATE_DIR", tmp_path)
    monkeypatch.setattr(NS, "STORE", tmp_path / "navrhy-summaries.jsonl.gz")
    monkeypatch.setattr(summarize, "STORE", tmp_path / "summaries.jsonl.gz")
    NS.save_store({"a": {"h": "a", "b": ["x"]}})

    def chyba():
        raise EOFError("useknutý soubor")

    monkeypatch.setattr(NS.NavrhyFronta, "load", staticmethod(chyba))
    monkeypatch.setattr(claude, "run", lambda fronty, limit: ([f.uloz() for f in fronty], {"volani": 0})[1])
    monkeypatch.setenv("CLAUDE_CODE_OAUTH_TOKEN", "x")
    try:
        summarize.run(tmp_path / "dist", run_llm=True)
    except Exception:  # noqa: BLE001 – projevy bez dat smějí selhat, jde jen o úložiště návrhů
        pass
    assert len(NS.load_store()) == 1


def test_chyba_ulohy_nezastavi_frontu(tmp_path, monkeypatch):
    """Jiná chyba než StopSummaries (zaseknuté CLI, nečekaný typ v odpovědi) se započte jako
    selhání úlohy a fronta pokračuje."""
    monkeypatch.setattr(NS, "STORE", tmp_path / "s.jsonl.gz")
    q = NS.NavrhyFronta({"tisky": [_maly_zakon(5), _maly_zakon(6) | {"predlozeno": "2026-02-01"}], "pn": []}, {})
    volani = []

    def fake_call(prompt, system, model, effort=None):
        volani.append(1)
        if len(volani) == 1:
            raise OSError("něco nečekaného")
        return json.dumps({"t5": ["Mění."] * 3})

    monkeypatch.setattr(claude, "call", fake_call)
    q.krok()
    assert q.stats["selhala"] == 1
    q.krok()
    assert q.stats["nova"] == 1


def test_timeout_cli_je_chyba_ulohy(monkeypatch, tmp_path):
    import subprocess

    monkeypatch.setattr(claude.shutil, "which", lambda x: "/bin/claude")

    def zasek(*a, **kw):
        raise subprocess.TimeoutExpired("claude", 1800)

    monkeypatch.setattr(claude.subprocess, "run", zasek)
    try:
        claude.call("x", "y", "opus")
    except RuntimeError as exc:
        assert "30 minut" in str(exc)
    else:
        raise AssertionError("čekal jsem RuntimeError")


def test_pn_nespravny_typ_shrnuti_neshodi_frontu(tmp_path, monkeypatch):
    monkeypatch.setattr(NS, "STORE", tmp_path / "s.jsonl.gz")
    t = _maly_zakon() | {"shrnout": False}
    pn = {"id": "10-sd7", "obd": 10, "cislo": 7, "ct": 5, "osoba": 1, "autor": "A B", "datum": "2026-02-01",
          "text": "Pozměňovací návrh.", "shrnout": True}
    odp = [{"7": {"shrnuti": 5, "souvislost": "souvisí"}}, {"7": {"shrnuti": ["Mění."], "souvislost": "souvisí"}}]
    monkeypatch.setattr(claude, "call", lambda *a, **kw: json.dumps(odp.pop(0)))
    q = NS.NavrhyFronta({"tisky": [t], "pn": [pn]}, {})
    q.krok()
    assert q.stats["opakovani"] == 1 and q.todo and q.todo[-1]["navazuje"]
    q.krok()
    assert q.stats["nova"] == 1


def test_find_prisna_shoda():
    assert NS._find({"SD 461/10": "a"}, "10") is None  # dřív PN 10 dostal shrnutí PN 461
    assert NS._find({"SD 461/10": "a"}, "461") == "a"
    assert NS._find({"t386": "a"}, "386") == "a" and NS._find({"386/10": "a"}, "386") == "a"
    assert NS._find({"1461": "a"}, "461") is None
    pouzite = set()
    data = {"SD 461": "a"}
    assert NS._find(data, "461", pouzite) == "a" and NS._find(data, "461", pouzite) is None


def test_opravne_volani_zakona_ma_prednost(tmp_path, monkeypatch):
    """Oprava shrnutí návrhu zákona jde hned po původním volání (text je v cache promptu), i když
    by remízu 50 : 50 jinak vyhrály projevy (autor 13. 12. 2026)."""
    monkeypatch.setattr(NS, "STORE", tmp_path / "s.jsonl.gz")
    monkeypatch.setattr(config, "SUMMARY_MAX_CALLS", 100)
    lim = claude.Limit(tmp_path / "l.json")
    lim.observe({"unifiedWindows": {"five_hour": {"utilization": 0.1, "resetsAt": 1000}}})
    odp = [["a"] * 9, ["Mění."] * 3]

    def fake_call(*a, **kw):  # návrh stojí víc limitu než projev
        lim.observe({"unifiedWindows": {"five_hour": {"utilization": lim.five + 0.05, "resetsAt": 1000}}})
        return json.dumps({"t5": odp.pop(0)})

    monkeypatch.setattr(claude, "call", fake_call)
    order = []
    q = NS.NavrhyFronta({"tisky": [_maly_zakon()], "pn": []}, {})
    orig = q.krok
    q.krok = lambda: (order.append("navrhy"), orig())[1]
    p = FakeQueue("projevy", ["2026-01-01"] * 3)
    p.lim = lim
    pk = p.krok
    p.krok = lambda: (order.append("projevy"), pk())[1]
    claude.run([p, q], lim)
    # projev (0,01) → návrh (0 < 0,01, stojí 0,05) → oprava návrhu hned, přestože projevy mají méně
    assert order[:3] == ["projevy", "navrhy", "navrhy"] and q.stats["nova"] == 1


def test_pad_cli_s_rate_limit_event_neni_limit(tmp_path, monkeypatch):
    """CLI spadne bez události result: řádek rate_limit_event ve výstupu není důvod ukončit běh."""
    import subprocess

    monkeypatch.setattr(claude.shutil, "which", lambda x: "/bin/claude")
    monkeypatch.setattr(claude, "_TOOLS_ARGS", ["--tools", ""])
    out = json.dumps({"type": "rate_limit_event", "rate_limit_info": {"unifiedWindows": {}}}) + "\n"
    monkeypatch.setattr(claude.subprocess, "run",
                        lambda *a, **kw: subprocess.CompletedProcess(a, 1, stdout=out, stderr="Segmentation fault"))
    try:
        claude.call("x", "y", "opus")
    except claude.StopSummaries:
        raise AssertionError("pád CLI nemá ukončit běh")
    except RuntimeError as exc:
        assert "Segmentation" in str(exc)


def test_limit_jen_pro_model_ukonci_jen_jeho_frontu(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "SUMMARY_MAX_CALLS", 100)

    class Opus(FakeQueue):
        def krok(self):
            raise claude.StopSummaries("Claude odmítl požadavek: Opus usage limit reached", jen_model=True)

    a = FakeQueue("projevy", ["2026-01-01", "2026-01-02"])
    b = Opus("navrhy", ["2026-03-01"])
    info = claude.run([a, b], claude.Limit(tmp_path / "l.json"))
    assert a.done == ["2026-01-02", "2026-01-01"] and "Opus" in info["fronty"]["navrhy"]["ukonceno"]
    # obecný limit (bez modelu) ukončí všechno
    monkeypatch.setattr(claude.shutil, "which", lambda x: "/bin/claude")
    monkeypatch.setattr(claude, "_TOOLS_ARGS", ["--tools", ""])
    import subprocess

    res = json.dumps({"type": "result", "is_error": True, "result": "Claude AI usage limit reached|1700000000"})
    monkeypatch.setattr(claude.subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess(a, 1, stdout=res, stderr=""))
    try:
        claude.call("x", "y", "opus")
    except claude.StopSummaries as exc:
        assert not exc.jen_model
    res = json.dumps({"type": "result", "is_error": True, "result": "You've reached your Opus limit"})
    monkeypatch.setattr(claude.subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess(a, 1, stdout=res, stderr=""))
    try:
        claude.call("x", "y", "opus")
    except claude.StopSummaries as exc:
        assert exc.jen_model


def test_stranka_bez_souboru_se_po_tydnu_stahne_znovu(tmp_path, monkeypatch):
    """Stránka dílčího tisku (usnesení výboru) nebo PN bez souboru se po MIN_REFETCH_DAYS stáhne
    znovu – dřív zůstala v cache navždy (kontrola 13. 12. 2026)."""
    from pipeline import fetch

    dest = tmp_path / "tisk-5-2.html"
    stranky = ["<p>bez souboru</p>", "<p>t000502.docx</p>"]
    stazeno = []

    def fake_fetch(url, d, **kw):
        stazeno.append(url)
        d.write_text(stranky[len(stazeno) - 1])
        return d, True

    monkeypatch.setattr(fetch, "fetch", fake_fetch)
    st = navrhy.Stahovani(1)
    najdi = lambda h: "t000502.docx" if "t000502" in h else None  # noqa: E731
    assert navrhy.stranka_se_souborem(st, "u", dest, najdi)[1] is None and len(stazeno) == 1
    monkeypatch.setattr(fetch, "fetched_days_ago", lambda p: 3)
    assert navrhy.stranka_se_souborem(st, "u", dest, najdi)[1] is None and len(stazeno) == 1  # mladší než týden
    monkeypatch.setattr(fetch, "fetched_days_ago", lambda p: 8)
    assert navrhy.stranka_se_souborem(st, "u", dest, najdi)[1] == "t000502.docx" and len(stazeno) == 2


def test_limit_bez_stavu_tydne_zastavi_a_okno_z_minula(tmp_path):
    """Když CLI po prvním volání nehlásí týdenní limit, běh skončí; před prvním voláním se
    týdenní podíl počítá s koncem okna z limit.json (autor 13. 12. 2026)."""
    lim = claude.Limit(tmp_path / "l.json")
    assert lim.stop_reason() is None
    lim.zacatek_volani()
    lim.observe({})  # žádný stav
    assert "nehlásí" in lim.stop_reason()
    reset, now = 1_000_000_000, 1_000_000_000 - 6.5 * DAY
    (tmp_path / "l2.json").write_text(json.dumps({"okno": reset, "automat": 0.2}))
    lim2 = claude.Limit(tmp_path / "l2.json", now=lambda: now)
    assert "týdenní podíl" in lim2.stop_reason()  # ještě před prvním voláním
    lim3 = claude.Limit(tmp_path / "l2.json", now=lambda: reset + 1)  # okno už skončilo
    assert lim3.cap() is None and lim3.stop_reason() is None


def test_hash_jen_z_textu():
    """Změna názvu, předkladatelů (ministr) nebo autora PN nevede k novému shrnutí; změna textu ano."""
    t = _maly_zakon() | {"shrnout": True}
    pn = {"id": "10-sd7", "obd": 10, "cislo": 7, "ct": 5, "osoba": 1, "autor": "A B", "datum": "2026-02-01",
          "text": "Pozměňovací návrh.", "shrnout": True}

    def klice(t, pn):
        q = NS.NavrhyFronta({"tisky": [t], "pn": [pn]}, {})
        return q.keys["10-t5"], q.keys["10-sd7"]

    zaklad = klice(t, pn)
    assert klice(t | {"nazev": "Jiný", "predkladatele": ["Nový Ministr"], "vladni": True}, pn | {"autor": "C D"}) == zaklad
    jiny_text = klice(t | {"text": t["text"].replace("Změna.", "Jiná změna.")}, pn)
    assert jiny_text[0] != zaklad[0] and jiny_text[1] != zaklad[1]  # PN má tisk v kontextu
    assert klice(t, pn | {"text": "Jiný návrh."})[1] != zaklad[1]
    # dva PN se stejným textem se shrnou jednou
    q = NS.NavrhyFronta({"tisky": [t], "pn": [pn, pn | {"id": "10-sd8", "cislo": 8}]}, {})
    assert q.keys["10-sd7"] == q.keys["10-sd8"] and sum(len(j["items"]) for j in q.jobs if j["kind"] == "pn") == 1


def test_pocet_souboru_bez_textu(tmp_path, monkeypatch):
    """Noční výpis: kolik převedených souborů nemá text, podle druhu; hlavičky HTTP se nepočítají."""
    from pipeline import navrhy

    monkeypatch.setattr(config, "CACHE_DIR", tmp_path)
    d = navrhy.cache_dir(10) / "soubory"
    d.mkdir(parents=True)
    (d / "1-a.docx.json").write_text(json.dumps({"text": "Zákon", "druh": "docx"}), "utf-8")
    (d / "1-a.docx.meta.json").write_text(json.dumps({"etag": "x"}), "utf-8")
    (d / "2-b.doc.json").write_text(json.dumps({"text": None, "druh": "doc"}), "utf-8")
    (d / "3-c.pdf.json").write_text(json.dumps({"text": None, "druh": "pdf"}), "utf-8")
    (d / "4-d.pdf.json").write_text(json.dumps({"text": None}), "utf-8")  # převedeno dřív, bez druhu
    celkem, bez = navrhy.soubory_bez_textu(10)
    assert celkem == 4
    assert dict(bez) == {"doc": 1, "pdf": 1, "nezjištěno": 1}


DOC_DIR = Path(__file__).parent / "fixtures" / "doc"


def test_text_stareho_wordu():
    """Starý Word (.doc, Word 97–2003, vyrobeno v LibreOffice): čeština, tabulka, pole (odkaz)."""
    raw = (DOC_DIR / "pn-word97.doc").read_bytes()
    assert dokumenty.kind(raw) == "doc"
    radky = dokumenty.lines(dokumenty.text_of(raw))
    assert radky[0] == "Pozměňovací návrh poslankyně Žofie Šťastné"
    assert "„rejstříku trestů“" in radky[1]
    assert radky[2] == "Sloupec A Příliš žluťoučký kůň"  # řádek tabulky
    assert radky[3].startswith("Odůvodnění:")
    # pole HYPERLINK: zůstane jen zobrazený text, bez kódu pole a adresy
    assert dokumenty.lines(dokumenty.text_of((DOC_DIR / "odkaz-word97.doc").read_bytes())) == [
        "Plain ASCII text only, see the web page here."]


def test_text_stareho_wordu_komprimovany_kus(tmp_path):
    """Kus textu uložený po jednom bajtu (cp1252) – Word to dělá u textu bez znaků mimo cp1252."""
    import shutil
    import struct

    import olefile

    f = tmp_path / "k.doc"
    shutil.copy(DOC_DIR / "odkaz-word97.doc", f)
    ole = olefile.OleFileIO(str(f), write_mode=True)
    wd = bytearray(ole.openstream("WordDocument").read())
    tname = "1Table" if struct.unpack_from("<H", wd, 0x0A)[0] & 0x0200 else "0Table"
    tb = bytearray(ole.openstream(tname).read())
    fc_clx, lcb = struct.unpack_from("<II", wd, 0x01A2)
    assert tb[fc_clx] == 0x02  # bez Prc
    n = (lcb - 5 - 4) // 12
    poz = fc_clx + 5 + (n + 1) * 4 + 2  # fc prvního kusu
    fc = struct.unpack_from("<I", tb, poz)[0]
    cps = struct.unpack_from(f"<{n + 1}i", tb, fc_clx + 5)
    text = wd[fc:fc + 2 * (cps[1] - cps[0])].decode("utf-16-le")
    wd[fc:fc + 2 * len(text)] = text.encode("cp1252").ljust(2 * len(text), b"\0")
    struct.pack_into("<I", tb, poz, (fc * 2) | 0x40000000)
    ole.write_stream("WordDocument", bytes(wd))
    ole.write_stream(tname, bytes(tb))
    ole.close()
    assert dokumenty.lines(dokumenty.text_of(f.read_bytes())) == ["Plain ASCII text only, see the web page here."]


def test_doc_bez_textu_se_prevede_znovu(tmp_path, monkeypatch):
    """Soubory .doc převedené dřív bez textu se jednou stáhnou a převedou znovu (autor 13. 12. 2026);
    dokud to rozpočet nedovolí, platí uložené údaje."""
    from pipeline import fetch

    monkeypatch.setattr(config, "CACHE_DIR", tmp_path)
    d = navrhy.cache_dir(9) / "soubory"
    d.mkdir(parents=True)
    side = d / "123-pn.doc.json"
    side.write_text(json.dumps({"v": navrhy.EXTRACT_VERSION, "text": None, "meta": [["Autor", "X"]],
                                "druh": "doc"}), "utf-8")
    raw = (DOC_DIR / "pn-word97.doc").read_bytes()
    stazeno = []

    def fake_fetch(url, dest, **kw):
        stazeno.append(url)
        dest.write_bytes(raw)
        return dest, True

    monkeypatch.setattr(fetch, "fetch", fake_fetch)
    f = ("https://www.psp.cz/sqw/text/orig2.sqw?idd=123", "pn.doc")
    # rozpočet vyčerpaný → uložené údaje
    st = navrhy.Stahovani(0)
    assert navrhy.file_info(st, 9, f)["meta"] == [["Autor", "X"]] and not stazeno
    st = navrhy.Stahovani(1)
    info = navrhy.file_info(st, 9, f)
    assert len(stazeno) == 1 and info["text"].startswith("Pozměňovací návrh poslankyně")
    assert json.loads(side.read_text("utf-8"))["doc_v"] == navrhy.DOC_VERSION
    navrhy.file_info(st, 9, f)
    assert len(stazeno) == 1  # podruhé už z uloženého výsledku


def test_soubeh_rozdeli_frontu_beze_zbytku(monkeypatch):
    """Souběžné úlohy (SUMMARY_SHARD i/N) dostanou disjunktní části, dohromady celou frontu."""
    from pipeline import config

    tisky = [{"id": f"10-t{i}", "obd": 10, "ct": i, "vladni": False, "zakon": True, "nazev": "N", "uplny_nazev": "",
              "predlozeno": f"2026-01-{i:02d}", "navrhovatel": "", "predkladatele": ["A B"], "shrnout": True,
              "osoby": [1], "text": f"Čl. I\nZměna {i}.\nDůvodová zpráva\nObecná část\nDůvod {i}."} for i in range(1, 13)]
    vse = sorted(j["id"] for j in NS.NavrhyFronta({"tisky": tisky, "pn": []}, {}).jobs)
    casti = []
    for i in range(3):
        monkeypatch.setattr(config, "SUMMARY_SHARD", f"{i}/3")
        casti.append(sorted(j["id"] for j in NS.NavrhyFronta({"tisky": tisky, "pn": []}, {}).jobs))
    assert sorted(sum(casti, [])) == vse and len(vse) == 12
    assert all(casti) and len(set(sum(casti, []))) == 12


def test_slouceni_stavu(tmp_path, monkeypatch):
    import gzip
    import importlib.util
    import json

    spec = importlib.util.spec_from_file_location("sloucit", Path(__file__).parent.parent / "scripts" / "sloucit_stav.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    monkeypatch.chdir(tmp_path)

    def zapis(p, recs):
        p.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(p, "wt", encoding="utf-8") as fh:
            fh.writelines(json.dumps(r) + "\n" for r in recs)

    zapis(tmp_path / "state" / "summaries.jsonl.gz", [{"h": "a", "b": ["stare"]}])
    zapis(tmp_path / "casti/stav-0/summaries.jsonl.gz", [{"h": "a", "b": ["jine"]}, {"h": "b", "b": ["x"]}])
    zapis(tmp_path / "casti/stav-1/navrhy-summaries.jsonl.gz", [{"h": "c", "b": ["y"]}])
    (tmp_path / "state/limit.json").write_text(json.dumps({"okno": 100000.0, "automat": 0.3}))
    (tmp_path / "casti/stav-1/limit.json").write_text(json.dumps({"okno": 100000.0, "automat": 0.5}))
    m.main([tmp_path / "casti/stav-0", tmp_path / "casti/stav-1"])
    s = m.nacti(tmp_path / "state" / "summaries.jsonl.gz")
    assert s == {"a": {"h": "a", "b": ["stare"]}, "b": {"h": "b", "b": ["x"]}}
    assert set(m.nacti(tmp_path / "state" / "navrhy-summaries.jsonl.gz")) == {"c"}
    assert json.loads((tmp_path / "state/limit.json").read_text())["automat"] == 0.5
