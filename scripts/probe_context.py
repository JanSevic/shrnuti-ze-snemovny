"""Co předchází vystoupení řečníka: konec projevu předchozího řečníka (jiná osoba, ne
předsedající, týž den) a slova předsedajícího mezi nimi. Jen k ladění promptu; čte z cache.

Použití: PYTHONPATH=. python scripts/probe_context.py [obdobi] [pocet_ukazek]
"""

import random
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from audit import cached_pages, people, meta, surnames, name_index  # noqa: E402
from pipeline import steno  # noqa: E402

num = int(sys.argv[1]) if len(sys.argv) > 1 else 10
n_show = int(sys.argv[2]) if len(sys.argv) > 2 else 40
period = next(p for p in people.periods if p.num == num)
speeches, _ = steno.build_speeches(period, cached_pages(period), meta, surnames, name_index)
speeches.sort(key=lambda s: (s.schuze, s.turn, s.aname or 0))

THANKS = re.compile(r"(děkuji|děkuju|díky)( vám)?( za (pozornost|slovo|trpělivost))?[.!]?\s*(\([^)]*\))?\s*$", re.I)
ADDRESS = re.compile(r"^\W*(vážen\w+ |milá |milý )?(paní|pane|kolegyně|kolego|kolegové)\b[^.,!?]{0,40}(poslan|kolegyně|kolego|ministr|předsed)", re.I)
NAMED = re.compile(r"(paní|pan|pane|poslan\w+|ministr\w*|předsed\w+)\s+[A-ZÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ][a-záčďéěíňóřšťúůýž]+")
CHAIR_REF = re.compile(r"(faktick\w+ poznámk\w+|reakc\w+|s přednostním právem|odpověď|odpovědět)[^.]{0,60}", re.I)


def words(s, n, tail=True):
    w = " ".join(s.paragraphs).split()
    return " ".join(w[-n:] if tail else w[:n])


def tail_stripped(s, n):
    """Konec projevu bez závěrečných poděkování a poznámek stenografů v závorce."""
    txt = re.sub(r"\([^)]*\)", " ", " ".join(s.paragraphs))
    txt = re.sub(r"\s+", " ", txt).strip()
    for _ in range(3):
        txt = THANKS.sub("", txt).strip()
    w = txt.split()
    return " ".join(w[-n:])


rows = []
prev_speaker = None
chair_between = []
day = None
for s in speeches:
    if (s.schuze, s.datum) != day:
        day, prev_speaker, chair_between = (s.schuze, s.datum), None, []
    if s.role == "chair":
        chair_between.append(s)
        continue
    if prev_speaker is not None and prev_speaker.id_osoba != s.id_osoba and s.paragraphs:
        rows.append((prev_speaker, chair_between[-1] if chair_between else None, s))
    prev_speaker, chair_between = s, []

c = Counter()
for p, ch, s in rows:
    raw = words(p, 60)
    c["celkem"] += 1
    c["konec = poděkování"] += bool(THANKS.search(raw))
    c["konec obsahuje poznámku v závorce"] += "(" in words(p, 15)
    c["předchozí projev < 60 slov"] += len(" ".join(p.paragraphs).split()) < 60
    c["řečník začíná oslovením bez jména"] += bool(ADDRESS.match(words(s, 12, False))) and not NAMED.search(words(s, 12, False))
    c["řečník v prvních 40 slovech jmenuje osobu"] += bool(NAMED.search(words(s, 40, False)))
    c["předsedající mezi nimi"] += ch is not None
    c["předsedající zmiňuje faktickou/reakci/odpověď"] += bool(ch and CHAIR_REF.search(" ".join(ch.paragraphs)))
    c["předsedající jmenuje předchozího"] += bool(ch and surnames.get(p.id_osoba, "~") in " ".join(ch.paragraphs))
print(f"{num}. období, párů předchozí řečník → řečník: {c['celkem']}")
for k, v in c.items():
    if k != "celkem":
        print(f"  {k}: {v} ({100 * v / c['celkem']:.0f} %)")

ends = Counter(" ".join(re.sub(r"\([^)]*\)", "", " ".join(p.paragraphs)).split()[-3:]).lower() for p, _, _ in rows)
print("  nejčastější 3 poslední slova:", ends.most_common(15))

random.seed(7)
print(f"\n==== {n_show} náhodných ukázek ====")
for p, ch, s in random.sample(rows, min(n_show, len(rows))):
    print(f"\n--- {s.id} {s.label} ← předchozí: {p.label}")
    print(f"  KONEC 60: {words(p, 60)}")
    print(f"  KONEC 60 bez poděkování/závorek: {tail_stripped(p, 60)}")
    if ch:
        print(f"  PŘEDSEDAJÍCÍ: {words(ch, 40)}")
    print(f"  ŘEČNÍK ZAČÁTEK: {words(s, 40, False)}")
