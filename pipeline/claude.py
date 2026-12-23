"""Volání Claude Code CLI, hlídání limitu předplatného a společná fronta shrnutí.

Claude CLI s `--output-format stream-json --verbose` vypisuje po řádcích události;
`rate_limit_event` nese čerpání předplatného: `unifiedWindows.five_hour` a `seven_day`
s `utilization` (0–1, po 1 %), `resetsAt` (unixový čas konce okna) a `status`.

Rozpočet (rozhodnutí autora 10. 12. 2026):
- pětihodinový limit smí noční běh vyčerpat celý;
- týdenní limit: shrnutí smí na začátku týdenního okna spotřebovat jen tolik, aby za celý
  týden vzala SUMMARY_WEEK_SHARE (50 %), rozloženo po dnech; poslední dvě noci před koncem
  okna se čerpá agresivně až do 100 % (zbytek limitu by propadl);
- podíl shrnutí se počítá z přírůstků `seven_day.utilization` během běhů a ukládá se
  v state/limit.json (spolu s koncem okna, ke kterému patří).

Fronta: projevy i návrhy se zpracovávají od nejnovějších (podle data); při stejném datu
dostane přednost ta fronta, která v tomto běhu zatím spotřebovala méně limitu – tedy 50 : 50.
Spotřeba volání = přírůstek `five_hour.utilization` oproti poslední známé hodnotě (po 1 %,
takže jednotlivá volání často ukážou 0 a některá 1–2 %; součet přírůstků ale přesně odpovídá
celkové spotřebě, takže se rozdělení v průměru vyrovná). `rate_limit_event` hlásí stav na
začátku volání, bez jeho vlastní spotřeby (ověřeno 12. 12. 2026: volání se 787 tis. tokeny
ukázalo +0 %, jeho cena se objevila až u dalšího), proto se přírůstek připíše frontě
PŘEDCHOZÍHO volání a na konci běhu se stav zjistí ještě jedním krátkým voláním.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import shutil
import subprocess
import tempfile
import time
from collections import defaultdict
from pathlib import Path
from typing import Protocol

from . import config

log = logging.getLogger(__name__)

WEEK = 7 * 86400


class StopSummaries(Exception):
    """Vyčerpaný limit předplatného nebo neopravitelná chyba – ukončit běh.
    `jen_model`: chyba se týká jen modelu tohoto volání (model není dostupný, limit jen pro ten
    model) – skončí jen fronta, která ho používá, ostatní pokračují."""

    def __init__(self, msg: str, jen_model: bool = False):
        super().__init__(msg)
        self.jen_model = jen_model


# ---------------------------------------------------------------------------
# Limit předplatného


class Limit:
    def __init__(self, path: Path | None = None, now=time.time):
        self.path = path or config.STATE_DIR / "limit.json"
        self.now = now
        self.state: dict = {}
        if self.path.exists():
            try:
                self.state = json.loads(self.path.read_text("utf-8"))
            except (OSError, ValueError):
                self.state = {}
        self.five: float | None = None
        self.seven: float | None = None
        self.reset7: float | None = None
        self.blocked: str | None = None
        self._last7: float | None = None
        self.run_start7: float | None = None
        self._reset5: float | None = None
        self.spotreba = 0.0  # součet přírůstků pětihodinového limitu v tomto běhu (0–1 na okno)
        self.podle_front: dict[str, float] = defaultdict(float)  # z toho podle front
        self.kdo: str | None = None  # fronta, která právě volá (nastavuje run)
        self._predchozi: str | None = None  # fronta předchozího volání
        self._komu: str | None = None  # komu patří přírůstek hlášený v tomto volání
        self._volani = False  # zacatek_volani() se používá (jinak přírůstek patří frontě `kdo`)
        self.pocet_volani = 0  # volání Claude v tomto běhu (kvůli kontrole, že CLI hlásí stav limitu)

    def zacatek_volani(self) -> None:
        """Volá se před každým voláním Claude: přírůstek hlášený v něm patří předchozímu volání."""
        self._volani = True
        self.pocet_volani += 1
        self._komu, self._predchozi = self._predchozi, self.kdo

    @property
    def automat(self) -> float:
        """Podíl týdenního limitu, který v aktuálním okně spotřebovala shrnutí (0–1)."""
        return float(self.state.get("automat") or 0.0)

    def observe(self, info: dict) -> None:
        """Zpracuje `rate_limit_info` z události rate_limit_event."""
        wins = info.get("unifiedWindows") or {}
        five, seven = wins.get("five_hour") or {}, wins.get("seven_day") or {}
        for w in (five, seven):
            st = w.get("status")
            if st and st not in ("allowed", "allowed_warning"):
                self.blocked = st
        if info.get("status") == "rejected":
            self.blocked = "rejected"
        if five.get("utilization") is not None:
            u5 = float(five["utilization"])
            reset5 = float(five["resetsAt"]) if five.get("resetsAt") else None
            if self.five is not None:  # první hodnota v běhu je výchozí stav, ne spotřeba
                nove_okno = reset5 is not None and self._reset5 is not None and abs(reset5 - self._reset5) > 600
                d = u5 if nove_okno else max(0.0, u5 - self.five)
                self.spotreba = round(self.spotreba + d, 4)
                komu = self._komu if self._volani else self.kdo
                if komu and d:
                    self.podle_front[komu] = round(self.podle_front[komu] + d, 4)
            self.five, self._reset5 = u5, reset5 or self._reset5
        if seven.get("utilization") is None:
            return
        u7 = float(seven["utilization"])
        reset = seven.get("resetsAt")
        if reset:
            reset = float(reset)
            okno = self.state.get("okno")
            if okno is None or abs(reset - float(okno)) > 6 * 3600:  # nové týdenní okno
                self.state = {"okno": reset, "automat": 0.0}
                self._last7 = None
            self.reset7 = reset
        if self._last7 is not None and u7 > self._last7:
            self.state["automat"] = round(self.automat + (u7 - self._last7), 4)
        if self.run_start7 is None:
            self.run_start7 = u7
        self._last7 = u7
        self.seven = u7

    def _konec_okna(self) -> float | None:
        """Konec týdenního okna: z rate_limit_event, před prvním voláním běhu z limit.json (jinak by
        první volání proběhlo, i když je týdenní podíl už vyčerpaný – autor 13. 12. 2026)."""
        if self.reset7 is not None:
            return self.reset7
        okno = self.state.get("okno")
        return float(okno) if okno is not None and float(okno) > self.now() else None

    def cap(self) -> float | None:
        """Povolený podíl shrnutí v týdenním okně pro tuto noc; None = čerpat až do limitu."""
        reset = self._konec_okna()
        if reset is None:
            return None
        left_h = (reset - self.now()) / 3600
        if left_h <= config.SUMMARY_AGGRESSIVE_HOURS:
            return None
        elapsed_days = max(0.0, 7 - left_h / 24)
        return config.SUMMARY_WEEK_SHARE * min(1.0, (elapsed_days + 1) / 7)

    def stop_reason(self) -> str | None:
        if self.pocet_volani and self.seven is None:
            # CLI (instaluje se nejnovější) nehlásí stav limitu – bez něj nejde hlídat týdenní podíl
            return "Claude CLI nehlásí stav týdenního limitu (rate_limit_event) – ukončeno pro jistotu"
        if self.blocked:
            return f"limit předplatného odmítl další volání ({self.blocked})"
        if self.five is not None and self.five >= config.SUMMARY_FIVE_HOUR_MAX:
            return f"vyčerpán pětihodinový limit ({self.five:.0%})"
        if self.seven is not None and self.seven >= config.SUMMARY_SEVEN_DAY_MAX:
            return f"vyčerpán týdenní limit ({self.seven:.0%})"
        c = self.cap()
        if c is not None and self.automat >= c:
            return f"týdenní podíl shrnutí na tuto noc vyčerpán ({self.automat:.0%} z povolených {c:.0%})"
        return None

    def summary(self) -> dict:
        c = self.cap()
        return {
            "pet_hodin": self.five,
            "tyden": self.seven,
            "tyden_na_zacatku_behu": self.run_start7,
            "tyden_shrnuti": self.automat,
            "tyden_strop_shrnuti": None if c is None else round(c, 3),
            "konec_okna": self._konec_okna(),
        }

    def save(self) -> None:
        if not self.state:
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.state), "utf-8")


# ---------------------------------------------------------------------------
# Volání CLI


USAGE: dict = defaultdict(float)
_TOOLS_ARGS: list[str] | None = None
LIMIT: Limit | None = None  # nastaví run(); volání mimo frontu limit jen nesledují
_POSLEDNI_MODEL: str | None = None  # model posledního volání (pro zjištění stavu limitu po běhu)


def call(prompt: str, system: str, model: str, effort: str | None = None) -> str:
    """Jedno volání Claude; vrací text odpovědi (spotřebu limitu zaznamená LIMIT)."""
    global _TOOLS_ARGS, _POSLEDNI_MODEL
    _POSLEDNI_MODEL = model
    exe = shutil.which("claude")
    if not exe:
        raise StopSummaries("Příkaz `claude` není nainstalovaný (npm i -g @anthropic-ai/claude-code)")
    base = [exe, "-p", "--output-format", "stream-json", "--verbose", "--model", model, "--max-turns", "1",
            "--system-prompt-file", "system.txt"] + (["--effort", effort] if effort else [])
    # systémový prompt ze souboru: u PN obsahuje celý tisk (až ~1,7 MB), to se do argumentu příkazu nevejde
    variants = [_TOOLS_ARGS] if _TOOLS_ARGS is not None else [
        ["--tools", ""],
        ["--disallowedTools", "Bash,Edit,Write,Read,Glob,Grep,WebFetch,WebSearch,NotebookEdit,Task,TodoWrite"],
    ]
    if LIMIT is not None:
        LIMIT.zacatek_volani()
    last_err = ""
    for extra in variants:
        with tempfile.TemporaryDirectory() as cwd:  # prázdný adresář – žádný CLAUDE.md, jen systémový prompt
            Path(cwd, "system.txt").write_text(system, encoding="utf-8")
            try:
                proc = subprocess.run(base + extra, input=prompt, capture_output=True, text=True, timeout=1800, cwd=cwd)
            except subprocess.TimeoutExpired as exc:
                # zaseknuté volání = chyba této úlohy, ne důvod ukončit celý běh
                raise RuntimeError("Claude neodpověděl do 30 minut") from exc
        out, err = proc.stdout, proc.stderr.strip()
        if proc.returncode != 0 and re.search(r"unknown option|unknown argument|error: option", err, re.I):
            last_err = err
            continue
        _TOOLS_ARGS = extra
        payload = None
        for line in out.splitlines():
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if ev.get("type") == "rate_limit_event" and LIMIT is not None:
                LIMIT.observe(ev.get("rate_limit_info") or {})
            elif ev.get("type") == "result":
                payload = ev
        if payload is None:
            # bez události result (pád CLI): zpráva jen ze stderr a z řádků, které nejsou události
            # stream-json – ty obsahují i rate_limit_event a slovo „rate limit“ by mylně ukončilo běh
            ostatni = "\n".join(l for l in out.splitlines() if l.strip() and not l.lstrip().startswith("{"))
            payload = {"is_error": True, "result": (err or ostatni.strip()[-500:]
                                                    or f"Claude CLI skončilo bez výsledku (kód {proc.returncode})")}
        result = str(payload.get("result") or "")
        for k in ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"):
            USAGE[k] += int((payload.get("usage") or {}).get(k) or 0)
        if payload.get("is_error") or proc.returncode != 0:
            msg = result or err
            # 401/403 = token, 404 = model není dostupný, 429 = limit – další volání nemají smysl
            if payload.get("api_error_status") in (401, 403, 404, 429) or re.search(
                r"usage limit|limit reached|reached your .{0,40}limit|rate.?limit|quota|overloaded|credit balance|authenticat|log ?in|invalid.*(token|api key)|oauth",
                msg, re.I,
            ):
                # model není dostupný (404) nebo limit jmenuje model (zvláštní limit pro Opus apod.)
                jen_model = payload.get("api_error_status") == 404 or bool(
                    re.search(r"\b(opus|sonnet|haiku|model)\b", msg, re.I)
                    and not re.search(r"authenticat|log ?in|token|api key|oauth|credit", msg, re.I))
                raise StopSummaries(f"Claude odmítl požadavek: {msg[:300]}", jen_model)
            raise RuntimeError(f"Claude vrátil chybu: {msg[:300]}")
        return result
    raise StopSummaries(f"Nepodařilo se spustit Claude CLI: {last_err[:300]}")


def v_casti(klic: str) -> bool:
    """Patří úloha s tímto klíčem do části fronty této úlohy (SUMMARY_SHARD „i/N“)? Stálé rozdělení
    podle hashe klíče, aby souběžné úlohy nikdy neshrnovaly totéž."""
    if not config.SUMMARY_SHARD:
        return True
    i, n = (int(x) for x in config.SUMMARY_SHARD.split("/"))
    return int(hashlib.sha1(klic.encode("utf-8")).hexdigest(), 16) % n == i


def parse_json(text: str):
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < 0:
        raise ValueError("Odpověď neobsahuje JSON")
    return json.loads(text[start: end + 1])


# ---------------------------------------------------------------------------
# Společná fronta


class Fronta(Protocol):
    nazev: str
    stats: dict

    def hlava(self) -> str | None:
        """Datum (ISO) další úlohy; None = fronta je prázdná."""

    def krok(self) -> None:
        """Provede jednu úlohu (jedno nebo několik volání Claude)."""

    def uloz(self) -> None:
        """Uloží hotová shrnutí."""

    # volitelně: def navazuje(self) -> bool – další úloha má přijít hned (stejný začátek promptu
    # v cache); run() ji pak dá přednost před střídáním front


def _stav_po_behu(limit: Limit, calls: int) -> None:
    """Krátké volání jen kvůli stavu limitu: rate_limit_event hlásí stav na začátku volání, bez
    spotřeby posledního volání běhu – ta by jinak chyběla v podílu front i v týdenním podílu shrnutí."""
    if not calls or limit.five is None or limit.blocked:
        return
    limit.kdo = None
    try:
        # týmž modelem jako poslední volání, ať se čte stejné okno limitu
        call("Odpověz jen slovem OK.", "Odpovídej jedním slovem.", _POSLEDNI_MODEL or config.SUMMARY_MODEL)
    except Exception as exc:  # noqa: BLE001 – jen informace, běh je hotový
        log.info("Stav limitu po běhu se nepodařilo zjistit: %s", exc)


def run(fronty: list[Fronta], limit: Limit) -> dict:
    """Střídá fronty od nejnovějších úloh, dokud nedojde práce, limit, strop volání nebo čas."""
    global LIMIT
    LIMIT = limit
    t0 = time.monotonic()
    calls = 0
    spent = limit.podle_front
    reason = None
    vse = list(fronty)  # i fronty ukončené kvůli chybě jen jejich modelu (uloží se taky)
    try:
        while True:
            akt = [f for f in fronty if f.hlava() is not None]
            if not akt:
                break
            if calls >= config.SUMMARY_MAX_CALLS:
                reason = "dosažen strop počtu volání"
                break
            if (time.monotonic() - t0) / 60 > config.SUMMARY_MAX_MINUTES:
                reason = "dosažen časový strop"
                break
            reason = limit.stop_reason()
            if reason:
                break
            newest = max(f.hlava()[:10] for f in akt)
            f = next((f for f in akt if getattr(f, "navazuje", lambda: False)()), None) or \
                min((f for f in akt if f.hlava()[:10] == newest), key=lambda f: spent[f.nazev])
            limit.kdo = f.nazev
            try:
                f.krok()
            except StopSummaries as exc:
                if not exc.jen_model:
                    raise
                # chyba jen modelu této fronty: skončí jen ona, ostatní fronty pokračují
                log.warning("Fronta %s ukončena: %s", f.nazev, exc)
                f.stats["ukonceno"] = str(exc)[:200]
                fronty = [x for x in fronty if x is not f]
            calls += 1
            if calls % 10 == 0:
                for x in vse:
                    x.uloz()
                limit.save()
                log.info("Shrnutí: %d volání, %s; limit %s", calls,
                         {x.nazev: dict(x.stats) for x in fronty}, limit.summary())
        _stav_po_behu(limit, calls)
    except StopSummaries as exc:
        reason = str(exc)
        log.warning("Shrnování ukončeno: %s", exc)
    finally:
        for x in vse:
            x.uloz()
        limit.save()
        LIMIT = None
    return {
        "volani": calls,
        "duvod_konce": reason,
        "fronty": {x.nazev: dict(x.stats) | {"limit_5h": round(spent[x.nazev], 3)} for x in vse},
        "limit": limit.summary(),
        "tokeny": dict(USAGE),
    }
