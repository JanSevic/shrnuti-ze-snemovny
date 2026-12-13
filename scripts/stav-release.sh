#!/usr/bin/env bash
# Stažení a nahrání uložených shrnutí (GitHub Release „state“) tak, aby přechodná chyba nikdy
# nepřepsala hotová shrnutí (nález kontroly 13. 12. 2026):
#   stahni SOUBORY…  stáhne soubory, které v Release jsou; když stažení nebo kontrola selže,
#                    skončí chybou (dřív se chyba sítě tvářila jako „soubor zatím není“ a běh
#                    začal s prázdným úložištěm, které pak přepsalo to v Release). Počet záznamů
#                    každého úložiště si zapíše do state/.radku-<soubor>.
#   nahraj SOUBORY…  nahraje soubory zpět; vynechá poškozený soubor a úložiště, které má méně
#                    záznamů, než kolik se stáhlo (úložiště shrnutí se nikdy nezmenšuje).
# Používá gh (GH_TOKEN, GH_REPO) a adresář state/.
set -euo pipefail

cmd=${1:?stahni|nahraj}; shift
mkdir -p state

zkus() {  # zkus POPIS PŘÍKAZ… – až 4 pokusy s rostoucí pauzou
  local popis=$1; shift
  for i in 1 2 3 4; do
    if "$@"; then return 0; fi
    echo "$popis: pokus $i selhal" >&2
    [ "$i" -lt 4 ] && sleep $((i * 15))
  done
  return 1
}

v_poradku() {  # kontrola celistvosti souboru
  case "$1" in
    *.gz) gzip -t "$1" ;;
    *.json) python -c 'import json, sys; json.load(open(sys.argv[1], encoding="utf-8"))' "$1" 2>/dev/null ;;
    *) true ;;
  esac
}

radku() { gzip -dc "$1" | grep -c . || true; }

seznam_assetu() {
  local out
  if out=$(gh release view state --json assets --jq '.assets[].name' 2>&1); then
    printf '%s\n' "$out"
    return 0
  fi
  if grep -qi "not found" <<<"$out"; then
    return 3  # Release ještě neexistuje (první běh)
  fi
  echo "$out" >&2
  return 1
}

case "$cmd" in
  stahni)
    rc=0
    for i in 1 2 3 4; do
      assets=$(seznam_assetu) && rc=0 && break || rc=$?
      [ "$rc" -eq 3 ] && break
      echo "Seznam souborů v Release: pokus $i selhal" >&2
      [ "$i" -lt 4 ] && sleep $((i * 15))
    done
    if [ "$rc" -eq 3 ]; then
      echo "Release 'state' zatím neexistuje – první běh."
      exit 0
    elif [ "$rc" -ne 0 ]; then
      echo "::error::Nepodařilo se zjistit obsah Release 'state' – bez uložených shrnutí nepokračuji"
      exit 1
    fi
    for f in "$@"; do
      if ! grep -qxF "$f" <<<"$assets"; then
        echo "$f v Release zatím není."
        continue
      fi
      if ! zkus "Stažení $f" gh release download state -p "$f" -D state --clobber; then
        echo "::error::$f se nepodařilo stáhnout – nepokračuji, aby se uložená shrnutí nepřepsala"
        rm -f "state/$f"
        exit 1
      fi
      if [[ "$f" == *.json ]] && ! v_poradku "state/$f"; then
        # neplatný limit.json: Limit začne znovu (jako nové týdenní okno), běh kvůli tomu nestojí
        echo "::warning::$f v Release je neplatný – pokračuji bez něj"
        rm -f "state/$f"
        continue
      fi
      if ! v_poradku "state/$f"; then
        echo "::error::$f se nepodařilo stáhnout celý – nepokračuji, aby se uložená shrnutí nepřepsala"
        rm -f "state/$f"
        exit 1
      fi
      if [[ "$f" == *.jsonl.gz ]]; then
        radku "state/$f" > "state/.radku-$f"
        echo "$f: $(cat "state/.radku-$f") záznamů"
      fi
    done
    ;;
  nahraj)
    files=()
    chyba=0
    for f in "$@"; do
      p="state/$f"
      [ -f "$p" ] || continue
      if ! v_poradku "$p"; then
        echo "::error::$f je poškozený – nenahrávám"
        chyba=1
        continue
      fi
      if [[ "$f" == *.jsonl.gz ]] && [ -f "state/.radku-$f" ]; then
        pred=$(cat "state/.radku-$f"); ted=$(radku "$p")
        if [ "$ted" -lt "$pred" ]; then
          echo "::error::$f má $ted záznamů, staženo jich bylo $pred – nenahrávám, aby se shrnutí neztratila"
          chyba=1
          continue
        fi
        echo "$f: $pred → $ted záznamů"
      fi
      files+=("$p")
    done
    if [ "${#files[@]}" -gt 0 ]; then
      if ! gh release view state >/dev/null 2>&1; then
        gh release create state --title "Stav zpracování (neměnit ručně)" \
          --notes "Automaticky udržované soubory s hotovými shrnutími projevů a návrhů a čerpáním limitu." --prerelease
      fi
      zkus "Nahrání" gh release upload state "${files[@]}" --clobber
    fi
    exit "$chyba"
    ;;
  *)
    echo "neznámý příkaz $cmd" >&2
    exit 2
    ;;
esac
