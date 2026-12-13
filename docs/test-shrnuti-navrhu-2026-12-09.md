# Test shrnutí návrhů – Sonnet vs. Opus (9. 12. 2026)

Výstup `scripts/probe_shrnuti.py` z workflow Diagnostika (větev `navrhy`), prompt 3. verze z `docs/prompty-navrhy.md`, úsilí high.
Pozměňovací návrhy Opusu jsou z opakovaného běhu (v prvním vrátil klíče ve tvaru, který skript nenašel). Ceny jsou přepočet na API (měřítko spotřeby, u předplatného se neplatí).

```
== PŘÍPRAVA VSTUPŮ
  vstup tisk 103/10 (t010300.docx): parag 2358, částí 7, obecná 1417, RIA nenalezena (0 slov), prompt 1576 slov
  vstup tisk 119/10 (t011900.docx): parag 1713, částí 3, obecná 1295, RIA nenalezena (0 slov), prompt 3090 slov
  vstup tisk 894/9 (t089400.docx): parag 1266, částí 4, obecná 1302, RIA nenalezena (0 slov), prompt 2669 slov
  vstup tisk 381/10 (t038100.docx): parag 1408, částí 3, obecná 3723, RIA v obecné části (0 slov), prompt 5171 slov
  vstup tisk 162/10 (t016200.docx): parag 2189, částí 4, obecná 14954, RIA v obecné části (0 slov), prompt 15072 slov
  vstup tisk 293/10 (t029300.docx): parag 13868, částí 7, obecná 17094, RIA nenalezena (0 slov), prompt 17209 slov
  vstup SD 461/10 k tisku 94: text 464 slov, platná znění 0, blok 504 slov
  vstup SD 2615/10 k tisku 216: text 539 slov, platná znění 0, blok 1592 slov
  vstup SD 593/10 k tisku 11: text 468 slov, platná znění 1, blok 1563 slov
  vstup SD 2320/10 k tisku 311: text 2595 slov, platná znění 0, blok 3640 slov
  vstup SD 2858/9 k tisku 488: text 245 slov, platná znění 1, blok 1664 slov
  vstup SD 6891/9 k tisku 876: text 514 slov, platná znění 1, blok 1619 slov
  kandidát SD 1359 k tisku 67 (Novela z. - stavební zákon): jiné zákony [('22', '2004')], platná znění []
  kandidát SD 1356 k tisku 67 (Novela z. - stavební zákon): jiné zákony [('44', '1988')], platná znění ['PLATNÉ ZNĚNÍ DOTČENÝCH USTANOVENÍ ZÁKONA Č. 44/1988 SB., O OCHRANĚ A VYUŽITÍ NEROSTNÉHO BOHATSTVÍ (HORNÍ ZÁKON), S VYZNAČENÍM NAVRHOVANÝCH ZMĚN A DOPLNĚNÍ']
  kandidát SD 1353 k tisku 67 (Novela z. - stavební zákon): jiné zákony [('183', '2006')], platná znění []
  přílepky: prohledáno 11 PN
  vstup SD 1359/10 k tisku 67: text 516 slov, platná znění 0, blok 1867 slov
  vstup SD 1356/10 k tisku 67: text 1004 slov, platná znění 1, blok 2380 slov
  vstup SD 1353/10 k tisku 67: text 1239 slov, platná znění 0, blok 2590 slov

== VOLÁNÍ MODELŮ ['sonnet', 'opus'] (15 dokumentů)

====================================================================================================
== MODEL sonnet
====================================================================================================
### volání (1 dok.): 11 s, vstup 2+0+7081 tok., výstup 1325 tok., $0.042, model claude-sonnet-5-5

**tisk 103/10 – Novela z. o elektronických úkonech a autorizované konverzi (Jan Bureš, Karel Haas, Renáta Zajíčková, Štěpán Slovák, Petr Sokol, Jana Černochová, Libor Hoppe, Jakub Janda, Petr Bendl, Jan Skopeček)**
  - Podle předkladatelů má řešit problém, že cizinci pobírající dávky tuzemského sociálního systému jsou pro stát často nekontaktní, protože o datovou schránku žádají jen výjimečně, a stát je proto nemůže snadno informovat ani vyzvat k doložení podkladů.
  - Zavádí automatické zřízení datové schránky cizinci, kterému vznikne nárok na dávku, bez nutnosti podávat žádost, jak to dnes vyžaduje zákon o elektronických úkonech.
  - Ukládá orgánům, které o dávkách rozhodují, informovat Digitální a informační agenturu, jakmile cizinci nárok na dávku vznikne, aby mu agentura datovou schránku zřídila.
  - Promítá tuto povinnost do zákonů o státní sociální podpoře, o důchodovém pojištění, o pomoci v hmotné nouzi, o nemocenském pojištění a o dávkách osobám se zdravotním postižením.
  - Podle předkladatelů přinese rychlejší a bezpečnější doručování než pošta, lepší dodržování lhůt a větší využívání elektronických služeb úřadů, a předejde tak i napětí mezi obyvatelstvem, které vzniká z dojmu, že se na cizince povinnosti nevztahují.
  - Předkladatelé uvádějí, že jde o prostou informační povinnost bez významných finančních, časových či personálních nákladů a bez dopadů na státní rozpočet, rozpočty krajů a obcí i podnikatelské prostředí, přičemž výdaje na obesílání cizinců by se mohly snížit, rozsah úspory ale nelze předpovědět.
  - Podle předkladatelů může návrh krátkodobě snížit příjem těm cizincům, kteří nesplní podmínky nároku na dávku, k nimž byli marně vyzváni přes datovou schránku, a zároveň podpořit jejich snahu hledat práci a zajistit si příjem vlastními silami.
  [odrážek 7]

### volání (1 dok.): 15 s, vstup 2+1585+10830 tok., výstup 1945 tok., $0.063, model claude-sonnet-5-5

**tisk 119/10 – Novela z. o doplňkovém penzijním spoření (Alena Schillerová, Patrik Nacher, Boris Šťastný, Tomio Okamura, Taťána Malá)**
  - Podle předkladatelů má řešit situaci „uzamčených účastníků“, kterým od 1. července 2024 zanikl nárok na státní příspěvek kvůli přiznanému starobnímu důchodu, ale kteří nemohli ze systému odejít bez finančních ztrát.
  - Zakládá nárok na jednorázové vyrovnání i těm účastníkům, kteří uzavřeli smlouvu do 29. prosince 2023, ale nesplňují obecné podmínky (doba spoření a věk), a to z doplňkového penzijního spoření i z penzijního připojištění.
  - Stanoví, že jednorázové vyrovnání lze čerpat jen ze všech prostředků účastníka, a umožňuje započítat dobu spoření v původním penzijním připojištění nebo u jiné penzijní společnosti.
  - Přiznává účastníkům, jejichž spoření nebo připojištění zaniklo od 1. ledna 2024 do účinnosti zákona, na žádost vrácení státního příspěvku, který penzijní společnost musela vrátit státu.
  - Určuje, že o vrácení příspěvku je třeba písemně požádat penzijní společnost do 6 měsíců od účinnosti, společnost žádá ministerstvo čtvrtletně a účastníkovi vyplatí příspěvek do 1 měsíce od jeho připsání.
  - Ukládá penzijní společnosti vyplatit účastníkovi bez nároku na odbytné, který nepřevedl prostředky jinam, i jeho ostatní prostředky, a osvobozuje toto plnění od daně z příjmů fyzických osob.
  - Upravuje zákon o daních z příjmů tak, aby nová možnost předčasného odchodu podle předkladatelů nezměnila daňovou podporu produktu, a doplňuje podmínku dosažení 60 let věku; zákon má nabýt účinnosti prvním dnem měsíce po vyhlášení.
  - Podle předkladatelů se změny týkají asi 150 000 účastníků, kteří jsou dosud v systému, asi 16 000 těch, kteří odešli bez příspěvku, a asi 100 těch, kteří přišli i o vlastní prostředky; odhadují náklady státního rozpočtu na zhruba 60 milionů Kč a žádný dopad na jiné veřejné rozpočty.
  [odrážek 8]

### volání (1 dok.): 9 s, vstup 2+1585+9203 tok., výstup 1037 tok., $0.047, model claude-sonnet-5-5

**tisk 894/9 – N.z. o povinném příspěvku na produkty spoření na stáří (Viktor Vojtko, Zbyněk Stanjura, Marian Jurečka, Pavla Pivoňka Vaňková, Jiří Navrátil, Michael Kohajda, Miloš Nový, Martin Dlouhý, Jan Skopeček, Jan Bauer)**
  - Podle předkladatelů má návrh doplnit systém z roku 2025 pro zaměstnance v rizikové práci čtvrté kategorie tím, že zaměstnancům v rizikové práci třetí kategorie pomůže naspořit prostředky v III. penzijním pilíři na tzv. předdůchod, protože pro ně se mělo řešení hledat právě tam.
  - Ukládá zaměstnavateli platit měsíčně povinný příspěvek na penzijní připojištění nebo doplňkové penzijní spoření zaměstnance, který vykonává rizikovou práci zařazenou do třetí kategorie pro vibrace, zátěž chladem, zátěž teplem nebo celkovou fyzickou zátěž.
  - Stanovuje výši příspěvku na 3 % z vyměřovacího základu při 3 až 10 odpracovaných směnách rizikové práce za měsíc a na 4 % při alespoň 11 směnách; kratší či delší směny se přepočítávají na osminy směny a zaplatit je nutno do konce následujícího měsíce.
  - Podmiňuje vznik povinnosti písemným oznámením zaměstnance o uplatnění práva (s údaji o penzijní společnosti a účtu) a ukládá zaměstnavateli předem zaměstnance písemně informovat o právu na příspěvek a vydat potvrzení o jeho zaplacení.
  - Zavádí přestupky za nezaplacení příspěvku (pokuta do 2 000 000 Kč) a za porušení informační či potvrzovací povinnosti (pokuta do 200 000 Kč), které projednává inspektorát práce, a rozšiřuje na tuto oblast kontrolní působnost inspekce práce.
  - Zmírňuje podmínky čerpání předdůchodu v doplňkovém penzijním spoření u zaměstnanců, za které se platil povinný příspěvek: spořicí dobu zkracuje na 1 rok a 3 měsíce a věkovou hranici snižuje o 3 roky a 9 měsíců, přičemž podmínka se uznává i při převodu z penzijního připojištění nebo od jiné penzijní společnosti.
  - Zákon má nabýt účinnosti 1. 7. 2025 a zaměstnavatelé mají u zaměstnanců, kteří rizikovou práci vykonávají k tomuto dni, splnit informační povinnost do 15 dnů.
  - Předkladatelé uvádějí, že dopad na státní rozpočet může vzniknout u zaměstnavatelů, kteří dosud příspěvek neplatili a nově uplatní daňové osvobození do 50 000 Kč ročně a snížení základu daně.
  - Podle důvodové zprávy nelze vyloučit mírně zvýšené náklady inspekce práce a dopad na další veřejné rozpočty, pokud veřejný sektor zaměstnává osoby v rizikové práci třetí kategorie.
  [odrážek 9]

### volání (1 dok.): 16 s, vstup 2+1585+16774 tok., výstup 2255 tok., $0.090, model claude-sonnet-5-5

**tisk 381/10 – Vl. n. ústav. zákona o referendu (vláda – Jeroným Tejc)**
  - Podle předkladatelů má návrh zavést obecné celostátní referendum, které ČR na rozdíl od většiny evropských zemí nemá, jako výjimečný doplněk zastupitelské demokracie, přičemž zákonodárná pravomoc zůstane plně u Parlamentu.
  - Dává právo podat návrh na konání referenda občanovi nebo skupině občanů starších 18 let, pokud jejich návrh podpoří petice nejméně 300 000 občanů, a to do 12 měsíců od oznámení zahájení sběru podpisů vládě; návrh může podat i Parlament se souhlasem nadpoloviční většiny všech poslanců a přítomných senátorů.
  - Vyžaduje otázku jednoznačnou a srozumitelnou, na kterou lze odpovědět ano či ne, bez klamavých či hodnotících částí; v jednom referendu může být více otázek, které si neodporují.
  - Vylučuje z referenda například základní práva a svobody, změnu ústavního pořádku, státní rozpočet a daně, mezinárodní závazky, členství v EU a NATO, obranu a bezpečnost, jmenování do funkcí, soudní moc, ČNB a NKÚ; referendem také nelze schvalovat ani rušit právní předpisy.
  - Stanoví postup: vláda do 90 dnů posoudí návrh a podá jej Ústavnímu soudu, ten rozhodne do 6 měsíců o souladu s ústavním pořádkem, prezident referendum vyhlásí do 30 dnů a koná se za 90 až 180 dnů od vyhlášení, případně společně s volbami nebo jiným referendem; za nouzového stavu, stavu ohrožení státu a válečného stavu se nekoná.
  - Určuje, že výsledek je závazný, pokud pro něj hlasovala nadpoloviční většina hlasujících a ta tvoří alespoň 35 % oprávněných voličů; po dobu 5 let zavazuje prezidenta, vládu i obě komory Parlamentu, které nesmí přijmout usnesení v rozporu s ním, a ve stejné věci lze návrh podat nejdříve po 5 letech.
  - Mění Ústavu: prezident vyhlašuje referendum a jeho výsledek, Ústavní soud rozhoduje o souladu návrhu s ústavním pořádkem a zákonem o referendu a ten se řadí mezi zákony schvalované oběma komorami; podrobnosti, včetně ověření petice, kampaně a soudního přezkumu, má upravit prováděcí zákon.
  - Nabývá účinnosti prvním dnem druhého kalendářního roku následujícího po vyhlášení.
  - Podle důvodové zprávy výdaje státního rozpočtu závisí na četnosti referend; referendum o vstupu do EU v roce 2003 stálo asi 401,6 mil. Kč, volby do Evropského parlamentu 2024 asi 719,2 mil. Kč a volby do Sněmovny 2025 asi 733,8 mil. Kč, přičemž hlasování v zahraničí by náklady zvýšilo; dopady na obce budou obdobné jako u voleb a hodnocení dopadů regulace (RIA) se u ústavních zákonů nezpracovává.
  [odrážek 9]

### volání (1 dok.): 9 s, vstup 2+1585+47465 tok., výstup 1053 tok., $0.201, model claude-sonnet-5-5

**tisk 162/10 – Novela z. - občanský soudní řád (vláda – Jeroným Tejc)**
  - Podle předkladatelů má novela provést směrnici EU 2024/1069 o ochraně před strategickými žalobami proti účasti veřejnosti (SLAPP), reagovat na dva rozsudky Soudního dvora EU k doručování do ciziny a napravit podle rozsudku ESLP ve věci Machalický odškodňování při zastavení trestního stíhání pro promlčení.
  - Zavádí ochranu žalovaného před zjevně bezdůvodnými a zneužívajícími žalobami ve věcech svobody projevu a souvisejících práv týkajících se veřejného zájmu, a to i ve vnitrostátních sporech, nejen v přeshraničních.
  - Umožňuje soudu na návrh žalovaného uložit žalobci jistotu na náklady řízení při zjevném zneužití práva nebo vážné obavě z nezaplacení nákladů, nikoli však žalobci osvobozenému od soudních poplatků.
  - Umožňuje žalovanému zastoupení právnickou osobou na ochranu svobod a demokratických hodnot (se souhlasem žalovaného, přes člena či zaměstnance s právnickým vzděláním), dále přiznání práva zveřejnit rozsudek na náklady žalobce a uložení pořádkové pokuty za podání sledující zjevné zneužití práva.
  - Zakládá pravomoc českých soudů pro žalobu na náhradu škody a nákladů po zneužívajícím řízení vedeném ve třetí zemi a stanoví přednostní vyřizování žalob proti svobodě projevu.
  - Ukládá účastníkovi, v jehož zájmu se písemnost zasílá do ciziny, složit zálohu na překlad a doručení; stát ji hradí při osvobození od zálohy. Lhůta k procesnímu úkonu začne běžet až po lhůtě pro odmítnutí přijetí písemnosti, aby se nepřekrývaly.
  - Mění odškodňovací zákon tak, že při zastavení trestního stíhání pro promlčení vzniká nárok na odškodnění až po dokončení trestního řízení, v němž soud vysloví vinu bez uložení trestu, takže civilní soudy nebudou posuzovat vinu.
  - Zavádí soudní poplatek 2 000 Kč za odvolání v řízeních o náhradě škody či újmy způsobené při výkonu veřejné moci.
  - Podle předkladatelů bude dopad na státní rozpočet neutrální až pozitivní; zneužívajících žalob odhadují v řádu jednotek ročně, zálohy na překlad a poplatek za odvolání mají rozpočet příznivě ovlivnit a ubýt má žádostí o odškodnění.
  - Hodnocení dopadů regulace (RIA) nebylo podle usnesení vlády zpracováno; podnikatelé podle předkladatelů mohou být na straně žalobců i žalovaných a směrnice musí být provedena do 7. května 2026.
  [odrážek 10]

### volání (1 dok.): 10 s, vstup 2+1585+54879 tok., výstup 1133 tok., $0.231, model claude-sonnet-5-5

**tisk 293/10 – Novela z. o podmín.provozu vozidel na pozemních komunikacích (vláda – Ivan Bednárik)**
  - Podle předkladatelů má návrh odstranit nutnost návštěvy úřadu při registraci vozidel, zavést automatizaci úkonů, rozvolnit přenositelnost značek a provést unijní nařízení o nesilničních mobilních strojích a Euro 7.
  - Umožňuje podávat žádosti a oznámení k registraci vozidel přes portál Ministerstva dopravy, ruší povinnost odevzdávat staré tabulky a osvědčení a umožňuje vyzvednout nové na výdejních místech za poplatek 100 Kč.
  - Zavádí plně automatizované vyřizování portálových podání bez příloh a bez vad; žádost, jejíž podmínky nejsou splněny, se bude považovat za nepodanou a žadatel bude o důvodech informován.
  - Ruší nutnost žádat o vyřazení odcizeného vozidla z provozu a o zápis zániku ekologicky zlikvidovaného vozidla; zápis provede Ministerstvo dopravy automaticky z údajů policie a systému vozidel s ukončenou životností.
  - Stanoví, že vozidlo bez technické prohlídky a bez povinného pojištění déle než 5 let se považuje za vyřazené z provozu přímo ze zákona, a ruší řízení o vyřazení z moci úřední pro absenci pojištění.
  - Rozšiřuje přenositelnost registračních značek na jiná vozidla a ruší vylepování kontrolních nálepek na zadní tabulku; nové úkony pro dovoz z třetích zemí zavádějí uvádění údaje o proclení.
  - Provádí nařízení o nesilničních mobilních strojích (nová kategorie „U“, Ministerstvo dopravy jako schvalovací a dozorový orgán) a nařízení Euro 7 včetně nových přestupků.
  - Přidává podmínky provozu do schválení technické způsobilosti a zavádí pokuty za provozování zkušební stanice bez oprávnění (do 500 000 Kč) a technické kontroly bez osvědčení (do 50 000 Kč); upravuje zkušební a manipulační provoz, náhradní vyznačení VIN a poskytování údajů o vozidlech včetně fotografií z prohlídek.
  - Zmírňuje odnímání profesního osvědčení kontrolního technika (lhůta pro novou žádost z 5 na 2 roky) a přenáší vydávání osvědčení k přepravě nebezpečných věcí (ADR) na stanice technické kontroly.
  - Ministerstvo dopravy odhaduje náklady na úpravu registru vozidel na 21 mil. Kč a Portálu dopravy na 6 mil. Kč bez DPH, roční výpadek příjmů státního podniku CENDIS z nálepek na 35 mil. Kč a nové příjmy státního rozpočtu z poplatků na 259 mil. Kč ročně na úkor obcí.
  - Předkladatelé uvádějí, že změny zjednoduší vyřizování pro občany a firmy a výrazně sníží agendu obecních úřadů obcí s rozšířenou působností; automatické vyřazení by se mohlo týkat asi 800 000 vozidel.
  [odrážek 11]

### volání (6 dok.): 36 s, vstup 2+0+36156 tok., výstup 5036 tok., $0.195, model claude-sonnet-5-5

**SD 461/10 k tisku 94 (Vít Rakušan)**
  - Zvyšuje o 100 mil. Kč výdaje kapitoly 304 – Úřad vlády, a to v položce „výdaje spojené s činností poradních orgánů vlády“.
  - Snižuje o stejných 100 mil. Kč výdaje kapitoly 329 – Ministerstvo zemědělství, konkrétně dotace Státnímu zemědělskému intervenčnímu fondu v rámci podpory agrárního sektoru.
  - Podle autorů je přesun nezbytný pro Národní protidrogovou centrálu, protože vláda snížila rozpočet na protidrogovou politiku z 415 na 315 mil. Kč; peníze chtějí vzít z plánovaných 250 mil. Kč na program podpory zpracování zemědělských produktů, z něhož podle nich profitují hlavně velké agropodniky.
  souvislost: souvisí | důvod:  | autoři: ['Vít Rakušan', 'Barbora Urbanová']
  [odrážek 3]

**SD 2615/10 k tisku 216 (Milan Brázdil)**
  - Doplňuje do trestního zákoníku (§ 325, násilí proti úřední osobě) nový trestný čin násilí proti zdravotnickému nebo sociálnímu pracovníkovi při výkonu povolání nebo pro jeho výkon, s trestem odnětí svobody až na čtyři roky.
  - Rozšiřuje na nový čin i přísnější sazby platné pro násilí proti úřední osobě, tedy útok se zbraní, ublížení na zdraví, větší škodu, těžkou újmu na zdraví, škodu velkého rozsahu a smrt; příprava zůstává trestná.
  - Podle autora návrh chrání oba druhy pracovníků i při odvetě po skončení práce, čin je dokonán už úmyslným užitím násilí bez ublížení na zdraví a základní sazba odpovídá násilí proti úřední osobě.
  souvislost: souvisí | důvod:  | autoři: ['Milan Brázdil']
  [odrážek 3]

**SD 593/10 k tisku 11 (Benjamin Činčila)**
  - Stanoví minimální měsíční vyměřovací základ OSVČ s hlavní činností na 37,5 % průměrné mzdy, a to místo dosavadního postupného růstu (30 % v roce 2024, 35 % v roce 2025, 40 % od roku 2026); mění se zákon o pojistném na sociální zabezpečení.
  - Podle autorů je snížení na 35 % navrhované tiskem příliš výrazné a představuje nepřiměřený zásah do příjmů důchodového systému, který může časem oslabit důchodové nároky OSVČ.
  - Označují 37,5 % za kompromis mezi odpovědným hospodařením veřejných financí a snížením odvodové zátěže OSVČ.
  souvislost: souvisí | důvod:  | autoři: ['Marian Jurečka', 'Benjamin Činčila']
  [odrážek 3]

**SD 2320/10 k tisku 311 (Marian Jurečka)**
  - Zavádí daňový bonus za umístění dítěte (školkovné) v zákoně o daních z příjmů: část slevy za umístění dítěte, kterou nelze uplatnit proti dani, se vyplatí; sleva a bonus dohromady nesmějí překročit roční limit na dítě. Bonus se vyplácí ročně a vyžaduje roční příjem alespoň ve výši trojnásobku minimální mzdy.
  - Umožňuje uplatnit slevu i bonus už za zdaňovací rok 2026, přestože zákon č. 180/2026 Sb. obnovuje školkovné až od roku 2027; ustanovení o školkovném mají účinnost od 1. 1. 2027, nejdříve však den po vyhlášení.
  - Ukládá předškolním zařízením nově oznamovat údaje za rok 2026, a to do 28. 2. 2027 nebo do 30 dnů od účinnosti, podle toho, co skončí později; jejich pochybení nemá rodiče připravit o nárok, pokud nárok doloží potvrzeními.
  - Podle autorů má návrh pomoci rodičům na zkrácený úvazek, vracejícím se do práce a nízkopříjmovým samoživitelům, kterým nevratná sleva nepomůže. Dopad na rozpočty uvádějí jen v modelových scénářích (např. 250 mil. Kč při 50 000 nárocích po 5 000 Kč).
  souvislost: souvisí | důvod:  | autoři: ['Marian Jurečka', 'Jiří Vojáček', 'Benjamin Činčila', 'Monika Brzesková', 'Václav Pláteník', 'Marek Výborný', 'Marie Kršková', 'Hayato Okamura']
  [odrážek 4]

**SD 2858/9 k tisku 488 (Jakub Michálek)**
  - Vypouští z konsolidačního balíčku celou část třicátou pátou, tedy změnu zákona o zabezpečení prezidenta republiky po skončení funkce, a přečíslovává následující části a články.
  - Podle autora by jinak došlo ke změně výpočtu renty bývalých prezidentů na dynamický způsob a k výrazné valorizaci renty a náhrad zhruba o milion korun ročně.
  - Autor považuje navýšení za „nemravné“, nespravedlivé a neodůvodnitelné v době úspor a tvrdí, že nemá oporu v koaliční dohodě a zatěžuje rozpočet částkou 2 miliony korun ročně.
  souvislost: souvisí | důvod:  | autoři: ['Jakub Michálek']
  [odrážek 3]

**SD 6891/9 k tisku 876 (Michal Kučera)**
  - Upravuje podmínky statusu člena rodinného zemědělského hospodářství pro fyzické osoby sdružené ve společnosti podle občanského zákoníku (§ 2j zákona o zemědělství): stačí, aby více než polovinu osob tvořili členové jedné rodiny, kterým náleží více než 50 % hlasů a více než 50 % podílu na majetku, zisku a ztrátě; zástupce se volí z členů rodiny.
  - Rozšiřuje obsah smlouvy o sdružení předkládané SZIF (§ 2l) o určení počtu hlasů a podílu každého společníka na majetku, zisku a ztrátě; doplňuje také formální slovo „která“ v § 2j odst. 2 písm. c).
  - Podle autora vychází návrh z debaty zemědělského výboru z 13. května 2025 a má sjednotit podmínky pro fyzické a právnické osoby. Požadavek, aby všichni sdružení byli členy jedné rodiny, označuje za příliš striktní, např. při rozvodu, úmrtí nebo u druha či družky.
  souvislost: souvisí | důvod:  | autoři: []
  [odrážek 3]

### volání (3 dok.): 16 s, vstup 2+1767+23879 tok., výstup 2162 tok., $0.117, model claude-sonnet-5-5

**SD 1359/10 k tisku 67 (Libor Vondráček)**
  - Ve stavebním zákoně (§ 132 odst. 1 ve znění komplexního návrhu) vypouští větu, podle které lze o plánovací smlouvě a záměru, který je jejím předmětem, konat místní referendum jen před uzavřením smlouvy.
  - Podle autora by omezení referenda na dobu před podpisem smlouvy občanům fakticky odebralo možnost bránit se záměrům, se kterými obyvatelé nesouhlasí, a označuje je za „neúměrný zásah“ do práva na místní referendum a do přímé demokracie.
  souvislost: souvisí | důvod:  | autoři: ['Libor Vondráček']
  [odrážek 2]

**SD 1356/10 k tisku 67 (Zdeněk Hřib)**
  - V horním zákoně stanoví dolní hranici sazby úhrady z vydobytých nerostů na 5 % referenční ceny vedle stávající horní hranice 10 %; je-li sazba v nařízení vlády nižší, použije se 5 %, je-li vyšší, použije se 10 %.
  - Stavební kámen a štěrkopísky přesouvá do režimu rozpočtového určení, v němž obci náleží 64 % výnosu úhrady; dosud podle odůvodnění patřily do zbytkové kategorie, kde obec dostává 40 %, stát 50 % a kraj 10 %.
  - Nová pravidla se nepoužijí na úhradové období, které začalo před účinností zákona.
  - Podle autorů jsou sazby u řady nerostů nyní výrazně pod 5 % (kolem 1 až 2,5 %), což snižuje veřejný výnos z těžby, a těžba stavebního kamene a štěrkopísků zatěžuje obce dopravou, prašností a hlukem.
  souvislost: sporné | důvod: Mění horní zákon v oblasti úhrad z vydobytých nerostů a jejich rozdělení mezi obce, kraje a stát, zatímco tisk se týká stavebního zákona, byť jeho část pátá horní zákon také novelizuje. | autoři: ['Zdeněk Hřib', 'Olga Richterová', 'Ivan Bartoš', 'Veronika Kovářová']
  [odrážek 4]

**SD 1353/10 k tisku 67 (Karel Haas)**
  - Ve stavebním zákoně stanoví, že regulační plán se považuje za rozhodnutí v části věci v řízení o povolení záměru.
  - Stavební úřad při povolování záměru podle regulačního plánu posoudí splnění podmínek jen v rozsahu, v jakém nebyly posouzeny už při vydání plánu.
  - Podle autorů regulační plán dnes stavebníkovi ani okolí nepřináší nic podstatného; návrh se vrací k úpravě ze stavebního zákona č. 183/2006 Sb., podle níž mohl regulační plán nahradit územní rozhodnutí, aby se už vyřešené otázky neposuzovaly znovu.
  souvislost: souvisí | důvod:  | autoři: ['Karel Haas', 'Jiří Havránek']
  [odrážek 3]

### CELKEM sonnet: {'input_tokens': 16.0, 'output_tokens': 15946.0, 'cache_read_input_tokens': 9692.0, 'cache_creation_input_tokens': 206267.0, 'cost_usd': 0.986, 'sec': 120.57}

== MODEL opus
====================================================================================================
### volání (1 dok.): 11 s, vstup 2+0+7077 tok., výstup 1076 tok., $0.078, model claude-opus-5-5

**tisk 103/10 – Novela z. o elektronických úkonech a autorizované konverzi (Jan Bureš, Karel Haas, Renáta Zajíčková, Štěpán Slovák, Petr Sokol, Jana Černochová, Libor Hoppe, Jakub Janda, Petr Bendl, Jan Skopeček)**
  - Podle předkladatelů jsou cizinci, kteří pobírají české sociální dávky, pro úřady často nekontaktní, protože si datovou schránku na žádost zřídí jen málokdo a obvykle nemají v Česku trvalý pobyt, což má vést ke zpožděním, zmeškaným lhůtám a k „napětí mezi obyvatelstvem“.
  - Zavádí automatické zřízení datové schránky cizinci, kterému vznikne nárok na dávku tuzemského sociálního systému, podobně jako dnes u podnikatelů a právnických osob.
  - Ukládá úřadům, které rozhodují o dávkách státní sociální podpory, důchodech, dávkách pomoci v hmotné nouzi, nemocenském a dávkách pro osoby se zdravotním postižením, informovat Digitální a informační agenturu, když cizinci vznikne nárok na dávku, aby mu mohla schránku zřídit.
  - Předkladatelé uvádějí, že návrh nezvýší výdaje státního rozpočtu ani rozpočtů krajů a obcí, protože úřadům přibude jen prostá informační povinnost, a že rychlejší doručování může snížit náklady na obesílání cizinců, i když úsporu nelze přesně vyčíslit.
  - Podle předkladatelů může návrh krátkodobě snížit příjem cizinců, kteří po marné výzvě do datové schránky nesplní povinnosti nutné pro nárok na dávku, ale zároveň je může motivovat k hledání práce a zabránit jejich trvalé závislosti na dávkách.
  [odrážek 5]

### volání (1 dok.): 19 s, vstup 2+1585+10827 tok., výstup 1986 tok., $0.127, model claude-opus-5-5

**tisk 119/10 – Novela z. o doplňkovém penzijním spoření (Alena Schillerová, Patrik Nacher, Boris Šťastný, Tomio Okamura, Taťána Malá)**
  - Podle předkladatelů má návrh řešit situaci tzv. „uzamčených účastníků“, tedy střadatelů, kteří od 1. července 2024 kvůli přiznání starobního důchodu ztratili nárok na státní příspěvek, ale nemohli ze systému odejít bez finančních ztrát.
  - Přiznává nárok na jednorázové vyrovnání ze všech naspořených prostředků účastníkům doplňkového penzijního spoření i penzijního připojištění, kteří uzavřeli smlouvu do 29. prosince 2023, kvůli starobnímu důchodu nemají nárok na státní příspěvek a nesplňují běžné podmínky pro jednorázové vyrovnání (potřebnou dobu spoření nebo věk).
  - Stanovuje toto pravidlo jako trvalé, takže bude platit i pro účastníky, kterým státní příspěvek přestane být poskytován v budoucnu.
  - Umožňuje účastníkům, kteří ze systému vystoupili od 1. ledna 2024 do účinnosti zákona a přišli přitom o státní příspěvky, požádat penzijní společnost do 6 měsíců od účinnosti o jejich vrácení, které uhradí Ministerstvo financí a penzijní společnost vyplatí do 1 měsíce od připsání peněz.
  - Ukládá penzijním společnostem vyplatit spolu s vráceným státním příspěvkem i vlastní prostředky těm účastníkům, kteří při výstupu ze systému přišli i o ně.
  - Osvobozuje vyplacené částky od daně z příjmů fyzických osob a upravuje daňové předpisy tak, aby nová možnost předčasného výstupu nezbavila produkt statusu daňově podporovaného spoření na stáří.
  - Navrhuje účinnost od prvního dne měsíce po vyhlášení a schválení již v prvním čtení, protože podle předkladatelů je žádoucí pomoci dotčeným co nejdříve.
  - Předkladatelé uvádějí, že možnost výstupu se týká zhruba 150 000 lidí, kteří jsou dosud v systému, vrácení státního příspěvku asi 16 000 lidí a vrácení vlastních prostředků asi 100 lidí; náklady státního rozpočtu odhadují zhruba na 60 milionů Kč, podle nich spíše méně, protože o vrácení nejspíš nepožádají všichni oprávnění.
  [odrážek 8]

### volání (1 dok.): 22 s, vstup 2+1585+9199 tok., výstup 2435 tok., $0.123, model claude-opus-5-5

**tisk 894/9 – N.z. o povinném příspěvku na produkty spoření na stáří (Viktor Vojtko, Zbyněk Stanjura, Marian Jurečka, Pavla Pivoňka Vaňková, Jiří Navrátil, Michael Kohajda, Miloš Nový, Martin Dlouhý, Jan Skopeček, Jan Bauer)**
  - Podle předkladatelů má návrh pomoci zaměstnancům, kteří vykonávají rizikovou práci třetí kategorie, naspořit ve III. penzijním pilíři peníze na tzv. předdůchod a doplnit tak snížení důchodového věku, které od roku 2025 platí jen pro práci čtvrté kategorie.
  - Ukládá zaměstnavatelům od 1. 7. 2025 platit zaměstnancům vykonávajícím rizikovou práci třetí kategorie (vibrace, zátěž chladem nebo teplem, celková fyzická zátěž) příspěvek na penzijní připojištění nebo doplňkové penzijní spoření.
  - Stanoví výši příspěvku na 3 % vyměřovacího základu, pokud zaměstnanec v měsíci odpracuje 3 až 10 rizikových směn, a na 4 % při 11 a více směnách; zaměstnavatel ho zaplatí do konce následujícího měsíce.
  - Váže vznik povinnosti na písemné oznámení zaměstnance, že právo uplatňuje, s uvedením penzijní společnosti a čísla účtu; příspěvek se platí od následujícího měsíce.
  - Ukládá zaměstnavatelům písemně informovat zaměstnance o právu na příspěvek před zahájením rizikové práce (u stávajících zaměstnanců do 15 dnů od účinnosti zákona) a vydat jim potvrzení o prvním zaplacení příspěvku.
  - Zavádí pokuty až 2 000 000 Kč za nezaplacení příspěvku a až 200 000 Kč za nesplnění informační povinnosti nebo nevydání potvrzení a kontrolu svěřuje inspekci práce.
  - Zmírňuje časové podmínky pro čerpání předdůchodu z doplňkového penzijního spoření, na které zaměstnavatel platil povinný příspěvek, mimo jiné zkracuje minimální dobu výplaty na 1 rok a 3 měsíce; úleva platí i po převodu prostředků k jiné penzijní společnosti nebo z penzijního připojištění.
  - Podle předkladatelů může státní rozpočet přijít o část příjmů, protože příspěvky jsou u zaměstnanců osvobozeny od daně do 50 000 Kč ročně a zaměstnavatelům snižují základ daně; zaměstnavatelům z veřejného sektoru mohou vzniknout náklady na příspěvky a inspekci práce mírně vyšší náklady na kontrolu.
  [odrážek 8]

### volání (1 dok.): 22 s, vstup 2+1585+16770 tok., výstup 2440 tok., $0.183, model claude-opus-5-5

**tisk 381/10 – Vl. n. ústav. zákona o referendu (vláda – Jeroným Tejc)**
  - Vláda návrh zdůvodňuje tím, že Česko je jednou z mála evropských zemí bez obecné úpravy referenda; chce občanům umožnit vykonávat státní moc přímo jako výjimečný doplněk zastupitelské demokracie a posílit vliv veřejného mínění.
  - Umožňuje podat návrh na celostátní referendum občanovi nebo skupině občanů starších 18 let, pokud jej podpoří petice nejméně 300 000 dospělých občanů a návrh je podán vládě do 12 měsíců od oznámení zahájení sběru podpisů.
  - Umožňuje navrhnout referendum také Parlamentu, a to se souhlasem nadpoloviční většiny všech poslanců a nadpoloviční většiny přítomných senátorů.
  - Vylučuje z referenda mimo jiné základní práva a svobody, změny ústavního pořádku, státní rozpočet a daně, členství v EU a NATO, obranu a bezpečnost, obsazování funkcí, soudnictví, Českou národní banku a Nejvyšší kontrolní úřad; referendem nelze ani přijímat, měnit či rušit právní předpisy.
  - Ukládá vládě do 90 dnů ověřit náležitosti návrhu a předat jej Ústavnímu soudu, který má 6 měsíců na posouzení jeho souladu s ústavním pořádkem; poté prezident do 30 dnů vyhlásí referendum, které se koná za 90 až 180 dnů.
  - Spojuje referendum s volbami, pokud by připadlo na posledních 12 měsíců volebního období, a odkládá jeho vyhlášení i konání po dobu nouzového stavu, stavu ohrožení státu nebo válečného stavu.
  - Stanoví, že výsledek je závazný, pokud pro něj hlasuje nadpoloviční většina hlasujících a tato většina zároveň tvoří alespoň 35 % oprávněných voličů; takový výsledek po 5 let zavazuje prezidenta, vládu i obě komory Parlamentu, jinak má jen konzultativní povahu.
  - Dává právo hlasovat občanům od 18 let, umožňuje navrhovateli vzít návrh zpět do vyhlášení referenda a dovoluje podat nový návrh ve stejné věci až po 5 letech od vyhlášení výsledku.
  - Svěřuje v Ústavě vyhlášení referenda a jeho výsledku prezidentovi a posouzení návrhů Ústavnímu soudu, podrobnosti včetně ověřování petic, pravidel kampaně a soudního přezkumu přenechává prováděcímu zákonu, který musí schválit obě komory, a nabývá účinnosti prvním dnem druhého kalendářního roku po vyhlášení.
  - Vláda uvádí, že náklady budou záviset na četnosti referend, a pro srovnání uvádí referendum o vstupu do EU v roce 2003 (asi 401,6 mil. Kč) a volby do Evropského parlamentu 2024 (asi 719,2 mil. Kč) či do Sněmovny 2025 (asi 733,8 mil. Kč); jako hlavní riziko pro ochranu osobních údajů zmiňuje zneužití údajů podporovatelů petic, které má omezit elektronický nástroj pro sběr podpisů a pravidla prováděcího zákona.
  [odrážek 10]

### volání (1 dok.): 31 s, vstup 2+1585+47461 tok., výstup 3692 tok., $0.454, model claude-opus-5-5

**tisk 162/10 – Novela z. - občanský soudní řád (vláda – Jeroným Tejc)**
  - Vláda návrh zdůvodňuje povinností provést do 7. května 2026 unijní směrnici proti tzv. SLAPP žalobám, které mají podle ní zastrašit novináře, aktivisty, akademiky či nevládní organizace a odradit je od veřejné debaty, a také potřebou reagovat na rozsudky Soudního dvora EU o doručování do ciziny a na rozsudek Evropského soudu pro lidská práva ve věci Machalický o presumpci neviny.
  - Zavádí ochranu žalovaných, kteří čelí žalobě kvůli výkonu svobody projevu, vědeckého bádání, umělecké tvorby nebo práva shromažďovacího, sdružovacího či petičního ve věcech veřejného zájmu, včetně osob, které takovou činnost připravovaly nebo podporovaly, a to nad rámec směrnice i ve sporech bez přeshraničního prvku.
  - Umožňuje, aby žalovaného s jeho souhlasem zastupovala právnická osoba zaměřená na ochranu těchto práv nebo demokratických hodnot, a to prostřednictvím zaměstnance či člena s právnickým vzděláním.
  - Umožňuje soudu na návrh žalovaného uložit žalobci složení jistoty na náklady řízení, pokud žalobce sleduje zjevné zneužití práva nebo hrozí, že náklady neuhradí, s výjimkou žalobců osvobozených od soudních poplatků, a ukládá soudům vyřizovat tyto žaloby přednostně.
  - Umožňuje soudu přiznat žalovanému v zamítavém rozsudku právo uveřejnit rozsudek na náklady žalobce a obecně ukládat pořádkovou pokutu za jakékoli podání, které sleduje zjevné zneužití práva.
  - Umožňuje žalovanému domáhat se u českého soudu náhrady škody a nákladů po žalobci ze státu mimo EU, který proti němu v cizině vedl zneužívající řízení.
  - Ukládá účastníkovi, v jehož zájmu se písemnost doručuje do ciziny, složit zálohu na náklady jejího překladu a doručení (za osvobozené účastníky ji platí stát), a stanoví, že procesní lhůty začnou běžet až po uplynutí lhůty, v níž adresát může přijetí písemnosti odmítnout.
  - Podmiňuje právo na odškodnění za trestní stíhání zastavené pro promlčení tím, že trestní řízení bude na žádost obviněného dokončeno a trestní soud rozhodne o vině, takže civilní soudy již nebudou trestněprávní otázky samy posuzovat.
  - Zavádí soudní poplatek 2 000 Kč za odvolání v řízeních o náhradě škody nebo jiné újmy způsobené výkonem veřejné moci, například nezákonným rozhodnutím, rozhodnutím o vazbě nebo nesprávným úředním postupem.
  - Vláda očekává neutrální či spíše pozitivní dopad na státní rozpočet, počet zneužívajících žalob odhaduje na jednotky ročně a úspory čeká ze záloh na překlad a doručení, z menšího počtu žádostí o odškodnění a z nového poplatku; hodnocení dopadů regulace (RIA) zpracováno nebylo.
  [odrážek 10]

### volání (1 dok.): 26 s, vstup 2+1585+54874 tok., výstup 2874 tok., $0.497, model claude-opus-5-5

**tisk 293/10 – Novela z. o podmín.provozu vozidel na pozemních komunikacích (vláda – Ivan Bednárik)**
  - Vláda návrh zdůvodňuje tím, že dnes nelze vyřídit všechny úkony spojené s registrací vozidel bez návštěvy úřadu, a chce je proto digitalizovat a částečně automatizovat; zároveň upravuje české právo podle dvou nařízení EU, o nesilničních mobilních strojích a Euro 7.
  - Umožňuje podávat žádosti a oznámení k registraci vozidel přes Portál dopravy s elektronickými kopiemi příloh a vyzvednout si nové tabulky nebo osvědčení o registraci na výdejním místě za poplatek 100 Kč.
  - Ruší povinnost odevzdávat úřadu staré tabulky a osvědčení, které má provozovatel místo toho zlikvidovat nebo odevzdat, a za jízdu s nepřidělenou značkou nebo porušení povinnosti likvidace stanoví pokutu až 50 000 Kč.
  - Zavádí automatické vyřízení bezvadných portálových podání bez příloh bez účasti úředníka a automatický zápis vyřazení odcizeného vozidla nahlášeného policii i zániku vozidla předaného k ekologické likvidaci, bez žádosti vlastníka.
  - Považuje za vyřazená z provozu přímo ze zákona vozidla, která déle než 5 let nemají povinné ručení a zároveň jsou více než 5 let po termínu technické prohlídky; provozovatel může kdykoli požádat o ukončení vyřazení.
  - Umožňuje převést i běžnou registrační značku na jiné vozidlo nebo si ji rezervovat na 6 měsíců a v souvislosti s tím ruší nálepky s termínem technické prohlídky na zadní tabulce.
  - Mění správní poplatky za registraci i schvalování vozidel tak, aby se platily už za přijetí žádosti a nezávisely na parametrech vozidla, a poplatky z portálových podání převádí v plné výši do státního rozpočtu.
  - Zavádí pro nesilniční mobilní stroje kategorii vozidel „U“ se schvalováním a dozorem Ministerstva dopravy od 1. července 2027 a stanoví přestupky za porušení nařízení Euro 7, například za montáž neschválených dílů nebo nedovolené zásahy do vozidla, a to i pro opravny.
  - Upravuje schvalování a provoz vozidel: umožňuje spojit schválení s provozními podmínkami, svěřuje posouzení dovezených vozidel schválených mimo EU technickým zkušebnám, osvědčení pro přepravu nebezpečných věcí stanicím technické kontroly, zpřísňuje postih zkušebních stanic bez oprávnění (až 500 000 Kč), zkracuje zákaz činnosti kontrolních techniků z 5 na 2 roky, upravuje zkušební a manipulační provoz, náhradní vyznačení VIN a zveřejňování údajů o vozidlech včetně anonymizovaných fotografií z prohlídek.
  - Ministerstvo dopravy odhaduje náklady na úpravu informačních systémů na 21 mil. Kč u registru vozidel a 6 mil. Kč u portálu (bez DPH), přesun asi 259 mil. Kč ročně z poplatků obcí do státního rozpočtu, úsporu desítek tisíc hodin práce úředníků, roční výpadek příjmů státního podniku CENDIS ve výši 35 mil. Kč a vyřazení zhruba 800 000 dlouhodobě nepojištěných vozidel.
  [odrážek 10]


== OPUS – pozměňovací návrhy (opakovaný běh)
### volání (6 dok.): 49 s, vstup 2+0+36168 tok., výstup 5854 tok., $0.406, model claude-opus-5-5

**SD 461/10 k tisku 94 (Vít Rakušan)**
  - Zvyšuje výdaje kapitoly Úřad vlády ČR na činnost poradních orgánů vlády o 100 milionů Kč.
  - Snižuje o stejných 100 milionů Kč výdaje kapitoly Ministerstvo zemědělství na podporu agrárního sektoru, konkrétně dotaci Státnímu zemědělskému intervenčnímu fondu.
  - Zdůvodňuje to potřebou udržet a posílit Národní protidrogovou centrálu, protože podle autorů roste nabídka rizikových drog a vláda Andreje Babiše snížila rozpočet na protidrogovou politiku ze 415 na 315 milionů Kč.
  - Podle autorů se mají peníze vzít z programu na podporu zpracování zemědělských produktů za 250 milionů Kč, „z nějž mají profitovat hlavně velké agropodniky“.
  souvislost: souvisí | důvod:  | autoři: ['Vít Rakušan', 'Barbora Urbanová']
  [odrážek 4]

**SD 2615/10 k tisku 216 (Milan Brázdil)**
  - Doplňuje do trestního zákoníku nový trestný čin násilí proti zdravotnickému nebo sociálnímu pracovníkovi, a to při výkonu povolání i jako odvetu za něj, s trestem odnětí svobody až na čtyři roky.
  - Rozšiřuje na tento čin přísnější tresty, které platí pro násilí proti úřední osobě: 6 měsíců až 6 let při útoku se zbraní, ublížení na zdraví nebo větší škodě, 3 až 12 let při těžké újmě na zdraví nebo škodě velkého rozsahu a 8 až 16 let při způsobení smrti.
  - Zdůvodňuje to tím, že napadení zdravotníka nebo sociálního pracovníka může přerušit poskytovanou pomoc a že ochrana má platit i při útoku po skončení práce; sazbu autor stanoví stejnou jako u násilí proti úřední osobě.
  souvislost: sporné | důvod: Mění trestní zákoník doplněním trestného činu násilí proti zdravotnickým a sociálním pracovníkům, tisk se v tomtéž zákoně týká postihu tajného podání návykové látky (spikingu). | autoři: ['Milan Brázdil']
  [odrážek 3]

**SD 593/10 k tisku 11 (Benjamin Činčila)**
  - Stanoví minimální měsíční vyměřovací základ pro pojistné u OSVČ s hlavní činností na 37,5 % průměrné mzdy, místo 35 % navrhovaných v tisku a 40 % podle platného zákona od roku 2026.
  - Podle autorů je snížení na 35 % „nepřiměřený zásah“ do příjmů důchodového systému a může oslabit budoucí důchody OSVČ, proto navrhují kompromis mezi hospodařením veřejných financí a snížením odvodové zátěže OSVČ.
  souvislost: souvisí | důvod:  | autoři: ['Marian Jurečka', 'Benjamin Činčila']
  [odrážek 2]

**SD 2320/10 k tisku 311 (Marian Jurečka)**
  - Zavádí daňový bonus za umístění dítěte (školkovné): část slevy, kterou rodič nevyužije kvůli nízké nebo nulové dani, se mu vyplatí, přičemž sleva a bonus dohromady nesmějí překročit roční strop ve výši minimální mzdy na dítě.
  - Podmiňuje výplatu bonusu ročním příjmem ze zaměstnání nebo podnikání alespoň ve výši trojnásobku minimální mzdy, tedy 67 200 Kč za rok 2026; bonus se uplatní jednou ročně v daňovém přiznání nebo v ročním zúčtování, ne měsíčně.
  - Umožňuje uplatnit slevu i bonus již za rok 2026 a ukládá školkám oznámit údaje za rok 2026 do 28. února 2027, případně do 30 dnů od účinnosti, pokud tato lhůta skončí později; ustanovení o školkovném mají platit od 1. ledna 2027.
  - Podle autorů má návrh pomoci pracujícím rodičům na zkrácený úvazek, rodičům vracejícím se do práce a nízkopříjmovým samoživitelům; náklady modelově odhadují na 50 až 500 milionů Kč ročně podle počtu nových nároků.
  souvislost: sporné | důvod: Mění zákon o daních z příjmů v oblasti slevy a bonusu za umístění dítěte, tisk se v tomtéž zákoně týká mimořádné sektorové daně pro zpracovatele ropy. | autoři: ['Marian Jurečka', 'Jiří Vojáček', 'Benjamin Činčila', 'Monika Brzesková', 'Václav Pláteník', 'Marek Výborný', 'Marie Kršková', 'Hayato Okamura']
  [odrážek 4]

**SD 2858/9 k tisku 488 (Jakub Michálek)**
  - Vypouští z konsolidačního balíčku část třicátou pátou, která podle přiloženého znění mění zákon o zabezpečení prezidenta republiky po skončení funkce a zavádí dynamický výpočet, tedy valorizaci renty bývalých prezidentů.
  - Autor zvýšení renty a náhrad bývalých prezidentů v době úspor označuje za „nemravné“; podle něj nemá oporu v koaliční dohodě a zatěžuje státní rozpočet částkou 2 miliony Kč ročně.
  souvislost: souvisí | důvod:  | autoři: ['Jakub Michálek']
  [odrážek 2]

**SD 6891/9 k tisku 876 (Michal Kučera)**
  - Zmírňuje podmínky pro status člena rodinného zemědělského hospodářství u fyzických osob sdružených ve společnosti podle občanského zákoníku: nemusí jít jen o členy jedné rodiny, stačí, když rodina tvoří víc než polovinu společníků a má víc než 50 % hlasů i podílu na majetku, zisku a ztrátě.
  - Mění pravidlo, podle něhož společníci určovali osobu „ze svého středu“, tak, že ji budou určovat z členů této rodiny.
  - Doplňuje, že smlouva o sdružení, kterou žadatel předkládá Státnímu zemědělskému intervenčnímu fondu, musí uvádět počet hlasů každého společníka a jeho podíl na majetku, zisku a ztrátě; ostatní úpravy jsou formální.
  - Podle odůvodnění je požadavek, aby všichni společníci byli členy jedné rodiny, příliš striktní, například po rozvodu nebo u druha či družky, a nová pravidla mají zůstat snadno kontrolovatelná.
  souvislost: souvisí | důvod:  | autoři: []
  [odrážek 4]

### volání (3 dok.): 20 s, vstup 2+1781+23876 tok., výstup 2108 tok., $0.234, model claude-opus-5-5

**SD 1359/10 k tisku 67 (Libor Vondráček)**
  - Vypouští z komplexního pozměňovacího návrhu větu, podle které by se místní referendum o plánovací smlouvě mezi obcí a stavebníkem a o záměru, který je jejím předmětem, smělo konat pouze před uzavřením této smlouvy.
  - Umožňuje tak občanům konat místní referendum o plánovací smlouvě i po jejím uzavření, pokud jsou splněny podmínky zákona o místním referendu.
  - Podle autora by navržené omezení představovalo „neúměrný zásah“ do práva na místní referendum a oslabilo principy místní samosprávy a přímé demokracie, například když zastupitelstvo uzavře smlouvu bez dostatečné veřejné diskuse nebo když po podpisu vyjdou najevo nové skutečnosti.
  souvislost: souvisí | důvod:  | autoři: ['Libor Vondráček']
  [odrážek 3]

**SD 1356/10 k tisku 67 (Zdeněk Hřib)**
  - Zavádí v horním zákoně minimální sazbu úhrady z vydobytých nerostů ve výši 5 % referenční ceny, takže vláda bude moci stanovit sazby jen v rozmezí 5 až 10 %; je-li sazba v nařízení vlády nižší, platí přímo ze zákona 5 %.
  - Zvyšuje podíl obcí na výnosu úhrady za těžbu stavebního kamene a štěrkopísků ze 40 % na 64 %; dosud z něj šlo 50 % do státního rozpočtu a 10 % kraji.
  - Stanoví, že pro úhradové období, které začalo před účinností zákona, platí dosavadní pravidla.
  - Podle autorů jsou dnes sazby u řady nerostů výrazně pod 5 %, u některých kolem 1 až 2,5 %, a obce nesou významnou část dopadů těžby, například nákladní dopravu, prašnost a hluk.
  souvislost: souvisí | důvod:  | autoři: ['Zdeněk Hřib', 'Olga Richterová', 'Ivan Bartoš', 'Veronika Kovářová']
  [odrážek 4]

**SD 1353/10 k tisku 67 (Karel Haas)**
  - Doplňuje do stavebního zákona, že vydaný regulační plán se považuje za rozhodnutí o části věci v řízení o povolení záměru.
  - Stanoví, že stavební úřad u takového záměru posuzuje podmínky povolení, včetně závazných stanovisek dotčených orgánů, vyjádření vlastníků sítí a námitek účastníků, jen v rozsahu, v jakém nebyly posouzeny při vydání regulačního plánu.
  - Podle autorů pořízení regulačního plánu dnes stavebníkovi ani okolí nic podstatného nepřináší; návrh se proto podle nich vrací k dřívější úpravě, kdy regulační plán mohl nahradit územní rozhodnutí, aby se jednou vyřešené otázky neposuzovaly znovu.
  souvislost: souvisí | důvod:  | autoři: ['Karel Haas', 'Jiří Havránek']
  [odrážek 3]

### CELKEM opus: {'input_tokens': 4.0, 'output_tokens': 7962.0, 'cache_read_input_tokens': 1781.0, 'cache_creation_input_tokens': 60044.0, 'cost_usd': 0.64, 'sec': 68.197}
```

## Opus medium – výstup (10. 12. 2026)

```
== MODEL opus@medium
====================================================================================================
### volání (1 dok.): 8 s, vstup 2+0+7077 tok., výstup 683 tok., $0.070, model claude-opus-5-5

**tisk 103/10 – Novela z. o elektronických úkonech a autorizované konverzi (Jan Bureš, Karel Haas, Renáta Zajíčková, Štěpán Slovák, Petr Sokol, Jana Černochová, Libor Hoppe, Jakub Janda, Petr Bendl, Jan Skopeček)**
  - Podle předkladatelů má návrh řešit to, že cizinci pobírající české sociální dávky si datovou schránku zřizují jen výjimečně, takže jsou pro úřady obtížně kontaktní, a to i kvůli chybějícímu trvalému pobytu v Česku.
  - Zavádí automatické zřízení datové schránky cizincům, kterým vznikne nárok na dávku tuzemského sociálního systému, a to i když v Česku nepodnikají.
  - Ukládá úřadům, které dávky přiznávají, informovat Digitální a informační agenturu o vzniku nároku cizince na dávku, aby mu mohla datovou schránku zřídit.
  - Zavádí tuto informační povinnost u dávek státní sociální podpory, důchodového a nemocenského pojištění, pomoci v hmotné nouzi a dávek pro osoby se zdravotním postižením, aniž by měnil podmínky nároku na tyto dávky.
  - Předkladatelé neočekávají zvýšení výdajů státního rozpočtu a připouštějí úspory na doručování písemností cizincům, jejichž výši však podle nich nelze přesně odhadnout.
  - Předkladatelé uvádějí, že cizinci, kteří nesplní povinnosti potřebné pro nárok na dávku ani po výzvě do datové schránky, mohou krátkodobě přijít o část příjmu, což má podle nich zároveň motivovat k hledání práce a omezit dlouhodobou závislost na dávkách.
  [odrážek 6]

### volání (1 dok.): 7 s, vstup 2+1585+10827 tok., výstup 719 tok., $0.101, model claude-opus-5-5

**tisk 119/10 – Novela z. o doplňkovém penzijním spoření (Alena Schillerová, Patrik Nacher, Boris Šťastný, Tomio Okamura, Taťána Malá)**
  - Podle předkladatelů má řešit situaci tzv. „uzamčených účastníků“ penzijního spoření a připojištění, kteří od 1. července 2024 kvůli přiznání starobního důchodu ztratili nárok na státní příspěvek, ale nemohli ze systému vystoupit bez finančních ztrát.
  - Zakládá nárok na jednorázové vyrovnání ze všech prostředků účastníkům, kteří uzavřeli smlouvu do 29. prosince 2023 a nesplňují obecné podmínky pro jednorázové vyrovnání ani pro nárok na státní příspěvek, a to i do budoucna pro ty, kterým se důchod přizná později.
  - Ukládá Ministerstvu financí vrátit státní příspěvek účastníkům, kteří od 1. ledna 2024 do účinnosti zákona ze systému vystoupili a o příspěvek kvůli tomu přišli, pokud o něj do 6 měsíců od účinnosti zákona písemně požádají svou penzijní společnost.
  - Ukládá penzijním společnostem vyplatit vrácený příspěvek do 1 měsíce od jeho připsání a účastníkům, kteří při výstupu přišli i o vlastní prostředky, vyplatit také tyto prostředky.
  - Osvobozuje vyplacená plnění od daně z příjmů fyzických osob a zajišťuje, že produkt kvůli nové možnosti předčasného výstupu nepřestane být daňově podporovaným spořením na stáří.
  - Stanoví účinnost od prvního dne měsíce následujícího po vyhlášení a předkladatelé navrhují schválení již v prvém čtení.
  - Předkladatelé uvádějí, že možnost bezztrátového výstupu se týká asi 150 000 lidí, vrácení státního příspěvku asi 16 000 lidí a vrácení vlastních prostředků asi 100 lidí, přičemž náklady státního rozpočtu odhadují zhruba na 60 milionů Kč.
  [odrážek 7]

### volání (1 dok.): 14 s, vstup 2+1585+9198 tok., výstup 1475 tok., $0.103, model claude-opus-5-5

**tisk 894/9 – N.z. o povinném příspěvku na produkty spoření na stáří (Viktor Vojtko, Zbyněk Stanjura, Marian Jurečka, Pavla Pivoňka Vaňková, Jiří Navrátil, Michael Kohajda, Miloš Nový, Martin Dlouhý, Jan Skopeček, Jan Bauer)**
  - Podle předkladatelů má návrh pomoci zaměstnancům v rizikové práci třetí kategorie naspořit ve třetím penzijním pilíři peníze na tzv. předdůchod, protože tito zaměstnanci byli při projednávání loňské důchodové novely vyřazeni ze snížení důchodového věku, které nakonec platí jen pro práci čtvrté kategorie.
  - Ukládá zaměstnavatelům od 1. července 2025 měsíčně platit zaměstnanci na penzijní připojištění nebo doplňkové penzijní spoření povinný příspěvek, pokud vykonává rizikovou práci třetí kategorie kvůli vibracím, chladu, teplu nebo celkové fyzické zátěži.
  - Stanoví výši příspěvku na 3 % vyměřovacího základu, pokud zaměstnanec v měsíci odpracuje 3 až 10 rizikových směn, a na 4 %, pokud jich odpracuje alespoň 11; zaměstnavatel příspěvek zaplatí do konce následujícího měsíce.
  - Přiznává právo na příspěvek až od měsíce následujícího poté, co o něj zaměstnanec písemně požádá a uvede svou penzijní společnost a číslo účtu.
  - Ukládá zaměstnavateli písemně informovat zaměstnance o právu na příspěvek před zahájením rizikové práce (u stávajících zaměstnanců do 15 dnů od účinnosti zákona) a vydat mu potvrzení o prvním zaplacení příspěvku.
  - Zavádí pokuty do 2 milionů Kč za nezaplacení příspěvku a do 200 000 Kč za nesplnění informační povinnosti nebo nevydání potvrzení; dodržování zákona bude kontrolovat inspekce práce.
  - Zmírňuje u spoření, na které zaměstnavatel platil povinný příspěvek, podmínky pro čerpání předdůchodu: minimální doba spoření klesá na 1 rok a 3 měsíce a věková hranice pro čerpání se snižuje o 3 roky a 9 měsíců.
  - Předkladatelé uvádějí, že státní rozpočet může přijít o daňové příjmy, protože příspěvky zaměstnavatele jsou do 50 000 Kč ročně osvobozené od daně a zaměstnavatelům snižují základ daně.
  - Předkladatelé dále nevylučují mírně vyšší náklady inspekce práce a náklady veřejných zaměstnavatelů, pokud zaměstnávají lidi v takto rizikové práci.
  [odrážek 9]

### volání (1 dok.): 19 s, vstup 2+1585+16770 tok., výstup 2177 tok., $0.178, model claude-opus-5-5

**tisk 381/10 – Vl. n. ústav. zákona o referendu (vláda – Jeroným Tejc)**
  - Vláda návrh zdůvodňuje tím, že Česká republika je jednou z mála evropských zemí bez obecného zákona o referendu; podle ní má referendum výjimečně doplnit zastupitelskou demokracii, umožnit občanům rozhodovat o zásadních otázkách přímo a zvýšit vliv veřejného mínění na výkon moci.
  - Zavádí celostátní referendum, které může navrhnout občan nebo skupina občanů starších 18 let s peticí alespoň 300 000 občanů, podanou vládě do 12 měsíců od oznámení začátku sběru podpisů.
  - Umožňuje navrhnout referendum také Parlamentu, a to se souhlasem nadpoloviční většiny všech poslanců a nadpoloviční většiny přítomných senátorů.
  - Vylučuje z referenda mimo jiné základní práva a svobody, změny ústavního pořádku, státní rozpočet a daně, členství v EU a NATO, obranu a bezpečnost, jmenování a odvolávání osob, soudy, Českou národní banku a Nejvyšší kontrolní úřad; referendem také nelze přijímat, měnit ani rušit právní předpisy.
  - Ukládá vládě do 90 dnů ověřit náležitosti návrhu a předat ho Ústavnímu soudu, který do 6 měsíců posoudí jeho soulad s ústavním pořádkem; prezident pak referendum vyhlásí do 30 dnů a koná se za 90 až 180 dní.
  - Stanoví, že referendum v posledních 12 měsících volebního období se spojí s volbami a během nouzového stavu, stavu ohrožení státu nebo válečného stavu se nekoná.
  - Stanoví, že výsledek je závazný, pokud pro něj hlasuje nadpoloviční většina hlasujících a zároveň alespoň 35 % oprávněných voličů; takový výsledek zavazuje na 5 let prezidenta, vládu i obě komory Parlamentu, jinak má jen konzultativní povahu a o stejné věci lze hlasovat znovu nejdříve po 5 letech.
  - Svěřuje hlasovací právo občanům od 18 let a podrobnosti, jako je ověřování podpisů, kampaň a soudní přezkum, ponechává prováděcímu zákonu, který musí schválit obě komory; účinnost nastává prvním dnem druhého kalendářního roku po vyhlášení.
  - Vláda uvádí, že náklady budou záviset na počtu konaných referend; pro srovnání stálo referendum o vstupu do EU v roce 2003 asi 401,6 mil. Kč a volby do Poslanecké sněmovny v roce 2025 asi 733,8 mil. Kč, přičemž hlasování v zahraničí by náklady zvýšilo.
  - Jako hlavní riziko vláda uvádí možný únik údajů podporovatelů petice, které mohou prozrazovat jejich politické názory; ochranu údajů má zajistit prováděcí zákon a elektronický nástroj pro sběr podpisů.
  [odrážek 10]

### volání (1 dok.): 17 s, vstup 2+1585+47462 tok., výstup 1813 tok., $0.416, model claude-opus-5-5

**tisk 162/10 – Novela z. - občanský soudní řád (vláda – Jeroným Tejc)**
  - Vláda návrh zdůvodňuje povinností převzít do 7. května 2026 evropskou směrnici o ochraně osob zapojených do veřejné debaty před zneužívajícími žalobami (tzv. SLAPP), dále rozsudky Soudního dvora EU o doručování do ciziny a rozsudkem Evropského soudu pro lidská práva ve věci Machalický, podle něhož civilní soudy porušily presumpci neviny.
  - Zavádí zvláštní ochranu pro žalované kvůli svému projevu, vědecké či umělecké činnosti, shromažďování, sdružování nebo peticím a kvůli činnostem s nimi přímo spojeným, pokud se týkají věcí veřejného zájmu; ochrana se nad rámec směrnice vztahuje i na čistě vnitrostátní spory a takové žaloby mají soudy vyřizovat přednostně.
  - Umožňuje soudu na návrh žalovaného uložit žalobci složení jistoty na náklady řízení, pokud žalobce zjevně zneužívá právo nebo hrozí, že náklady neuhradí; jistotu nelze uložit žalobci osvobozenému od soudních poplatků.
  - Umožňuje, aby žalovaného s jeho souhlasem zastupovala právnická osoba zaměřená na ochranu těchto práv nebo demokratických hodnot, a to prostřednictvím člena či zaměstnance s vysokoškolským právnickým vzděláním.
  - Umožňuje soudu přiznat žalovanému v zamítavém rozsudku právo uveřejnit rozsudek na náklady žalobce a v jakémkoli řízení uložit pořádkovou pokutu za podání, které sleduje zjevné zneužití práva.
  - Umožňuje osobám, proti nimž osoba ze země mimo EU vedla v cizině zneužívající řízení, domáhat se náhrady škody a nákladů u českého soudu.
  - Ukládá účastníkovi, v jehož zájmu se písemnost doručuje do ciziny, zaplatit zálohu na náklady jejího překladu a doručení (za osvobozené účastníky platí stát) a stanoví, že lhůta k procesnímu úkonu začne běžet až po uplynutí lhůty k odmítnutí přijetí písemnosti.
  - Podmiňuje odškodnění za trestní stíhání zastavené pro promlčení tím, že obviněný si vymůže pokračování trestního řízení, v němž soud vysloví vinu, ale neuloží trest, aby civilní soudy samy neposuzovaly vinu; zavádí také soudní poplatek 2 000 Kč za odvolání v řízeních o náhradu škody způsobené výkonem veřejné moci.
  - Vláda očekává neutrální až spíše příznivý dopad na státní rozpočet díky úsporám na překladech, menšímu počtu žádostí o odškodnění a novému poplatku; počet zneužívajících žalob odhaduje v řádu jednotek ročně.
  [odrážek 9]

### volání (1 dok.): 29 s, vstup 2+1585+54876 tok., výstup 3148 tok., $0.502, model claude-opus-5-5

**tisk 293/10 – Novela z. o podmín.provozu vozidel na pozemních komunikacích (vláda – Ivan Bednárik)**
  - Vláda návrh zdůvodňuje tím, že dosavadní úprava neumožňuje vyřídit všechny úkony spojené s registrací vozidel bez návštěvy úřadu, a zároveň jím přizpůsobuje české právo unijním nařízením o nesilničních mobilních strojích a Euro 7.
  - Umožňuje podávat žádosti a oznámení k registraci vozidel přes Portál dopravy Ministerstva dopravy, přikládat doklady jen jako elektronické kopie, platit poplatky bezhotovostně a převzít tabulky a osvědčení o registraci na výdejním místě za poplatek 100 Kč, přičemž převzetí na úřadě zůstává zachováno.
  - Ruší povinnost odevzdávat úřadu staré tabulky a osvědčení o registraci (s výjimkou osvědčení z jiného státu EU), které má provozovatel místo toho zlikvidovat, nebo odevzdat, a za provoz vozidla se značkou, která mu není přidělena, zavádí pokutu až 50 000 Kč pro provozovatele i řidiče.
  - Zavádí automatické vyřízení bezvadných portálových podání bez příloh bez účasti úředníka (kromě např. značek na přání a úkonů s emisním poplatkem), přičemž žádost s nesplněnou podmínkou, která se nedokládá přílohou, se považuje za nepodanou.
  - Stanoví, že vozidla vedená policií jako odcizená se automaticky vyřadí z provozu, ekologicky zlikvidovaná vozidla se automaticky zapíší jako zaniklá a vozidla déle než 5 let bez technické prohlídky i bez povinného ručení se považují za vyřazená přímo ze zákona, což se podle vlády může týkat asi 800 000 vozidel.
  - Umožňuje přenést i běžnou registrační značku na jiné vozidlo nebo ji rezervovat na 6 měsíců a v souvislosti s tím ruší nálepky s termínem technické prohlídky na zadní tabulce.
  - Mění správní poplatky tak, že se platí již za přijetí žádosti, u registrace nezávisí na parametrech vozidla a u schvalování se dílčím způsobem zvyšují, a poplatky za podání přes portál převádí v plné výši do státního rozpočtu místo obcím.
  - Zavádí kategorii vozidel U pro nesilniční mobilní stroje se schvalováním a dozorem nad trhem Ministerstvem dopravy a přestupky za porušení nařízení Euro 7, včetně montáže neschválených komponent a nedovolených zásahů do vozidel servisy.
  - Dále mimo jiné umožňuje stanovit při schválení vozidla podmínky jeho provozu, svěřuje posuzování dovezených vozidel schválených mimo EU technickým zkušebnám, zavádí pokutu až 500 000 Kč za provoz zkušební stanice bez oprávnění, přenáší vydávání osvědčení pro přepravu nebezpečných věcí na stanice technické kontroly, zjednodušuje zkušební a manipulační provoz, upravuje náhradní vyznačení VIN a zveřejňování údajů a fotografií z prohlídek, žádá v žádosti o zápis dovezeného vozidla údaj z celního řízení a zkracuje zákaz činnosti kontrolních techniků po odnětí osvědčení z 5 na 2 roky.
  - Ministerstvo dopravy odhaduje náklady na úpravu informačních systémů na 21 mil. Kč (registr vozidel) a 6 mil. Kč (portál) bez DPH, přesun zhruba 259 mil. Kč ročně z příjmů obcí do státního rozpočtu při úspoře desítek tisíc hodin práce úředníků a roční výpadek příjmů státního podniku CENDIS z nálepek ve výši 35 mil. Kč.
  [odrážek 10]

### volání (6 dok.): 36 s, vstup 2+0+36167 tok., výstup 4075 tok., $0.371, model claude-opus-5-5

**SD 461/10 k tisku 94 (Vít Rakušan)**
  - Přesouvá 100 mil. Kč z kapitoly Ministerstva zemědělství, konkrétně z dotace Státnímu zemědělskému intervenčnímu fondu v rámci podpory agrárního sektoru, do kapitoly Úřadu vlády na výdaje spojené s činností poradních orgánů vlády.
  - Podle autorů mají peníze posílit Národní protidrogovou centrálu, protože vláda snížila rozpočet na protidrogovou politiku z 415 na 315 mil. Kč a drogový trh se podle nich vyvíjí nepříznivě.
  - Peníze podle autorů mají pocházet z plánovaného programu na podporu zpracování zemědělských produktů za 250 mil. Kč, z něhož mají podle nich „profitovat hlavně velké agropodniky“.
  souvislost: souvisí | důvod:  | autoři: ['Vít Rakušan', 'Barbora Urbanová']
  [odrážek 3]

**SD 2615/10 k tisku 216 (Milan Brázdil)**
  - Zavádí do trestního zákoníku nový trestný čin násilí proti zdravotnickému nebo sociálnímu pracovníkovi při výkonu jeho povolání nebo kvůli němu, s trestem odnětí svobody až na čtyři roky.
  - Vztahuje na tento čin přísnější tresty, které platí pro násilí proti úřední osobě: od šesti měsíců do šesti let při použití zbraně nebo ublížení na zdraví a až šestnáct let při způsobení smrti.
  - Zdůvodňuje to tím, že napadení může přerušit poskytovanou pomoc, a chce, aby ochrana platila i při útoku po skončení práce jako odvetě za provedený úkon.
  souvislost: souvisí | důvod:  | autoři: ['Milan Brázdil']
  [odrážek 3]

**SD 593/10 k tisku 11 (Benjamin Činčila)**
  - Stanoví minimální měsíční vyměřovací základ pro pojistné OSVČ s hlavní samostatnou výdělečnou činností na 37,5 % průměrné mzdy, místo 35 % navrhovaných v tisku a 40 % platných od roku 2026.
  - Podle autorů by snížení na 35 % nepřiměřeně zasáhlo do příjmů důchodového systému a oslabilo budoucí důchody OSVČ, a 37,5 % proto považují za kompromis mezi odpovědným hospodařením a nižšími odvody.
  souvislost: souvisí | důvod:  | autoři: ['Marian Jurečka', 'Benjamin Činčila']
  [odrážek 2]

**SD 2320/10 k tisku 311 (Marian Jurečka)**
  - Doplňuje do zákona o daních z příjmů vratný daňový bonus za umístění dítěte (školkovné): část slevy, kterou nelze uplatnit kvůli nízké nebo nulové dani, se rodiči vyplatí, a to společně se slevou nejvýše do výše minimální mzdy na dítě za rok.
  - Podmiňuje bonus ročním příjmem ze zaměstnání nebo podnikání alespoň ve výši trojnásobku minimální mzdy, za rok 2026 tedy 67 200 Kč, a vyplácí ho jednou ročně v daňovém přiznání nebo ročním zúčtování.
  - Umožňuje uplatnit slevu i bonus již za rok 2026 a předškolním zařízením ukládá oznámit údaje za tento rok do 28. února 2027 nebo do 30 dnů od účinnosti, podle toho, co nastane později.
  - Podle autorů má návrh pomoci pracujícím rodičům na zkrácený úvazek, rodičům vracejícím se do práce a nízkopříjmovým samoživitelům, kterým nevratná sleva pomáhá málo nebo vůbec.
  souvislost: souvisí | důvod:  | autoři: ['Marian Jurečka', 'Jiří Vojáček', 'Benjamin Činčila', 'Monika Brzesková', 'Václav Pláteník', 'Marek Výborný', 'Marie Kršková', 'Hayato Okamura']
  [odrážek 4]

**SD 2858/9 k tisku 488 (Jakub Michálek)**
  - Vypouští z konsolidačního balíčku část třicátou pátou, která měnila zákon o zabezpečení prezidenta republiky po skončení funkce a zaváděla dynamický výpočet a valorizaci renty bývalých prezidentů.
  - Podle autora nemá navýšení renty a náhrad bývalých prezidentů oporu v koaliční dohodě a v době úspor ho považuje za „nemravné“, „nespravedlivé a neodůvodnitelné“.
  souvislost: souvisí | důvod:  | autoři: ['Jakub Michálek']
  [odrážek 2]

**SD 6891/9 k tisku 876 (Michal Kučera)**
  - Zmírňuje podmínku pro status člena rodinného zemědělského hospodářství: místo toho, aby všichni společníci ve společnosti podle občanského zákoníku byli členy jedné rodiny, stačí, aby rodina tvořila více než polovinu společníků a měla většinu hlasů i podílu na majetku, zisku a ztrátě.
  - Vyžaduje, aby zástupce společnosti byl vybrán z členů této rodiny a aby smlouva o společnosti předkládaná Státnímu zemědělskému intervenčnímu fondu určovala hlasy a podíly jednotlivých společníků.
  - Podle autora je současný požadavek příliš přísný, například vůči bývalým švagrům po rozvodu nebo úmrtí či vůči druhovi a družce, a navržené podmínky lze snadno kontrolovat.
  souvislost: souvisí | důvod:  | autoři: []
  [odrážek 3]

### volání (3 dok.): 19 s, vstup 2+1781+23875 tok., výstup 2011 tok., $0.232, model claude-opus-5-5

**SD 1359/10 k tisku 67 (Libor Vondráček)**
  - Vypouští z komplexního pozměňovacího návrhu ke stavebnímu zákonu větu, podle níž by se o plánovací smlouvě obce se stavebníkem a o záměru, který je jejím předmětem, smělo konat místní referendum pouze před uzavřením smlouvy.
  - Zachovává tak občanům možnost vyvolat místní referendum o plánovací smlouvě i po jejím uzavření, pokud jsou splněny obecné podmínky zákona o místním referendu.
  - Podle autora by omezení referenda jen na dobu před podpisem smlouvy představovalo „neúměrný zásah“ do práva občanů a oslabilo místní samosprávu a přímou demokracii, například když zastupitelstvo uzavře smlouvu bez dostatečné veřejné diskuse nebo když po podpisu vyjdou najevo nové skutečnosti.
  souvislost: souvisí | důvod:  | autoři: ['Libor Vondráček']
  [odrážek 3]

**SD 1356/10 k tisku 67 (Zdeněk Hřib)**
  - Zavádí v horním zákoně spodní hranici sazby úhrady z vydobytých nerostů ve výši 5 % referenční ceny, takže vláda bude moci sazby stanovit jen v rozmezí 5 až 10 %; pokud nařízení vlády stanoví sazbu nižší, platí přímo ze zákona 5 %.
  - Mění rozdělení výnosu úhrady u stavebního kamene a štěrkopísků tak, že obci připadne 64 % místo dosavadních 40 % (dosud 50 % státní rozpočet a 10 % kraj).
  - Stanoví, že pro úhradové období zahájené před účinností zákona se použijí dosavadní pravidla.
  - Zdůvodňují to tím, že sazby jsou u řady nerostů výrazně nižší než 5 %, u některých kolem 1 až 2,5 %, a že obce nesou dopady těžby, jako je nákladní doprava, prašnost, hluk a zátěž místních komunikací.
  souvislost: sporné | důvod: Mění horní zákon, který tisk také novelizuje, ale v oblasti výše úhrad z vydobytých nerostů a jejich rozdělení mezi stát, kraje a obce, zatímco tisk se týká územního plánování a povolování staveb. | autoři: ['Zdeněk Hřib', 'Olga Richterová', 'Ivan Bartoš', 'Veronika Kovářová']
  [odrážek 4]

**SD 1353/10 k tisku 67 (Karel Haas)**
  - Doplňuje do stavebního zákona, že regulační plán se považuje za rozhodnutí v části věci v řízení o povolení záměru.
  - Stanoví, že u záměru v území s regulačním plánem posuzuje stavební úřad záměr jen v rozsahu, který nebyl posouzen už při vydání regulačního plánu, včetně závazných stanovisek dotčených orgánů, vyjádření vlastníků sítí a námitek účastníků řízení.
  - Podle autorů pořízení regulačního plánu dnes stavebníkovi ani okolí „nic podstatného nepřináší“; návrh se proto vrací k myšlence dřívějšího stavebního zákona, podle něhož mohl regulační plán nahradit územní rozhodnutí, aby se již vyřešené otázky neposuzovaly znovu.
  souvislost: souvisí | důvod:  | autoři: ['Karel Haas', 'Jiří Havránek']
  [odrážek 3]

### CELKEM opus@medium: {'input_tokens': 16.0, 'output_tokens': 16101.0, 'cache_read_input_tokens': 9706.0, 'cache_creation_input_tokens': 206252.0, 'cost_usd': 1.974, 'sec': 149.691}
```
