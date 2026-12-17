#!/bin/sh
# Vitrine visual: abre o jogo em janela (1280x720) numa partida do mapa
# aleatório Mainland com a civ escolhida como jogador 1; o gatilho
# tools/mars_port/zz_showcase.js põe as construções e unidades dela perto do
# centro e leva a câmera por elas, e este script grava uma imagem da janela a
# cada 3 segundos em <pasta>. Mostra no fim os erros e avisos do jogo.
#
# Os arquivos temporários (gatilho, script de interface, .json do mapa) são
# apagados no fim.
#
# Uso (na pasta do mod):  sh tools/mars_port/showcase.sh <civ> <pasta> [segundos]
MOD=$(cd "$(dirname "$0")/../.." && pwd)
NAME=$(basename "$MOD")
REV=$(echo "$MOD" | sed -n 's|.*/snap/0ad/\([0-9]*\)/.*|\1|p')
LOG="$HOME/snap/0ad/$REV/.local/state/0ad/log/interestinglog.html"
CIV=${1:?civ}
OUT=${2:?pasta}
WAIT=${3:-150}
mkdir -p "$OUT"

cp "$MOD/tools/mars_port/zz_showcase.js" "$MOD/maps/scripts/zz_showcase.js"
cp "$MOD/tools/mars_port/zz_showcase_gui.js" "$MOD/gui/session/zz_showcase_gui.js"
cat > "$MOD/maps/random/zz_showcase.json" <<JSON
{
	"settings": {
		"Name": "Vitrine",
		"Script": "mainland.js",
		"Description": "Arquivo temporário de tools/mars_port/showcase.sh.",
		"SupportedBiomes": "generic/",
		"PlayerPlacements": ["circle"],
		"CircularMap": true,
		"TriggerScripts": ["scripts/TriggerHelper.js", "scripts/zz_showcase.js"]
	}
}
JSON
trap 'rm -f "$MOD/maps/scripts/zz_showcase.js" "$MOD/gui/session/zz_showcase_gui.js" "$MOD/maps/random/zz_showcase.json"' EXIT

(cd /tmp && timeout "$WAIT" snap run 0ad -mod=public -mod="$NAME" \
	-autostart="random/zz_showcase" -autostart-size=256 -autostart-players=2 -autostart-seed=11 -autostart-biome=generic/temperate \
	-autostart-civ=1:"$CIV" -autostart-civ=2:"$CIV" \
	-conf=windowed:true -conf=xres:1280 -conf=yres:720 -conf=pauseonfocusloss:false \
	-conf=view.scroll.speed:0 -conf=view.scroll.mouse.detectdistance:0 -conf=view.zoom.default:70 >/dev/null 2>&1) &
GAME=$!
i=0
while kill -0 "$GAME" 2>/dev/null; do
	sleep 3
	ID=$(xwininfo -name "0 A.D." 2>/dev/null | sed -n 's/^xwininfo: Window id: \(0x[0-9a-f]*\).*/\1/p')
	if [ -n "$ID" ]; then
		i=$((i + 1))
		import -silent -window "$ID" "$OUT/frame_$(printf %03d $i).png" 2>/dev/null
	fi
done
sed 's/<[^>]*>//g' "$LOG" | grep -E 'showcase|ERROR|WARNING' | sed 's/^WARNING: \[showcase\] /  /' | sort | uniq -c | sort -rn | cut -c1-400 | head -60
