# Předávací dokument – Shrnutí ze Sněmovny, dříve PSP-app (založeno 13. 11. 2026)

Projekt vznikl v prostředí, odkud **nebyl dosažitelný psp.cz** (blokovaný proxy) a nefungoval
GitHub CLI. Proto kód nikdy neběžel proti skutečným datům. Ověřený je jen proti napodobenině
(`tests/fake_psp.py`), která odráží **moje předpoklady** o formátu. Hlavním úkolem teď je
tyto předpoklady ověřit na skutečných datech a opravit, co nesedí.

## 1. Zadání (odsouhlasené s autorem)

Původní požadavek: aplikace, která projde web Poslanecké sněmovny (ideálně přes API),
stenoprotokoly ze všech schůzí a výsledky hlasování. Pro každého poslance pak ukáže:

1. **Přehled všech hlasování**: název hlasování, zda se účastnil a jak hlasoval.
   Název prokliká na detail hlasování.
2. **Log toho, co řekl** ve Sněmovně: primárně jeho vlastní slova, s možností dostat se
   ke kontextu celého jednání.
3. **Zjednodušenou verzi** s krátkým shrnutím, co řekl, a proklikem na plné znění.

Upřesnění z doptávání (odpovědi autora):

| Otázka | Rozhodnutí |
|---|---|
| Forma | Webová aplikace, sběr dat přes GitHub Actions každou půlnoc |
| Volební období | Hlasování **všechna dostupná**. Projevy (texty, shrnutí, fulltext) **od 2017**; starší autor vyřeší později (limit 1 GB GitHub Pages) |
| Shrnutí | Přes **autorovo Claude předplatné** (token z `claude setup-token` v GitHub Secrets) |
| Starší projevy bez shrnutí | **Postupně po dávkách**: každou noc nejdřív nové, pak starší od nejnovějších |
| Granularita shrnutí | **Bod pořadu**: jedno shrnutí všeho, co osoba řekla k jednomu bodu |
| Délka shrnutí | **Odrážky** |
| „Kontext celého jednání“ | **Odkaz na psp.cz** (na místo ve stenoprotokolu) |
| Proklik z hlasování | **Stránka hlasování na psp.cz** |
| „Zápisy“ | Nic navíc, stačí hlasování a stenoprotokoly |
| Kdo má stránku | **Všichni mluvčí** včetně neposlanců (ministři, hosté) a vystoupení **v roli předsedajícího** |
| Více období | **Samostatná stránka za každé období** |
| Funkce navíc | Filtry v hlasování, statistiky poslance, fulltext v projevech, seznam a hledání poslanců |
| Hosting | GitHub Pages, repo `JanSevic/shrnuti-ze-snemovny` (do 4. 12. 2026 `PSP-app`) |
| Čas běhu | Půlnoc **pražského času** (i po změně na letní čas) |
| Vzhled | Zatím bez požadavků, ladit se bude společně později |

Moje návrhy, které autor schválil („ano, pusť se do toho“):
- řazení hlasování od nejnovějších a označení zmatečných hlasování;
- opakované stažení stenoprotokolů, které se změnily (autorizace textů);
- globální fulltext přes všechny mluvčí;
- strop počtu volání Claude na jeden běh;
- komprese textů kvůli limitu 1 GB a kontrola velikosti v buildu.

**Rozhodnuto bez výslovného souhlasu (autorovi oznámeno až po dokončení, potvrdit):**
- body, kde osoba jen řídila schůzi, se neshrnují (zobrazí se „Pouze řízení schůze“);
- vystoupení kratší než 25 slov se místo shrnutí zobrazí celá;
- výchozí model shrnutí je `sonnet`, dávky po max. 8 bodech nebo ~12 000 slovech,
  strop 200 volání a 180 minut za běh;
- velmi dlouhé skupiny (>60 000 slov) se pro shrnutí zkracují;
- úvodní stránka má záložky Poslanci / Ostatní řečníci / Hledat v projevech;
- statistika hlasování jako na psp.cz (`sqw/pstat.sqw`): Hlasoval = A + N + zdržel se (C, F, K);
  Omluven = M; Nepřihlášen = @; základ = hlasování během mandátu bez zmatečných a bez W.
  Kódy `@` v době omluvy z tabulky `omluvy` (hl-<rok>ps.zip: id_organ, id_poslanec, den, od, do;
  prázdné od/do = celý den) se přeznačí na `M` – otevřená data u omluvených uvádějí `@`.
  Formát časů od/do v reálných datech neověřen (parser bere HH:MM i HH.MM), viz log „Omluvy: …“.

## 2. Architektura v kostce

```
nightly.yml: gate (půlnoc Praha) → data → summaries → site → deploy   (každá úloha vlastní limit)
  data:       cache restore → python -m pipeline build → cache save (vždy) → artefakt „data“
              (dist/ + state/work/); stahování má časový rozpočet PSP_FETCH_BUDGET_MINUTES
  summaries:  artefakt „data“ + release state → python -m pipeline summarize
              → release state (vždy) → artefakt „summary-status“
  site:       běží vždy, když doběhla data (i když shrnování selže / je přeskočené):
              artefakt „data“ + release state → write-sums → site + build-search.mjs + check-size
              → upload-pages-artifact → deploy
```

Stahování (14. 11. 2026, po prvních bězích na GitHubu):
- psp.cz **nepodporuje podmíněné požadavky** (vždy vrací celý soubor). Proto se o novém
  stažení rozhoduje podle stáří: ZIPy stenoprotokolů a `hl-*.zip` uzavřených období se
  z cache nestahují (kromě týdenní kontroly v neděli, `PSP_REFRESH_WEEKDAY`); ZIP schůze
  aktuálního období se stahuje znovu do `PSP_ZIP_RECHECK_DAYS` (60) dní od konce schůze;
  jednotlivé stránky do `PSP_PAGE_RECHECK_DAYS` (14) dní.
- Z GitHubu je psp.cz pomalé (~10 s na ZIP, ~8 s na stránku stahovanou zvlášť, občas
  „Connection refused“ / timeout). Stránky zvlášť se stahují v `PSP_FETCH_WORKERS` (2)
  souběžných požadavcích, nejnovější první, s průběžným výpisem každých 100 stránek.
  Po vyčerpání rozpočtu se použije cache a zbytek se dotáhne při dalším běhu.
- Chyba stažení jedné stránky build nezastaví (stránka se přeskočí, příště se zkusí znovu).
- psp.cz po ~150 rychlých požadavcích začne odmítat spojení / neodpovídat (rate limiting).
  `fetch` proto pauzu mezi požadavky přizpůsobuje: při odmítnutí, timeoutu nebo HTTP 429/5xx
  ji zdvojnásobí (nejvýš `PSP_MAX_DELAY` 30 s, respektuje `Retry-After`), po
  `PSP_BACKOFF_RECOVER` (20) úspěších v řadě ji zkrátí na polovinu. Navázání spojení má
  timeout 20 s (`PSP_CONNECT_TIMEOUT`), čtení 90 s. Změny pauzy jsou v logu („psp.cz nestíhá …“).

Zdroje (`PSP_BASE=https://www.psp.cz`):
- `eknih/cdrom/opendata/poslanci.zip`: `osoby`, `poslanec`, `organy`, `typ_organu`, `zarazeni`
- `eknih/cdrom/opendata/hl-<rok>ps.zip`: `hl<rok>s.unl` (hlasování), `hl<rok>h<N>.unl`
  (hlasy poslanců), `zmatecne.unl`
- `eknih/cdrom/opendata/schuze.zip`: `schuze`, `bod_schuze`
- `eknih/cdrom/opendata/steno.zip`: `steno` (turny), `rec` (vystoupení: osoba, aname, bod, druh),
  `steno_bod`
- `eknih/<rok>ps/stenprot/zip/index.htm` → `NNNschuz.zip` se stránkami `sSSSTTT.htm`;
  chybějící stránky se stahují zvlášť z `eknih/<rok>ps/stenprot/NNNschuz/sSSSTTT.htm`

Schémata tabulek jsou převzatá z `kokes/od` (`data/psp/mapping.json`) a dokumentace psp.cz.
Pořadí sloupců je v `pipeline/opendata.py` (`COLS`).

Výstupy pro web (`dist/data`):
- `periods.json`: období, počty, čas zpracování, číselník kódů hlasování
- `<P>/people.json`: osoby v období (poslanci i ostatní řečníci)
- `<P>/votes.json`: `{cols, rows}` všech hlasování
- `<P>/o/<id_osoba>.json`: detail osoby. Hlasování jsou uložená jako řetězec kódů
  `hlasovani.kody` od indexu `offset` do pole `votes.rows`.
- `<P>/s/<id_osoba>.json.gz`: projevy seskupené podle `key = "<schuze>-b<id_bod>"`
- `<P>/sum/<id_osoba>.json`: `{key: {s: ok|short|chair|pending, b: [odrážky]}}`
- `summary-status.json`: stav shrnování a info o posledním běhu
- `<P>/fotky.json` + `<P>/foto/<id_osoba>.jpg`: fotky poslanců (sloupec `poslanec.foto = 1`,
  URL `/eknih/cdrom/<rok>ps/eknih/<rok>ps/poslanci/i<id>.jpg`, 201×250 px). Stahují se jen jednou,
  nejnovější období první, v rámci časového rozpočtu. Podmínky psp.cz: fotky neměnit ani neořezávat,
  nepoužít komerčně ani pro volební kampaň, u fotky uvést „Foto: Kancelář Poslanecké sněmovny“.
- Účast a přehled hlasování se počítají jen z doby mandátu (`mask_to_mandate`): otevřená data
  obsahují u některých poslanců záznamy i mimo mandát.

## 3. Neověřené předpoklady – ověřit jako první

Seřazeno podle rizika. U každého je uvedeno, jak ho ověřit.

1. **HTML stenoprotokolů** (`steno.parse_page`). Předpokládám:
   - začátek vystoupení je `<p>` s odkazem `…detail.sqw?id=<id_osoba>`, jehož text je jmenovka
     („Poslanec Jan Novák“) na začátku odstavce, za ní `:` a text;
   - kotva `<a id|name="r<aname>">` je v odstavci nebo těsně před ním;
   - nadpis bodu je celý tučný odstavec;
   - odstavce před prvním řečníkem na stránce pokračují vystoupením z předchozího turnu;
   - obsah je v `#main-content` (jinak `body`) a navigační odstavce obsahují odkazy na
     `s*.htm` / `index.htm`;
   - kódování cp1250, pokud meta neříká jinak.

   *Ověření:* stáhnout pár stránek, např. `eknih/2021ps/stenprot/001schuz/s001002.htm` a jednu
   z 2017 a 2025, prohlédnout HTML a pustit na ně `parse_page`. Skutečné vzorky pak dát do
   `tests/fixtures/` a upravit `fake_psp.py`. V logu Actions hledat varování
   „parser žádné nenašel“ a krok „Statistiky parsování stenoprotokolů“ (`matched_rec`,
   `by_order`, `no_rec`, `osoba_mismatch`, `continuations`).
2. **`steno.zip` v opendata** existuje a má sloupce `steno(id_steno,id_org,schuze,turn,od_steno,jd,od_t,do_t)`,
   `rec(id_steno,id_osoba,aname,id_bod,druh)`, `steno_bod(id_steno,aname,id_bod)`.
   Dále předpokládám, že `rec.aname` odpovídá kotvě `r<aname>` na stránce a že `druh` 2/4 znamená
   předsedajícího. Bez `steno.zip` parser použije osobu z odkazu a hádá roli podle jmenovky.
3. **ZIPy stenoprotokolů**: umístění indexu (`zip/index.htm`, pro 2017 možná jen `zip/`),
   názvy `NNNschuz.zip`, názvy stránek uvnitř `sSSSTTT.htm`. Není jasné, co se děje při
   čísle turnu nad 999. Ověřit, jestli ZIPy existují i pro 2025 a jestli se aktualizují
   během probíhající schůze.
4. **Hlasování**: názvy souborů v `hl-<rok>ps.zip`, formát data (`DD.MM.YYYY` i `YYYY-MM-DD`
   jsou podporované), kódy `A,B/N,C,F,@,M,W,K`. Detail hlasování na psp.cz:
   `sqw/hlasy.sqw?g=<id_hlasovani>` (ověřeno z výsledků hledání).
5. **Období a kluby**: období = `organy.zkratka ~ ^PSP\d+$`, rok z `od_organ`. Kluby jsou
   orgány typu „Klub“ s rodičem = orgán období. Mandát se bere ze `zarazeni` do orgánu PSPx.
   Odkaz na osobu `sqw/detail.sqw?id=<id_osoba>`.
6. **Claude CLI v CI**: flagy `-p --output-format json --model --max-turns 1 --system-prompt`
   a `--tools ""` (při chybě se zkouší `--disallowedTools …`). Autentizace přes
   `CLAUDE_CODE_OAUTH_TOKEN`. Detekce vyčerpaného limitu je regex nad chybovou hláškou
   v `summarize.call_claude`. Ověřit lokálně jedním voláním a zkontrolovat tvar JSON výstupu
   (`result`, `is_error`).
7. **Pagefind**: Node API `createIndex` / `addCustomRecord` / `writeFiles`, verze 1.6.0. Lokálně
   funguje na malých datech; neznámá je velikost indexu a spotřeba paměti na plných
   datech (odhad stovky tisíc záznamů).
8. **GitHub Actions**: verze akcí (`checkout@v6`, `setup-python@v6`, `setup-node@v6`,
   `cache@v5`, `upload-pages-artifact@v5`, `deploy-pages@v5`). Gate pro půlnoc používá
   `github.event.schedule` a posun `TZ=Europe/Prague`. Neověřeno je i to, že se první běh
   vejde do 6 hodin a že release `state` půjde vytvořit s `GITHUB_TOKEN`.
9. **Podmíněné požadavky**: psp.cz posílá `ETag` / `Last-Modified` a respektuje
   `If-None-Match` / `If-Modified-Since`. Pokud ne, každou noc se stáhne všechno znovu.

## 3a. Ověřeno na skutečných datech (13. 11. 2026, období 10)

psp.cz je z lokálního prostředí dosažitelný. `python -m pipeline build --periods 10` proběhl
(první běh ~10 min, další ~7 min kvůli podmíněným požadavkům na stránky z posledních 60 dní).
Statistika: 4 548 stránek, 21 568 vystoupení; 14 537 spárováno podle kotvy, 6 145 podle pořadí,
12 zarovnáním osob, 874 bez `rec` (poslední schůze, data ještě nedoplněná), 39 neshod osoby.
Data období 10: 13,4 MB.

- **Bod 2 (steno.zip)**: existuje, sloupce sedí. `rec.druh`: 2/4 = řídí schůzi, 3/5 = řečník
  (3 = předseda PSP mluví jako řečník), u období ≤ 6 prázdné. **`rec.id_bod = 0` znamená
  „nevyplněno“** (~25 % záznamů, i uprostřed rozpravy) → bod se přenáší z předchozího
  vystoupení schůze, dokud nepřijde značka ze `steno_bod`.
- **Bod 1 (HTML)**: web: kotva `id="r<aname>"` je přímo na odkazu na osobu uvnitř `<b>`,
  obsah v `#main-content`. **Stránky v ZIPech nemají kotvy ani `<b>`** → párování podle pořadí,
  při rozdílném počtu zarovnání posloupnosti osob (`_align_by_osoba`). **Členové vlády mají
  odkaz na vlada.cz** místo `detail.sqw` → řečník se pozná podle odkazu + dvojtečky.
  Občas odkaz `detail.sqw?id=0` (chyba v datech) → osoba neznámá. Když `rec` nesouhlasí
  s odkazem (posunutý turn), věří se odkazu. Vzorky jsou v `tests/fixtures/steno/`.
- **Bod 3 (ZIPy)**: `zip/index.htm` funguje i pro 2017; ZIPy pro 2025 jsou jen do 23. schůze
  (novější se stahují po stránkách). Max. turn 651.
- **Bod 4 (hlasování)**: `hl2025s.unl`, `hl2025h1.unl`, `zmatecne.unl` (+ `omluvy.unl`).
  87 hlasování (bod 0) nemá název ani na psp.cz.
- **Bod 6 (claude CLI 2.1.x)**: flagy včetně `--max-turns` a `--tools ""` přijímá, JSON má
  `result`, `is_error`, `api_error_status` (401/403/404/429 → shrnování se zastaví).
  Skutečné shrnutí zatím nevyzkoušeno (čeká na souhlas autora – stojí limit).
- Zbývá: období 9 a 8, Pagefind na plných datech, kontrola webu v prohlížeči, GitHub Actions.

## 3b. Rozhodnutí a stav po 13. 11. 2026 (večer)

Odsouhlaseno autorem:
- **Shrnutí:** prompt v5 (`summarize.SYSTEM_PROMPT`): tvrzení připsaná řečníkovi, adresáti
  otázek, excesy doslovně v uvozovkách bez zjemňování (vč. fyzických potyček, rušení pořádku,
  výkřiků), tón jako poslední odrážka „Tón: …“ nad limit 6 odrážek, volný popis tónu.
- **Citace:** kontrola v kódu je přísná (politika – citlivé, netolerovat jiný tvar slova).
  Nedoslovná citace nebo chybějící tón → jedno opakování, pak uvozovky pryč + „(parafráze)“.
- **Model a úsilí:** Sonnet, `--effort high` pro vše. Logika „důležitých jednání“
  (`effort_for`: typ bodu A + rozsah/vyhrocenost B) zůstává pro případné snížení.
- **Strop:** 105 volání za noc ≈ 35 % týdenního limitu (měřeno: ~1 % za 21 volání se smíšeným
  úsilím; s high pro vše bude spotřeba vyšší – po prvních nocích porovnat `cost_usd` v
  `summary-status.json` s `/usage`).
- **Poznámky stenografů o osobách** (výkřiky, chování) se přiřazují osobě; shodná příjmení
  rozhoduje kontext, jinak se nepřiřadí; odhad je na webu označen.

Zjištění:
- Parser ověřen na všech obdobích (`scripts/check_parser.py`). Období 2 (1996–98) má stránky
  uspořádané podle bodů a chybí mu `rec` – pro případné zpracování starších projevů potřebuje
  vlastní stahování.
- `bod_schuze.id_typ`: 1 = 1. čtení, 2/3 = 2. čtení, 5 = 3. čtení, 13/14 = zákon vrácený
  prezidentem/Senátem, 0 = ostatní (odvozeno z nadpisů stenoprotokolů).
- Ne všechno je ve stenozáznamu: např. výkřik o menopauze (Ševčík, 10. období) stenografové
  nezapsali; zachytí se jen ve shrnutích těch, kdo na něj reagovali.

## 4. Stav a další kroky (k 4. 12. 2026)

Původní kroky 1–6 (ověření na skutečných datech, nasazení, první shrnutí) jsou hotové;
web běží, noční běh funguje. Aktuální stav:

- **Shrnutí:** 10. období hotové (kromě schůzí mladších 14 dní), 9. období zhruba z poloviny,
  8. období čeká. Strop volání za noc je v proměnné repozitáře `SUMMARY_MAX_CALLS`
  (autor ji nastavil po přechodu na předplatné Max); časový strop `SUMMARY_MAX_MINUTES` 180.
- **Rozpracováno na větvi `navrhy` – přehled návrhů osoby (nápad autora 4. 12. 2026):** ke každé
  osobě (a) návrhy zákonů, které podala jako předkladatel/spolupředkladatel, a (b) písemné
  pozměňovací návrhy (sněmovní dokumenty), každý se shrnutím. Procedurální návrhy
  z vystoupení do toho **nepatří** (jsou ve shrnutích projevů).
  Rozhodnutí autora (4. 12. 2026): shrnutí obsahu přes Claude u návrhů zákonů **i** pozměňovacích
  návrhů (shrnutí jsou hlavní přínos webu; prompt pro tohle použití se odladí společně);
  období jen poslední 3 (8.–10.), možná jen 2 – upřesnit; ministrům se zobrazí i vládní návrhy,
  které předložili; noční limit volání Claude dělit 50/50 mezi projevy a návrhy.
  Upřesnění autora: jen **10. a 9. období**, od nejnovějších (jako projevy). **Vždy prohledat
  metadata souborů** (novináři podle metadat odhalili návrhy připravené lidmi z firem, kterých se
  návrh týká).
  Nic se neimplementuje bez schváleného návrhu.
  *Metadata – vzorek 10. období (4. 12. 2026, `scripts/probe_metadata.py`, 29 PN + 11 zákonů):*
  DOCX mají `docProps/core.xml` (autor, naposledy upravil, revize, vytvořeno/upraveno, poslední
  tisk) a `app.xml` (organizace, šablona, doba úprav); ~25 % souborů metadata nemá vůbec.
  Signály: organizace ministerstva u poslaneckých návrhů a PN (MF, MV, MPSV, ÚVČR), autor
  s firmou („… | ARROWS …“ – advokátní kancelář) u poslaneckého návrhu, datum vytvoření
  starší než období (převzatý dokument), SharePoint `ContentTypeId`, Grammarly ID. Sledované
  změny, komentáře ani cesty k souborům ve vzorku nebyly. psp.cz runnerům často neodpovídá
  (ConnectTimeout u každého druhého požadavku) – stahování souborů musí mít vlastní rozpočet
  a cache (soubory PN se nemění, stačí jednou).
  *Vzorek 9. období (25 PN + 16 zákonů):* stejný obraz – organizace ministerstev u PN poslanců
  (MZe, MV, MMR, ÚVČR, MPSV) i u poslaneckých návrhů (Úřad vlády); tentýž autor souboru
  (JUDr. Jiří Beran, MF) u poslaneckých návrhů v 9. i 10. období – užitečné propojení přes
  osoby; u vládních návrhů cesty k šablonám s uživatelským jménem (`file:///C:\Users\…`).
  Hodnoty bez výpovědní hodnoty: „Autor“, „Microsoft Office User“, „python-docx“, „HP“.
  **Rozhodnutí autora (4. 12. 2026) – zobrazení metadat, varianta (b):** u každého dokumentu
  sbalitelné „Údaje ze souboru“ se všemi poli včetně jmen, bez hodnocení, a navíc zvýrazněné
  upozornění, když organizace nebo autor ukazuje mimo Sněmovnu (ministerstvo, firma).
  Automaticky se hodnotí jen organizace (u samotného jména nelze poznat příslušnost),
  s poznámkou, že metadata jsou vodítko, ne důkaz. Metadata se nedávají do promptu shrnutí.
  **Prompty** (koncept v `docs/prompty-navrhy.md`, připomínky autora 9. 12. 2026): návrh zákona –
  nejdřív uváděný důvod, pak hlavní opatření, nevynechat žádný aspekt; rozsah podle velikosti
  (malý ~3, střední ~6, velký až 10 odrážek, nikdy víc). Pozměňovací návrh – 1–4 odrážky
  a vždy posoudit souvislost s tiskem (**přílepky**). Obojí s vysokým úsilím (`--effort high`).
  Doplněno 9. 12.: **obecná část důvodové zprávy se posílá celá** (měřeno `scripts/probe_delky.py`
  na 56 návrzích 9./10. obd.: obecná část vládních medián 6–9 tis. slov, max 17 tis.; poslaneckých
  medián 1–1,3 tis., max 6,7 tis.; nic nad 30 tis.; pojistka 40 tis. slov jen proti chybnému
  rozdělení dokumentu). **Dopady (RIA a oddíly o dopadech) 1–2 odrážky** – jsou uvnitř obecné
  části, samostatnou přílohou tisku nejsou (`scripts/probe_ria.py`). Starší tisky mají hlavní
  soubor někdy jen jako .doc nebo PDF – implementace musí umět obojí.
  **Model:** autor předpokládal Opus; shrnutí projevů běží na Sonnetu (rozhodnutí z 11/2026,
  viz výše). Pro návrhy test obou: `scripts/probe_shrnuti.py sonnet,opus …` přes diag workflow
  s `claude=ano` (předá token předplatného; jen na větvi `navrhy`).
  **Rozhodnutí autora 10. 12. 2026** (po kontrole testu, `docs/kontrola-shrnuti-navrhu-2026-12-10.md`):
  model **Opus, úsilí high** (nejméně věcných chyb; medium jen o ~6 % levnější a horší);
  posílat **celý návrh** – paragrafové znění i celou důvodovou zprávu – jen se stropem proti
  přetečení (`CELKEM_MAX` 55 000 slov ≈ 175 tis. tokenů; zkracuje se nejdřív zvláštní část);
  **pevný počet odrážek** spočítaný v kódu a předaný modelu (zatím podle délky důvodové zprávy:
  < 2 500 slov 3, < 8 000 6, < 20 000 8, jinak 10 – kalibrace na 6 tiscích, technický návrh);
  **odrážka nejvýš 35 slov**; **přílepek přesně podle Ústavního soudu** (Pl. ÚS 41/23):
  PN, který nemá úzký vztah k předmětu ani k účelu původního návrhu – rozhoduje téma, ne
  měněný zákon. **Plný text nálezu ověřen 13. 12. 2026** (autor: „ověřit plný text“; usoud.cz,
  PDF nálezu vč. disentu a „Otázky a odpovědi“ ÚS): body 106–115 – přílepek = PN bez úzkého
  vztahu ani k předmětu (obsahu), ani k účelu původního návrhu (stačí jedno z toho, b. 113);
  rozhoduje obsah, ne měněný zákon (b. 109, 113–114: doručování v s. ř. s. vs. o. s. ř. je v
  pořádku; b. 115: i změna téhož kodexu může být přílepkem); účel konkrétně, ne abstraktně
  („ochrana základních práv“ nestačí, b. 112); technická ustanovení obsahově srovnatelná s
  původním návrhem souvisejí (b. 110). Druhé kritérium – PN nepodpořený širokým konsenzem
  (ústavní většina vč. ne malé části opozice, b. 117–118) – se z textu posoudit nedá; web proto
  píše „Možný přílepek“ s poznámkou, že nejde o rozhodnutí o ústavnosti. PROMPT_PN kritériu odpovídá.
  Otevřené: celý návrh + Opus zvýší spotřebu na volání (velké vládní návrhy ~3× vstup) –
  dělení nočního limitu 50/50 podle počtu volání nestačí, protože noční běh projevů už bere
  ~96 % pětihodinového limitu.
  *Zjištěno 10. 12.* (`scripts/probe_limit.py`): Claude CLI s `--output-format stream-json --verbose`
  vrací událost `rate_limit_event` s čerpáním předplatného – `unifiedWindows.five_hour.utilization`
  a `seven_day.utilization` (0–1, po 1 %), `resetsAt`, `status`. Rozpočet lze tedy hlídat přímo
  v procentech limitu, ne v přepočtu na API (autor používá předplatné, ne API). Kontextové okno
  modelů je 1 mil. tokenů (strop `CELKEM_MAX` je jen pojistka). Autor souhlasí s posíláním PN
  po tiscích (kontext tisku jednou na dávku). Pozn.: noční běh projevů bere víc, protože autor
  zvýšil strop volání, aby lépe využil limit Max.
  Upřesnění autora 10. 12.: PN se posílají **se vším, co dostal model shrnující tisk** (hlavně
  paragrafové znění, které PN mění) – tedy celý tisk jako kontext dávky PN téhož tisku.
  Noční běh smí vyčerpat **až 100 % pětihodinového limitu**. **Týdenní limit** (autor 10. 12.):
  ideálně vyčerpat celý; na začátku týdenního okna čerpat tak, aby samotná shrnutí za týden
  spotřebovala 50 %, ke konci okna čerpat agresivněji (zbytek). Návrh mechanismu viz odpověď
  10. 12. (sledovat podíl automatu přes rozdíly `seven_day.utilization`, ke konci okna strop
  na celkové čerpání). **Dělení projevy/návrhy** (autor 10. 12.): v první řadě **novější první**
  napříč oběma frontami; při stejné novosti (stejné datum) 50/50 podle spotřebovaného limitu.
  **Implementace (10. 12. 2026, větev `navrhy`, do main jen se souhlasem autora):**
  `pipeline/navrhy.py` (data), `dokumenty.py` (text a metadata souborů), `navrhy_shrnuti.py`
  (prompty v4 z `scripts/probe_shrnuti.py`, PN dostávají celý text tisku), `claude.py` (volání
  CLI se `stream-json`, limit, společná fronta), záložka „Návrhy“ na stránce osoby (`web/app.js`).
  Datum PN ze stránky `ppn.sqw?id=&o=` (jedna stránka na osobu místo stránky na každý PN;
  záloha `sd.sqw`, pak datum nejbližšího staršího PN); odrážky se kontrolují v kódu a při
  porušení se návrh jednou shrne znovu. Stav: `state/navrhy-summaries.jsonl.gz` a
  `state/limit.json` v GitHub Release `state`.
  **Rozhodnutí autora 10. 12. (odpověď na technické volby):** shrnují se **všechny návrhy
  zákonů** 9. a 10. období (i Senát, kraje, vláda); hlavní je samostatná sekce webu
  „Návrhy zákonů“ s přehledem všeho (záložka období `#/<obd>/zakony`, data
  `data/<obd>/zakony.json` + `zsum.json`), přiřazení osobám je navíc. U vládních návrhů se na
  organizaci upozorňuje, jen když to není ministerstvo. „Přednesen ve 2. čtení“ jen kladně –
  souhlas. Stahování 60 min za noc – souhlas; soubory se po převodu mažou – souhlas.
  Remíza 50 : 50 se měří **skutečnou spotřebou limitu** z `rate_limit_event` (přírůstky
  `five_hour.utilization`), ne cenou API. Do kontextu PN přidat **usnesení výborů**
  (komplexní pozměňovací návrh; `tisky_za` id_druh 8, strop `NAVRHY_USNESENI_MAX_SLOV`
  40 000 slov, verze promptu n2). U státního rozpočtu doplnit důvodovou zprávu ze
  samostatných příloh. Proměnnou repozitáře `SUMMARY_MAX_CALLS` smazat (workflow ji už
  nečte; smazání musí udělat autor v nastavení repozitáře – proxy cloudového prostředí
  zápis do nastavení Actions nepovoluje). Starou větev `claude/gracious-meitner-3o0ef3`
  smazat (totéž – musí autor). **Do main nic, dokud to nebude důkladně otestované,
  odladěné a autorem schválené.**
  *Zkouška 10. 12. večer* (`probe_navrhy.py 10 80`, kód po rozhodnutích autora): psp.cz večer
  odpovídal rychle – za 26 min staženo vše (1 996 souborů): 188 návrhů zákonů (90 vládních,
  98 ostatních) s textem u všech, 1 139 z 1 140 PN s textem i datem, usnesení výborů u 56 tisků
  (108 usnesení, nejvíc 12 948 slov u 77/10), 501 PN „přednesen“. Státní rozpočet má v číselníku
  druh 3 (dřív se vůbec nepočítal mezi zákony); důvodová zpráva z přílohy nalezena u 324, 94 a 17.
  Důvodová zpráva pod nadpisem „Odůvodnění“ (100/10) nebo jen „Obecná část“ (193/10) – doplněno.
  Úlohy: 188 zákonů + 216 dávek PN; odrážky 3/6/8/10: 60/46/48/34. Texty nad strop 55 000 slov
  (zkráceny): 64/10 (319 tis.), 144/10 (220 tis.), 63, 67, 189, 300, 367, 69.
  *Doplnění autora 10. 12. (2):* PN se po novém usnesení výboru **shrnou znovu** (hash PN zahrnuje
  kontext tisku včetně usnesení); u vládních návrhů se nehlásí ani Úřad vlády. Dlouhé tisky
  (`scripts/probe_dlouhe.py`): 64/10 (doprovodný zákon k zákonu o účetnictví, přes 110 částí
  měnících jiné zákony) 319 tis. slov = paragrafové znění 91 tis. + obecná část DZ 26 tis. +
  zvláštní část 202 tis.; 144/10 (cizinecký zákon) 221 tis. (105 + 15 + 101); 63/10 (zákon
  o účetnictví) 138 tis.; 67/10 (stavební zákon, poslanci) 119 tis. Strop 55 000 slov by u nich
  zahodil zvláštní část a velkou část paragrafového znění – autor to považuje za velkou chybu.
  **Rozhodnutí autora 10. 12. (3):** posílat celé paragrafové znění, strop **250 000 slov**
  (`NAVRHY_MAX_SLOV`), gigantickým návrhům povolit **až 15 odrážek**; návrhy delší než strop
  (dnes jen 64/10) shrnout **po dílech** (varianta B): dílčí shrnutí skupin částí, pak celkové
  shrnutí z nich. K státnímu rozpočtu přidat **svazky A i B** dokumentace. Implementace (verze
  promptu n3; technické volby Clauda, ke schválení): „gigantický“ = celý tisk nad 55 000 slov
  (`OBRI_SLOV`) → 15 odrážek; díl nejvýš 120 000 slov (`NAVRHY_DIL_SLOV`), dělí se po `ČÁST …`
  paragrafového znění a „K části …“ zvláštní části, každý díl dostane i obecnou část DZ;
  dílčí shrnutí ≤ 25 odrážek po ≤ 40 slovech (`PROMPT_DIL`); u dávek PN k obřím tiskům se kontext
  tisku zkracuje (nejdřív zvláštní část, pak podklady, pak znění), aby se vešel pod strop.
  Z textu DOCX se odstraňují kódy polí Wordu (obsah, odkazy na stránky – `TOC`, `PAGEREF`,
  `SEQ`). Na webu u rozpočtu odkazy na svazky A a B.
  *Ověřeno na skutečných datech 11. 12.:* tisk 64/10 (318 808 slov) → 3 díly: paragrafové znění
  (91 tis.), zvláštní část DZ 1 (119 tis.), zvláštní část DZ 2 (83 tis., od „K části padesáté
  šesté“); každý díl s obecnou částí DZ (26 tis.). 144/10 (220 tis.) jde jedním voláním
  s 15 odrážkami. Svazky A/B se poznají podle písmena svazku u názvu; titulní list
  „Dokumentace“ s obsahem (t0324j0.docx, t0017j0.pdf) se dřív chybně bral jako A i B –
  opraveno. Správně: 324/10, 17/10, 94/10, 32/9, 315/9, 549/9 (A 6–8 tis. slov, B 25–35 tis.;
  B v 9. obd. jen PDF); 805/9 neověřeno (psp.cz během zkoušky neodpovídal). Kódy polí Wordu
  v textech po úpravě nezůstávají.
  **Autor 11. 12.:** schválil 4 technické volby výše (55 000 slov → 15 odrážek, díl 120 tis.,
  dílčí shrnutí ≤ 25 × 40 slov, zkracování kontextu PN). Pro PN je důležitější paragrafové znění
  (v jakém kontextu se co mění) – zůstává celé, stejně jako obecná část DZ. Zvláštní část DZ
  se u obřích tisků **vybírá cíleně**: nejdřív oddíly „K části …“ k částem, na které PN v dávce
  odkazují („v části padesáté šesté“, „čl. LXXX“ → část podle paragrafového znění), zbylé místo
  oddíly od začátku, vynechaná místa označená. Hash PN se počítá z kontextu bez výběru (shrnutí
  nezávisí na tom, s jakými PN je v dávce). Místo pro tisk = 250 000 − max(12 000, skutečná délka
  PN v dávce) − usnesení. Ověřeno (`scripts/probe_pn_obri.py 10 64`): 64/10 má ve zvláštní
  části 150 oddílů „K části …“ (největší k části 23: 72 tis. slov), 141 článků přiřazeno
  k částem; oba PN k tisku (SD 2620 – 20 tis. slov, SD 2346) dostaly zdůvodnění všech částí,
  na které odkazují. Státní rozpočet: vlastní důvodová zpráva (t0324i0) má jen ~1 000
  slov; skutečné zdůvodnění čísel je ve svazku B „Zpráva k návrhu zákona o státním rozpočtu“
  (t0324l0, 28 tis. slov: priority, příjmy, výdaje, komentáře ke kapitolám, vztahy k EU, tabulky)
  a A „Makroekonomický rámec, fiskální politika a výdajový rámec“ (t0324k0, 8 tis.).
  *Zkouška shrnutí přes Claude 11. 12.* (`scripts/probe_shrnuti_navrhy.py`, se souhlasem autora;
  běhy 48765604713 a 48776533002): 383/10 (10 odrážek), 324/10 s A+B (10), 313/10 (3), 64/10
  po 3 dílech + celkové (15) – vše v pravidlech (počet, ≤ 35 slov); 9 volání = 16 %
  pětihodinového limitu (64/10 sám ~10 %), 1 % týdenního; volání 0,3–1,9 min. Dvě volání
  opravná (důvod se nelogoval – doplněno `opakuji (…)`). PN: SD 2620 a SD 2346 k 64/10
  (kontext 230–238 tis. slov, zvláštní část vybraná cíleně, souvislost souvisí / nesouvisí)
  a nejnovější dávka 4 PN k 77/10; 3 volání = 12 % pětihodinového limitu, bez oprav.
  SD 2620 má se zkopírovaným platným zněním 231 tis. slov, po jeho odříznutí ~20 tis.
  Opraveno 11. 12. (autor: „oprav chyby, kterých sis všiml“): (1) cíleně vybraná zvláštní část
  je v kontextu PN až na konci, takže začátek (znění, obecná část) je u všech dávek k témuž obřímu
  tisku stejný, a další dávky k tomuto tisku jdou hned po sobě (`NavrhyFronta.navazuje`, přednost
  i před frontou projevů) – zbytek vstupu se vezme z cache promptu (prompt caching = opakovaný
  stejný začátek vstupu se nezpracovává znovu a čerpá méně limitu). **Ověřeno 11. 12. (běh
  48840765254): cache se nevyužije vůbec** – `cache_read_input_tokens` 4 388 (jen systémový prompt)
  ze 2,3 mil. vstupních tokenů, a to ani u opakovaného volání SD 2620 se stejným kontextem.
  Příčina: `claude -p` dává bod cache (cache breakpoint) jen na konec systémového promptu a na
  konec zprávy; celý vstup je jeden blok, takže shodný začátek se z cache nevezme. Týká se všech
  dávek PN (každá platí celý kontext tisku znovu), nejen obřích tisků. Návrh: stálou část
  kontextu tisku dát do systémového promptu (ke kterému cache funguje), PN do zprávy.
  Spotřeba: 3 volání k 64/10 = 16 % pětihodinového limitu. **Provedeno 11. 12. (autor: „Zkusme
  tu zkoušku“, commit 3d42667):** kontext tisku (znění, obecná část, usnesení výborů) je v
  systémovém promptu za pravidly PN (`PN_TISK_UVOD`), ve zprávě jen PN a u obřích tisků cíleně
  vybraná zvláštní část. Systémový prompt se předává souborem (`--system-prompt-file system.txt`
  v dočasném adresáři) – u obřích tisků má až ~1,7 MB a jeden argument příkazu smí mít nejvýš
  128 KiB. Dávky PN k témuž tisku jdou po sobě u všech tisků (můj návrh; mírně mění pořadí
  „od nejnovějších“). Hash shrnutí PN se nemění, `NAVRHY_PROMPT_VERSION` zůstává n3 (v ostrém
  úložišti zatím nic není). **Ověřeno 11. 12. (běh 48897906472, 77/10, 2 dávky = 12 PN):** 1.
  volání zapsalo do cache 119 tis. tokenů, 2. volání (jiná dávka) přečetlo z cache 81 856 tokenů
  (celý kontext tisku) a zapsalo jen 15 tis.; opravné volání SD 792 (citace „duální kariéru“
  nebyla doslovná) taky 81 856 z cache. Celkem 3 volání = 6 % pětihodinového limitu (1. dávka
  ~5 %, 2. dávka +1 %, oprava +0 %); dřív stála jedna dávka bez cache ~6 %. Souvislost u
  1130/890/889/887 stejná jako v prvním běhu (souvisí / sporné / nesouvisí / sporné).
  **Obří tisk 64/10 (12. 12., běh 48975297278, SD 2346 + SD 2620, každý zvlášť):** 1. volání
  zapsalo do cache 787 tis. tokenů, 2. přečetlo jen 383 tis. a 372 tis. zapsalo znovu (+6 %
  pětihodinového limitu; 1. volání neznámo, limit už byl načatý – celkem odhadem ~15 %).
  Shrnutí obou PN v pořádku, bez oprav (SD 2620 souvisí, SD 2346 nesouvisí). Domněnka, že se
  stálá část lišila podle velikosti dávky, byla **mylná** (ověřovací běh 49014717056 ukázal
  stejných 382 863 tokenů z cache). Úprava `rezerva`/`zv_navic` (aabeffa) přesto zůstává – řeší
  jiný případ: malá dávka by se s tiskem vešla celá a velká ne, pak by se systémové prompty lišily
  (test `test_davky_pn_k_obrimu_tisku_stejna_stala_cast`). **Skutečná příčina:** z cache se čte
  celá stálá část (znění, obecná část, dokumentace ≈ 383 tis. tokenů); cíleně vybraná zvláštní
  část ve zprávě má u 64/10 dalších ≈ 370–400 tis. tokenů, protože výběr dorovnává volné místo
  do stropu oddíly od začátku (`zv_vyber`), a ta se platí u každé dávky i opravy znovu.
  **Ověřovací běh 49014717056:** limit před během 25 %, po 3 voláních (SD 2620 + oprava, SD 2346)
  35 % + neznámá cena posledního volání. **`rate_limit_event` hlásí stav na začátku volání**
  (volání s 787 tis. tokeny zápisu ukázalo +0 %, jeho cena se objevila až u dalšího volání), takže
  přírůstek patří předchozímu volání: 1. volání ~7 %, 2. ~3 %, 3. odhadem ~3 %. Totéž zkresluje
  rozdělení 50 : 50 v `claude.run` (spotřeba se připíše frontě dalšího volání) i týdenní podíl
  shrnutí (cena posledního volání běhu se nezapočte). **Opraveno 12. 12. (autor: „Ano a ano“):**
  (a) `zv_vyber` bere ze zvláštní části jen úvod a oddíly k částem, které PN v dávce mění, bez
  dorovnávání dalšími oddíly; (b) `Limit.zacatek_volani()` před každým voláním – přírůstek se
  připíše frontě předchozího volání (`Limit.podle_front`, z toho `run` bere 50 : 50) a po běhu
  `_stav_po_behu` udělá krátké volání („OK“, týmž modelem jako poslední volání), aby se
  započetla i cena posledního volání (pětihodinový i týdenní podíl). Hash PN beze změny
  (počítá se z kontextu bez výběru). **Ověřeno 12. 12. (běh 49035414933, 64/10):** limit před
  během 23 %, po běhu 28 % včetně posledního volání. SD 2620 (mění celou část o daních z příjmů,
  výběr zvláštní části ~73 tis. slov – oprávněně) zapsal 666 tis. tokenů a stál 5 %; SD 2346
  (výběr ~12 tis. slov) přečetl 383 tis. z cache, zapsal 45 tis. a stál < 1 %. Celkem ~5 %
  místo ~13 %, bez oprav; shrnutí obou PN obsahově stejná jako dřív (souvisí / nesouvisí).
  Fronta `navrhy` má `limit_5h` 0,05 = celá spotřeba (dřív se cena posledního volání ztrácela).
  **Větší zkouška jako v noci 12. 12. (autor: „Udělej větší zkoušku“, 30 % pětihodinového limitu,
  jen fronta návrhů; `scripts/probe_noc.py 10 0.30`, běh 49036763651):** stahování 25 min
  (193 tisků, 1140 PN, vše s textem), 408 úloh; limit 30 → 58 % (týdenní 39 → 42 %), 43 volání,
  hotovo 5 návrhů zákonů (386, 385, 383, 381, 380) a 83 PN, zbývá 378 úloh; vše `ok`, žádné
  selhání, odrážky ≤ 35 slov, souvislost 62 souvisí / 13 nesouvisí / 8 sporné (namátkou
  zkontrolováno, rozumné). **14 ze 43 volání bylo opravných** (11× odrážka přes 35 slov,
  3× nedoslovná citace, 1× 5 odrážek u PN); oprava návrhu zákona posílá celý text znovu, takže
  stojí stejně jako první volání (t386 2 + 2 %, t383 1 + 1 %). SD 2662 a 2664 (Turek, téměř
  shodný text) mají shodné shrnutí. Report: shrnutí všech výsledků (mimo repozitář).
  **Úpravy 13. 12. (autor):** (a) text návrhu zákona (i celkové shrnutí obřího návrhu z dílů)
  je v systémovém promptu za pokyny (`ZAKON_DATA_UVOD`), zpráva obsahuje jen `ZAKON_ZPRAVA`
  a případnou opravu → opravné volání čte text z cache; hash beze změny tvaru, ale
  `NAVRHY_PROMPT_VERSION` = n4 (změna znění PROMPT_ZAKON; v ostrém úložišti nic není, nic
  nestojí). (b) Tolerance kontroly (autor: „překročení o 1 počtu bodů nebo o 5 slov“, upřesněno:
  do 40 slov tolerovat, nad 40 opravit; počet o jednu víc i méně): `ODRAZKA_TOLERANCE_SLOV` = 5,
  `ODRAZEK_TOLERANCE` = 1 (u PN 1–5); v pokynech pro Claude zůstává 35 slov a přesný počet.
  **Ověřeno 13. 12. (běh 49114358449, 386/383/381):** 3 volání bez oprav, limit 47 → 53 %
  (386 3 %, 383 2 %, 381 1 %; dřív i s opravami 7 %); tolerance zabrala u 383 (4 odrážky po
  37 slovech) a 381 (1 × 36) – dřív by šly na opravu; nejdelší odrážka 37 slov, počty přesné.
  Čtení textu z cache při opravě zákona se tím neověřilo (žádná oprava nebyla), mechanismus je
  stejný jako u PN a pokrývá ho test. (c) Autor se pozastavil nad „nesouvisí“ u PN k tisku 216/10 (rejstřík
  trestů): tisk 216 (`scripts/probe_tisk_obsah.py 10 216`) je poslanecká novela jen trestního
  zákoníku (3 900 slov) zavádějící jediný trestný čin – tajné podání návykové látky (spiking);
  PN SD 2391/2392/2450/2613 mění zákon o rejstříku trestů (výpisy pro práci s dětmi, evidence,
  tábory) – podle kritéria v PROMPT_PN (Pl. ÚS 41/23: úzký vztah k předmětu nebo účelu)
  výsledek odpovídá; autor si nechal ověřit plný text nálezu (viz výše), kritérium beze změny.
  **Web 13. 12. (autor):** z hlavičky odstraněn podtitul „· hlasování a projevy“ (i z `<title>`);
  patička zmiňuje texty návrhů na psp.cz a shrnutí projevů i návrhů; **jedno vyhledávací okénko**
  (záložka „Hledat“ u období i osoby) s volbou „v projevech i návrzích / jen v projevech / jen
  v návrzích“ (volba jen tam, kde jsou oba druhy). Autor zvolil **plné texty návrhů** v indexu
  (`navrhy.build` píše `state/work/search-navrhy-<obd>.jsonl.gz`: návrh zákona = úplný název,
  navrhovatel a text, PN = popis a text bez přiloženého platného znění; filtr Pagefind `druh`,
  u návrhu zákona `osoba` = všichni předkladatelé na webu). Odkaz z výsledku: návrh zákona →
  `#/<obd>/zakony?t=<ct>` (jen ten tisk, odkaz zpět na všechny), PN → `#/<obd>/o/<osoba>/navrhy/sd<č>`
  (karta zvýrazněná a odscrollovaná). Velikost indexu na skutečných datech zatím neověřena
  (web 311 MB z 1 GB; odhad +desítky MB).
  **Kontrola větve 13. 12. (agent, opravy schválil autor):** (a) náhradní fronta návrhů (příprava
  selhala) je jen pro čtení a úložiště se zapisuje jen při nových (i dílčích) shrnutích – dřív by
  prázdné úložiště přepsalo Release; (b) jiná chyba než StopSummaries (CLI zaseknuté 30 min =
  RuntimeError, nečekaný typ v odpovědi) = selhání jedné úlohy; (c) `scripts/stav-release.sh`:
  chyba stažení z Release ukončí úlohu, nenahraje se poškozený ani zmenšený soubor (i úloha site:
  raději nenasadit než web bez shrnutí – můj návrh); (d) pád CLI bez `result` se nevydává za limit
  (zpráva ze stderr), chyba jmenující model (Opus limit, 404) ukončí jen jeho frontu (rozpoznání
  odhadem); (e) `_find` jen celé označení, jedna odpověď jedné položce; (f) opravná a dělená volání
  mají přednost (`navazuje`, autor); (g) `diag.yml` vstupy přes env; (h) stránky dílčích tisků
  a PN bez souboru se po 7 dnech stáhnou znovu (`stranka_se_souborem`); (i) **týdenní limit:**
  když CLI po prvním volání nehlásí `seven_day`, běh skončí; před prvním voláním se strop počítá
  s koncem okna z `limit.json`; (j) **hash shrnutí návrhů jen z textů** (`_hash` vynechá atributy
  `<tisk|navrh|pn ...>`: název, předkladatelé/ministr, autor PN) – změna předkladatele nevede
  k novému shrnutí; PN se stejným textem se shrnou jednou. Ověření bodů 4 (soubory bez textu),
  9 a 10 (předkladatelé Rakušana) na skutečných datech: `scripts/probe_overeni.py`.
  Výsledek běhu 49127500939 (13. 12., psp.cz velmi pomalé – `orig2.sqw` opakovaně neodpověděl do 3 min,
  za 170 min staženo 307 souborů, odloženo 5739): 10. obd. – všech 154 stažených souborů (152 DOCX,
  2 PDF s textovou vrstvou) má text; 9. obd. se k souborům nedostalo; pět tisků bez textu = stažení
  selhalo, zkusí se znovu. Stránky dílčích tisků v cache (54) všechny se souborem, PN záloha nepoužita.
  Rakušan: web dává 24, 25, 120, 138, 146, 205, 206, 214, 313 – 138 má jen `tisky.id_osoba`
  (`predkladatel` prázdný, jediný předkladatel), 25 je vládní návrh (navrhovatel „ministr vnitra“, nejspíš předložen ještě
  vládou P. Fialy), který psp.cz v `tisky.sqw?nz=` (jen poslanecké) neuvádí; ministrům se vládní
  návrhy zobrazují podle rozhodnutí autora – rozdíl je tedy v pořádku.
  **Před nasazením (autor 13. 12.):** noční výpis hlásí počet souborů bez textu podle druhu
  (`soubory_bez_textu`; podporu `.doc`/OCR řešit až podle čísel). Pomalost psp.cz se neřeší.
  Zkouška celého nočního běhu z větve bez shrnutí a bez nasazení (vstup `nasadit` v `nightly.yml`;
  „Aktualizace vzhledu“ bere web jen z běhů na main), pak snímky webu autorovi ke schválení.
  Návrhy jdou na web **hned po sloučení** a shrnutí se doplňují postupně („Shrnutí zatím není
  hotové…“). Smazání `SUMMARY_MAX_CALLS` a staré větve udělá autor, nasazení to neblokuje.
  **Zkouška 13. 12. (běh 49153208231, bez shrnutí a nasazení):** vše prošlo; data 70 min
  (návrhy 60 min: staženo 5 794 souborů, odloženo 1 760 – psp.cz večer rychlé), web 4 min.
  Tisky s textem 734 z 735, PN 1 997 z 3 954 (zbytek příště). 9. obd.: 197 souborů starého
  Wordu `.doc` bez textu, 10. obd.: 0. Web 437,6 MB z 950 MB (pagefind 251 MB, data 186 MB).
  Snímky (`scripts/nahledy.py` přes diag.yml, běh 49161314850): bez chyb JavaScriptu.
  **Starý Word `.doc` (13. 12.):** `dokumenty.doc_text` čte Word 97–2003 (olefile, tabulka kusů
  textu – piece table) bez dalších programů; neumí zašifrované soubory a Word 6/95. Dřívější `.doc`
  bez textu se jednou stáhnou znovu (`DOC_VERSION`, klíč `doc_v` v sidecaru). Ověření
  (`scripts/probe_doc.py 9`, běh 49164736157): 9. obd. 197 souborů `.doc`, text u 193, ukázky
  čitelné. Bez textu zůstaly 240693-25561-39653, 244992-26055-40565, 244993-26056-40566,
  248714-27231-42391 (příčina nezjištěna – zašifrování, starší formát nebo chyba stažení).
  Přeškrtnutý (rušený) text z PN zůstává v textu vedle nového („5 10 %“), stejně jako dosud.
  **Autor 13. 12. schválil sloučení `navrhy` do `main`;** návrhy jdou na web hned, shrnutí se
  doplňují postupně v nočních bězích.
  (2) SD 1130/10 jméno předkladatele v textu vůbec nemá („podávám“, bez podpisu), proto
  Claude vrátil prázdné `autori`; do výstupu se teď vždy přidá i autor podle sd.zip (bez duplicit).
  Pole `autori` web zatím nezobrazuje. (3) Log „text pro kontext zkrácen na …“ ukazuje skutečnou délku.
  Lepší zdroj než psp.cz (průzkum 10. 12.): soubory tisků a PN 9. a 10. období v plném
  rozsahu jinde nejsou (Hlídač státu, e-Sbírka/e-Legislativa, ODok KPL, Senát ani zrcadla na
  GitHubu je nenabízejí; e-Legislativa/ODok jen část vládních návrhů před podáním). Doporučení:
  zůstat u psp.cz a každý soubor stahovat jen jednou do trvalého úložiště.
  *Zkouška na skutečných datech 10. 12.* (`scripts/probe_navrhy.py`, 10. obd., odpoledne, psp.cz
  většinu času neodpovídal): za 72 min stažen text 55 tisků (DOCX), PN zatím žádný (stahují se
  až po tiscích; cache se mezi nocemi zachovává, takže se postupně doplní). Odrážky 3/6/8/10:
  8/15/16/10. Bez rozpoznané důvodové zprávy byly 3 tisky (`scripts/probe_dz.py`): dva vládní
  návrhy usnesení k rozpočtům fondů (mají id_druh návrhu zákona, teď se vyřazují podle názvu
  bez „zákon“) a státní rozpočet 324/10, jehož důvodová zpráva je v samostatných přílohách
  (shrne se jen z paragrafového znění, 3 odrážky). Organizace mimo Sněmovnu: 3× Ministerstvo
  financí u poslaneckých návrhů.
  *Ověřeno 4. 12. 2026* (průzkum `scripts/probe_tisky.py`, `probe_tisky2.py` přes diag workflow):
  - `tisky.zip`: `tisky` (24 sloupců dle dokumentace k=1303: id_tisk, id_druh, id_stav, ct, cislo_za,
    id_navrh, id_org, id_org_obd, id_osoba, navrhovatel, nazev_tisku, predlozeno, rozeslano, …,
    uplny_nazev_tisku, …, t_url, …), `predkladatel(id_tisk, id_osoba, poradi, typ)` – typ 1 =
    připojil se později; podle dokumentace jen při více předkladatelích, jinak `tisky.id_osoba`;
    u vládních návrhů je tam příslušný ministr. Tabulka `navrh_podpis` (zpětvzetí podpisu) je
    v dokumentaci, ale v ZIPu chybí. Kontrola na V. Rakušanovi (10. obd.): psp.cz `tisky.sqw?nz=`
    uvádí 24,120,138,146,205,206,214,313, `predkladatel` dává 24,25,120,146,205,206,214,313 –
    rozdíl (25, 138) dořešit. Počty návrhů zákonů (8./9./10. obd.): poslanecké a jiné nevládní
    406/172/98, vládní 355/361/86.
  - `sd.zip`: `sd_dokument(id_dokument, id_obdobi, cislo, typ, nazev, predkladatel, ct, id_x, end)`,
    typ 13 = písemný pozměňovací návrh, `id_x` = id_osoba autora (ověřeno 16 = 16 u Rakušana),
    `ct` = číslo tisku. Jen jeden autor (spoluautoři jen v textu). Počty PN (6.–10. obd.):
    393/1812/3633/2814/1138.
  - **Platnost podání PN** (`scripts/probe_platnost.py`): psp.cz ji u SD neeviduje (dokumentace k=1309,
    stránka `sd.sqw?cd=&o=` stav nemá), ale **dá se odvodit** ze souhrnného tisku „Pozměňovací
    a jiné návrhy“ (`tisky_za.id_druh = 10`, např. 488/7 v 9. obd.): platně podané návrhy jsou
    v něm s odkazem „(SD 3118)“ a jménem poslance, který je přednesl (nemusí být autor), a písmenem
    (C.1.). U 488/7 nalezeno 77 ze 134 SD k tisku (regex bral jen první číslo za „SD“ – možná
    podhodnoceno). Návrh bez souhrnného tisku = zatím nepřednesen. Výjimka: státní rozpočet
    (94/3 v 10. obd.) má návrhy v příloze PDF/XLSM, ne v DOCX. Doplňkově se přihlášení dá najít
    ve stenoprotokolech („přihlásit k pozměňovacímu návrhu evidovanému pod číslem 1448“).
  - Popis PN (krátký text autora, často prázdný) je jen na webu: `sqw/ppn.sqw?id=<osoba>`
    (číslo, tisk, soubor, popis, datum) a na `historie.sqw`. Soubory: `sqw/text/orig2.sqw?idd=…`
    vrací přímo .docx (starší i .doc/.pdf); vzorek 4 PN: 500–8 400 slov. Text návrhu zákona:
    `sqw/text/tiskt.sqw?O=<obd>&CT=<ct>&CT1=0` → PDF i DOCX (návrh + důvodová zpráva).
- **Přejmenování (rozhodnutí autora 4. 12. 2026):** web se bude jmenovat „Shrnutí ze Sněmovny“,
  adresa `shrnuti-ze-snemovny` (místo `psp-app`). Důvod: shrnutí projevů jsou to, co web
  nabízí navíc oproti psp.cz (statistiky tam jsou také). Stará adresa `/psp-app/` nemá
  zůstat ani přesměrovat (rozhodnutí autora). Hotovo: repozitář přejmenoval autor; User-Agent,
  názvy v dokumentaci a package.json upraveny. Kód nemá absolutní cesty /psp-app/ a workflow
  pracují s aktuálním repozitářem, takže přejmenování nic nerozbíjí. Titulek a lišta webu
  (varianta A, schválil autor 4. 12. 2026): lišta „Shrnutí ze Sněmovny · hlasování a projevy“,
  titulek „Shrnutí ze Sněmovny – hlasování a projevy“, podstránky „<název> – Shrnutí ze Sněmovny“.
  Ověřeno 4. 12. 2026: www.jansevic.cz/shrnuti-ze-snemovny/ vrací 200, /psp-app/ i /PSP-app/ 404
  (jansevic.cz a jansevic.github.io přesměrují 301 na www.jansevic.cz).
- **Odloženo autorem:** jména adresátů ve shrnutích (viz část 5).
- Větve `oprava-kontrola` (sloučená) a `ladeni-kontextu` (ladicí skript, nesloučit) zůstaly
  na GitHubu.
- **Modely (23. 12. 2026):** aliasy `sonnet`/`opus` v CLI ukazují na Sonnet 5.6 / Opus 5.6 –
  produkce je tedy používá bez změny kódu. Srovnání s 5.5 (`scripts/probe_modely.py`, diag běh
  51410938366): kvalita srovnatelná, 5.6 stručnější a čtivější, spotřeba limitu podobná. Autor
  rozhodl zůstat u aliasů (posunou se samy s novou verzí CLI).
- **Workflow „Jen shrnutí“ (`shrnuti.yml`, 23. 12. 2026):** ruční spuštění bez stahování z psp.cz
  (data = artefakt `data` posledního úspěšného nočního běhu, 2 dny). Vstup `soubeh` (1–8): frontu
  si rozdělí N souběžných úloh podle hashe (`SUMMARY_SHARD` „i/N“: projevy po bodech, návrhy po
  tiscích), úloha `slouceni` sjednotí úložiště (`scripts/sloucit_stav.py`) a nahraje do Release.
  Sdílí skupinu `nightly` – GitHub drží jen jeden čekající běh skupiny, takže spuštění při čekajícím
  nočním běhu ho zruší. Nenasazuje, na web shrnutí dá noční běh.
  Zkušenost 23.–24. 12. (dvojnásobné limity): 1 vlákno nestihlo vyčerpat pětihodinové okno
  (~2,6 % týdne/h); 8 úloh ho vyčerpalo za 55 min (5 229 skupin), jedno okno ≈ 8 % týdenního
  limitu, takže brzdou je pětihodinové okno. Souběžná volání předplatné neodmítalo.
- **Stav 24. 12. 2026:** všechny projevy z uzavřených schůzí shrnuté (úložiště 36 838 záznamů),
  návrhy: zákony 729 ok / 1 bez textu, PN 3 049 ok / 924 bez textu – nic dalšího k shrnutí.

## Přiřazení vystoupení k bodům (oprava 14. 11. 2026)

- `rec.id_bod` chybí u vystoupení mimo projednávaný bod (přednostní práva na začátku
  dne, návrhy k pořadu, po přerušení). 10. období: 15 411 záznamů s bodem, 5 120 bez bodu
  na hranici bodů, jen 179 bez bodu uvnitř rozpravy k jednomu bodu (9. období obdobně).
- Dřív se taková vystoupení přilepila k bodu předchozího vystoupení téže schůze (i z jiného
  dne) – shrnutí pak neodpovídala názvu bodu (nahlášeno u V. Rakušana). Nově: značka bodu
  na téže stránce → jinak bod jen tehdy, když předchozí i následující záznam s bodem mají
  stejný bod (`infer_missing_bods`) → jinak skupina za den „Mimo projednávaný bod (přednostní práva, pořad schůze,
  procedurální vystoupení)“ (`MIMO_BOD`; autor zvolil jeden obecný název místo odhadu druhu).
- Ověřování na reálných datech: workflow „Diagnostika dat osoby“ (`diag.yml`) – vypíše
  data osoby z hotového webu, `rec`/`steno_bod`/nadpisy stránek (`scripts/diag_turns.py`)
  nebo souhrn `--stats` do logu běhu (logy jsou čitelné přes `gh api .../jobs/<id>/logs`).
- Web běží na https://jansevic.cz/shrnuti-ze-snemovny/ (GitHub Pages s vlastní doménou; do 4. 12. 2026 /psp-app/).

## Kontrola správnosti dat (14. 11. 2026)

Workflow „Diagnostika dat osoby“ s parametrem `kontrola` (např. `8 9 10`) spustí
`scripts/audit.py` a `scripts/audit_probe.py` nad cache a posledním webem a vypíše podezřelá
místa (jmenovka vs. přiřazená osoba, role, body chybějící v bod_schuze, vystoupení bez `rec`,
značky bodů, součty statistik hlasování). Spustit lze i na větvi (`ref`), nic nenasazuje.

Nalezeno a opraveno (větev `oprava-kontrola`):
- 9. období: ~730 vystoupení připsáno jiné osobě. Stránky ze ZIPů 2021 nemají odkaz na osobu
  a `rec` je v některých turnech posunuté (hlavně 112. schůze) – text předsedajícího se připsal
  ministrovi, text poslance předsedajícímu (a jako „řízení“ se neshrnul). Nově: když příjmení
  osoby z `rec` v jmenovce není a jmenovka jednoznačně patří jiné osobě, platí jmenovka
  (`osoba_dle_jmenovky` ve statistice). Zbylé neshody jsou změny příjmení (Opltová/Řehková).
- Body z `rec`, které v bod_schuze chybí (sloučené rozpravy, sliby – ~2 400 vystoupení
  v 8. období, ~1 300 v 9.), měly název „Mimo projednávaný bod“. Nově nadpis ze stenoprotokolu.
- Web: pohlaví žen je v otevřených datech „Ž“ (výjimečně „Z“), statistiky hlasování testovaly
  jen „Z“ → u většiny poslankyň mužský rod.

Zjištěno, neřešeno (ke zvážení s autorem):
- `steno_bod.aname` nesouvisí s kotvami `r<aname>` (shoda <1 %); pravidlo „značka bodu na
  stránce“ se uplatní jen výjimečně (1× za období). Neškodí, ale nic nepřináší.
- 10. období: 941 vystoupení bez `rec` (stránka má víc vystoupení než data; nejnovější schůze
  rec zatím nemá vůbec) – bod se přebírá z předchozího vystoupení schůze, případně nadpis
  stránky. Zkušební omezení na týž den zvýšilo počet „mimo bod“ o ~800 (hlavně 10. schůze),
  proto vráceno; správnost obou variant neověřena.
- Shrnutí se cachují jen podle textu, ne podle názvu bodu. Když se změní jen přiřazení bodu
  (text skupiny stejný), zůstane shrnutí vytvořené s původním názvem bodu.
- Shrnování šlo od nejnovějších schůzí, u kterých psp.cz ještě nemusí mít úplná data.
  Vyřešeno (rozhodnutí autora 14. 11. 2026): shrnují se jen schůze, které už mají v `rec`
  záznamy a skončily aspoň před `SUMMARY_MIN_AGE_DAYS` (14) dny. Úplnost `rec` po stránkách
  podmínkou být nemůže – i staré schůze mají část stránek bez `rec` natrvalo (8. období:
  92 ze 119 schůzí, 10. schůze 10. období 125 z 306 stránek). Neověřeno: zda psp.cz u
  čerstvých schůzí doplňuje `rec` postupně (např. 34. schůze 10. období 8 dní po konci:
  134 z 651 stránek bez `rec`) – sledovat řádek „Schůze zatím neuzavřené…“ v logu.
- **Nekonkrétní adresáti ve shrnutích** („poslankyni vzkazuje“, „reaguje na dotaz poslance“),
  řešeno 4. 12. 2026, odloženo autorem. Příčina: model vidí jen vystoupení jedné osoby a jméno
  adresáta v textu často nezazní. Měření (10. období, 8 840 dvojic předchozí řečník → řečník,
  `scripts/probe_context.py` na větvi `ladeni-kontextu`): adresát je často o 2–5 řečníků dřív
  (řetězení faktických poznámek), takže samotný „předchozí řečník“ by vedl ke špatným jménům.
  Zvažovaná varianta: seznam posledních ~6 řečníků rozpravy + očištěný konec předchozího
  projevu (~50 slov) + poslední věta předsedajícího; autor ji zatím zamítl kvůli riziku chyb.
  Zamýšlený postup: nejdřív otestovat lokálně přes subagenty, pak přeshrnout vše (verze promptu).
- Texty posílané ke shrnutí obsahují značky stránek „*** Neprošlo jazykovou korekturou,
  neautorizováno!“ – šum; odstranit až při příštím zvýšení verze promptu (změna textu = nové shrnutí).
- `omluvy.unl` pro 9. období obsahuje každý záznam až ~2 000× (992 673 řádků, 28 573
  unikátních) – výsledek to nemění, jen log ukazuje přehnaný počet.

## 5. Známé slabiny a nápady (neřešit bez domluvy)

- **Statistika hlasování se liší od psp.cz o 23 hlasování** (ověřeno 14. 11. 2026 na 10. období,
  data hl-2025ps.zip ze 14. 11. 01:54, devět poslanců: Havlíček, Adamec, Babiš, Bartoň,
  Bartošová, Bendl, Berkovcová, Bouška, Bureš). psp.cz (`sqw/pstat.sqw`) má u všech celkem
  2651 hlasování, my 2674 (2702 minus 28 zmatečných ze `zmatecne.unl`). Jde o stejných 23
  hlasování pro všechny; omluvy a kategorie jinak sedí, procento „Hlasoval“ na desetinu.
  Vyloučeno: nejnovější hlasování (zpoždění), sousedé zmatečných, celá schůze/den,
  výsledek, počet přihlášených, prázdný název. Domněnka: psp.cz má vlastní seznam vyřazených
  hlasování, který v otevřených datech není. Autor rozhodl nechat zatím tak, bez poznámky
  na webu. Možné další kroky: dotaz na Sněmovnu, nebo porovnání se seznamem hlasování
  na pstat.sqw pro jednoho poslance (pokud ho psp.cz vypisuje).

- **Spotřeba předplatného na shrnutí** (změřil autor 14. 11. 2026): jeden noční běh shrnutí
  (`SUMMARY_MAX_CALLS` 105, sonnet, úsilí high; autor pak výchozí strop snížil na 50) bere 8–9 % týdenního limitu a 96 %
  pětihodinového (session) limitu, tedy je těsně pod stropem. Autor rozhodl nechat beze
  změny. Kdyby bylo potřeba šetřit: méně volání za noc, střední úsilí pro krátké skupiny
  (`effort_for` v kódu je připravené), nebo shrnovat jen obden.

- `actions/cache` ukládá každou noc nový klíč s celou cache (stovky MB až GB). Zvážit
  stabilnější klíč nebo ukládat jen při změně.
- `web/app.js` → `otherPeriods` načítá `people.json` všech období kvůli odkazům
  „Další období“. Lepší by byl jeden malý index osoba → období.
- Turny neveřejných jednání se značí souborem `.404` v cache; zmizí se smazáním cache.
- Ruční hlasování (`druh_hlasovani = R`) nemají hlasy jednotlivců a u osob se nezobrazí.
- **Nejvýš jednou za týden** (`PSP_MIN_REFETCH_DAYS`, 7): ZIP ani stránka stenoprotokolu
  stažená před méně než týdnem se znovu nestahuje, i když spadá do okna kontrol
  (`PSP_ZIP_RECHECK_DAYS`, `PSP_PAGE_RECHECK_DAYS`). Stáří se čte z `fetched` v `.meta.json`.
  Tabulky otevřených dat (hl-*.zip, schuze, steno, poslanci) se kontrolují dál každou noc.
- **Jistič výpadku** (`fetch.py`): psp.cz občas runnerům GitHubu úplně přestane navazovat
  spojení (14. 11. 2026: ~2 h ConnectTimeout, každá stránka ~1,5 min marných pokusů). Po
  `PSP_OUTAGE_FAILS` síťových chybách za sebou se na psp.cz přestane chodit, vše se vezme
  z cache a chybějící soubory se dotáhnou příští noc; každých `PSP_OUTAGE_PROBE_MINUTES`
  se zkusí jeden požadavek. V souhrnu stránek je „cache“ = použita starší kopie.
- Workflow `web.yml` (Aktualizace vzhledu) potřebuje artefakt `site` z nočního běhu, který
  se drží 30 dní. Pokud noční běh měsíc neproběhne úspěšně, je nutné ho nejdřív spustit.
  Workflow sdílí skupinu `nightly`, takže čeká, dokud noční běh neskončí.
- Ve veřejném repu GitHub po 60 dnech bez commitu vypíná plánované workflow.
- Projevy před rokem 2017 jsou odložené (limit 1 GB). Možnosti řešení byly s autorem
  probrány: externí úložiště (např. Cloudflare R2) nebo vlastní server.
- Testy v `tests/fake_psp.py` kopírují moje předpoklady. Dokud v nich nejsou skutečné
  vzorky, nedokazují správnost parsování.
