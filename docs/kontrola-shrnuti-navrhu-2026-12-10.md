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

## Test 4. verze promptu (Opus high, 10. 12. 2026)

Celý návrh na vstupu, pevný počet odrážek z kódu, max. 35 slov, přílepky podle Pl. ÚS 41/23.
Výstup níže. Kontrola (spot-check proti plným textům):
- dříve nalezené chyby zmizely: 894/9 (nevyžaduje se doba spoření, výplata 15 měsíců místo
  2 let), 162/10 (odškodnění při promlčení; jistota podle paragrafového znění), 119/10,
  293/10 („nové po 2 místo 5 letech“); nově uvedená čísla (800 Kč, osvobození u značky
  elektrického vozidla, ~10 000 Kč za posouzení dovezeného vozidla, nezdanění příspěvků
  zaměstnavatele u 119/10) v textu jsou;
- počet odrážek dodržen u 5 ze 6 návrhů, 293/10 má 11 místo 10 → v pipeline kontrola a jedno
  opakování; délka: většina ≤ 35 slov, výjimky 36–37, jednou 41 → stejně;
- přílepky: SD 2615, 2320 a 1356 nově „nesouvisí“ (s věcným důvodem), ostatní „souvisí“;
- drobnosti: SD 2320 „nevratná sleva nepomáhá“ (text: „menší nebo žádnou pomoc“),
  SD 6891 „bývalým švagrům“ (text: „dříve sešvagřených osob“);
- spotřeba: 3,99 $ (přepočet na API) za 8 volání, tj. ~1,9× proti 3. verzi; 293/10 sám
  1,47 $ (158 tis. tokenů vstupu).

```
== MODEL opus
====================================================================================================
### volání (1 dok.): 29 s, vstup 2+0+17437 tok., výstup 3514 tok., $0.210, model claude-opus-5-5

**tisk 103/10 – Novela z. o elektronických úkonech a autorizované konverzi (Jan Bureš, Karel Haas, Renáta Zajíčková, Štěpán Slovák, Petr Sokol, Jana Černochová, Libor Hoppe, Jakub Janda, Petr Bendl, Jan Skopeček)**
  - Podle předkladatelů má návrh řešit to, že cizinci pobírající české sociální dávky si datovou schránku zakládají jen výjimečně a často bez trvalého pobytu jsou pro úřady obtížně kontaktní, což komplikuje doručování.
  - Ukládá Digitální a informační agentuře bezplatně zřídit datovou schránku cizinci, kterému byl přiznán důchod či dávka nemocenského pojištění, státní sociální podpory, hmotné nouze nebo pro zdravotně postižené, jakmile ji o tom informuje rozhodující úřad.
  - Předkladatelé neočekávají zvýšení veřejných výdajů a uvádějí, že mohou klesnout náklady na kontaktování cizinců; krátkodobě se podle nich může snížit příjem cizinců, kteří po marné výzvě do datové schránky nesplní podmínky nároku na dávku.
  [odrážek 3 (cíl 3); slov na odrážku max 34, průměr 33]

### volání (1 dok.): 31 s, vstup 2+1766+17594 tok., výstup 3502 tok., $0.211, model claude-opus-5-5

**tisk 119/10 – Novela z. o doplňkovém penzijním spoření (Alena Schillerová, Patrik Nacher, Boris Šťastný, Tomio Okamura, Taťána Malá)**
  - Podle předkladatelů má návrh řešit situaci tzv. uzamčených účastníků, kteří od 1. července 2024 kvůli přiznanému starobnímu důchodu nedostávají státní příspěvek a nemohli z penzijního spoření vystoupit bez finančních ztrát.
  - Přiznává jednorázové vyrovnání ze všech prostředků účastníkům doplňkového penzijního spoření a penzijního připojištění se smlouvou uzavřenou do 29. prosince 2023, kterým kvůli starobnímu důchodu nenáleží státní příspěvek a nesplňují běžné podmínky vyrovnání.
  - Ukládá Ministerstvu financí doplatit státní příspěvek uzamčeným účastníkům, jejichž spoření zaniklo od 1. ledna 2024 do účinnosti zákona, pokud o něj do 6 měsíců od účinnosti zákona písemně požádají u své bývalé penzijní společnosti.
  - Ukládá penzijním společnostem vyplatit účastníkům, kteří při vystoupení neměli nárok ani na odbytné, také jejich vlastní prostředky a osvobozuje tuto výplatu od daně z příjmů.
  - Upravuje zákon o daních z příjmů tak, aby uzamčení účastníci při jednorázovém vyrovnání nepřišli o daňovou podporu spoření a aby se nezdaňovaly příspěvky zaměstnavatele zaplacené na jejich spoření.
  - Předkladatelé uvádějí, že ke konci roku 2025 bylo v systému asi 150 000 uzamčených účastníků a asi 16 000 už vystoupilo, a odhadují náklady státního rozpočtu na cca 60 milionů Kč, přičemž pravděpodobně nepožádají všichni oprávnění.
  [odrážek 6 (cíl 6); slov na odrážku max 36, průměr 30; NAD 35 SLOV: [36]]

### volání (1 dok.): 28 s, vstup 2+1766+18688 tok., výstup 3391 tok., $0.218, model claude-opus-5-5

**tisk 894/9 – N.z. o povinném příspěvku na produkty spoření na stáří (Viktor Vojtko, Zbyněk Stanjura, Marian Jurečka, Pavla Pivoňka Vaňková, Jiří Navrátil, Michael Kohajda, Miloš Nový, Martin Dlouhý, Jan Skopeček, Jan Bauer)**
  - Podle předkladatelů má návrh doplnit snížení důchodového věku, které od roku 2025 platí jen pro rizikovou práci čtvrté kategorie, a pomoci zaměstnancům v rizikové práci třetí kategorie naspořit si na tzv. předdůchod.
  - Ukládá zaměstnavatelům od 1. července 2025 přispívat na penzijní připojištění nebo doplňkové penzijní spoření zaměstnancům, kteří vykonávají rizikovou práci třetí kategorie kvůli vibracím, chladu, teplu nebo celkové fyzické zátěži, pokud právo u zaměstnavatele uplatní.
  - Stanoví příspěvek ve výši 3 % vyměřovacího základu za měsíc, v němž zaměstnanec odpracoval alespoň 3 a méně než 11 směn rizikové práce, a 4 % při alespoň 11 směnách.
  - Ukládá zaměstnavatelům písemně informovat zaměstnance o právu na příspěvek před zahájením rizikové práce a vydat potvrzení o jeho zaplacení; za porušení ukládá inspekce práce pokuty až 200 000 Kč, za nezaplacení až 2 miliony Kč.
  - Zmírňuje podmínky tzv. předdůchodu z doplňkového penzijního spoření pro zaměstnance, na jejichž spoření zaměstnavatel platil povinný příspěvek: nevyžaduje minimální spořicí dobu 10, resp. 5 let a zkracuje minimální dobu výplaty ze dvou let na 15 měsíců.
  - Podle předkladatelů může státnímu rozpočtu vzniknout dopad z daňového zvýhodnění příspěvků, inspekci práce se nedá vyloučit mírný nárůst nákladů a zaměstnavatelům z veřejného sektoru mohou vzniknout náklady na povinný příspěvek.
  [odrážek 6 (cíl 6); slov na odrážku max 36, průměr 32; NAD 35 SLOV: [36]]

### volání (1 dok.): 56 s, vstup 2+1766+34023 tok., výstup 6892 tok., $0.410, model claude-opus-5-5

**tisk 381/10 – Vl. n. ústav. zákona o referendu (vláda – Jeroným Tejc)**
  - Vláda návrh zdůvodňuje tím, že Česká republika je jednou z mála evropských zemí bez obecného zákona o referendu; chce občanům umožnit spolurozhodovat o zásadních otázkách a referendum má přitom zůstat výjimečným doplňkem zastupitelské demokracie.
  - Umožňuje navrhnout celostátní referendum občanům ČR starším 18 let, pokud návrh do 12 měsíců od oznámení sběru vládě podpoří petice nejméně 300 000 dospělých občanů, a také Parlamentu souhlasem nadpoloviční většiny všech poslanců i přítomných senátorů.
  - Vylučuje z referenda základní práva a svobody, změny ústavního pořádku, státní rozpočet a daně, členství v EU a NATO, obranu a bezpečnost, obsazování funkcí, soudnictví, ČNB a NKÚ i schvalování či změny právních předpisů.
  - Stanoví, že výsledek je závazný, pokud pro něj hlasuje nadpoloviční většina hlasujících tvořící alespoň 35 % oprávněných; prezidenta a vládu pak pět let zavazuje k provedení a Parlamentu zakazuje přijímat odporující usnesení.
  - Ukládá vládě do 90 dnů ověřit náležitosti návrhu a postoupit ho Ústavnímu soudu, který do šesti měsíců posoudí jeho ústavnost; prezident pak referendum vyhlásí do 30 dnů s konáním za 90 až 180 dní.
  - Přiznává hlasovací právo každému občanovi ČR, který nejpozději poslední den referenda dosáhne 18 let, a zakazuje nový návrh ve stejné věci, dokud se o ní koná jiné referendum nebo neuplynulo pět let od vyhlášení výsledku.
  - Stanoví, že referendum připadající do posledních 12 měsíců volebního období se spojí s volbami a za nouzového stavu, stavu ohrožení státu či válečného stavu se nevyhlašuje ani nekoná; podrobnosti upraví prováděcí zákon schvalovaný oběma komorami.
  - Vláda uvádí, že náklady budou záviset na četnosti referend a měly by být do jisté míry srovnatelné s volbami do Evropského parlamentu 2024 (asi 719,2 mil. Kč) a Sněmovny 2025 (asi 733,8 mil. Kč).
  [odrážek 8 (cíl 8); slov na odrážku max 36, průměr 34; NAD 35 SLOV: [36]]

### volání (1 dok.): 66 s, vstup 2+1766+74298 tok., výstup 8011 tok., $0.755, model claude-opus-5-5

**tisk 162/10 – Novela z. - občanský soudní řád (vláda – Jeroným Tejc)**
  - Podle vlády má návrh provést směrnici EU proti zneužívajícím žalobám (SLAPP), které mají odrazovat novináře, aktivisty či akademiky od veřejné debaty, a reagovat na rozsudky evropských soudů o doručování a odškodnění.
  - Zavádí od 1. července 2026 zvláštní režim, i pro vnitrostátní spory, pro žaloby podané kvůli projevu, vědě, umění, petici, shromáždění či sdružování žalovaného nebo přímo související činnosti v otázkách veřejného zájmu, s přednostním projednáním.
  - Umožňuje žalovanému v těchto sporech nechat se zastoupit právnickou osobou, jejímž účelem podle zakladatelského jednání je ochrana těchto práv nebo demokratických hodnot, pokud za ni jedná osoba s právnickým vzděláním vyžadovaným pro advokacii.
  - Umožňuje soudu na návrh žalovaného uložit žalobci přiměřenou jistotu na náhradu nákladů řízení, je-li vážná obava, že by je při neúspěchu nenahradil, s přihlédnutím k jeho majetkovým poměrům; nesložení jistoty vede k zastavení řízení.
  - Umožňuje soudu přiznat žalovanému právo uveřejnit rozsudek na náklady žalobce, který řízení vedl ve zneužívajícím úmyslu, a osobám takto žalovaným v cizině osobou z mimounijního státu uplatnit majetková práva u svého soudu.
  - Rozšiřuje možnost uložit pořádkovou pokutu na jakékoli podání, které sleduje zjevné zneužití práva, nejen ve sporech SLAPP, a ukládá ministerstvu zveřejňovat na webu informace o procesních zárukách a podpoře proti těmto žalobám.
  - Ukládá účastníkovi, v jehož zájmu se písemnosti doručují do ciziny, složit zálohu na překlad či doručení; trvá-li na zaslání bez překladu, platí ji až po důvodném odmítnutí, a nesložení vede u žalobce k zastavení řízení.
  - Stanoví, že procesní lhůta při doručení do ciziny začne běžet až po marném uplynutí lhůty adresáta k odmítnutí písemnosti, a umožňuje činit prohlášení o přijetí či odmítnutí dědictví podle nařízení EU před okresním soudem.
  - Vylučuje odškodnění za trestní stíhání zastavené pro promlčení – obviněný se ho podle vlády může domoci, bude-li trvat na dokončení trestního řízení – a zavádí poplatek 2 000 Kč za odvolání ve sporech o odškodnění od státu.
  - Vláda očekává neutrální či spíše pozitivní dopad na státní rozpočet díky zálohám na překlad, novému poplatku a očekávanému poklesu žádostí o odškodnění; počet zneužívajících žalob odhaduje v řádu jednotek ročně, hodnocení RIA nezpracovala.
  [odrážek 10 (cíl 10); slov na odrážku max 37, průměr 33; NAD 35 SLOV: [37]]

### volání (1 dok.): 83 s, vstup 2+1766+158142 tok., výstup 10204 tok., $1.470, model claude-opus-5-5

**tisk 293/10 – Novela z. o podmín.provozu vozidel na pozemních komunikacích (vláda – Ivan Bednárik)**
  - Vláda návrh zdůvodňuje tím, že úkony spojené s registrací vozidel zatím nelze vyřídit bez návštěvy úřadu; chce je digitalizovat a automatizovat, ulevit obecním úřadům a provést unijní nařízení Euro 7 a o nesilničních mobilních strojích.
  - Umožňuje od 1. července 2027 podávat žádosti k registraci vozidel přes Portál dopravy, bezvadné žádosti bez příloh vyřizovat automaticky bez úřední osoby (až na výjimky) a nechat si tabulky a osvědčení doručit do výdejního místa.
  - Ruší povinnost odevzdávat úřadu staré tabulky a osvědčení o registraci; provozovatel je musí zlikvidovat nebo odevzdat pod pokutou do 50 000 Kč a nově se výslovně zakazuje provozovat či řídit vozidlo vyřazené z provozu.
  - Umožňuje přenést jakoukoli registrační značku, nejen značku na přání, na jiné vozidlo žadatele nebo si ji rezervovat na 6 měsíců, pokud odpovídá druhu vozidla; zároveň ruší kontrolní nálepky s termínem technické prohlídky na tabulkách.
  - Zavádí od 1. července 2028 automatické vyřazení z provozu vozidel evidovaných policií jako odcizená a vozidel déle než 5 let bez technické prohlídky i povinného ručení a automatický zápis zániku vozidel předaných na vrakoviště.
  - Mění poplatky: zpoplatňuje už přijetí žádosti, sjednocuje poplatek za zápis vozidla i změnu vlastníka na 800 Kč, ruší osvobození spojená se značkou elektrického vozidla a poplatky z portálu převádí z obcí do státního rozpočtu.
  - Adaptuje nařízení EU: zavádí kategorii U pro nesilniční mobilní stroje schvalované a dozorované Ministerstvem dopravy, zakazuje zabudovat do vozidel Euro 7 neschválené díly a trestá manipulační zařízení i nedovolené zásahy do vozidel.
  - Stanoví, že u dovezených vozidel schválených mimo EU smí protokol o technických požadavcích vydat jen technická zkušebna, upravuje náhradní vyznačení VIN a od 2028 zpřístupňuje podle VIN údaje o vozidle včetně fotografií z prohlídek.
  - Zmírňuje odebírání osvědčení kontrolním technikům (jen za závažné porušení, nové po 2 místo 5 letech), svěřuje stanicím technické kontroly vydávání osvědčení ADR a ruší úřední vyřazování vozidel bez povinného ručení po 30 dnech.
  - Vláda odhaduje, že poplatky z portálu přinesou státu asi 259 milionů Kč ročně, o které přijdou obce; jejich úřadům však podle ní ubudou desítky tisíc člověkohodin a automatické vyřazení se může týkat asi 800 000 vozidel.
  - Ministerstvo odhaduje úpravy registru a Portálu dopravy na 27 milionů Kč bez DPH, výpadek příjmů CENDIS ze zrušených nálepek na 35 milionů Kč ročně a zdražení posouzení několika tisíc dovezených vozidel zhruba o 10 000 Kč.
  [odrážek 11 (cíl 10); slov na odrážku max 36, průměr 34; NAD 35 SLOV: [36, 36]]

### volání (5 dok.): 38 s, vstup 2+0+35947 tok., výstup 4401 tok., $0.376, model claude-opus-5-5

**SD 461/10 k tisku 94 (Vít Rakušan)**
  - Přesouvá 100 milionů Kč ve státním rozpočtu na rok 2026 z kapitoly Ministerstva zemědělství (dotace Státnímu zemědělskému intervenčnímu fondu na podporu agrárního sektoru) do kapitoly Úřadu vlády na výdaje poradních orgánů vlády.
  - Zdůvodňuje to potřebou udržet a posílit Národní protidrogovou centrálu, protože podle autorů vláda snížila rozpočet na protidrogovou politiku z 415 na 315 milionů Kč a drogový trh se podle zpráv rozšiřuje.
  - Podle autorů se peníze vezmou z programu podpory zpracování zemědělských produktů s alokací 250 milionů Kč, z něhož mají profitovat „hlavně velké agropodniky“.
  souvislost: souvisí | důvod:  | autoři: ['Vít Rakušan', 'Barbora Urbanová']
  [odrážek 3; slov na odrážku max 32, průměr 28]

**SD 2615/10 k tisku 216 (Milan Brázdil)**
  - Doplňuje do trestního zákoníku nový trestný čin násilí proti zdravotnickému nebo sociálnímu pracovníkovi při výkonu povolání nebo kvůli němu, s trestem odnětí svobody až na čtyři roky.
  - Rozšiřuje na tento čin přísnější sazby platné pro násilí proti úřední osobě: šest měsíců až šest let při použití zbraně nebo ublížení na zdraví, až osm až šestnáct let při způsobení smrti.
  - Podle autora může napadení těchto pracovníků přerušit poskytovanou pomoc a návrh je má chránit i při útoku jako odvetě po skončení práce, i když nedojde k ublížení na zdraví.
  souvislost: nesouvisí | důvod: Návrh zavádí trestný čin násilí proti zdravotnickým a sociálním pracovníkům, tisk zavádí trestný čin tajného podání návykové látky jiné osobě (tzv. spiking). | autoři: ['Milan Brázdil']
  [odrážek 3; slov na odrážku max 32, průměr 29]

**SD 593/10 k tisku 11 (Benjamin Činčila)**
  - Stanovuje minimální měsíční vyměřovací základ pro pojistné OSVČ s hlavní činností na 37,5 % průměrné mzdy místo 35 %, které navrhuje tisk; platný zákon počítá od roku 2026 se 40 %.
  - Podle autorů je snížení na 35 % nepřiměřeným zásahem do příjmů důchodového systému a může oslabit budoucí důchody OSVČ; 37,5 % považují za kompromis mezi odpovědným hospodařením a nižší odvodovou zátěží.
  souvislost: souvisí | důvod:  | autoři: ['Marian Jurečka', 'Benjamin Činčila']
  [odrážek 2; slov na odrážku max 31, průměr 31]

**SD 2320/10 k tisku 311 (Marian Jurečka)**
  - Zavádí vratný daňový bonus za umístění dítěte (školkovné): část prokázaných výdajů, kterou rodič nemůže uplatnit jako slevu na dani, se mu vyplatí, v součtu se slevou nejvýše do výše minimální mzdy na dítě ročně.
  - Podmiňuje výplatu bonusu ročním příjmem ze zaměstnání nebo podnikání alespoň ve výši trojnásobku minimální mzdy, pro rok 2026 tedy 67 200 Kč; bonus se vyplácí jednou ročně v přiznání nebo ročním zúčtování.
  - Umožňuje uplatnit slevu i bonus již za rok 2026, ačkoli ustanovení nabývají účinnosti 1. ledna 2027, a ukládá předškolním zařízením oznámit údaje za rok 2026 do 28. února 2027.
  - Podle autorů nevratná sleva nepomáhá rodičům na zkrácený úvazek, rodičům vracejícím se do práce ani nízkopříjmovým samoživitelům, přitom úhrada péče o dítě může být podmínkou jejich pracovního zapojení.
  souvislost: nesouvisí | důvod: Návrh zavádí daňový bonus za školkovné pro rodiče, tisk zavádí mimořádnou sektorovou daň z mimořádných zisků v sektoru zpracování ropy. | autoři: ['Marian Jurečka', 'Jiří Vojáček', 'Benjamin Činčila', 'Monika Brzesková', 'Václav Pláteník', 'Marek Výborný', 'Marie Kršková', 'Hayato Okamura']
  [odrážek 4; slov na odrážku max 34, průměr 30]

**SD 2858/9 k tisku 488 (Jakub Michálek)**
  - Vypouští z konsolidačního balíčku část třicátou pátou, která podle odůvodnění mění výpočet renty bývalých prezidentů republiky na dynamický způsob s výraznou valorizací; ostatní části se přečíslují.
  - Podle autora zvýšení renty a náhrad bývalých prezidentů nemá oporu v koaliční dohodě, zatěžuje státní rozpočet a v době, kdy se šetří na důchodcích i rodinách s dětmi, je „nemravné“.
  souvislost: souvisí | důvod:  | autoři: ['Jakub Michálek']
  [odrážek 2; slov na odrážku max 30, průměr 28]

### volání (4 dok.): 26 s, vstup 2+1979+35320 tok., výstup 2842 tok., $0.340, model claude-opus-5-5

**SD 6891/9 k tisku 876 (Michal Kučera)**
  - Zmírňuje podmínky, za kterých může fyzická osoba sdružená ve společnosti podle občanského zákoníku získat status člena rodinného zemědělského hospodářství: nemusí jít jen o členy jedné rodiny.
  - Postačí, aby členové jedné rodiny tvořili víc než polovinu společníků a měli víc než 50 % hlasů i víc než poloviční podíl na majetku, zisku a ztrátě společnosti.
  - Stanoví, že osoba podle § 2j odst. 4 písm. e) se volí z členů rodiny, ne ze všech společníků. Smlouva o sdružení předkládaná Státnímu zemědělskému intervenčnímu fondu musí nově určovat hlasy a podíly každého společníka.
  - Zdůvodňuje to tím, že požadavek, aby všichni společníci byli z jedné rodiny, je „příliš striktní“, například vůči bývalým švagrům po rozvodu, druhům nebo rodinným přátelům. Podle autora zůstanou podmínky snadno kontrolovatelné.
  souvislost: souvisí | důvod:  | autoři: []
  [odrážek 4; slov na odrážku max 35, průměr 30]

**SD 1359/10 k tisku 67 (Libor Vondráček)**
  - Vypouští z komplexního pozměňovacího návrhu ke stavebnímu zákonu větu, podle které by se místní referendum o plánovací smlouvě obce s investorem a o jejím záměru dalo konat jen před uzavřením smlouvy.
  - Podle autora by omezení fakticky odebralo občanům možnost bránit se referendem smlouvám, se kterými většina nesouhlasí, a představovalo by „neúměrný zásah“ do přímé demokracie a místní samosprávy.
  souvislost: souvisí | důvod:  | autoři: ['Libor Vondráček']
  [odrážek 2; slov na odrážku max 31, průměr 29]

**SD 1356/10 k tisku 67 (Zdeněk Hřib)**
  - Zavádí do horního zákona dolní hranici sazby úhrady z vydobytých nerostů ve výši 5 % referenční ceny. Vláda tak bude stanovovat sazby nařízením v rozmezí 5 až 10 %.
  - Stanoví, že pokud je sazba v nařízení vlády nižší než 5 %, platí ze zákona 5 %. Pokud je vyšší než 10 %, platí 10 %. Nová pravidla se nepoužijí na již započaté úhradové období.
  - Zvyšuje podíl obcí na výnosu úhrady za stavební kámen a štěrkopísky ze 40 % na 64 %. Dosud z ní šlo 50 % do státního rozpočtu a 10 % kraji.
  - Zdůvodňuje to tím, že současné sazby jsou u některých nerostů jen kolem 1 až 2,5 % a že obce nesou dopady těžby, jako je doprava, prach a hluk. Souvislost s tiskem autor spatřuje v tom, že komplexní návrh mění horní zákon.
  souvislost: nesouvisí | důvod: Návrh mění výši úhrad z vydobytých nerostů a jejich rozdělení mezi stát, kraje a obce, tisk upravuje územní plánování a sjednocení a zrychlení povolování staveb. | autoři: ['Zdeněk Hřib', 'Olga Richterová', 'Ivan Bartoš', 'Veronika Kovářová']
  [odrážek 4; slov na odrážku max 41, průměr 33; NAD 35 SLOV: [41]]

**SD 1353/10 k tisku 67 (Karel Haas)**
  - Doplňuje do stavebního zákona, že regulační plán se považuje za rozhodnutí v části věci v řízení o povolení záměru.
  - Stanoví, že stavební úřad u záměru v území s regulačním plánem posuzuje podmínky povolení jen v rozsahu, v jakém nebyly posouzeny už při vydání regulačního plánu.
  - Podle autorů pořízení regulačního plánu dnes stavebníkovi ani okolí „nic podstatného nepřináší“. Návrh se podle nich vrací k dřívější úpravě, kdy regulační plán mohl nahradit územní rozhodnutí, a zabraňuje opakovanému posuzování týchž otázek.
  souvislost: souvisí | důvod:  | autoři: ['Karel Haas', 'Jiří Havránek']
  [odrážek 3; slov na odrážku max 33, průměr 26]

### CELKEM opus: {'input_tokens': 16.0, 'output_tokens': 42757.0, 'cache_read_input_tokens': 10809.0, 'cache_creation_input_tokens': 391449.0, 'cost_usd': 3.989, 'sec': 357.169}
```
