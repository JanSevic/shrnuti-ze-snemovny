"""Snímky obrazovky hotového webu z nočního běhu (pro schválení autorem).

Použití (v CI přes diag.yml, potřebuje GH_TOKEN):
    python scripts/nahledy.py ID_BĚHU [OSOBA] [HLEDANÝ_VÝRAZ…]

Stáhne artefakt „site“ z běhu ID_BĚHU, spustí místní server a vyfotí sekci Návrhy zákonů,
návrhy osoby (výchozí 6524 = V. Rakušan) a vyhledávání na počítači i na telefonu.
Snímky (JPEG) vypíše do logu jako base64 mezi značkami ===== SNÍMEK jméno / ===== KONEC SNÍMKU,
protože artefakty z prostředí agenta nejdou stáhnout.
"""

from __future__ import annotations

import base64
import functools
import http.server
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

beh = sys.argv[1]
osoba = sys.argv[2] if len(sys.argv) > 2 else "6524"
dotaz = " ".join(sys.argv[3:]) or "rejstřík trestů"

dist = Path(tempfile.mkdtemp()) / "dist"
subprocess.run(["gh", "run", "download", beh, "-n", "site", "-D", str(dist)], check=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "playwright"], check=True)
subprocess.run([sys.executable, "-m", "playwright", "install", "--with-deps", "chromium"], check=True,
               stdout=subprocess.DEVNULL)

from playwright.sync_api import sync_playwright  # noqa: E402

handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(dist))
handler.log_message = lambda *a, **k: None
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_address[1]}/index.html"

STRANKY = [
    ("zakony-10", "#/10/zakony", None),
    ("zakony-10-tisk", "#/10/zakony?t=216", None),
    ("zakony-9", "#/9/zakony", None),
    ("osoba-navrhy", f"#/10/o/{osoba}/navrhy", None),
    ("hledat", "#/10/hledat", dotaz),
]


def vypis(jmeno: str, data: bytes) -> None:
    b = base64.b64encode(data).decode()
    print(f"===== SNÍMEK {jmeno} ({len(data)} B)")
    for i in range(0, len(b), 4000):
        print(b[i:i + 4000])
    print("===== KONEC SNÍMKU", flush=True)


def fotit(page, jmeno: str, hash_: str, q: str | None, max_vyska: int) -> None:
    page.goto(base + hash_)
    page.wait_for_load_state("networkidle")
    if q:
        page.fill("#q", q)
        page.press("#q", "Enter")
        page.wait_for_timeout(3000)
        page.wait_for_load_state("networkidle")
    page.wait_for_timeout(800)
    vyska = min(page.evaluate("document.documentElement.scrollHeight"), max_vyska)
    w = page.viewport_size["width"]
    vypis(jmeno, page.screenshot(type="jpeg", quality=72, clip={"x": 0, "y": 0, "width": w, "height": vyska},
                                 full_page=True))


with sync_playwright() as p:
    b = p.chromium.launch()
    chyby = []
    pc = b.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=2)
    pc.on("pageerror", lambda e: chyby.append(str(e)))
    for jmeno, h, q in STRANKY:
        fotit(pc, f"pc-{jmeno}", h, q, 2200)
    tel = b.new_context(**p.devices["iPhone 13"]).new_page()
    tel.on("pageerror", lambda e: chyby.append(str(e)))
    for jmeno, h, q in STRANKY:
        if jmeno in ("zakony-10", "osoba-navrhy", "hledat"):
            fotit(tel, f"tel-{jmeno}", h, q, 2400)
    print("Chyby JavaScriptu:", chyby or "žádné")
    b.close()
srv.shutdown()
print("===== HOTOVO")
