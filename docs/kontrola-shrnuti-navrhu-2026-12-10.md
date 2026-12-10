# Kontrola testu shrnutí návrhů (10. 12. 2026)

Ověření výstupů z `docs/test-shrnuti-navrhu-2026-12-09.md` (Sonnet high, Opus high) a z běhu
Opus medium (stejné vstupy, `scripts/probe_shrnuti.py opus@medium …`) proti plným textům
dokumentů (stažené `scripts/probe_texty.py max:80000 …`). Kontrolu dělali pomocní agenti Claude,
každý nad jedním až třemi dokumenty; výsledky jsou zde zkrácené.

## Věcné chyby (tvrzení v rozporu s textem)

| Dokument | Sonnet high | Opus high | Opus medium |
|---|---|---|---|
| 119/10 penzijní spoření | „doplňuje podmínku 60 let“ – je to naopak (podmínka se odpouští); „započítat dobu spoření“ – jde o datum uzavření smlouvy | – | – |
| 894/9 příspěvek za rizikovou práci | „spořicí dobu zkracuje na 1 rok a 3 měsíce“ – jde o minimální dobu výplaty předdůchodu | – (jediný správně) | „minimální doba spoření klesá na 1 rok a 3 měsíce“ – totéž co Sonnet |
| 162/10 SLAPP / odškodnění | nárok na odškodnění „po řízení, v němž soud vysloví vinu bez trestu“ – obráceně (nárok jen při zproštění) | – | stejná chyba jako Sonnet |
| 293/10 registrace vozidel | 11 odrážek (strop 10) | „zpřísňuje postih zkušebních stanic“ – postih se zavádí nově | pokuta 50 000 Kč „i pro řidiče“ – nepodložené |
| **celkem věcných chyb** | **4** (+ porušení stropu) | **1** | **2** (+ 1 nepodložené) |

Nepřesností (zobecnění, vypuštěná podmínka, „může“ → „má“) mají všechny tři varianty po
několika; nejvíc Sonnet (např. SD 593: „místo postupného růstu 30/35/40 %“ zakrývá, že jde
o snížení proti platným 40 %), u Opusu např. SD 2320 „náklady 50–500 mil. Kč“ (autoři
výslovně píší, že nejde o odhad), 293/10 „zákaz činnosti“ místo lhůty pro novou žádost.
Pozměňovací návrhy: žádná vymyšlená fakta, citace doslovné.

**Příčiny ve vstupu:** chyby u 162/10 a 894/9 vznikly z obecné části důvodové zprávy, která je
nepřesná nebo bez zvláštní části nesrozumitelná (162/10: věta „trestní soud vysloví vinu,
ne však trest“; 894/9: význam „1 rok a 3 měsíce“ vysvětluje až zvláštní část). U 162/10 si
obecná část odporuje s paragrafovým zněním (jistota na náklady řízení), které model neměl
(2 189 slov, nad limitem 2 000).

## Stručnost – kompaktní verze kontrolorů

Kontroloři napsali vlastní verze s odrážkami do ~30 slov a co nejmenším počtem odrážek:

| Dokument | odrážek Sonnet / Opus high / Opus medium | kompaktní verze | co ztrácí |
|---|---|---|---|
| 103/10 (malý) | 7 / 5 / 6 | 3 | jen „podmínky nároku se nemění“ |
| 119/10 (střední) | 8 / 8 / 7 | 5 | účinnost, schválení v 1. čtení |
| 894/9 (střední) | 9 / 8 / 9 | 6 | přepočet směn, lhůta 15 dnů |
| 381/10 (velký) | 9 / 10 / 10 | 9 | dílčí čísla (EP 2024), ochrana údajů |
| 162/10 (velký) | 10 / 10 / 9 | 9 | výčet typických cílů SLAPP, podnikatelé |
| 293/10 (velký) | 11 / 10 / 10 | 10 | dílčí výjimky a technické úpravy |

Závěr: u malých a středních návrhů jde stejně věrně o 2–3 odrážky méně; u velkých počet
zůstává (9–10), ale odrážky mohou být o polovinu kratší (dnes 40–70 slov, kompaktně ~25–30).
Výhrada: kompaktní verze psal kontrolor s plným textem a bez časového tlaku – je to horní
mez toho, co lze čekat.

## Opus medium vs. high

Cena (přepočet na API, 8 volání): Sonnet high 0,99 $, Opus high ~2,10 $, Opus medium 1,97 $.
Medium je jen o ~6 % levnější, protože spotřebu tvoří hlavně vstup (dlouhé důvodové zprávy);
je rychlejší (150 s vs. 200 s celkem). Má víc chyb než high (2 vs. 1) a u přílepků
odpovídá jinak než high (viz níže).

## Přílepky – judikatura a test modelů

Ústavní soud (nález **Pl. ÚS 41/23** ze 4. 12. 2024, „lex Babiš II“; navazuje na
**Pl. ÚS 77/06** z 15. 2. 2007): pozměňovací návrh je přílepkem, pokud **nemá úzký vztah
k předmětu ani k účelu původního návrhu**; rozhodující **není, kterých zákonů se návrhy
týkají**. Účel se nemá vymezovat příliš abstraktně (jinak by test nic nevylučoval). Pro
protiústavnost soud navíc posuzuje, zda změna neměla ve Sněmovně široký konsenzus – to je
procedurální kritérium, které z textu návrhu poznat nelze.
*Zdroj: shrnutí z vyhledávání (zakonyprolidi.cz, mezisoudy.cz, sagit.cz, ak-vrana.cz,
wintr.cz); plné texty nálezů na usoud.cz/nalus.usoud.cz jsem si nemohl přečíst (přístup
z prostředí zablokován) – doslovné znění je potřeba ještě ověřit.*

Hodnocení modelů u sporných PN:

| PN | co mění (podle textu) | tisk | Sonnet | Opus high | Opus medium |
|---|---|---|---|---|---|
| SD 2615/10 | trestní zákoník: nový trestný čin násilí proti zdravotníkům a sociálním pracovníkům | 216: tajné podání návykové látky (spiking) | souvisí | sporné | souvisí |
| SD 2320/10 | zákon o daních z příjmů: vratný bonus za školkovné | 311: mimořádná sektorová daň | souvisí | sporné | souvisí |
| SD 1356/10 | horní zákon: sazby a rozdělení úhrad z těžby | 67: stavební zákon (KPN mění horní zákon v jiném bodě) | sporné | souvisí | sporné |

Podle testu „jiný předmět a účel“ by všechny tři byly přinejmenším „sporné“; prompt (který
dnes říká „mění tytéž zákony nebo tutéž oblast“ = souvisí) je proto potřeba přepsat.
