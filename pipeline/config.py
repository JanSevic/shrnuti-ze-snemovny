"""Konfigurace pipeline. Hodnoty lze přepsat proměnnými prostředí."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Základní adresa psp.cz. Pro testy lze nasměrovat na lokální server.
PSP_BASE = os.environ.get("PSP_BASE", "https://www.psp.cz").rstrip("/")
OPENDATA_BASE = f"{PSP_BASE}/eknih/cdrom/opendata"

# Lokální adresáře
CACHE_DIR = Path(os.environ.get("PSP_CACHE_DIR", ROOT / "cache"))
STATE_DIR = Path(os.environ.get("PSP_STATE_DIR", ROOT / "state"))
DIST_DIR = Path(os.environ.get("PSP_DIST_DIR", ROOT / "dist"))

# Od kterého roku začátku volebního období se zpracovávají projevy
# (plné texty, shrnutí, fulltext). Hlasování se zpracovávají vždy všechna.
SPEECHES_FROM_YEAR = int(os.environ.get("SPEECHES_FROM_YEAR", "2017"))

# Slušnost vůči psp.cz: pauza mezi požadavky (s)
REQUEST_DELAY = float(os.environ.get("PSP_REQUEST_DELAY", "0.3"))
HTTP_TIMEOUT = float(os.environ.get("PSP_HTTP_TIMEOUT", "90"))  # čtení odpovědi (s)
CONNECT_TIMEOUT = float(os.environ.get("PSP_CONNECT_TIMEOUT", "20"))  # navázání spojení (s)
# Přizpůsobení pauzy: když psp.cz odmítá spojení, neodpovídá nebo vrací 429/5xx,
# pauza mezi požadavky se zdvojnásobí (nejvýš MAX_DELAY); po BACKOFF_RECOVER
# úspěšných požadavcích v řadě se zase zkrátí na polovinu (nejméně REQUEST_DELAY).
MAX_DELAY = float(os.environ.get("PSP_MAX_DELAY", "30"))
BACKOFF_RECOVER = int(os.environ.get("PSP_BACKOFF_RECOVER", "20"))
# Výpadek („jistič“): po OUTAGE_FAILS síťových chybách za sebou se přestane na psp.cz
# chodit – co je v cache, vezme se z cache, zbytek se dotáhne příště. Jednou za
# OUTAGE_PROBE_MINUTES se zkusí jeden požadavek, jestli už server zase odpovídá.
OUTAGE_FAILS = int(os.environ.get("PSP_OUTAGE_FAILS", "8"))
OUTAGE_PROBE_MINUTES = float(os.environ.get("PSP_OUTAGE_PROBE_MINUTES", "10"))
USER_AGENT = os.environ.get(
    "PSP_USER_AGENT",
    "Shrnuti ze Snemovny (https://github.com/JanSevic/shrnuti-ze-snemovny; nocni zpracovani otevrenych dat)",
)

# Opakované stahování. psp.cz nepodporuje podmíněné požadavky (vždy vrací celý
# soubor), proto se o novém stažení souboru z cache rozhoduje podle stáří dat:
# - ZIPy stenoprotokolů a hlasování uzavřených období se z cache znovu nestahují,
#   kromě týdenní kontroly (REFRESH_WEEKDAY) kvůli případným opravám;
# - ZIP schůze aktuálního období se stahuje znovu, pokud schůze skončila před
#   méně než ZIP_RECHECK_DAYS dny;
# - jednotlivá stránka se stahuje znovu, pokud je mladší než PAGE_RECHECK_DAYS dní;
# - v každém případě se znovu nestahuje ZIP ani stránka, kterou máme v cache
#   staženou před méně než MIN_REFETCH_DAYS dny (kontrola nejvýš jednou za týden).
#   Netýká se tabulek otevřených dat (hlasování, schůze, steno) – ty se kvůli
#   novým hlasováním kontrolují každou noc.
MIN_REFETCH_DAYS = float(os.environ.get("PSP_MIN_REFETCH_DAYS", "7"))
ZIP_RECHECK_DAYS = int(os.environ.get("PSP_ZIP_RECHECK_DAYS", "60"))
PAGE_RECHECK_DAYS = int(os.environ.get("PSP_PAGE_RECHECK_DAYS", "14"))
REFRESH_WEEKDAY = int(os.environ.get("PSP_REFRESH_WEEKDAY", "6"))  # 0 = pondělí, 6 = neděle, -1 = nikdy
# Časový rozpočet stahování: po jeho vyčerpání se už nestahuje nic nového, zpracuje se
# to, co je v cache, a zbytek se dotáhne při dalším běhu.
FETCH_BUDGET_MINUTES = float(os.environ.get("PSP_FETCH_BUDGET_MINUTES", "180"))
# Souběžné požadavky při stahování jednotlivých stránek
FETCH_WORKERS = int(os.environ.get("PSP_FETCH_WORKERS", "2"))

SITE_SIZE_LIMIT_MB = int(os.environ.get("SITE_SIZE_LIMIT_MB", "950"))

# Shrnutí
SUMMARY_MODEL = os.environ.get("SUMMARY_MODEL", "sonnet")
# Pojistka počtu volání za běh. Hlavní brzdou je čerpání limitu předplatného (SUMMARY_*_MAX níže).
SUMMARY_MAX_CALLS = int(os.environ.get("SUMMARY_MAX_CALLS", "1000"))
SUMMARY_MAX_MINUTES = float(os.environ.get("SUMMARY_MAX_MINUTES", "180"))
# souběžné shrnování (workflow „Jen shrnutí“): „i/N“ = tato úloha zpracuje jen i-tou z N částí fronty
# (projevy po bodech, návrhy po tiscích); prázdné = celá fronta
SUMMARY_SHARD = os.environ.get("SUMMARY_SHARD", "").strip()
SUMMARY_BATCH_WORDS = int(os.environ.get("SUMMARY_BATCH_WORDS", "12000"))
SUMMARY_BATCH_GROUPS = int(os.environ.get("SUMMARY_BATCH_GROUPS", "8"))
SUMMARY_GROUP_MAX_WORDS = int(os.environ.get("SUMMARY_GROUP_MAX_WORDS", "60000"))
SUMMARY_MIN_WORDS = int(os.environ.get("SUMMARY_MIN_WORDS", "25"))
# Shrnovat jen uzavřené schůze: psp.cz k nim už zveřejnilo `rec` (osoby a body)
# a od posledního dne schůze uplynulo aspoň tolik dní (psp.cz data doplňuje se zpožděním).
SUMMARY_MIN_AGE_DAYS = int(os.environ.get("SUMMARY_MIN_AGE_DAYS", "14"))
SUMMARY_PROMPT_VERSION = "v5"  # v5: citace jako přímá řeč, aby seděla gramatika
# Úsilí (claude --effort): výchozí, a vyšší pro důležitá jednání (viz summarize.effort_for)
# Rozhodnutí autora 13. 11. 2026: Sonnet high pro všechna jednání. Rozlišení podle důležitosti
# (SUMMARY_EFFORT_HIGH, effort_for) zůstává pro případ, že se výchozí úsilí zase sníží.
SUMMARY_EFFORT = os.environ.get("SUMMARY_EFFORT", "high")
SUMMARY_EFFORT_HIGH = os.environ.get("SUMMARY_EFFORT_HIGH", "high")
SUMMARY_HIGH_WORDS = int(os.environ.get("SUMMARY_HIGH_WORDS", "3000"))  # dlouhá skupina
SUMMARY_HIGH_SPEAKERS = int(os.environ.get("SUMMARY_HIGH_SPEAKERS", "50"))  # řečníků k bodu
SUMMARY_HIGH_HEAT = int(os.environ.get("SUMMARY_HIGH_HEAT", "3"))  # poznámek o vyhrocení

# Přehled návrhů osob: návrhy zákonů a písemné pozměňovací návrhy (rozhodnutí autora 10. 12. 2026)
NAVRHY_PERIODS = {int(x) for x in os.environ.get("NAVRHY_PERIODS", "9,10").split(",") if x.strip()}
# Vlastní časový rozpočet stahování souborů návrhů (min); co se nestihne, dotáhne se příště
NAVRHY_FETCH_MINUTES = float(os.environ.get("NAVRHY_FETCH_MINUTES", "60"))
NAVRHY_MODEL = os.environ.get("NAVRHY_MODEL", "opus")
NAVRHY_EFFORT = os.environ.get("NAVRHY_EFFORT", "high")
NAVRHY_PROMPT_VERSION = "n4"  # n4: text návrhu zákona v systémovém promptu (zatím nic neshrnuto)
# celý návrh do jednoho volání (asi 800 tis. tokenů, kontextové okno modelu je 1 mil.); delší návrhy
# se shrnují po dílech (autor 10. 12. 2026)
NAVRHY_MAX_SLOV = int(os.environ.get("NAVRHY_MAX_SLOV", "250000"))
NAVRHY_DIL_SLOV = int(os.environ.get("NAVRHY_DIL_SLOV", "120000"))  # jeden díl obřího návrhu
NAVRHY_USNESENI_MAX_SLOV = int(os.environ.get("NAVRHY_USNESENI_MAX_SLOV", "40000"))  # usnesení výborů v kontextu PN
NAVRHY_PN_DAVKA_SLOV = int(os.environ.get("NAVRHY_PN_DAVKA_SLOV", "12000"))  # text PN v jedné dávce
NAVRHY_PN_DAVKA_POCET = int(os.environ.get("NAVRHY_PN_DAVKA_POCET", "8"))

# Čerpání limitu předplatného (podle událostí rate_limit_event z Claude CLI, 0–1):
# - pětihodinový limit smí noční běh vyčerpat celý (SUMMARY_FIVE_HOUR_MAX);
# - týdenní: shrnutí smí za týdenní okno spotřebovat SUMMARY_WEEK_SHARE, rozložené
#   rovnoměrně po dnech (každou noc strop podíl × uplynulá část okna včetně této noci);
#   posledních SUMMARY_AGGRESSIVE_HOURS hodin před koncem okna se čerpá až do
#   SUMMARY_SEVEN_DAY_MAX celkového týdenního čerpání.
SUMMARY_FIVE_HOUR_MAX = float(os.environ.get("SUMMARY_FIVE_HOUR_MAX", "1.0"))
SUMMARY_SEVEN_DAY_MAX = float(os.environ.get("SUMMARY_SEVEN_DAY_MAX", "1.0"))
SUMMARY_WEEK_SHARE = float(os.environ.get("SUMMARY_WEEK_SHARE", "0.5"))
SUMMARY_AGGRESSIVE_HOURS = float(os.environ.get("SUMMARY_AGGRESSIVE_HOURS", "48"))
