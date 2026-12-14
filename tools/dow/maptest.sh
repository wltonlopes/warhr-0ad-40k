#!/bin/sh
# Gera cada mundo do 40k numa partida sem interface (IA contra IA) e mostra os
# erros e avisos do jogo. Uso (na pasta do mod): sh tools/dow/maptest.sh [segundos] [mapa ...]
MOD=$(cd "$(dirname "$0")/../.." && pwd)
NAME=$(basename "$MOD")
REV=$(echo "$MOD" | sed -n 's|.*/snap/0ad/\([0-9]*\)/.*|\1|p')
LOG="$HOME/snap/0ad/$REV/.local/state/0ad/log/interestinglog.html"
WAIT=${1:-45}
shift 2>/dev/null
MAPS=${*:-$(cd "$MOD/maps/random" && ls w40k_*.json | sed 's/\.json$//')}
for m in $MAPS; do
	echo "== $m"
	(cd /tmp && timeout "$WAIT" snap run 0ad -mod=public -mod="$NAME" -autostart="random/$m" -autostart-size=256 \
		-autostart-players=4 -autostart-civ=1:imperial -autostart-civ=2:orks -autostart-civ=3:eldar -autostart-civ=4:necron \
		-autostart-ai=1:petra -autostart-ai=2:petra -autostart-ai=3:petra -autostart-ai=4:petra \
		-autostart-nonvisual >/dev/null 2>&1)
	sed 's/<[^>]*>//g' "$LOG" | grep -E 'ERROR|WARNING' | grep -v ParamNode | sort | uniq -c | sort -rn | head -15
done
