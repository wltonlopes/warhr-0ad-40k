#!/bin/sh
# Autoteste das mecânicas trazidas do mars_wars: roda uma partida do modo
# batalha sem interface (rfs contra rfs, mapa Selva Amazônica) com o trigger
# tools/mars_port/zz_selftest.js e mostra o que ele registrou, mais os erros e
# avisos do jogo.
#
# Os dois arquivos temporários (o trigger em maps/scripts/ e um .json de mapa
# de teste) são apagados no fim.
#
# Uso (na pasta do mod):  sh tools/mars_port/selftest.sh [segundos de espera]
MOD=$(cd "$(dirname "$0")/../.." && pwd)
NAME=$(basename "$MOD")
REV=$(echo "$MOD" | sed -n 's|.*/snap/0ad/\([0-9]*\)/.*|\1|p')
LOG="$HOME/snap/0ad/$REV/.local/state/0ad/log/interestinglog.html"
WAIT=${1:-150}

cp "$MOD/tools/mars_port/zz_selftest.js" "$MOD/maps/scripts/zz_selftest.js"
cat > "$MOD/maps/random/battle/zz_selftest.json" <<JSON
{
	"settings": {
		"Name": "Autoteste",
		"Script": "battle/selva_amazonica.js",
		"Description": "Arquivo temporário de tools/mars_port/selftest.sh.",
		"Keywords": ["battle"],
		"CircularMap": true,
		"TriggerScripts": ["scripts/TriggerHelper.js", "scripts/zz_selftest.js", "scripts/BattleMode.js"]
	}
}
JSON
trap 'rm -f "$MOD/maps/scripts/zz_selftest.js" "$MOD/maps/random/battle/zz_selftest.json"' EXIT

(cd /tmp && timeout "$WAIT" snap run 0ad -mod=public -mod="$NAME" \
	-autostart="random/battle/zz_selftest" -autostart-size=256 -autostart-players=2 \
	-autostart-civ=1:rfs -autostart-civ=2:rfs -autostart-nonvisual 2>&1 | tail -c 3000 > "${SELFTEST_OUT:-/dev/null}")

sed 's/<[^>]*>//g' "$LOG" | grep -E 'selftest|ERROR|WARNING' | sed 's/^WARNING: \[selftest\] /  /'
grep -q 'selftest\] fim' "$LOG" || echo "AVISO: o autoteste não chegou ao fim em $WAIT s (aumente a espera)."
