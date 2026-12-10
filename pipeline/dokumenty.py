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


def text_of(raw: bytes) -> str | None:
    """Text dokumentu, nebo None (neznámý formát, starý DOC bez převodu, poškozený soubor)."""
    k = kind(raw)
    try:
        if k == "docx":
            return docx_text(raw)
        if k == "pdf":
            return pdf_text(raw)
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
