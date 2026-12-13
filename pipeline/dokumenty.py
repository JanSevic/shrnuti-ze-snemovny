"""Text a metadata souborů návrhů (DOCX, PDF, starý DOC).

Metadata = údaje, které do souboru zapsal textový editor (autor, organizace, šablona,
data vytvoření a úprav…). Na webu se zobrazují jako „Údaje ze souboru“; organizace,
která ukazuje mimo Sněmovnu (ministerstvo, úřad, firma), se zvýrazní. Metadata jsou
jen vodítko: soubor mohl vzniknout ze staršího dokumentu nebo na cizím počítači.
"""

from __future__ import annotations

import html
import io
import logging
import re
import zipfile

from lxml import etree

log = logging.getLogger(__name__)


def kind(raw: bytes) -> str:
    if raw[:2] == b"PK":
        return "docx"
    if raw[:4] == b"%PDF":
        return "pdf"
    if raw[:4] == b"\xd0\xcf\x11\xe0":
        return "doc"
    return "?"


# ---------------------------------------------------------------------------
# Text

_DEL_RE = re.compile(r"<w:del\b[^>]*>.*?</w:del>", re.S)  # smazaný text ze sledovaných změn


def docx_text(raw: bytes) -> str:
    z = zipfile.ZipFile(io.BytesIO(raw))
    xml = z.read("word/document.xml").decode("utf-8", "replace")
    xml = _DEL_RE.sub("", xml)
    xml = re.sub(r"<w:instrText\b[^>]*>.*?</w:instrText>", "", xml, flags=re.S)  # kódy polí (TOC, PAGEREF, SEQ)
    xml = re.sub(r"<w:(tab|br|cr)\b[^>]*/>", " ", xml)
    xml = re.sub(r"</w:p>", "\n", xml)
    xml = re.sub(r"</w:tc>", " ", xml)
    xml = re.sub(r"<[^>]+>", "", xml)
    return html.unescape(xml)


def pdf_text(raw: bytes) -> str:
    from pypdf import PdfReader

    return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(raw)).pages)


_DOC_ZNAKY = str.maketrans({"\r": "\n", "\x0b": "\n", "\x0c": "\n", "\x07": "\t", "\x1e": "-",
                           "\x1f": "", "\x01": "", "\x08": "", "\x02": "", "\x05": ""})


def _doc_pole(text: str) -> str:
    """Pole Wordu (\\x13 kód \\x14 výsledek \\x15): ponechá jen zobrazený výsledek, kód pole vynechá."""
    out, zasobnik = [], []  # zásobník: True = jsme v kódu pole (před \x14)
    for ch in text:
        if ch == "\x13":
            zasobnik.append(True)
        elif ch == "\x14" and zasobnik:
            zasobnik[-1] = False
        elif ch == "\x15" and zasobnik:
            zasobnik.pop()
        elif not any(zasobnik):
            out.append(ch)
    return "".join(out)


def doc_text(raw: bytes) -> str | None:
    """Text starého Wordu (.doc, Word 97–2003) z tabulky kusů textu (piece table) – bez dalších programů.
    Bere hlavní text a poznámky pod čarou; zašifrované soubory a Word 6/95 vrací None."""
    import struct

    import olefile

    ole = olefile.OleFileIO(io.BytesIO(raw))
    wd = ole.openstream("WordDocument").read()
    ident, nfib, _, _, _, flags = struct.unpack_from("<HHHHHH", wd, 0)
    if ident != 0xA5EC or nfib < 0x00C1 or flags & 0x0100:  # není Word 97+, nebo zašifrovaný
        return None
    tabulka = "1Table" if flags & 0x0200 else "0Table"
    if not ole.exists(tabulka):
        return None
    tb = ole.openstream(tabulka).read()
    ccp_text, ccp_ftn = struct.unpack_from("<ii", wd, 0x004C)
    fc_clx, lcb_clx = struct.unpack_from("<II", wd, 0x01A2)
    clx = tb[fc_clx:fc_clx + lcb_clx]
    i = 0
    while i < len(clx) and clx[i] == 0x01:  # Prc – formátování, přeskočit
        i += 3 + struct.unpack_from("<H", clx, i + 1)[0]
    if i >= len(clx) or clx[i] != 0x02:
        return None
    lcb = struct.unpack_from("<I", clx, i + 1)[0]
    plc = clx[i + 5:i + 5 + lcb]
    n = (lcb - 4) // 12
    cps = struct.unpack_from(f"<{n + 1}i", plc, 0)
    casti = []
    for k in range(n):
        fc = struct.unpack_from("<I", plc, (n + 1) * 4 + 8 * k + 2)[0]
        pocet = cps[k + 1] - cps[k]
        if fc & 0x40000000:  # komprimovaný kus: 1 bajt na znak (cp1252)
            od = (fc & 0x3FFFFFFF) // 2
            casti.append(wd[od:od + pocet].decode("cp1252", "replace"))
        else:  # UTF-16
            casti.append(wd[fc:fc + 2 * pocet].decode("utf-16-le", "replace"))
    vse = "".join(casti)
    text = vse[:ccp_text] + ("\n" + vse[ccp_text:ccp_text + ccp_ftn] if ccp_ftn > 0 else "")
    text = _doc_pole(text).replace("\x07\x07", "\x07\r").translate(_DOC_ZNAKY)  # konec buňky + konec řádku
    return text if text.strip() else None


def text_of(raw: bytes) -> str | None:
    """Text dokumentu, nebo None (neznámý formát, nečitelný nebo poškozený soubor, sken bez textu)."""
    k = kind(raw)
    try:
        if k == "docx":
            return docx_text(raw)
        if k == "pdf":
            return pdf_text(raw)
        if k == "doc":
            return doc_text(raw)
    except Exception as exc:  # poškozený soubor – nezastavit celé zpracování
        log.warning("Text souboru nelze přečíst (%s): %s", k, exc)
    return None


def lines(text: str) -> list[str]:
    """Neprázdné řádky s normalizovanými mezerami."""
    return [" ".join(x.split()) for x in text.splitlines() if x.strip()]


# ---------------------------------------------------------------------------
# Metadata

_CORE = {
    "title": "Název",
    "subject": "Předmět",
    "creator": "Autor",
    "lastModifiedBy": "Naposledy upravil(a)",
    "revision": "Revize",
    "created": "Vytvořeno",
    "modified": "Upraveno",
    "lastPrinted": "Naposledy tištěno",
    "keywords": "Klíčová slova",
    "description": "Popis",
    "category": "Kategorie",
}
_APP = {
    "Company": "Organizace",
    "Manager": "Správce",
    "Application": "Aplikace",
    "Template": "Šablona",
    "TotalTime": "Doba úprav (min)",
}
_PDF = {
    "Author": "Autor",
    "Title": "Název",
    "Subject": "Předmět",
    "Creator": "Vytvořeno v",
    "Producer": "Převod do PDF",
    "CreationDate": "Vytvořeno",
    "ModDate": "Upraveno",
}
_OLE = {
    "author": "Autor",
    "last_saved_by": "Naposledy upravil(a)",
    "company": "Organizace",
    "manager": "Správce",
    "template": "Šablona",
    "title": "Název",
    "subject": "Předmět",
    "creating_application": "Aplikace",
    "revision_number": "Revize",
    "create_time": "Vytvořeno",
    "last_saved_time": "Upraveno",
}
PATH_RE = re.compile(r"(?:[A-Za-z]:\\[^\"<>|]{3,160}|\\\\[^\"<>|\\]{2,80}\\[^\"<>|]{1,120}|file:///[^\"<> ]{3,160})")


def _xml_props(raw: bytes) -> dict[str, str]:
    out = {}
    root = etree.fromstring(raw)
    for el in root:
        name = etree.QName(el).localname
        if len(el):  # custom.xml: <property name="…"><vt:lpwstr>…</vt:lpwstr></property>
            out[el.get("name") or name] = (el[0].text or "").strip()
        elif el.text and el.text.strip():
            out[name] = el.text.strip()
    return out


def _clean(v) -> str:
    if isinstance(v, bytes):
        v = v.decode("cp1250", "replace")
    s = " ".join(str(v).replace("\x00", "").split())
    return s[:300]


def docx_meta(raw: bytes) -> list[list[str]]:
    z = zipfile.ZipFile(io.BytesIO(raw))
    names = set(z.namelist())
    out: list[list[str]] = []
    if "docProps/core.xml" in names:
        core = _xml_props(z.read("docProps/core.xml"))
        out += [[label, core[k]] for k, label in _CORE.items() if core.get(k)]
    if "docProps/app.xml" in names:
        app = _xml_props(z.read("docProps/app.xml"))
        out += [[label, app[k]] for k, label in _APP.items() if app.get(k) and not (k == "TotalTime" and app[k] == "0")]
    if "docProps/custom.xml" in names:
        for k, v in _xml_props(z.read("docProps/custom.xml")).items():
            if v and not re.fullmatch(r"(?i)contenttypeid|_?MarkAsFinal", k):
                out.append([f"Vlastní pole „{k}“", v])
    doc = z.read("word/document.xml").decode("utf-8", "replace") if "word/document.xml" in names else ""
    zmeny = sorted(set(re.findall(r'<w:(?:ins|del)\b[^>]*w:author="([^"]*)"', doc)))
    if zmeny:
        out.append(["Sledované změny – autoři", ", ".join(html.unescape(x) for x in zmeny)])
    if "word/comments.xml" in names:
        kom = sorted(set(re.findall(r'w:author="([^"]*)"', z.read("word/comments.xml").decode("utf-8", "replace"))))
        if kom:
            out.append(["Komentáře – autoři", ", ".join(html.unescape(x) for x in kom)])
    if "word/_rels/settings.xml.rels" in names:
        for t in re.findall(r'Target="([^"]+)"', z.read("word/_rels/settings.xml.rels").decode("utf-8", "replace")):
            out.append(["Připojená šablona", html.unescape(t)])
    xml_all = "".join(z.read(n).decode("utf-8", "replace") for n in names if n.endswith((".xml", ".rels")))
    paths = sorted(set(html.unescape(p) for p in PATH_RE.findall(xml_all)))[:5]
    if paths:
        out.append(["Cesty k souborům", "; ".join(paths)])
    return [[a, _clean(b)] for a, b in out]


def pdf_meta(raw: bytes) -> list[list[str]]:
    from pypdf import PdfReader

    info = PdfReader(io.BytesIO(raw)).metadata or {}
    out = []
    for k, label in _PDF.items():
        v = info.get("/" + k)
        if v:
            v = str(v)
            m = re.match(r"D:(\d{4})(\d{2})(\d{2})(\d{2})?(\d{2})?", v)
            if m:
                v = f"{m[1]}-{m[2]}-{m[3]}" + (f" {m[4]}:{m[5] or '00'}" if m[4] else "")
            out.append([label, _clean(v)])
    return out


def doc_meta(raw: bytes) -> list[list[str]]:
    import olefile

    md = olefile.OleFileIO(io.BytesIO(raw)).get_metadata()
    out = []
    for k, label in _OLE.items():
        v = getattr(md, k, None)
        if v not in (None, b"", "", 0):
            out.append([label, _clean(v)])
    return out


def metadata(raw: bytes) -> list[list[str]]:
    """Seznam dvojic [popisek, hodnota]; prázdný seznam = soubor metadata nemá nebo nejdou přečíst."""
    k = kind(raw)
    try:
        if k == "docx":
            return docx_meta(raw)
        if k == "pdf":
            return pdf_meta(raw)
        if k == "doc":
            return doc_meta(raw)
    except Exception as exc:
        log.warning("Metadata souboru nelze přečíst (%s): %s", k, exc)
    return []


# ---------------------------------------------------------------------------
# Upozornění na organizaci mimo Sněmovnu

# Ministerstva a úřady (zkratky jako samostatná slova)
URAD_RE = re.compile(
    r"(?i)ministerstv|úřad|urad vlady|\bvlád|státní|statni|agentur|inspekc|kraj(ský|ského)? úřad|magistrát|"
    r"česká národní banka|\bČNB\b|\bČSSZ\b|\bGFŘ\b|finanční správ|celní správ|policie|ředitelství"
)
URAD_ZKRATKY_RE = re.compile(
    r"(?<![\w])(MF|MFČR|MF ČR|MV|MVČR|MV ČR|MPSV|MZe|MZE|MMR|MPO|MŽP|MZP|MŠMT|MSMT|MZd|MZD|MZČR|MO|MZV|MK|MSp|MSP|MD|"
    r"ÚVČR|ÚV ČR|UVCR|ÚOOÚ|ČTÚ|ERÚ|ÚOHS|NKÚ|ČSÚ)(?![\w])"
)
FIRMA_RE = re.compile(
    r"(?i)s\.\s?r\.\s?o\.|\bspol\.|\ba\.\s?s\.|\bk\.\s?s\.|\bv\.\s?o\.\s?s\.|\bse\b(?=\s*$)|advokát|\blegal\b|\blaw\b|"
    r"attorneys|partners|consult|\bgroup\b|\bholding\b|\bgmbh\b|\bltd\b|\binc\b|\bllp\b|\bs\.r\.o\b|ARROWS|"
    r"svaz|asociace|komora|\bz\.\s?s\.|\bo\.\s?p\.\s?s\.|nadace"
)
SNEMOVNA_RE = re.compile(r"(?i)poslaneck|sněmovn|snemovn|\bpsp\b|parlament")
# u vládních návrhů jsou ministerstvo a Úřad vlády očekávané (autor 10. 12. 2026: upozorňovat jen na jiné organizace)
MINISTERSTVO_RE = re.compile(
    r"(?i)ministerstv|úřad vlády|urad vlady|(?<![\w])(MF|MFČR|MF ČR|MV|MVČR|MV ČR|MPSV|MZe|MMR|MPO|MŽP|MZP|MŠMT|MSMT|"
    r"MZd|MZČR|MO|MZV|MK|MSp|MD|ÚVČR|ÚV ČR|UVCR|ÚV)(?![\w])"
)


def mimo_snemovnu(meta: list[list[str]], vladni: bool = False) -> list[list[str]]:
    """Pole metadat s organizací mimo Sněmovnu: [[popisek, hodnota, druh]] (druh: úřad / firma či organizace).
    U vládních návrhů se ministerstva vynechávají."""
    out = []
    for label, value in meta:
        if label not in ("Organizace", "Správce", "Autor", "Naposledy upravil(a)") and not label.startswith("Vlastní pole"):
            continue
        v = value
        if label in ("Autor", "Naposledy upravil(a)"):
            # u jména se příslušnost poznat nedá; hodnotí se jen připojená organizace („Jméno | Firma“, „Jméno (MF)“)
            m = re.search(r"[|/,(]\s*(.+?)\)?\s*$", value)
            if not m:
                continue
            v = m.group(1)
        if SNEMOVNA_RE.search(v) or (vladni and MINISTERSTVO_RE.search(v)):
            continue
        if URAD_RE.search(v) or URAD_ZKRATKY_RE.search(v):
            out.append([label, value, "úřad"])
        elif FIRMA_RE.search(v):
            out.append([label, value, "firma či organizace"])
    return out
