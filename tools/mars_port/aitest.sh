#!/bin/sh
# Observação da IA: roda uma partida comum sem interface (imperial contra necron, as
# duas pela IA Petra + AIStrategist, num mapa de escaramuça do jogo base) com o trigger
# tools/mars_port/zz_aitest.js e mostra o censo que ele registra a cada 2
# minutos de jogo (24 minutos ao todo), mais os erros do jogo.
#
# Os arquivos temporários (o trigger em maps/scripts/ e a cópia do mapa em
# maps/skirmishes/) são apagados no fim. AITEST_MAP troca o mapa.
#
# Uso (na pasta do mod):  sh tools/mars_port/aitest.sh [segundos de espera]
# AITEST_CIV1 e AITEST_CIV2 trocam as civs (padrão: imperial contra necron).
MOD=$(cd "$(dirname "$0")/../.." && pwd)
NAME=$(basename "$MOD")
REV=$(echo "$MOD" | sed -n 's|.*/snap/0ad/\([0-9]*\)/.*|\1|p')
LOG="$HOME/snap/0ad/$REV/.local/state/0ad/log/interestinglog.html"
WAIT=${1:-240}

MAP=${AITEST_MAP:-alpine_valleys_2p}
ZIP="/snap/0ad/$REV/binaries/data/mods/public/public.zip"
cp "$MOD/tools/mars_port/zz_aitest.js" "$MOD/maps/scripts/zz_aitest.js"
# Cópia do mapa de escaramuça do jogo base, com o trigger ligado.
unzip -p "$ZIP" "maps/skirmishes/$MAP.pmp" > "$MOD/maps/skirmishes/zz_aitest.pmp"
unzip -p "$ZIP" "maps/skirmishes/$MAP.xml" | sed 's|^  "CircularMap": |  "TriggerScripts": ["scripts/TriggerHelper.js", "scripts/zz_aitest.js"],\n  "CircularMap": |' > "$MOD/maps/skirmishes/zz_aitest.xml"
trap 'rm -f "$MOD/maps/scripts/zz_aitest.js" "$MOD/maps/skirmishes/zz_aitest.pmp" "$MOD/maps/skirmishes/zz_aitest.xml"' EXIT

(cd /tmp && timeout "$WAIT" snap run 0ad -mod=public -mod="$NAME" \
	-autostart="skirmishes/zz_aitest" \
	-autostart-civ=1:${AITEST_CIV1:-imperial} -autostart-civ=2:${AITEST_CIV2:-necron} -autostart-ai=1:petra -autostart-ai=2:petra \
	-autostart-nonvisual 2>&1 | tail -c 2000 > "${AITEST_OUT:-/dev/null}")

sed 's/<[^>]*>//g' "$LOG" | grep -E 'aitest|ERROR|WARNING' | sed 's/^WARNING: \[aitest\] /  /' | cut -c1-900
grep -q 'aitest\] fim' "$LOG" || echo "AVISO: a partida não chegou ao fim em $WAIT s (aumente a espera)."
