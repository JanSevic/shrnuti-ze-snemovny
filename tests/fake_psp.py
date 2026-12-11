"""Vytvoří adresář napodobující strukturu psp.cz (pro testy a lokální ukázku).

Formát odpovídá dokumentaci otevřených dat; HTML stenoprotokolů je
zjednodušená napodobenina skutečných stránek.

Použití: python -m tests.fake_psp <cílový adresář>
"""

from __future__ import annotations

import sys
from http.server import SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import unquote, urlsplit

from pipeline.unl import zip_bytes


def unl(rows: list[list]) -> bytes:
    lines = []
    for r in rows:
        lines.append("|".join("" if v is None else str(v) for v in r) + "|")
    return ("\n".join(lines) + "\n").encode("cp1250")


def steno_page(paragraphs: list[str]) -> bytes:
    html = (
        '<html><head><meta http-equiv="Content-Type" content="text/html; charset=windows-1250">'
        "<title>Stenoprotokol</title></head><body><div id=\"main-content\">"
        '<p class="nav"><a href="index.htm">Obsah</a> <a href="s001002.htm">Další</a></p>'
        + "".join(paragraphs)
        + "</div></body></html>"
    )
    return html.encode("cp1250")


def speaker(aname: int | None, osoba: int, label: str, text: str) -> str:
    a = f'<a id="r{aname}"></a>' if aname is not None else ""
    return f'<p align="justify">{a}<b><a href="/sqw/detail.sqw?id={osoba}">{label}</a>:</b> {text}</p>'


class Handler(SimpleHTTPRequestHandler):
    """Jako SimpleHTTPRequestHandler, ale stránky s parametry (tiskt.sqw?O=9&CT=10) mají vlastní
    soubor: <cesta>@<parametry> (viz sqw())."""

    def translate_path(self, path):
        parts = urlsplit(path)
        base = super().translate_path(parts.path)
        if parts.query:
            return base + "@" + unquote(parts.query)
        return base

    def log_message(self, *args):
        pass


def sqw(root: Path, path: str, query: str, content: bytes) -> None:
    dest = root / (path + "@" + query)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(content)


def docx(paragraphs: list[str], company: str | None = None, author: str | None = None) -> bytes:
    """Minimální DOCX: text po odstavcích a metadata (autor, organizace)."""
    from xml.sax.saxutils import escape

    body = "".join(f"<w:p><w:r><w:t>{escape(p)}</w:t></w:r></w:p>" for p in paragraphs)
    doc = ('<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/'
           f'wordprocessingml/2006/main"><w:body>{body}</w:body></w:document>')
    files = {"word/document.xml": doc.encode("utf-8")}
    if author:
        files["docProps/core.xml"] = (
            '<?xml version="1.0"?><cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/'
            'metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/">'
            f"<dc:creator>{escape(author)}</dc:creator></cp:coreProperties>"
        ).encode("utf-8")
    if company:
        files["docProps/app.xml"] = (
            '<?xml version="1.0"?><Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/'
            f'extended-properties"><Company>{escape(company)}</Company><Application>Microsoft Office Word'
            "</Application></Properties>"
        ).encode("utf-8")
    return zip_bytes(files)


def file_link(idd: int, name: str) -> str:
    return f'<span class="file docx"><a href="/sqw/text/orig2.sqw?idd={idd}">{name}</a> (20 KB)</span>'


def page(body: str) -> bytes:
    return (f'<html><head><meta charset="utf-8"></head><body><div id="main-content">{body}</div></body></html>').encode("utf-8")


def build_navrhy(root: Path, od: Path) -> None:
    """Tisky a pozměňovací návrhy 9. období (id_org_obd 173)."""
    tisky = [
        # id_tisk, id_druh, id_stav, ct, cislo_za, id_navrh, id_org, id_org_obd, id_osoba, navrhovatel, nazev,
        # predlozeno, rozeslano, dal, tisk_tisk, uplny_nazev
        [9010, 2, 1, 10, 0, 3, None, 173, 101, "Novák J. a další", "Novela z. o dálnicích", "10.5.2023", "11.5.2023",
         None, None, "Návrh poslanců na vydání zákona, kterým se mění zákon o dálnicích"],
        [9011, 1, 1, 11, 0, 1, None, 173, 200, "Vláda", "Vl.n.z. o mýtu", "1.6.2023", "1.6.2023", None, None,
         "Vládní návrh zákona o mýtném"],
        [9013, 3, 1, 13, 0, 1, None, 173, 200, "Vláda", "Vl.n.z. o státním rozpočtu ČR na rok 2024", "2.10.2023",
         "2.10.2023", None, None, "Vládní návrh zákona o státním rozpočtu České republiky na rok 2024"],
        [9012, 2, 1, 12, 0, 3, None, 173, None, "Senát", "N.z. o senátních věcech", "1.1.2023", "1.1.2023", None,
         None, "Senátní návrh zákona o senátních věcech"],
    ]
    predkl = [[9010, 101, 1, 0], [9010, 102, 2, 0], [9011, 200, 1, 0]]
    tisky_za = [[9010, 3, 99001, 10, "Pozměňovací a jiné návrhy k tisku 10/0", "", "2023-09-01 10:00"],
                [9010, 2, 99002, 8, "Usnesení HV", "Usnesení hospodářského výboru k tisku 10/0", "2023-08-01 10:00"]]
    (od / "tisky.zip").write_bytes(zip_bytes({
        "tisky.unl": unl(tisky), "predkladatel.unl": unl(predkl), "tisky_za.unl": unl(tisky_za),
    }))
    sd = [
        # id_dokument, id_obdobi, cislo, typ, nazev, predkladatel, ct, id_x, end
        [1, 173, 501, 13, "PN", "Novák", 10, 101, None],
        [2, 173, 502, 13, "PN", "Svobodová", 11, 102, None],
        [3, 173, 503, 14, "Jiný dokument", "", 10, 101, None],
    ]
    (od / "sd.zip").write_bytes(zip_bytes({"sd_dokument.unl": unl(sd)}))

    def orig(idd: int, content: bytes) -> None:
        sqw(root, "sqw/text/orig2.sqw", f"idd={idd}", content)

    zakon10 = [
        "Návrh zákona, kterým se mění zákon o dálnicích",
        "Čl. I",
        "V § 5 se rychlost 130 km/h nahrazuje rychlostí 150 km/h.",
        "Důvodová zpráva",
        "Obecná část",
        "Návrh reaguje na rychlejší auta a má zkrátit dobu jízdy.",
        "Dopady na státní rozpočet nebudou žádné.",
        "Zvláštní část",
        "K čl. I: Zvyšuje se rychlost.",
    ]
    sqw(root, "sqw/text/tiskt.sqw", "O=9&CT=10&CT1=0", page(file_link(7001, "t001000.docx")))
    orig(7001, docx(zakon10, company="Poslanecká sněmovna", author="Jan Novák"))
    sqw(root, "sqw/text/tiskt.sqw", "O=9&CT=11&CT1=0", page(file_link(7002, "t001100.docx")))
    orig(7002, docx(["Vládní návrh zákona o mýtném", "§ 1 Mýtné platí všichni.", "Důvodová zpráva",
                     "Obecná část", "Vláda chce vybrat víc peněz.", "Zvláštní část", "K § 1: Platí všichni."],
                    company="Ministerstvo dopravy"))
    sqw(root, "sqw/text/tiskt.sqw", "O=9&CT=12&CT1=0", page("<p>Bez souborů</p>"))
    # státní rozpočet: důvodová zpráva v samostatné příloze (t0013c0), ostatní přílohy jsou tabulky
    sqw(root, "sqw/text/tiskt.sqw", "O=9&CT=13&CT1=0", page(
        file_link(7010, "t001300.docx") + file_link(7011, "t0013a0.xlsx") + file_link(7012, "t0013b0.docx")
        + file_link(7013, "t0013c0.docx") + file_link(7016, "t0013d0.docx") + file_link(7014, "t0013e0.docx")
        + file_link(7015, "t0013f0.docx")))
    orig(7010, docx(["Vládní návrh", "ZÁKON", "o státním rozpočtu České republiky na rok 2024",
                     "§ 1 Příjmy státního rozpočtu se stanoví částkou 2 000 mld. Kč."], company="Ministerstvo financí"))
    orig(7012, docx(["Příloha č. 1 k zákonu", "Ukazatel v Kč", "Příjmy celkem 2 000"]))
    orig(7013, docx(["Důvodová zpráva", "k návrhu zákona o státním rozpočtu České republiky na rok 2024", "Obecná část",
                     "Rozpočet je schodkový, schodek činí 250 mld. Kč.", "Zvláštní část", "K § 1: Příjmy."]))
    # svazky dokumentace A a B (jen ty se k rozpočtu přidávají)
    # (titulní list „Dokumentace“ se seznamem svazků – nesmí se splést se svazky samotnými)
    orig(7016, docx(["Dokumentace", "Obsah:", "Makroekonomický rámec, fiskální politika a výdajový rámec na rok 2024",
                     "Zpráva k návrhu zákona o státním rozpočtu ČR na rok 2024"]))
    orig(7014, docx(["Ministerstvo financí", "A.", "Makroekonomický rámec, fiskální politika a výdajový rámec",
                     "HDP poroste o 2,5 %."]))
    orig(7015, docx(["Ministerstvo financí", "B.", "Zpráva k návrhu zákona o státním rozpočtu České republiky na rok 2024",
                     "Výdaje na obranu dosáhnou 2 % HDP."]))
    sqw(root, "sqw/text/tiskt.sqw", "O=9&CT=10&CT1=2", page(file_link(7004, "t001002.docx")))
    orig(7004, docx(["Usnesení hospodářského výboru", "Komplexní pozměňovací návrh",
                     "V § 5 se rychlost 130 km/h nahrazuje rychlostí 140 km/h."]))
    sqw(root, "sqw/text/tiskt.sqw", "O=9&CT=10&CT1=3", page(file_link(7003, "t001003.docx")))
    orig(7003, docx(["Pozměňovací a jiné návrhy", "C.1. Poslanec Jan Novák", "SD 501", "Text návrhu."]))
    # seznam PN osoby 101; osoba 102 seznam nemá (404) → záloha přes stránku SD
    row = ('<tr valign="top"><td align="right"><b>501</b></td><td align="right"><a href="historie.sqw?t=10&amp;o=9">10</a>'
           '</td><td>Novela z. o dálnicích</td><td nowrap><a href="https://www.psp.cz/sqw/text/orig2.sqw?idd=7101">'
           '20501-1.docx</a> (20 KB)</td><td>Snížení rychlosti v tunelech</td><td>5. 9. 2023 10:00:00</td></tr>')
    sqw(root, "sqw/ppn.sqw", "id=101&o=9", page(f"<table><tr><td><b>Číslo</b></td></tr>{row}</table>"))
    orig(7101, docx(["Pozměňovací návrh poslance Jana Nováka k tisku 10", "V čl. I se číslo 150 nahrazuje číslem 120.",
                     "Odůvodnění: V tunelech je to bezpečnější.", "Platné znění dotčených ustanovení zákona o dálnicích",
                     "§ 5 Rychlost je 130 km/h."], author="Jan Novák"))
    sqw(root, "sqw/sd.sqw", "cd=502&o=9", page(
        '<table><tr><td><b>Předkladatel</b></td><td>Eva Svobodová</td></tr><tr><td><b>Předloženo</b></td>'
        '<td>2. 10. 2023 v 09:00:00</td></tr></table><div class="attachments">' + file_link(7102, "20502-2.docx") + "</div>"))
    orig(7102, docx(["Pozměňovací návrh k tisku 11", "Zavádí se bonus za školkovné 1000 Kč."],
                    company="Ministerstvo financí", author="Úředník | MF"))


def build(root: Path) -> None:
    od = root / "eknih" / "cdrom" / "opendata"
    od.mkdir(parents=True, exist_ok=True)

    # --- poslanci.zip
    typ_organu = [[11, None, "Parlament", "Parliament", None, 1], [1, None, "Klub", "Club", None, 2], [75, None, "Volební kraj", "Region", None, 3]]
    organy = [
        [171, None, 11, "PSP7", "Poslanecká sněmovna", "Chamber", "2013-10-26", "2017-10-21", 1, None],
        [173, None, 11, "PSP9", "Poslanecká sněmovna", "Chamber", "2021-10-09", "2025-10-04", 1, None],
        [174, None, 11, "PSP10", "Poslanecká sněmovna", "Chamber", "2025-10-04", None, 1, None],
        [501, 173, 1, "KlA", "Poslanecký klub A", "Club A", "2021-10-09", None, 1, None],
        [502, 173, 1, "KlB", "Poslanecký klub B", "Club B", "2021-10-09", None, 1, None],
        [601, None, 75, "PHA", "Hlavní město Praha", "Prague", None, None, 1, None],
        [701, None, 2, "STRA", "Strana A", "Party A", None, None, 1, None],
    ]
    osoby = [
        [100, None, "Předseda", "Jan", None, "1970-01-01", "M", None, None],
        [101, "Ing.", "Novák", "Jan", "Ph.D.", "1975-05-05", "M", None, None],
        [102, "Mgr.", "Svobodová", "Eva", None, "1980-02-02", "Z", None, None],
        [200, None, "Ministr", "Petr", None, "1965-03-03", "M", None, None],
        [103, None, "Starý", "Karel", None, "1950-03-03", "M", None, None],
    ]
    poslanec = [
        [9100, 100, 601, 701, 173] + [None] * 10,
        [9101, 101, 601, 701, 173] + [None] * 9 + [1],  # foto = 1 (fotka existuje)
        [9102, 102, 601, 701, 173] + [None] * 9 + [1],  # foto = 1, ale na serveru chybí (404)
        [7103, 103, 601, 701, 171] + [None] * 10,
        [7101, 101, 601, 701, 171] + [None] * 10,
    ]
    zarazeni = [
        [100, 173, 0, "2021-10-21 00", None, None, None],
        [101, 173, 0, "2021-10-21 00", None, None, None],
        [102, 173, 0, "2021-10-21 00", "2023-01-01 00", None, None],
        [100, 501, 0, "2021-10-21 00", None, None, None],
        [101, 501, 0, "2021-10-21 00", "2022-06-01 00", None, None],
        [101, 502, 0, "2022-06-01 00", None, None, None],
        [102, 502, 0, "2021-10-21 00", None, None, None],
        [103, 171, 0, "2013-10-26 00", "2017-10-21 00", None, None],
        [101, 171, 0, "2013-10-26 00", "2017-10-21 00", None, None],
    ]
    foto = root / "eknih" / "cdrom" / "2021ps" / "eknih" / "2021ps" / "poslanci"
    foto.mkdir(parents=True, exist_ok=True)
    (foto / "i101.jpg").write_bytes(b"\xff\xd8\xff\xe0fake-jpeg")
    (od / "poslanci.zip").write_bytes(
        zip_bytes(
            {
                "typ_organu.unl": unl(typ_organu),
                "organy.unl": unl(organy),
                "osoby.unl": unl(osoby),
                "poslanec.unl": unl(poslanec),
                "zarazeni.unl": unl(zarazeni),
            }
        )
    )

    # --- hlasování 2021 (zahrnuje escapovaný oddělovač v názvu)
    hl = [
        [80001, 173, 1, 1, 1, "10.11.2021", "10:15", 2, 0, 0, 0, 3, 2, "N", "A", "Návrh zákona o něčem – prvé čtení", "Zákon o něčem"],
        [80002, 173, 1, 2, 1, "10.11.2021", "10:30", 1, 2, 0, 0, 3, 2, "N", "R", "Pozměňovací návrh A\\|B", "PN A|B"],
        [80003, 173, 2, 1, 0, "2022-01-12", "11:00", 0, 0, 0, 0, 0, 0, "N", "Z", "Zmatečné hlasování", ""],
    ]
    hl_posl = [
        [9100, 80001, "A"], [9101, 80001, "A"], [9102, 80001, "@"],
        [9100, 80002, "B"], [9101, 80002, "A"], [9102, 80002, "N"],
        [9100, 80003, "M"], [9101, 80003, "C"],
    ]
    (od / "hl-2021ps.zip").write_bytes(
        zip_bytes({"hl2021s.unl": unl(hl), "hl2021h1.unl": unl(hl_posl), "zmatecne.unl": unl([[80003]]),
                  # Svobodová omluvena 10. 11. 2021 10:00–10:20 → hlasování 80001 (10:15) je „omluven“
                  "omluvy.unl": unl([[173, 9102, "10.11.2021", "10:00", "10:20"], [173, 9100, "12.01.2022", None, None]])})
    )
    hl13 = [[60001, 171, 5, 3, 2, "2014-03-04", "09:00", 1, 1, 0, 0, 2, 2, "N", "A", "Starší hlasování", ""]]
    (od / "hl-2013ps.zip").write_bytes(
        zip_bytes({"hl2013s.unl": unl(hl13), "hl2013h1.unl": unl([[7103, 60001, "A"], [7101, 60001, "N"]]), "zmatecne.unl": b""})
    )
    (od / "hl-2025ps.zip").write_bytes(zip_bytes({"hl2025s.unl": b"", "zmatecne.unl": b""}))

    # --- schuze.zip
    schuze = [[3001, 173, 1, "2021-11-10 09", "2021-11-12 18", None, None], [3002, 173, 2, "2022-01-12 09", None, None, None]]
    bod = [
        [4001, 3001, None, 3, 1, "Vládní návrh zákona o něčem", "/sněmovní tisk 12/ - prvé čtení", None, 1, None, None, None, 0, None, None],
        [4002, 3001, None, 3, 2, "Návrh na změnu pořadu", None, None, 1, None, None, None, 0, None, None],
        [4003, 3002, None, 3, 1, "Interpelace", None, None, 1, None, None, None, 1, None, None],
    ]
    (od / "schuze.zip").write_bytes(zip_bytes({"schuze.unl": unl(schuze), "bod_schuze.unl": unl(bod)}))

    # --- steno.zip (metadata)
    steno = [
        [5001, 173, 1, 1, "2021-11-10", 1, 540, 550],
        [5002, 173, 1, 2, "2021-11-10", 1, 550, 560],
        [5003, 173, 2, 1, "2022-01-12", 1, 600, 610],
    ]
    rec = [
        [5001, 100, 1, 4001, 2],
        [5001, 101, 2, 4001, 3],
        [5001, 100, 3, 4001, 2],
        [5002, 102, 1, 4001, 3],
        [5002, 200, 2, 4002, 5],
        [5003, 101, 1, 4003, 3],
    ]
    steno_bod = [[5001, 1, 4001], [5002, 2, 4002], [5003, 1, 4003]]
    (od / "steno.zip").write_bytes(zip_bytes({"steno.unl": unl(steno), "rec.unl": unl(rec), "steno_bod.unl": unl(steno_bod)}))

    # --- stenoprotokoly 2021: schůze 1 v ZIPu, schůze 2 jen jako samostatná stránka
    sp = root / "eknih" / "2021ps" / "stenprot"
    (sp / "zip").mkdir(parents=True, exist_ok=True)
    long_text = " ".join(["Toto je dlouhé vystoupení o rozpočtu a dopravě."] * 12)
    p1 = steno_page(
        [
            "<p><b>1. Vládní návrh zákona o něčem /sněmovní tisk 12/ - prvé čtení</b></p>",
            speaker(1, 100, "Předseda PSP Jan Předseda", "Zahajuji projednávání bodu. Slovo má pan poslanec Novák."),
            speaker(2, 101, "Poslanec Jan Novák", "Děkuji za slovo. Navrhuji zamítnutí tohoto návrhu zákona v prvém čtení. " + long_text),
            f"<p>{long_text}</p>",
            speaker(3, 100, "Předseda PSP Jan Předseda", "Děkuji. Nyní paní poslankyně Svobodová."),
        ]
    )
    p2 = steno_page(
        [
            "<p>(Pokračování.) Proto návrh nepodpořím a žádám o hlasování.</p>",
            speaker(1, 102, "Poslankyně Eva Svobodová", "Děkuji. Podporuji návrh a navrhuji zkrátit lhůtu na 30 dnů. " + long_text),
            speaker(2, 200, "Ministr dopravy ČR Petr Ministr", "Vážené poslankyně, vážení poslanci, děkuji za podporu. " + long_text),
        ]
    )
    (sp / "zip" / "001schuz.zip").write_bytes(zip_bytes({"s001001.htm": p1, "s001002.htm": p2}))
    (sp / "zip" / "index.htm").write_bytes(
        b'<html><body><div id="main-content"><a href="001schuz.zip">1. schuze</a></div></body></html>'
    )
    (sp / "002schuz").mkdir(parents=True, exist_ok=True)
    (sp / "002schuz" / "s002001.htm").write_bytes(
        steno_page([speaker(1, 101, "Poslanec Jan Novák", "Ptám se pana ministra na stav dálnice D35. " + long_text)])
    )
    build_navrhy(root, od)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
