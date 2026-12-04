"""Průzkum (ladicí skript, jen výpis do logu): metadata souborů pozměňovacích návrhů
(sněmovní dokumenty typu 13) a návrhů zákonů v 10. a 9. období.

Z DOCX čte docProps/core.xml (autor, naposledy upravil, revize, data), app.xml
(aplikace, organizace, správce, šablona, doba úprav), custom.xml (vlastní vlastnosti,
např. ID z DMS advokátních kanceláří), připojenou šablonu (settings.xml.rels),
autory komentářů a sledovaných změn, people.xml, počet editačních relací (rsid)
a cesty k souborům/odkazy v XML. Z PDF Info + XMP, ze starého DOC (OLE) souhrnné vlastnosti.

Použití: probe_metadata.py [počet_PN_na_období] [počet_zákonů_na_období]
"""

import io
import re
import subprocess
import sys
import time
import zipfile
from collections import Counter, defaultdict
from urllib.parse import urljoin, urlparse

subprocess.run([sys.executable, "-m", "pip", "install", "-q", "olefile", "pypdf"], check=False)

import requests
from lxml import etree, html as LH

from pipeline import config
from pipeline.fetch import decode_html
from pipeline.unl import iter_records

BASE = config.PSP_BASE
S = requests.Session()
S.headers["User-Agent"] = config.USER_AGENT
_last = 0.0
AGG = defaultdict(Counter)


def get(url, tries=4):
    global _last
    for k in range(tries):
        wait = 1.5 - (time.monotonic() - _last)
        if wait > 0:
            time.sleep(wait)
        _last = time.monotonic()
        try:
            r = S.get(url, timeout=(30, 180))
            if r.status_code == 200:
                return r
            print(f"  [{r.status_code}] {url}")
            return None
        except requests.RequestException as e:
            print(f"  [ERR {type(e).__name__}] {url} (pokus {k + 1})", flush=True)
            time.sleep(8 * (k + 1))
    return None


def section(t):
    print(f"\n{'=' * 100}\n== {t}\n{'=' * 100}", flush=True)


def files_on(url):
    r = get(url)
    if r is None:
        return []
    doc = LH.fromstring(decode_html(r.content))
    return [(urljoin(r.url, a.get("href")), " ".join(a.text_content().split())) for a in doc.iter("a")
            if a.get("href") and "orig2" in a.get("href")]


def localname(el):
    return etree.QName(el).localname


def xml_props(raw):
    out = {}
    root = etree.fromstring(raw)
    for el in root:
        if len(el):  # custom.xml: <property name="..."><vt:lpwstr>…
            out[el.get("name") or localname(el)] = (el[0].text or "").strip()
        elif el.text and el.text.strip():
            out[localname(el)] = el.text.strip()
    return out


PATH_RE = re.compile(r"(?:[A-Za-z]:\\\\?[^\"<>|]{3,120}|\\\\\\\\[^\"<>|]{3,120}|file:///[^\"<> ]{3,120}|/Users/[^\"<> ]{3,120})")


def docx_meta(raw):
    z = zipfile.ZipFile(io.BytesIO(raw))
    names = z.namelist()
    m = {}
    for part, key in (("docProps/core.xml", "core"), ("docProps/app.xml", "app"), ("docProps/custom.xml", "custom")):
        if part in names:
            try:
                m[key] = xml_props(z.read(part))
            except Exception as e:
                m[key] = {"!": str(e)}
    app = m.get("app", {})
    for k in ("HeadingPairs", "TitlesOfParts", "Lines", "Paragraphs", "Characters", "CharactersWithSpaces",
              "DocSecurity", "ScaleCrop", "LinksUpToDate", "SharedDoc", "HyperlinksChanged"):
        app.pop(k, None)
    xml_all = ""
    for n in names:
        if n.endswith((".xml", ".rels")):
            xml_all += z.read(n).decode("utf-8", "replace")
    doc = z.read("word/document.xml").decode("utf-8", "replace") if "word/document.xml" in names else ""
    m["sledovane_zmeny"] = dict(Counter(re.findall(r'<w:(?:ins|del)\b[^>]*w:author="([^"]*)"', doc)))
    if "word/comments.xml" in names:
        m["komentare"] = dict(Counter(re.findall(r'w:author="([^"]*)"', z.read("word/comments.xml").decode("utf-8", "replace"))))
    if "word/people.xml" in names:
        m["people"] = re.findall(r'w:author="([^"]*)"', z.read("word/people.xml").decode("utf-8", "replace"))
    if "word/settings.xml" in names:
        st = z.read("word/settings.xml").decode("utf-8", "replace")
        m["rsid_relaci"] = len(set(re.findall(r'<w:rsid w:val="([^"]+)"', st)))
    if "word/_rels/settings.xml.rels" in names:
        m["sablona"] = re.findall(r'Target="([^"]+)"', z.read("word/_rels/settings.xml.rels").decode("utf-8", "replace"))
    m["cesty"] = sorted(set(PATH_RE.findall(xml_all)))[:6]
    hosts = Counter(urlparse(u).hostname for u in re.findall(r'Target="(https?://[^"]+)"', xml_all))
    m["odkazy_domeny"] = dict(hosts)
    m["neobvykle_casti"] = [n for n in names if re.search(r"customXml|vbaProject|embeddings|attachedTemplate", n)][:6]
    return m


def pdf_meta(raw):
    from pypdf import PdfReader
    r = PdfReader(io.BytesIO(raw))
    info = {k.lstrip("/"): str(v)[:120] for k, v in (r.metadata or {}).items()}
    xmp = re.findall(rb"<(?:dc:creator|xmp:CreatorTool|pdf:Producer)[^>]*>(.*?)</", raw[:200000] + raw[-200000:], re.S)
    if xmp:
        info["xmp"] = [re.sub(rb"<[^>]+>", b" ", x).decode("utf-8", "replace").split()[:8] for x in xmp][:4]
    return {"pdf": info}


def doc_meta(raw):
    import olefile
    o = olefile.OleFileIO(io.BytesIO(raw))
    md = o.get_metadata()
    keep = ("author", "last_saved_by", "company", "manager", "template", "creating_application", "title",
            "subject", "revision_number", "create_time", "last_saved_time", "total_edit_time")
    return {"ole": {k: (v.decode("cp1250", "replace") if isinstance(v, bytes) else v) for k in keep
                    if (v := getattr(md, k, None)) not in (None, b"", "")}}


def meta(raw, name):
    if raw[:2] == b"PK":
        return docx_meta(raw)
    if raw[:4] == b"%PDF":
        return pdf_meta(raw)
    if raw[:4] == b"\xd0\xcf\x11\xe0":
        return doc_meta(raw)
    return {"?": raw[:8]}


def record(kind, label, m):
    core, app, custom = m.get("core", {}), m.get("app", {}), m.get("custom", {})
    ole, pdf = m.get("ole", {}), m.get("pdf", {})
    a = AGG[kind]
    a["autor:" + str(core.get("creator") or ole.get("author") or pdf.get("Author"))] += 1
    a["upravil:" + str(core.get("lastModifiedBy") or ole.get("last_saved_by"))] += 1
    a["organizace:" + str(app.get("Company") or ole.get("company"))] += 1
    a["aplikace:" + str(app.get("Application") or ole.get("creating_application") or pdf.get("Producer"))] += 1
    a["sablona:" + str(app.get("Template") or ole.get("template"))] += 1
    for k in custom:
        a["custom:" + k] += 1
    for k in m.get("sledovane_zmeny", {}):
        a["zmeny:" + k] += 1
    for k in m.get("komentare", {}):
        a["komentar:" + k] += 1
    if m.get("cesty"):
        a["ma_cesty"] += 1
    print(f"  {label}\n      {m}", flush=True)


def main(n_pn, n_law, periods="10,9"):
    r = get(f"{config.OPENDATA_BASE}/sd.zip")
    sd = list(iter_records(zipfile.ZipFile(io.BytesIO(r.content)).read("sd_dokument.unl")))
    r = get(f"{config.OPENDATA_BASE}/tisky.zip")
    tisky = list(iter_records(zipfile.ZipFile(io.BytesIO(r.content)).read("tisky.unl")))
    for obd in [int(x) for x in str(periods).split(",")]:
        org = str(obd + 164)
        section(f"Pozměňovací návrhy, {obd}. období (vzorek {n_pn}, rovnoměrně od nejnovějších)")
        pn = sorted((x for x in sd if x[1] == org and x[3] == "13"), key=lambda x: -int(x[2]))
        for x in pn[:: max(1, len(pn) // n_pn)][:n_pn]:
            fl = files_on(f"{BASE}/sqw/sd.sqw?cd={x[2]}&o={obd}")
            pick = [f for f in fl if re.search(r"\.docx?$", f[1], re.I)] or fl
            pdfs = [f for f in fl if f[1].lower().endswith(".pdf")]
            for h, name in pick[:1]:
                f = get(h)
                if f is not None and f.content[:2] == b"PK" and pdfs and "core" not in docx_meta(f.content):
                    p = get(pdfs[0][0])  # DOCX bez metadat – zkusit PDF téhož dokumentu
                    if p is not None:
                        try:
                            record(f"PN {obd} PDF", f"SD {x[2]} {pdfs[0][1]} (DOCX bez metadat)", meta(p.content, pdfs[0][1]))
                        except Exception as e:
                            print(f"  SD {x[2]} PDF: !! {e}")
                if f is not None:
                    try:
                        record(f"PN {obd}", f"SD {x[2]} tisk {x[6]} osoba {x[7]} {name} {len(f.content)} B", meta(f.content, name))
                    except Exception as e:
                        print(f"  SD {x[2]} {name}: !! {type(e).__name__}: {e}")
        for druh, nazev in (("2", "poslanecké/nevládní"), ("1", "vládní")):
            section(f"Návrhy zákonů {nazev}, {obd}. období (vzorek {n_law})")
            laws = sorted((t for t in tisky if t[7] == org and t[1] == druh), key=lambda t: -int(t[3]))
            for t in laws[:: max(1, len(laws) // n_law)][:n_law]:
                fl = files_on(f"{BASE}/sqw/text/tiskt.sqw?O={obd}&CT={t[3]}&CT1=0")
                pick = [f for f in fl if re.search(r"\.docx?$", f[1], re.I) and not re.search(r"\d[a-z]\d\.", f[1])] or \
                       [f for f in fl if f[1].lower().endswith(".pdf") and f[1] != "Celý sněmovní tisk"]
                for h, name in pick[:1]:
                    f = get(h)
                    if f is not None:
                        try:
                            record(f"zákon {nazev} {obd}", f"tisk {t[3]} {t[9]!r} {t[10][:50]!r} {name} {len(f.content)} B",
                                   meta(f.content, name))
                        except Exception as e:
                            print(f"  tisk {t[3]} {name}: !! {type(e).__name__}: {e}")
    section("Souhrn (počty hodnot ve vzorku)")
    for kind, c in AGG.items():
        print(f"\n--- {kind}")
        for k, v in sorted(c.items(), key=lambda kv: (kv[0].split(":")[0], -kv[1])):
            print(f"    {v:3}  {k[:150]}")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(*([int(x) for x in a[:2]] + [30, 10][len(a[:2]):]), *(a[2:3] or ["10,9"]))
    print("\n===== KONEC")
